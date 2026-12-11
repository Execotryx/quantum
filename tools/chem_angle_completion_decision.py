"""Compare immutable Git evidence from four matched ANGLE factorial treatments."""

import argparse
import gzip
import json
import re
import subprocess
from collections.abc import Mapping
from fractions import Fraction
from hashlib import sha256
from pathlib import Path, PurePosixPath

from qcompile.chemistry.circuit_attribution import catalog_index, validate_sidecar
from qcompile.chemistry.completion_factorial import FullTable, WriterLayout, verify_full_table
from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.chemistry.xag_schedule import Schedule, replay_schedule
from qcompile.chemistry.xag_writer import Xag
from qcompile.io import identity
from tools.chem_angle_completion_limits import DEFAULT_LIMITS, INCOMPLETE, PHASE_LIMITS, CompletionRound
from tools.chem_angle_completion_registration import CATALOG, CELLS, CONTRACT, POLICY, ROOT, external
from tools.chem_angle_writer_execution import source_closure
from tools.degree35_budget import trusted_registration, unique_object

SCHEMA = "angle-completion-factorial-comparison-v1"
INDEX_SCHEMA = "angle-completion-factorial-evidence-index-v1"
COMPARISON_BRANCH = "codex/angle-completion-comparison"
ANALYZER = "tools/chem_angle_completion_decision.py"
COMPLETE = ("complete_verified", "complete_over_budget")
EXACT_ALLOWANCE = Fraction(
    582742458555921292389229649440140519200791684070552548,
    233029415298307618550116011457479067038719762966125,
)
SOURCE_PATHS = (
    "src",
    "tools",
    "configs",
    "contracts",
    "tests",
    "plugins",
    ".github",
    "pyproject.toml",
    "uv.lock",
)
ARTIFACT_POINTERS = {
    "initial-graph.json.gz": "initial_graph_sha256",
    "canonical-graph.json.gz": "canonical_graph_sha256",
    "schedule.json.gz": "schedule_sha256",
    "proof.json": "proof_sha256",
    "body-tape.json.gz": "body_tape_sha256",
    "member-tape.json.gz": "member_tape_sha256",
    "completion-table.json": "full_table_sha256",
}
REUSED_ARTIFACTS = ("canonical-graph.json.gz", "schedule.json.gz", "body-tape.json.gz", "member-tape.json.gz")


def _git(root: Path, *args: str) -> bytes:
    return subprocess.run(
        ("git", "-C", str(root), *args),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
    ).stdout


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _valid_hex(value: object, size: int) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{size}}}", value) is not None


def _object(raw: bytes) -> dict:
    record = json.loads(raw, object_pairs_hook=unique_object, parse_constant=_reject_constant)
    if not isinstance(record, dict):
        raise ValueError("Expected a JSON evidence object")
    return record


def _reject_constant(value: str) -> None:
    raise ValueError(f"Nonfinite evidence value: {value}")


def _path(value: str) -> str:
    parts = PurePosixPath(value).parts
    if (
        not parts
        or value != "/".join(parts)
        or any(part.startswith((".", "/")) or "\\" in part or ":" in part for part in parts)
    ):
        raise ValueError(f"Invalid evidence path: {value}")
    return value


def _index(root: Path, entry: dict, base: str) -> tuple[dict[str, bytes], bool]:
    commit, path = entry["evidence_commit_sha"], _path(entry["path"])
    if (
        not _valid_hex(commit, 40)
        or _git(root, "rev-parse", f"{commit}^{{commit}}").decode().strip() != commit
    ):
        raise ValueError("An evidence commit must be a full immutable commit ID")
    close_to_base = _git(root, "merge-base", commit, base).decode().strip() == base
    circuit_changes = _git(
        root,
        "diff",
        "--name-only",
        "-z",
        base,
        commit,
        "--",
        *SOURCE_PATHS,
        CATALOG.as_posix(),
        CONTRACT.as_posix(),
        "LICENSE",
        "NOTICE",
    )
    paths = _git(root, "ls-tree", "-rlz", commit, "--", path).split(b"\0")
    payloads: dict[str, bytes] = {}
    total = 0
    for line in filter(None, paths):
        metadata, raw_path = line.split(b"\t", maxsplit=1)
        mode, _, object_id, size = metadata.split()
        name = raw_path.decode()
        if mode != b"100644" or not name.startswith(path + "/"):
            raise ValueError("Evidence must be a directory of regular, non-executable committed files")
        relative = _path(name.removeprefix(path + "/"))
        total += int(size)
        if total > DEFAULT_LIMITS["retained_bytes_per_cell"]:
            raise ValueError("Evidence exceeds the frozen per-cell artifact cap")
        payloads[relative] = _git(root, "cat-file", "blob", object_id.decode())
    return payloads, close_to_base and not circuit_changes


def _verify_manifest(payloads: dict[str, bytes], entry: dict, receipt: dict) -> bool:
    if _digest(payloads["final.json"]) != entry["receipt_sha256"]:
        raise ValueError("Immutable cell receipt digest differs")
    expected = entry["manifest_sha256"]
    if expected is None:
        if receipt.get("manifest_sha256") is not None or "manifest.json" in payloads:
            raise ValueError("A retained cell manifest requires an independently pinned digest")
        return False
    if receipt.get("manifest_sha256") != expected or _digest(payloads["manifest.json"]) != expected:
        raise ValueError("Immutable cell manifest digest differs")
    manifest = _object(payloads["manifest.json"])
    actual = {
        name: {"bytes": len(data), "sha256": _digest(data)}
        for name, data in payloads.items()
        if name not in ("final.json", "manifest.json")
    }
    if manifest != actual:
        raise ValueError("Artifact inventory changed relative to the committed cell manifest")
    return True


def _expected_registration(frozen: dict, digest: str, cell: str) -> dict:
    extension, factoring, branch = CELLS[cell]
    item = frozen["scientific"]["lanes"]["original"]
    source = frozen["source"]
    return {
        "schema": "angle-completion-factorial-cell-v1",
        "round_id": frozen["round_id"],
        "round_registration_sha256": digest,
        "experiment_base_sha": frozen["experiment_base_sha"],
        "execution_source_sha": frozen["experiment_base_sha"],
        "source_closure_sha256": source["closure_sha256"],
        "source_catalog_sha256": source["source_catalog_sha256"],
        "backend_implementation_sha256": source["backend_implementation_sha256"],
        "cell": cell,
        "branch": branch,
        "lane": "original",
        "member": 0,
        "extension": extension,
        "factoring": factoring,
        "decision_sha256": None,
        "full_table_sha256": item["tables"][extension],
        "prepared_slot": item["binding"],
        "layout": item["layout"],
        "fixed_wrappers": item["fixed_wrappers"],
        "exact_allowance": frozen["scientific"]["exact_allowance"],
        "body_ceiling": frozen["scientific"]["symmetric_slot_zero_body_ceiling"],
        "native_asset_blockers": frozen["scientific"]["backend_inventory"]["stage_blockers"]["native"],
        "policy": frozen["policy"],
    }


def _events(rows: list) -> tuple[GateEvent, ...]:
    return tuple(GateEvent(operation, tuple(wires)) for operation, wires in rows)


def _reopen(payloads: dict[str, bytes], name: str):
    return json.loads(
        gzip.decompress(payloads[name]), object_pairs_hook=unique_object, parse_constant=_reject_constant
    )


def _attributed(root: Path, payloads: dict[str, bytes], receipt: dict, tape: str, digest: str) -> None:
    sidecar = _object(payloads[f"{tape}-tape.sources.json"])
    catalog_raw = (root / CATALOG).read_bytes()
    catalog = _object(catalog_raw)
    validate_sidecar(sidecar, catalog, circuit_sha256=digest, catalog_sha256=_digest(catalog_raw), root=root)
    authors = {source: row["authors"] for source, row in catalog_index(catalog).items()}
    if (
        sidecar.get("project_commit") != receipt["execution_source_sha"]
        or sidecar.get("project_backend_sha256") != receipt["backend_implementation_sha256"]
        or sidecar.get("source_catalog_sha256") != receipt["source_catalog_sha256"]
        or sidecar.get("credited_authors") != {source: authors[source] for source in sidecar["source_ids"]}
        or any(
            sidecar.get(f"{field}_sha256") != _digest((root / field.upper()).read_bytes())
            for field in ("license", "notice")
        )
    ):
        raise ValueError("Circuit attribution source, authors or notices differ")


def _verify_resources(receipt: dict) -> None:
    resources, limits = receipt["resources"], receipt["policy"]["limits"]
    phases, counters = resources["phases"], resources["counters"]
    if (
        any(
            phases[name]["status"] != "completed" or not 0 <= phases[name]["elapsed_seconds"] <= limits[limit]
            for name, limit in PHASE_LIMITS.items()
        )
        or not 0 <= resources["elapsed_seconds"] <= limits["per_cell_wall_seconds"]
        or not 0 <= resources["retained_bytes"] <= limits["retained_bytes_per_cell"]
        or any(type(value) is not int or not 0 <= value <= limits[name] for name, value in counters.items())
    ):
        raise ValueError("Complete schedule receipt exceeds registered phase or resource limits")


def _verify_complete(root: Path, payloads: dict[str, bytes], receipt: dict, status: str) -> int:
    for name, pointer in ARTIFACT_POINTERS.items():
        if _digest(payloads[name]) != receipt[pointer]:
            raise ValueError(f"Receipt pointer does not bind {name}")
    table_data = _object(payloads["completion-table.json"])
    table = FullTable(
        tuple(table_data["address_wires"]), tuple(table_data["output_wires"]), tuple(table_data["values"])
    )
    layout_data = receipt["layout"]
    layout = WriterLayout(
        tuple(layout_data["address_wires"]),
        tuple(layout_data["output_wires"]),
        tuple(layout_data["work_wires"]),
        tuple(layout_data["lease_wires"]),
        layout_data["raw_child"],
        layout_data["width"],
    )
    if table.canonical_bytes != payloads["completion-table.json"] or (
        len(table.values),
        len(table.output_wires),
        len(layout.work_wires),
        len(layout.lease_wires),
        layout.raw_child,
        layout.width,
    ) != (2048, 95, 21, 10, 7, 128):
        raise ValueError("Complete table does not bind the canonical physical interface")
    Xag.from_record(_reopen(payloads, "initial-graph.json.gz"), table.values, table_sha256=table.sha256)
    graph = Xag.from_record(
        _reopen(payloads, "canonical-graph.json.gz"), table.values, table_sha256=table.sha256
    )
    context = {
        "canonical_graph_sha256": receipt["canonical_graph_sha256"],
        "policy": receipt["policy"],
        "layout": receipt["layout"],
        "backend": receipt["backend_implementation_sha256"],
    }
    if identity(context) != receipt["scheduler_context_sha256"]:
        raise ValueError("Scheduler context does not bind the graph, ports and frozen policy")
    body = _events(_reopen(payloads, "body-tape.json.gz"))
    raw_ledger = _reopen(payloads, "schedule.json.gz")
    schedule = Schedule(
        raw_ledger["policy"],
        raw_ledger["schedule_disposition"],
        body,
        tuple(tuple(item) for item in _reopen(payloads, "event-owners.json.gz")),
        tuple(tuple(item) for item in _reopen(payloads, "factor-lifetimes.json.gz")),
        raw_ledger["unique_and_nodes"],
        raw_ledger["scheduler_states"],
        raw_ledger["peak_clean_work"],
    )
    if schedule.status != "complete" or schedule.record() != raw_ledger:
        raise ValueError("Paid event ownership does not reconcile with the full tape")
    scope = replay_schedule(
        graph, schedule, layout.address_wires, layout.output_wires, layout.work_wires, protected=(7,)
    )
    proof = verify_full_table(table, layout, body)
    proof.update(
        scheduler_proof=scope,
        physical_cases=4760,
        allocated_width=128,
        body_tape_sha256=receipt["body_tape_sha256"],
        member_tape_sha256=receipt["member_tape_sha256"],
    )
    if proof != _object(payloads["proof.json"]) or receipt.get("physical_cases") != 4760:
        raise ValueError("Missing complete arbitrary-output or physical endpoint proof")
    stages = tuple((name, _events(events)) for name, events in _reopen(payloads, "member-tape.json.gz"))
    wrappers = tuple(
        (name, tuple((event.operation, event.wires) for event in events))
        for name, events in stages
        if name != "writer"
    )
    if (
        tuple(name for name, _ in stages) != ("route", "encode", "writer", "decode", "unroute")
        or stages[2][1] != body
        or identity(wrappers) != receipt["fixed_wrappers"]["ordered_stage_sha256"]
        or sum(gate_counts(events)["charged"] for name, events in stages if name != "writer") != 16
        or receipt.get("fixed_wrapper_charge_per_visit") != 16
    ):
        raise ValueError("The fixed wrapper ledger or the member writer differs")
    cost = schedule.charge
    within = cost <= receipt["body_ceiling"]
    if (
        type(receipt["complete_body_cost"]) is not int
        or receipt["complete_body_cost"] != cost
        or receipt["body_gate_counts"] != gate_counts(body)
        or receipt["peak_work"] != schedule.peak_clean_work
        or not 0 <= schedule.peak_clean_work <= 21
        or any(
            receipt.get(flag) is not True
            for flag in ("complete_body_verified", "arbitrary_output_proved", "phase_proved")
        )
        or receipt.get("cost_within_allowance") is not within
        or status != ("complete_verified" if within else "complete_over_budget")
    ):
        raise ValueError("Complete charged cost or qualification flags do not follow from actual tape")
    for tape in ("body", "member"):
        _attributed(root, payloads, receipt, tape, receipt[f"{tape}_tape_sha256"])
    _verify_resources(receipt)
    return cost


def _observation(
    root: Path, frozen: dict, digest: str, cell: str, entry: dict
) -> tuple[dict, dict[str, bytes]]:
    payloads, solely_evidence = _index(root, entry, frozen["experiment_base_sha"])
    receipt = _object(payloads["final.json"])
    has_manifest = _verify_manifest(payloads, entry, receipt)
    expected = _expected_registration(frozen, digest, cell)
    status = receipt["status"]
    shared = receipt.get("shared_execution")
    underlying = (
        shared["underlying_status"] if status == "shared_execution" and isinstance(shared, dict) else status
    )
    if underlying not in (*COMPLETE, *INCOMPLETE) or (status == "shared_execution") != isinstance(
        shared, dict
    ):
        raise ValueError("Invalid ANGLE terminal status or shared-execution binding")
    if any(
        receipt.get(flag) is not False
        for flag in (
            "native_verified",
            "complete_family_verified",
            "source_qualified",
            "portfolio_certified",
            "release_verified",
        )
    ):
        raise ValueError("Primary slot-zero receipts cannot claim downstream qualification")
    record = _object(payloads["registration.json"]) if "registration.json" in payloads else None
    if record is not None and _digest(payloads["registration.json"]) != receipt["registration_sha256"]:
        raise ValueError("Registered cell digest differs from its immutable bytes")
    matched = (
        solely_evidence
        and receipt.get("schema") == "angle-completion-factorial-receipt-v1"
        and all(receipt.get(key) == value for key, value in expected.items() if key != "schema")
        and (record is None or record == expected)
    )
    cost = None
    if underlying in COMPLETE and matched:
        if not has_manifest or record is None:
            raise ValueError("A complete cost requires the committed registration and manifest")
        cost = _verify_complete(root, payloads, receipt, underlying)
    elif underlying in INCOMPLETE and receipt.get("complete_body_cost") is not None:
        raise ValueError("An incomplete cell cannot supply a complete body cost")
    ledger = _reopen(payloads, "schedule.json.gz") if cost is not None else None
    row = {
        "cell": cell,
        "extension": expected["extension"],
        "factoring": expected["factoring"],
        "status": status,
        "underlying_status": underlying,
        "matched": matched,
        "complete_body_cost": cost,
        "reported_complete_body_cost": receipt.get("complete_body_cost"),
        "peak_work": receipt.get("peak_work"),
        "physical_width": 128 if cost is not None else None,
        "body_gate_counts": receipt.get("body_gate_counts") if cost is not None else None,
        "verified_schedule_metrics": ledger,
        "body_phase_proved": cost is not None,
        "evidence": entry,
        "execution_source_sha": receipt.get("execution_source_sha"),
        "canonical_graph_sha256": receipt.get("canonical_graph_sha256"),
        "scheduler_context_sha256": receipt.get("scheduler_context_sha256"),
        "shared_execution": shared,
        "native_verified": False,
        "complete_family_verified": False,
        "resources": receipt.get("resources"),
        "stop_reason": receipt.get(
            "stop_reason", receipt.get("failure", receipt.get("partial_schedule_status"))
        ),
    }
    return row, {name: payloads[name] for name in REUSED_ARTIFACTS if name in payloads}


def _verify_reuse(rows: Mapping[str, dict], artifacts: Mapping[str, dict[str, bytes]]) -> list[list[str]]:
    groups: dict[tuple[str, str], list[str]] = {}
    for cell, row in rows.items():
        context = row["canonical_graph_sha256"], row["scheduler_context_sha256"]
        if row["matched"] and all(_valid_hex(value, 64) for value in context):
            group = groups.setdefault(context, [])
            if group and artifacts[group[0]].get("canonical-graph.json.gz") != artifacts[cell].get(
                "canonical-graph.json.gz"
            ):
                raise ValueError("Graph digest equality does not match canonical graph bytes")
            group.append(cell)
        shared = row.get("shared_execution")
        if shared is None:
            continue
        source = shared["source_cell"]
        if source not in rows or source == cell:
            raise ValueError("A shared execution must name a distinct source cell")
        anchor = rows[source]
        files = artifacts[cell]
        if (
            not row["matched"]
            or not anchor["matched"]
            or anchor.get("shared_execution") is not None
            or row["underlying_status"] != anchor["underlying_status"]
            or row["complete_body_cost"] != anchor["complete_body_cost"]
            or shared["source_receipt_sha256"] != anchor["evidence"]["receipt_sha256"]
            or context != (anchor["canonical_graph_sha256"], anchor["scheduler_context_sha256"])
            or not all(_valid_hex(value, 64) for value in context)
            or "canonical-graph.json.gz" not in files
            or files != artifacts[source]
            or (row["complete_body_cost"] is not None and set(files) != set(REUSED_ARTIFACTS))
        ):
            raise ValueError("Shared execution lacks exact graph, scheduler context, source or tape identity")
    return [cells for cells in groups.values() if len(cells) > 1]


def rank_results(rows: Mapping[str, dict], body_ceiling: int) -> dict:
    """Calculate exact contrasts only from verified and matched complete costs."""
    costs = {cell: row["complete_body_cost"] if row["matched"] else None for cell, row in rows.items()}

    def contrast(zero: str, alternate: str) -> int | None:
        before, after = costs[zero], costs[alternate]
        return after - before if before is not None and after is not None else None

    measured = sorted(
        ((cost, rows[cell]["peak_work"], cell) for cell, cost in costs.items() if cost is not None),
    )
    shannon, davio = contrast("A", "B"), contrast("C", "D")
    tie = measured[0][0] if measured else None
    best_extension = {}
    for extension in ("zero", "alternate"):
        viable = [item for item in measured if CELLS[item[2]][0] == extension]
        best_extension[extension] = (
            {"cell": viable[0][2], "cost": viable[0][0], "complete_cells": len(viable), "expected_cells": 2}
            if viable
            else {"cell": None, "cost": None, "complete_cells": 0, "expected_cells": 2}
        )
    return {
        "contrasts": {
            "B-A": shannon,
            "D-C": davio,
            "interaction": davio - shannon if davio is not None and shannon is not None else None,
        },
        "best_observed_by_extension": best_extension,
        "selected_cell": measured[0][2] if measured else None,
        "selected_body_cost": tie,
        "tied_best_body_charge_cells": [item[2] for item in measured if item[0] == tie],
        "matched_complete_cells": len(measured),
        "independent_complete_executions": sum(
            rows[item[2]].get("shared_execution") is None for item in measured
        ),
        "family_expansion_admitted": tie is not None and tie <= body_ceiling,
        "selection_rule": ["lowest_verified_complete_body_cost", "lowest_peak_work", "lexicographic_cell"],
    }


def _analyzer(root: Path, frozen: dict) -> dict:
    head = _git(root, "rev-parse", "HEAD").decode().strip()
    if (
        _git(root, "symbolic-ref", "--short", "HEAD").decode().strip() != COMPARISON_BRANCH
        or _git(root, "status", "--porcelain", "--untracked-files=all")
        or _git(root, "merge-base", head, frozen["experiment_base_sha"]).decode().strip()
        != frozen["experiment_base_sha"]
    ):
        raise ValueError("Compare only from the clean isolated branch descended from the frozen common base")
    source = source_closure(root)
    expected = frozen["source"]["files"]
    changed = {path for path in source.keys() | expected.keys() if source.get(path) != expected.get(path)}
    modified_paths = set(
        _git(
            root,
            "diff",
            "--name-only",
            "-z",
            frozen["experiment_base_sha"],
            head,
            "--",
            *SOURCE_PATHS,
            CATALOG.as_posix(),
            CONTRACT.as_posix(),
            "LICENSE",
            "NOTICE",
        )
        .decode()
        .split("\0")
    ) - {""}
    if (changed | modified_paths) - {ANALYZER}:
        raise ValueError("Comparison checkout changed the frozen circuit execution source")
    return {"head": head, "source_closure_sha256": identity(source), "analyzer_sha256": source[ANALYZER]}


def compare(
    frozen: dict,
    round_sha: str,
    index: dict,
    index_sha: str,
    *,
    root: Path = ROOT,
) -> dict:
    if (
        frozen.get("schema") != "angle-completion-factorial-round-v1"
        or frozen.get("policy") != POLICY
        or frozen.get("cells") != {key: list(value) for key, value in CELLS.items()}
        or frozen.get("source", {}).get("head") != frozen["experiment_base_sha"]
        or frozen["source"]["closure_sha256"] != identity(frozen["source"]["files"])
        or frozen["scientific"]["symmetric_slot_zero_body_ceiling"] != 810
        or frozen["scientific"]["fixed_family_wrapper_charge"] != 160
        or Fraction(frozen["scientific"]["exact_allowance"]) != EXACT_ALLOWANCE
        or index.get("schema") != INDEX_SCHEMA
        or set(index.get("cells", {})) != set(CELLS)
    ):
        raise ValueError("Unexpected frozen round or evidence index")
    analyzer = _analyzer(root, frozen)
    rows, artifacts = {}, {}
    for cell, entry in sorted(index["cells"].items()):
        rows[cell], artifacts[cell] = _observation(root, frozen, round_sha, cell, entry)
    confluence = _verify_reuse(rows, artifacts)
    return {
        "schema": SCHEMA,
        "round_registration_sha256": round_sha,
        "evidence_index_sha256": index_sha,
        "experiment_base_sha": frozen["experiment_base_sha"],
        "analyzer": analyzer,
        "exact_family_allowance": frozen["scientific"]["exact_allowance"],
        "symmetric_slot_zero_body_ceiling": 810,
        "cells": rows,
        "exact_graph_and_schedule_context_confluence": confluence,
        **rank_results(rows, frozen["scientific"]["symmetric_slot_zero_body_ceiling"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round", type=Path)
    parser.add_argument("round_sha256")
    parser.add_argument("evidence_index", type=Path)
    parser.add_argument("index_sha256")
    parser.add_argument("output_root", type=Path, help="External output root shared by the primary round")
    args = parser.parse_args()
    frozen = trusted_registration(external(args.round), args.round_sha256)
    index = trusted_registration(external(args.evidence_index), args.index_sha256)
    campaign = CompletionRound(external(args.output_root), ROOT, args.round_sha256)
    with campaign.shared("comparison", receipt_base={"evidence_index_sha256": args.index_sha256}) as run:
        decision = compare(frozen, args.round_sha256, index, args.index_sha256)
        digest = run.write_json("comparison.json", decision)
        run.finish(
            {
                "status": "complete_verified",
                "comparison_sha256": digest,
                "selected_cell": decision["selected_cell"],
                "matched_complete_cells": decision["matched_complete_cells"],
                "family_expansion_admitted": decision["family_expansion_admitted"],
            }
        )
    if run.result is None or run.result["status"] != "complete_verified":
        raise SystemExit(2)
    print(f"{run.path / 'comparison.json'} {run.result['comparison_sha256']}")


if __name__ == "__main__":
    main()
