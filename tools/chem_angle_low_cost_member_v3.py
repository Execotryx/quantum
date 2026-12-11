"""Bounded current-support ANGLE v3 member search and independent encoder reopen."""

import argparse
import os
import signal
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path, PurePosixPath

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.chemistry.relative_selector import RelativeCut
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_low_cost_affine_v3 import V3Cut
from tools.chem_angle_low_cost_contract_v3 import POLICY_SHA256, load_v3_policy, seed_admitted
from tools.chem_angle_low_cost_search_v3 import Meter, SearchLimit, grammar_search, metered, reopen_transition
from tools.chem_angle_successor_contract import static_body, tape_rows
from tools.degree35_budget import trusted_registration

NODE = "angle-v3-member-node-request"
SELECTED = "angle-v3-selected-member-encoder"
type Seed = tuple[dict, dict]


def _reference_record(reference: RelativeCut) -> dict:
    return {
        "physical_to_folded": reference.physical_to_folded,
        "states": tuple(map(hex, reference.states)),
        "targets": reference.targets,
        "work": reference.work,
        "binding": dict(reference.binding),
        "points_sha256": reference.points_sha256,
    }


def _reference_from_record(record: dict) -> RelativeCut:
    reference = RelativeCut(
        tuple(record["physical_to_folded"]),
        tuple(int(item, 16) for item in record["states"]),
        tuple(record["targets"]),
        tuple(record["work"]),
        record["binding"],
    )
    if identity(_reference_record(reference)) != identity(record):
        raise ValueError("Serialized member reference changed its exact physical aliases or states")
    return reference


def _node_reference(directory: Path, digest: str) -> RelativeCut:
    return _reference_from_record(trusted_registration(directory.parent.parent / "reference.json", digest))


def _run_node(request: Path, digest: str) -> None:
    spec = trusted_registration(request, digest)
    if spec["schema"] != NODE or spec["policy_sha256"] != POLICY_SHA256:
        raise ValueError("Unregistered ANGLE v3 node request")
    policy = load_v3_policy()
    directory = request.parent
    with (directory / "transport-meter.bin").open("xb") as stream:
        meter = Meter(stream, spec["query_limit"], spec["elimination_limit"])
        reference = _node_reference(directory, spec["reference_sha256"])
        try:
            cut = V3Cut.from_record(reference, spec["cut"], count=meter.elimination)
        except SearchLimit as error:
            write_json(directory / "transport-result.json", {"status": "censored", "reason": str(error)})
            return
    grammar_search(
        cut,
        spec["grammar"],
        spec["source"],
        policy,
        directory,
        initial=False,
        paid=spec["paid"],
        ceiling=spec["ceiling"],
        prefix_events=spec["prefix_events"],
        query_limit=spec["query_limit"],
        elimination_limit=spec["elimination_limit"] - meter.eliminations,
    )


def _kill_group(process: subprocess.Popen) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def _execute_node(directory: Path, spec: dict, seconds: float) -> tuple[int | None, str | None, float]:
    request = directory / "request.json"
    write_json(request, spec)
    started = time.monotonic()
    command = (
        sys.executable,
        "-m",
        "tools.chem_angle_low_cost_member_v3",
        "--node",
        str(request),
        "--request-sha256",
        sha256(request),
    )
    if seconds <= 0:
        return None, "member_search_deadline", 0
    with (directory / "stdout.log").open("xb") as stdout, (directory / "stderr.log").open("xb") as stderr:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            start_new_session=True,
        )
        try:
            returncode = process.wait(timeout=max(0, seconds - (time.monotonic() - started)))
        except subprocess.TimeoutExpired:
            _kill_group(process)
            return None, "node_wall_limit", time.monotonic() - started
        finally:
            if process.poll() is None:
                _kill_group(process)
    return returncode, None, time.monotonic() - started


@dataclass(frozen=True)
class _Atom:
    relative_path: str
    sha256: str
    seed: int | None

    def record(self) -> dict:
        return {"path": self.relative_path, "sha256": self.sha256, "seed": self.seed}


@dataclass(frozen=True)
class _State:
    cut: V3Cut
    events: tuple[GateEvent, ...]
    atoms: tuple[_Atom, ...]
    peak_work: int = 0

    @cached_property
    def counts(self) -> dict[str, int]:
        return gate_counts(self.events)

    @cached_property
    def tape_sha256(self) -> str:
        return identity(tape_rows(self.events))

    @cached_property
    def fingerprint(self) -> str:
        return identity(
            (
                POLICY_SHA256,
                self.cut.support_sha256,
                self.cut.frame_sha256,
                self.cut.protected,
                self.tape_sha256,
            )
        )

    def key(self) -> tuple[int, int, int, int, str]:
        paid = self.counts["charged"]
        return paid + self.cut.rank, paid, self.peak_work, self.counts.get("CX", 0), self.tape_sha256

    def record(self) -> dict:
        return {
            "state_sha256": self.fingerprint,
            "support_sha256": self.cut.support_sha256,
            "frame_sha256": self.cut.frame_sha256,
            "protected": self.cut.protected,
            "rank": self.cut.rank,
            "counts": self.counts,
            "prefix_sha256": self.tape_sha256,
            "prefix_events": len(self.events),
            "peak_work": self.peak_work,
            "layers": len(self.atoms),
            "atoms": [atom.record() for atom in self.atoms],
        }


def _checked_atom(
    state: _State,
    directory: Path,
    path: Path,
    source: dict,
    meter: Meter,
    seed: int | None = None,
) -> _State:
    row = read_json(path)
    updated, events = reopen_transition(state.cut, row, source, meter=meter)
    if updated.rank != state.cut.rank - 1 or len(updated.mutable) != len(state.cut.mutable) - 1:
        raise ValueError("A reopened member atom did not remove exactly one rank dimension")
    atom = _Atom(path.relative_to(directory).as_posix(), sha256(path), seed)
    return _State(
        updated,
        (*state.events, *events),
        (*state.atoms, atom),
        max(state.peak_work, row["proof"]["peak_work"]),
    )


def _read_meter(path: Path) -> tuple[int, int]:
    return metered(path) if path.is_file() else (0, 0)


def _node_receipt(
    directory: Path,
    grammar: str,
    returncode: int | None,
    stop: str | None,
    elapsed: float,
) -> tuple[dict, list[Path]]:
    search = _read_meter(directory / "meter.bin")
    transport = _read_meter(directory / "transport-meter.bin")
    if transport[0]:
        raise ValueError("Node transport attempted an unregistered oracle query")
    candidates = sorted(directory.glob("candidate-*.json"))
    if len(candidates) > 2 or any(path.name != f"candidate-{i}.json" for i, path in enumerate(candidates)):
        raise ValueError("ANGLE node retained an invalid candidate inventory")
    if returncode == -signal.SIGXFSZ:
        stop = "node_artifact_limit"
    if stop is not None:
        census = {"status": "censored", "reason": stop, "queries_completed": None}
    elif returncode != 0:
        census = {"status": "invalid", "reason": f"node_worker_exit_{returncode}", "queries_completed": None}
    elif (directory / "transport-result.json").is_file():
        census = read_json(directory / "transport-result.json")
        if search != (0, 0) or candidates or census["status"] != "censored":
            raise ValueError("A censored v3 transport also reports grammar search evidence")
        census["queries_completed"] = 0
    else:
        census = read_json(directory / "result.json")
        if (
            census["grammar"] != grammar
            or census["local_pass_candidates"] != len(candidates)
            or (census["queries_started"], census["gf2_eliminations"]) != search
        ):
            raise ValueError("Node result differs from retained census and attempt bytes")
    receipt = {
        **census,
        "grammar": grammar,
        "queries_started": search[0],
        "gf2_eliminations": search[1] + transport[1],
        "transport_eliminations": transport[1],
        "local_pass_candidates": len(candidates),
        "node_elapsed_seconds": elapsed,
        "worker_return_code": returncode,
        "complete_body_cost": None,
    }
    write_json(directory / "node-receipt.json", receipt)
    return receipt, candidates


class _Search:
    def __init__(
        self, registered: dict, policy: dict, reference: RelativeCut, output: Path, meter: Meter
    ) -> None:
        self.source = registered["source"]
        self.policy = policy
        self.limits = policy["continuation"]
        self.ceiling = registered["member_ceiling"]
        self.output = output
        self.meter = meter
        self.deadline = (
            time.monotonic() + policy["reservations"]["member"]["phases_seconds"]["bounded_search"]
        )
        reference_path = output / "reference.json"
        write_json(reference_path, _reference_record(reference))
        self.reference_sha256 = sha256(reference_path)
        self.ever_censored = False
        self.expanded = self.nodes = 0
        self.retained: set[str] = set()

    def keep(self, state: _State) -> bool:
        if state.fingerprint in self.retained:
            return False
        if len(self.retained) >= self.limits["max_retained_distinct_states_per_member"]:
            raise SearchLimit("retained_distinct_state_limit")
        self.retained.add(state.fingerprint)
        write_json(self.output / "retained" / f"state-{len(self.retained):03d}.json", state.record())
        return True

    def admitted(self, state: _State) -> bool:
        return (
            state.counts["charged"] + state.cut.rank <= self.ceiling
            and 2 * len(state.events) + 1 <= self.limits["max_complete_body_events"]
        )

    def node(self, state: _State, grammar: str) -> list[_State]:
        seconds = min(self.limits[f"node_{grammar}_seconds"], self.deadline - time.monotonic())
        if seconds <= 0:
            raise SearchLimit("member_search_deadline")
        cut_record = state.cut.record()
        available_queries = self.meter.query_limit - self.meter.queries
        available_eliminations = self.meter.elimination_limit - self.meter.eliminations
        if available_queries <= 0:
            raise SearchLimit("oracle_query_limit")
        if available_eliminations <= 0:
            raise SearchLimit("gf2_elimination_limit")
        self.nodes += 1
        directory = self.output / "nodes" / f"node-{self.nodes:03d}-{grammar}"
        directory.mkdir(parents=True)
        spec = {
            "schema": NODE,
            "policy_sha256": POLICY_SHA256,
            "input_state_sha256": state.fingerprint,
            "reference_sha256": self.reference_sha256,
            "cut": cut_record,
            "source": self.source,
            "grammar": grammar,
            "paid": state.counts["charged"],
            "ceiling": self.ceiling,
            "prefix_events": len(state.events),
            "query_limit": available_queries,
            "elimination_limit": available_eliminations,
            "allowed_node_seconds": seconds,
        }
        returncode, stop, elapsed = _execute_node(directory, spec, seconds)
        receipt, candidates = _node_receipt(directory, grammar, returncode, stop, elapsed)
        used_queries, used_eliminations = receipt["queries_started"], receipt["gf2_eliminations"]
        if not 0 <= used_queries <= available_queries or not 0 <= used_eliminations <= available_eliminations:
            raise ValueError("A node exceeded its remaining member oracle or elimination reservation")
        self.meter.queries += used_queries
        self.meter.eliminations += used_eliminations
        if receipt["status"] == "invalid":
            raise ValueError(f"Invalid registered {grammar} node: {receipt['reason']}")
        if receipt["status"] not in (
            "censored",
            "positive_stop",
            "complete_no_witness",
            "complete_with_witness",
        ):
            raise ValueError("Unknown member node census status")
        self.ever_censored |= receipt["status"] == "censored"
        admitted = []
        for path in candidates:
            candidate_record = read_json(path)
            if candidate_record["grammar"] != grammar:
                raise ValueError("Member node retained a candidate from another grammar")
            try:
                child = _checked_atom(state, self.output, path, self.source, self.meter)
            except SearchLimit as error:
                self.ever_censored = True
                write_json(
                    directory / "local-reopen-stop.json", {"candidate": path.name, "reason": str(error)}
                )
                if not admitted:
                    raise
                break
            if not self.admitted(child):
                raise ValueError(
                    "A retained member candidate disagrees with its registered price or tape limit"
                )
            admitted.append(child)
        return admitted

    def expand(self, state: _State) -> list[_State]:
        if self.expanded >= self.limits["max_expanded_states_per_member"]:
            raise SearchLimit("expanded_state_limit")
        self.expanded += 1
        proposals = self.node(state, "g1")
        g2_skipped = bool(proposals)
        if not g2_skipped:
            proposals = self.node(state, "g2")
        write_json(
            self.output / "expansions" / f"expansion-{self.expanded:03d}.json",
            {
                "input_state_sha256": state.fingerprint,
                "proposed_state_sha256": [candidate.fingerprint for candidate in proposals],
                "g2_skipped": g2_skipped,
            },
        )
        return proposals


def _seed_states(search: _Search, initial: _State, seeds: Sequence[Seed]) -> list[_State]:
    if not seeds:
        return [initial]
    if len(seeds) > search.policy["initial_screen"]["primary_seed_limit"]:
        raise ValueError("Member imported too many v3 initial-screen seeds")
    states = []
    for index, (row, original_source) in enumerate(seeds):
        path = search.output / "seeds" / f"seed-{index}.json"
        write_json(path, row)
        seeded = _checked_atom(initial, search.output, path, original_source, search.meter, index)
        if not seed_admitted(
            initial.counts["charged"], row["counts"]["charged"], seeded.cut.rank, search.ceiling
        ):
            raise ValueError("Imported seed is not eligible under the registered member ceiling")
        if not search.admitted(seeded) or not search.keep(seeded):
            raise ValueError("Imported seed exceeds tape limits or duplicates an exact retained prefix")
        states.append(seeded)
    return sorted(states, key=_State.key)


def _beam(search: _Search, initial: _State, seeds: Sequence[Seed]) -> _State | None:
    if not search.admitted(initial):
        raise ValueError("Registered fixed member prefix exceeds its exact budget or event cap")
    search.keep(initial)
    beam = _seed_states(search, initial, seeds)
    while beam:
        if beam[0].cut.rank == 0:
            if beam[0].cut.mutable:
                raise ValueError("Rank-zero v3 state did not expose its entire canonical payload")
            return beam[0]
        if len(beam[0].atoms) >= search.limits["max_rank_reducing_layers"]:
            raise SearchLimit("rank_reducing_layer_limit")
        proposed = []
        capped = None
        for state in beam:
            try:
                proposed.extend(search.expand(state))
            except SearchLimit as error:
                capped = error
                search.ever_censored = True
                break
        beam = []
        for candidate in sorted(proposed, key=_State.key):
            if search.keep(candidate):
                beam.append(candidate)
                if len(beam) >= search.limits["beam_width"]:
                    break
        if capped is not None and (not beam or beam[0].cut.rank != 0):
            raise capped
    return None


def member_search(
    registered: dict,
    policy: dict,
    reference: RelativeCut,
    initial_cut: V3Cut,
    prefix_events: tuple[GateEvent, ...],
    seeds: Sequence[Seed],
    output: Path,
    *,
    initial_queries: int = 0,
    initial_eliminations: int = 0,
) -> dict:
    """Search one member under its exact prefix and nested nontransferable allowances."""
    if reference != initial_cut.reference:
        raise ValueError("V3 member cut differs from its registered physical reference")
    if type(registered["member_ceiling"]) is not int or registered["member_ceiling"] < 0:
        raise ValueError("Invalid member encoder ceiling")
    limits = policy["continuation"]
    query_limit = limits["max_oracle_queries_per_member_including_initialization"]
    elimination_limit = limits["max_gf2_eliminations_per_member"]
    if (
        type(initial_queries) is not int
        or not 0 <= initial_queries <= query_limit
        or type(initial_eliminations) is not int
        or not 0 <= initial_eliminations <= elimination_limit
    ):
        raise ValueError("Invalid v3 member initialization attempt counts")
    output.mkdir(parents=True, exist_ok=True)
    reason = None
    with (output / "member-meter.bin").open("xb") as stream:
        meter = Meter(stream, query_limit, elimination_limit)
        meter.queries = initial_queries
        meter.eliminations = initial_eliminations
        search = _Search(registered, policy, reference, output, meter)
        root = _State(initial_cut.tracked(meter.elimination), prefix_events, ())
        selected = None
        try:
            selected = _beam(search, root, seeds)
            if selected is None:
                status = "censored" if search.ever_censored else "registered_search_exhausted"
                if search.ever_censored:
                    reason = "one_or_more_node_coverage_limits"
            else:
                status = "complete_encoder"
        except SearchLimit as error:
            status, reason = "censored", str(error)
        except ValueError as error:
            status, reason = "invalid", str(error)

        if selected is not None:
            selected_path = output / "selected.json"
            proof = {
                "schema": SELECTED,
                "policy_sha256": POLICY_SHA256,
                "execution_source_sha": registered["source"]["execution_source_sha"],
                "member_ceiling": search.ceiling,
                "reference_sha256": search.reference_sha256,
                "fixed_prefix_sha256": root.tape_sha256,
                "fixed_prefix_counts": root.counts,
                "state": selected.record(),
                "encoder_events": tape_rows(selected.events),
                "complete_body_cost": None,
            }
            write_json(selected_path, proof)
            selected_sha256 = sha256(selected_path)
        else:
            selected_sha256 = None
        result = {
            "schema": "angle-v3-member-search",
            "status": status,
            "reason": reason,
            "member_ceiling": search.ceiling,
            "oracle_queries_total": meter.queries,
            "gf2_eliminations_total": meter.eliminations,
            "initialization_queries": initial_queries,
            "initialization_eliminations": initial_eliminations,
            "expanded_states": search.expanded,
            "retained_distinct_states": len(search.retained),
            "node_attempts": search.nodes,
            "censored_node_coverage": search.ever_censored,
            "selected_encoder_sha256": selected_sha256,
            "complete_body_cost": None,
        }
    write_json(output / "result.json", result)
    return result


def _member_path(output: Path, relative: str) -> Path:
    candidate = PurePosixPath(relative)
    if candidate.is_absolute() or candidate.as_posix() != relative or ".." in candidate.parts:
        raise ValueError("Selected member atom lacks a canonical relative path")
    return output.joinpath(*candidate.parts)


def reopen_member(
    initial_cut: V3Cut,
    prefix_events: tuple[GateEvent, ...],
    output: Path,
    source: dict,
    seeds: Sequence[Seed] = (),
    *,
    ceiling: int | None = None,
) -> tuple[V3Cut, tuple[GateEvent, ...], dict]:
    """Reopen every selected atom from its original input and check the complete saved encoder."""
    receipt = read_json(output / "result.json")
    if receipt["status"] != "complete_encoder":
        raise ValueError("V3 member lacks a complete locally selected encoder")
    proof = trusted_registration(output / "selected.json", receipt["selected_encoder_sha256"])
    if (
        proof["schema"] != SELECTED
        or proof["policy_sha256"] != POLICY_SHA256
        or proof["execution_source_sha"] != source["execution_source_sha"]
        or proof["member_ceiling"] != receipt["member_ceiling"]
        or ceiling is not None
        and proof["member_ceiling"] != ceiling
    ):
        raise ValueError("Selected member changed its frozen policy, ceiling or execution source")
    reference = trusted_registration(output / "reference.json", proof["reference_sha256"])
    if identity(reference) != identity(_reference_record(initial_cut.reference)):
        raise ValueError("Selected member changed its exact physical reference")
    state = _State(initial_cut, prefix_events, ())
    if proof["fixed_prefix_sha256"] != state.tape_sha256 or proof["fixed_prefix_counts"] != state.counts:
        raise ValueError("Selected member changed the exact prices or bytes of its fixed prefix")
    for index, step in enumerate(proof["state"]["atoms"]):
        relative, expected, origin = step["path"], step["sha256"], step["seed"]
        path = _member_path(output, relative)
        row = trusted_registration(path, expected)
        if origin is None:
            if not relative.startswith("nodes/") or index == 0 and seeds:
                raise ValueError("Selected member discarded its registered seed provenance")
            atom_source = source
        else:
            if index != 0 or type(origin) is not int or not 0 <= origin < len(seeds):
                raise ValueError("Selected member replaced or reused its registered seed")
            seed, atom_source = seeds[origin]
            if relative != f"seeds/seed-{origin}.json" or identity(seed) != identity(row):
                raise ValueError("Selected member imported changed seed bytes")
        updated, events = reopen_transition(state.cut, row, atom_source)
        if updated.rank != state.cut.rank - 1 or len(updated.mutable) != len(state.cut.mutable) - 1:
            raise ValueError("Selected member reopened an atom without exactly one verified rank reduction")
        state = _State(
            updated,
            (*state.events, *events),
            (*state.atoms, _Atom(relative, expected, origin)),
            max(state.peak_work, row["proof"]["peak_work"]),
        )
        if state.counts["charged"] + state.cut.rank > proof["member_ceiling"]:
            raise ValueError("Selected member crosses the paid-prefix-plus-rank budget")
    limits = load_v3_policy()["continuation"]
    if (
        state.cut.rank
        or state.cut.mutable
        or len(state.atoms) != initial_cut.rank
        or len(state.atoms) > limits["max_rank_reducing_layers"]
        or 2 * len(state.events) + 1 > limits["max_complete_body_events"]
        or state.events != static_body(proof["encoder_events"])
        or identity(state.record()) != identity(proof["state"])
    ):
        raise ValueError("Reopened complete member does not match its saved canonical cut and encoder")
    return state.cut, state.events, proof


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", type=Path, required=True)
    parser.add_argument("--request-sha256", required=True)
    params = parser.parse_args()
    _run_node(params.node, params.request_sha256)
