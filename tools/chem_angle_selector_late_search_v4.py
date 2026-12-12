"""Bounded v4 beam search, exact attempt ledgers and independent prefix replay."""

import gzip
import json
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.chemistry.relative_selector import RelativeCut
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_low_cost_member_v3 import _kill_group, _reference_from_record
from tools.chem_angle_low_cost_search_v3 import Meter, SearchLimit, metered, trace
from tools.chem_angle_selector_late_body_v4 import attribution
from tools.chem_angle_selector_late_contract_v4 import POLICY_SHA256
from tools.chem_angle_selector_late_cut_v4 import LateCut
from tools.chem_angle_selector_late_oracle_v4 import LateOracle
from tools.chem_angle_successor_contract import tape_rows
from tools.degree35_budget import trusted_registration

NODE = "angle-v4-current-support-node"
PREFIX = "angle-v4-verified-prefix"
MODULE = "tools.chem_angle_selector_late_run"


@dataclass(frozen=True)
class State:
    cut: LateCut
    events: tuple[GateEvent, ...]
    trail: tuple[tuple[str, str], ...] = ()

    @property
    def paid(self) -> int:
        return gate_counts(self.events)["charged"]

    def record(self) -> dict:
        return {
            "cut": self.cut.record(),
            "events": tape_rows(self.events),
            "trail": [list(row) for row in self.trail],
            "rank": self.cut.rank,
            "paid": self.paid,
        }

    def order(self) -> tuple:
        counts = gate_counts(self.events)
        return (
            self.paid + self.cut.rank,
            self.paid,
            counts.get("CX", 0),
            counts.get("X", 0),
            identity(tape_rows(self.events)),
        )


def queries(bank: tuple[int, ...], min_weight: int) -> Iterator[tuple[int, ...]]:
    yield from ((left,) for left in bank)
    yield from (
        (left, right)
        for left, right in combinations(bank, 2)
        if max(left.bit_count(), right.bit_count()) >= min_weight
    )


def _reference(spec: dict) -> RelativeCut:
    return _reference_from_record(trusted_registration(Path(spec["reference"]), spec["reference_sha256"]))


def node_phase(request: Path, digest: str) -> None:
    spec = trusted_registration(request, digest)
    directory = request.parent
    if spec["schema"] != NODE or spec["policy_sha256"] != POLICY_SHA256:
        raise ValueError("V4 node is missing its exact request identity")
    reference = _reference(spec)
    completed = 0
    candidates = 0
    duplicates: set[str] = set()
    status = "exhausted"
    reason = None
    with (
        (directory / "meter.bin").open("xb") as stream,
        gzip.GzipFile(directory / "attempts.jsonl.gz", mode="xb", mtime=0) as ledger,
    ):
        meter = Meter(stream, spec["query_limit"], spec["elimination_limit"])
        try:
            cut = LateCut.from_record(reference, spec["state"]["cut"], count=meter.elimination)
            oracle = LateOracle(cut, charge=meter.elimination)
            for query in queries(tuple(spec["bank"]), spec["min_weight"]):
                meter.query()
                trace(ledger, {"ordinal": meter.queries, "query": query, "status": "started"})
                outcome = oracle.query(*query)
                row = {"ordinal": meter.queries, "query": query, "certificate": outcome.record()}
                if outcome.status == "found":
                    reduction = oracle.realize(outcome)
                    reduced = reduction.record()
                    cost = gate_counts(reduction.events)["charged"]
                    key = identity((reduction.cut.record(), tape_rows(reduction.events)))
                    if reduction.cut.rank != cut.rank - 1 or cost not in (1, 2):
                        raise ValueError("V4 accepted local block lacks one exact paid rank reduction")
                    if spec["state"]["paid"] + cost + reduction.cut.rank > spec["ceiling"]:
                        row["status"] = "budget_pruned"
                    elif 2 * (len(spec["state"]["events"]) + len(reduction.events)) + 1 > spec["event_limit"]:
                        row["status"] = "event_pruned"
                    elif key in duplicates:
                        row["status"] = "duplicate"
                    else:
                        row["status"] = "retained"
                        name = f"candidate-{candidates}.json"
                        rows = tape_rows(reduction.events)
                        write_json(
                            directory / name,
                            {
                                "proof": reduced,
                                "attribution": attribution(spec["source"], rows, "directional_reduction"),
                            },
                            replace=True,
                        )
                        row["candidate"] = name
                        candidates += 1
                        duplicates.add(key)
                else:
                    row["status"] = "no_witness"
                trace(ledger, row)
                completed += 1
                if candidates == spec["child_limit"]:
                    status = "positive_stop"
                    break
        except SearchLimit as error:
            status, reason = "censored", str(error)
    write_json(
        directory / "result.json",
        {
            "status": status,
            "reason": reason,
            "queries_started": meter.queries,
            "queries_completed": completed,
            "gf2_eliminations": meter.eliminations,
            "candidates": candidates,
        },
    )


def _execute_node(directory: Path, spec: dict, seconds: float) -> str | None:
    path = directory / "request.json"
    write_json(path, spec)
    start = time.monotonic()
    argv = [sys.executable, "-m", MODULE, "_node", str(path), sha256(path)]
    with (directory / "stdout.log").open("xb") as out, (directory / "stderr.log").open("xb") as err:
        process = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True
        )
        try:
            code = process.wait(timeout=max(0, seconds - (time.monotonic() - start)))
        except subprocess.TimeoutExpired:
            return "node_wall_limit"
        finally:
            if process.poll() is None:
                _kill_group(process)
    if code:
        raise ValueError(f"V4 node failed ({code}), see {directory.name}/stderr.log")
    return None


def _extend(state: State, stage: Path, candidate: Path, source: dict, oracle: LateOracle) -> State:
    saved = read_json(candidate)
    reduction = oracle.reopen(saved["proof"])
    rows = tape_rows(reduction.events)
    if identity(saved["attribution"]) != identity(attribution(source, rows, "directional_reduction")):
        raise ValueError("V4 retained transition changed its tape attribution")
    return State(
        reduction.cut,
        (*state.events, *reduction.events),
        (*state.trail, (candidate.relative_to(stage).as_posix(), sha256(candidate))),
    )


def _progress(state: State, depth: int) -> dict:
    return {
        "rank": state.cut.rank,
        "paid": state.paid,
        "depth": depth,
        "bound": state.paid + state.cut.rank,
        "tape_sha256": identity(tape_rows(state.events)),
    }


def search(
    start: State, bank: tuple[int, ...], registered: dict, policy: dict, staging: Path, output: Path
) -> None:
    plan = policy["search"]
    is_cell = registered["reservation_name"] == "cell"
    max_depth = plan["depth_per_cell"] if is_cell else start.cut.rank
    max_nodes = plan["max_cell_expanded_nodes"] if is_cell else 2 * max_depth - 1
    query_limit = plan["max_cell_queries"] if is_cell else plan["max_member_queries"]
    elimination_limit = plan["max_cell_eliminations"] if is_cell else plan["max_member_eliminations"]
    deadline = time.monotonic() + registered["reservation"]["phases_seconds"]["search"] - 10
    reference = staging / "intake/reference.json"
    reference_sha = sha256(reference)
    ceiling = registered["ceiling"]
    history = [_progress(start, 0)]
    found = start
    beam = [start]
    status = "depth_reached"
    nodes = []
    total_q = total_e = 0
    for depth in range(1, max_depth + 1):
        level: dict[str, State] = {}
        capped = False
        for parent in beam:
            remaining = min(plan["node_seconds"], deadline - time.monotonic())
            if (
                len(nodes) >= max_nodes
                or remaining <= 0
                or total_q >= query_limit
                or total_e >= elimination_limit
            ):
                capped = True
                break
            directory = output / f"node-{len(nodes):03d}"
            directory.mkdir()
            spec = {
                "schema": NODE,
                "policy_sha256": POLICY_SHA256,
                "source": registered["source"],
                "reference": str(reference),
                "reference_sha256": reference_sha,
                "state": parent.record(),
                "bank": bank,
                "min_weight": plan["minimum_max_factor_weight_for_pairs"],
                "child_limit": plan["children_per_node"],
                "ceiling": ceiling,
                "event_limit": plan["max_complete_body_events"],
                "query_limit": query_limit - total_q,
                "elimination_limit": elimination_limit - total_e,
            }
            stop = _execute_node(directory, spec, remaining)
            meter_path = directory / "meter.bin"
            qs, es = metered(meter_path) if meter_path.is_file() else (0, 0)
            total_q, total_e = total_q + qs, total_e + es
            result_path = directory / "result.json"
            report = (
                read_json(result_path) if result_path.is_file() else {"status": "censored", "reason": stop}
            )
            if not stop and (report["queries_started"], report["gf2_eliminations"]) != (qs, es):
                raise ValueError("V4 node result disagrees with its attempt meter")
            capped |= stop is not None or report["status"] == "censored"
            node = {
                "name": directory.name,
                "status": "censored" if stop else report["status"],
                "reason": stop or report["reason"],
                "queries": qs,
                "eliminations": es,
            }
            nodes.append(node)
            files = sorted(directory.glob("candidate-*.json"))
            if files:
                with (directory / "replay-meter.bin").open("xb") as stream:
                    meter = Meter(stream, 0, elimination_limit - total_e)
                    try:
                        oracle = LateOracle(parent.cut, charge=meter.elimination)
                        for candidate in files:
                            child = _extend(parent, staging, candidate, registered["source"], oracle)
                            level.setdefault(identity((child.cut.record(), tape_rows(child.events))), child)
                    except SearchLimit:
                        capped = True
                    total_e += meter.eliminations
        if not level:
            status = "censored" if capped else "exhausted"
            break
        beam = sorted(level.values(), key=State.order)[: plan["beam_width"]]
        found = beam[0]
        history.append(_progress(found, depth))
    write_json(output / "selected.json", found.record())
    write_json(
        output / "result.json",
        {
            "status": status,
            "nodes": nodes,
            "queries": total_q,
            "gf2_eliminations": total_e,
            "progress": history,
            "selected_sha256": sha256(output / "selected.json"),
        },
    )


def _audit_attempts(
    directory: Path, oracle: LateOracle, bank: tuple[int, ...], weight: int, *, censored: bool
) -> dict:
    meter = directory / "meter.bin"
    qs, es = metered(meter) if meter.is_file() else (0, 0)
    path = directory / "attempts.jsonl.gz"
    dictionary = tuple(queries(bank, weight))
    first: dict[int, dict] = {}
    last: dict[int, dict] = {}
    started = completed = 0
    mentioned: set[str] = set()
    if path.is_file():
        try:
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                for line in stream:
                    if not line.endswith("\n") and censored:
                        break
                    record = json.loads(line)
                    ordinal, query = record["ordinal"], tuple(record["query"])
                    if not 0 < ordinal <= len(dictionary) or query != dictionary[ordinal - 1]:
                        raise ValueError("V4 search departed from frozen query order")
                    if record["status"] == "started":
                        if ordinal != started + 1 or started != completed:
                            raise ValueError("V4 query ledger has reordered or duplicate starts")
                        started += 1
                    else:
                        if ordinal != started or started != completed + 1:
                            raise ValueError("V4 query result lacks its exact start record")
                        completed += 1
                        if record["status"] == "no_witness":
                            first.setdefault(len(query), record)
                            last[len(query)] = record
                        if record["status"] == "retained":
                            name = record["candidate"]
                            if name in mentioned or not (directory / name).is_file():
                                raise ValueError("V4 query ledger lost its retained candidate")
                            candidate = read_json(directory / name)
                            if identity(candidate["proof"]["query"]) != identity(record["certificate"]):
                                raise ValueError(
                                    "V4 retained block certificate differs from its ledger query"
                                )
                            mentioned.add(name)
        except EOFError:
            if not censored:
                raise
    if not completed <= started <= qs <= len(dictionary) or (not censored and qs != started):
        raise ValueError("V4 saved query coverage disagrees with its attempt meter")
    report = directory / "result.json"
    if report.is_file():
        result = read_json(report)
        if (
            result["queries_started"] != qs
            or result["queries_completed"] != completed
            or result["gf2_eliminations"] != es
            or result["candidates"] != len(mentioned)
            or (result["status"] == "exhausted" and completed != len(dictionary))
        ):
            raise ValueError("V4 completed node has a different attempt inventory")
    checks = {row["ordinal"]: row for row in (*first.values(), *last.values())}
    for row in checks.values():
        proof = oracle.reopen_query(row["certificate"])
        if proof.status != "no_witness" or proof.lefts != tuple(row["query"]):
            raise ValueError("V4 independent negative certificate replay disagrees")
    replay_path = directory / "replay-meter.bin"
    replay_q, replay_e = metered(replay_path) if replay_path.is_file() else (0, 0)
    if replay_q:
        raise ValueError("V4 parent replay charged a search query")
    return {
        "node": directory.name,
        "queries": qs,
        "completed": completed,
        "eliminations": es + replay_e,
        "negative_checks": sorted(checks),
        "censored": censored,
    }


def reopen_search(
    start: State, bank: tuple[int, ...], registered: dict, policy: dict, staging: Path, output: Path
) -> tuple[State, dict]:
    stage = staging / "search"
    path = stage / "result.json"
    computed = read_json(path) if path.is_file() else None
    announced = {row["name"]: row for row in computed["nodes"]} if computed else {}
    states = {identity(start.record()): start}
    audits = []
    for directory in sorted(stage.glob("node-*")):
        request = directory / "request.json"
        if not request.is_file() and not computed:
            continue
        spec = read_json(request)
        if (
            spec["schema"] != NODE
            or spec["policy_sha256"] != POLICY_SHA256
            or identity(spec["source"]) != identity(registered["source"])
            or tuple(spec["bank"]) != bank
            or spec["min_weight"] != policy["search"]["minimum_max_factor_weight_for_pairs"]
            or spec["ceiling"] != registered["ceiling"]
            or spec["reference_sha256"] != sha256(staging / "intake/reference.json")
        ):
            raise ValueError("V4 independent phase disagrees with node input identity")
        parent = states[identity(spec["state"])]
        oracle = LateOracle(parent.cut)
        row = announced.get(directory.name)
        censored = row is None or row["status"] == "censored"
        audit = _audit_attempts(directory, oracle, bank, spec["min_weight"], censored=censored)
        audits.append(audit)
        for candidate in sorted(directory.glob("candidate-*.json")):
            child = _extend(parent, staging, candidate, registered["source"], oracle)
            if child.paid + child.cut.rank > registered["ceiling"]:
                raise ValueError("V4 independently replayed candidate exceeds the encoder bound")
            states[identity(child.record())] = child
    queries_started = sum(row["queries"] for row in audits)
    eliminations = sum(row["eliminations"] for row in audits)
    status = "censored"
    if computed is None:
        found = min(states.values(), key=lambda state: (state.cut.rank, state.order()))
        progress = [_progress(start, 0)]
        if found.cut.rank < start.cut.rank:
            progress.append(_progress(found, start.cut.rank - found.cut.rank))
    else:
        if set(announced) != {row["node"] for row in audits} or (
            computed["queries"],
            computed["gf2_eliminations"],
        ) != (queries_started, eliminations):
            raise ValueError("V4 independent attempt totals differ from the saved search")
        saved = trusted_registration(stage / "selected.json", computed["selected_sha256"])
        found = states[identity(saved)]
        status = computed["status"]
        progress = computed["progress"]
        expected_progress = {
            identity(_progress(item, start.cut.rank - item.cut.rank)) for item in states.values()
        }
        if any(identity(item) not in expected_progress for item in progress) or progress[-1] != _progress(
            found, start.cut.rank - found.cut.rank
        ):
            raise ValueError("V4 independent progress differs from retained prefix proofs")
        if status == "exhausted" and any(row["censored"] for row in audits):
            status = "censored"
    write_json(output / "attempt-audit.json", audits)
    return found, {
        "status": status,
        "drops": start.cut.rank - found.cut.rank,
        "initial_rank": start.cut.rank,
        "rank": found.cut.rank,
        "paid": found.paid,
        "queries": queries_started,
        "queries_completed": sum(row["completed"] for row in audits),
        "gf2_eliminations": eliminations,
        "censored_nodes": sum(row["censored"] for row in audits),
        "progress": progress,
    }
