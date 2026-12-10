"""Freeze and replay the selected B128 saved shear with a concrete prefix-trie writer."""

import argparse
import gzip
import hashlib
import json
import subprocess
import time
from collections.abc import Sequence
from dataclasses import asdict, replace
from fractions import Fraction
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import numpy as np

from qcompile.chemistry.common_recovery import B128_WORDS, RAW_CHILD, RAW_SELECTION
from qcompile.chemistry.endpoint_composition import (
    EightCacheLayout,
    GateTape,
    WriterBoundPremises,
    bitplanes,
    gate_counts,
    replay,
    separated_writer_bound,
)
from qcompile.chemistry.endpoint_frames import AffineFrame, column_relations
from qcompile.chemistry.endpoint_shear import SelectedShear
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_router_workspace import PairedSlot, emit_mapped_slot, encoded_delta, paired_slots

ROOT = Path(__file__).resolve().parents[1]
INPUT = Path("docs/evidence/angle-post-review-20261210/review-inputs.json")
AUDIT = INPUT.with_name("research-audit.zip")
AUDIT_SHA256 = "19a8e6470e68fa260fbeb03e6d7d98ec392ff8932803e1a5ed9a10a5fac29541"
SHEAR_PROBE = "quantum-results-review-2026-12-10/audit/synthesis/bank_shear_probe.json"
SHEAR_STREAMS = "research-investigator-review-2026-12-10/circuit_bounds"
SOURCE_PATHS = (
    "tools/chem_angle_selected_screen.py",
    "tools/chem_angle_router_workspace.py",
    "tools/chem_b128_pad_address.py",
    "src/qcompile/chemistry/common_recovery.py",
    "src/qcompile/chemistry/endpoint_composition.py",
    "src/qcompile/chemistry/endpoint_frames.py",
    "src/qcompile/chemistry/endpoint_shear.py",
    "src/qcompile/chemistry/representation.py",
    "src/qcompile/chemistry/quadratic_compiler.py",
    "src/qcompile/portfolio.py",
    "src/qcompile/reference/scoring.py",
    "src/qcompile/io.py",
    "uv.lock",
)


def freeze(lane: str, table: Path) -> dict[str, Any]:
    if lane not in {"original", "completed"}:
        raise ValueError("An exact original or completed B128 lane is required")
    plan = read_json(ROOT / INPUT)
    role = "original_padded_npz" if lane == "original" else "completed_research_npz"
    asset = next(item for item in plan["missing_primary_inputs"] if item["role"] == role)
    if sha256(table) != asset["expected_sha256"] or sha256(ROOT / AUDIT) != AUDIT_SHA256:
        raise ValueError("Table or immutable research input differs from its registered identity")
    return {
        "format": "angle-selected-writer-screen-v1",
        "lane": lane,
        "table_repository_path": asset["original_repository_path"],
        "table_sha256": asset["expected_sha256"],
        "audit_sha256": AUDIT_SHA256,
        "held_inputs_sha256": sha256(ROOT / INPUT),
        "directional_allowance": plan["held_economics"]["directional_sum_cap_exact"],
        "source_files": {item: sha256(ROOT / item) for item in SOURCE_PATHS},
        "execution_revision": subprocess.check_output(
            ("git", "rev-parse", "HEAD"), cwd=ROOT, text=True
        ).strip(),
        "control": {"encoding": "saved_global_affine", "writer": "folded_xor_prefix_trie", "width": 124},
        "candidate": {
            "encoding": "selected560",
            "writer": "folded_xor_prefix_trie",
            "width": 128,
            "changed_premise": "prefix products with direct address-only XOR fanout replace the separated natural cache-incidence grammar",
        },
        "limits": {
            "candidate_schedules": 1,
            "slots": 5,
            "workers": 1,
            "seconds_per_slot": 1200,
            "retained_bytes": 2 << 30,
            "process_tree_bytes": 4 << 30,
            "native_families": 0,
        },
    }


def saved_lanes() -> dict[str, tuple[tuple[AffineFrame, SelectedShear, str], ...]]:
    if sha256(ROOT / AUDIT) != AUDIT_SHA256:
        raise ValueError("The archived selected coefficient and stream identities changed")
    lanes = {}
    with ZipFile(ROOT / AUDIT) as archive:
        report = json.loads(archive.read(SHEAR_PROBE))
        for lane in report["reports"]:
            name = lane["endpoint"]
            slots = []
            if sha256(ROOT / lane["source_relative_path"]) != lane["source_sha256"]:
                raise ValueError(f"Saved affine frame certification changed for {name}")
            for record in lane["slots"]:
                slot = record["slot"]
                frame_raw = record["global_frame"]
                frame = AffineFrame(
                    tuple(frame_raw["word_rows"]),
                    tuple(frame_raw["address_rows"]),
                    tuple(frame_raw["constants"]),
                    frame_raw["address_bits"],
                    tuple(frame_raw["clean_indices"]),
                )
                selected = min(
                    (item for item in record["attempts"] if item["feasible"]),
                    key=lambda item: item["ccx_per_direction_upper_bound"],
                )
                planes = tuple(
                    sorted(
                        (item["high_monomial_mask"], item["affine_parity_mask"])
                        for item in selected["coefficient_planes"]
                        if item["affine_parity_mask"]
                    )
                )
                shear = SelectedShear(planes)
                raw = archive.read(f"{SHEAR_STREAMS}/factored-{name}-slot{slot}-gates.json")
                saved = json.loads(raw)
                if (
                    saved["target"] != selected["physical_target"]
                    or tuple(saved["initially_clean"]) != shear.temporaries
                ):
                    raise ValueError("Selected map coordinate preconditions differ from the saved schedule")
                if shear.gates != tuple(tuple(gate) for gate in saved["gates"]):
                    raise ValueError("Ported selected map differs from its archived gate stream")
                shear.verify_map()
                slots.append((frame, shear, hashlib.sha256(raw).hexdigest()))
            if tuple(shear.charge for _, shear, _ in slots) != (32, 62, 62, 62, 62):
                raise ValueError("The selected lane has an unexpected source-confirmed charge")
            lanes[name] = tuple(slots)
    if any(slot[0] != lanes["original"][0][0] for slots in lanes.values() for slot in slots):
        raise ValueError("The ten selected base frames do not share the reviewed global map")
    return lanes


def transition_ranks(delta: dict[int, int]) -> list[int]:
    """Recompute the complete coefficient ranks in the writer's folded low-six chart."""
    planes = [[delta.get((high << 6) | low, 0) for high in range(32)] for low in range(64)]
    for bit in range(6):
        mask = 1 << bit
        for low in range(64):
            if low & mask:
                planes[low] = [
                    value ^ half for value, half in zip(planes[low], planes[low ^ mask], strict=True)
                ]
    return [column_relations(plane)[0] for plane in planes]


def prove_slot(
    slot: PairedSlot, frame: AffineFrame, shear: SelectedShear | None, *, ledger_file: Path, output_limit: int
) -> dict[str, Any]:
    width = 124 if shear is None else 128
    support = len(slot.physical_to_folded)
    active, delta = encoded_delta(slot, frame, shear)
    tape = GateTape()
    cut_indices = [("raw_entry", 0)]
    emit_mapped_slot(
        tape,
        RAW_SELECTION,
        B128_WORDS,
        tuple(range(117, width)),
        frame,
        active,
        delta,
        shear=shear,
        boundary=lambda label: cut_indices.append((label, len(tape.events))),
    )
    cut_indices.append(("complete", len(tape.events)))
    by_address = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    endpoints = tuple(by_address[folded] for folded in slot.physical_to_folded)
    raw_states = tuple(
        raw | (packet[visit] << 12) for visit in (0, 1) for raw, packet in enumerate(endpoints)
    )
    expected = tuple(
        raw | (packet[1 - visit] << 12) for visit in (0, 1) for raw, packet in enumerate(endpoints)
    )
    routed = tuple(
        ((folded & 127) | (raw & 128) | ((folded >> 7) << 8))
        for raw, folded in enumerate(slot.physical_to_folded)
    )
    expected_routed = bitplanes(routed * 2, 12)
    selection = bitplanes(tuple(range(support)) * 2, 12)
    state = bitplanes(raw_states, width)
    layout = EightCacheLayout() if shear is not None else None
    events = tape.events
    stage_ledger = []
    for (begin, start), (end, finish) in zip(cut_indices, cut_indices[1:]):
        stage_events = events[start:finish]
        if begin == "writer_entry" and any(RAW_CHILD in event.wires for event in stage_events):
            raise ValueError("The writer uses the omitted raw-child coordinate")
        state = replay(stage_events, state, (1 << len(raw_states)) - 1)
        if end != "complete" and state[:12] != expected_routed:
            raise ValueError(f"Selection or raw-child does not agree with the physical map at {end}")
        if layout is not None and end != "complete":
            layout.check_boundary(end, state)
        stage_ledger.append(
            {"start": begin, "end": end, "gate_span": [start, finish], **gate_counts(stage_events)}
        )
    if state != bitplanes(expected, width) or state[:12] != selection:
        raise ValueError("The same portable member did not exchange and clean both physical endpoints")
    operations = [[event.operation, *event.wires] for event in events]
    compressed = gzip.compress(json.dumps(operations, separators=(",", ":")).encode(), mtime=0)
    if len(compressed) > output_limit:
        raise OverflowError("registered gate-ledger output cap reached")
    with ledger_file.open("xb") as stream:
        stream.write(compressed)
    ranks = transition_ranks(delta)
    return {
        "width": width,
        "scope": "portable complete same-program Boolean replay; native phase not measured",
        "physical_addresses_per_visit": support,
        "native_verified": False,
        "both_visits_restore_selection": True,
        "phase_cleanup_evidence": "checked original repayment factor values; native phase not measured",
        "counts": gate_counts(events),
        "stages": stage_ledger,
        "gate_ledger": ledger_file.name,
        "gate_ledger_sha256": sha256(ledger_file),
        "transition_sha256": identity(delta),
        "writer_low6_ranks": ranks,
        "nonlinear_low6_rank_sum": sum(rank for low, rank in enumerate(ranks) if low.bit_count() >= 2),
    }


def _conditional_bounds(
    plan: dict[str, Any],
    slots: Sequence[dict[str, Any]],
    selected: Sequence[tuple[AffineFrame, SelectedShear, str]],
) -> list[dict[str, Any]]:
    with ZipFile(ROOT / AUDIT) as archive:
        raw_bound = archive.read(f"{SHEAR_STREAMS}/projected_writer_bound_results.json")
    bound = json.loads(raw_bound)
    base = WriterBoundPremises(
        plan["table_sha256"],
        identity([slot["candidate"]["transition_sha256"] for slot in slots]),
        identity([shear.map_sha256 for _, shear, _ in selected]),
        identity(asdict(selected[0][0])),
        tuple(range(6)),
        sum(bound["projected_coefficient_rank_floors"]),
        8,
        "separated natural address monomials",
        "fixed output direction",
        57,
        14,
        True,
        True,
        "unconditional",
    )
    allowance = Fraction(plan["directional_allowance"])
    overhead = bound["frame_plus_router_ccx"]
    return [
        {
            "capacity": capacity,
            "premises": asdict(identity_model),
            "archive_source_sha256": hashlib.sha256(raw_bound).hexdigest(),
            **separated_writer_bound(identity_model, identity_model, allowance, overhead=overhead),
            "prefix_trie_transfer": separated_writer_bound(
                replace(identity_model, cache_grammar=plan["candidate"]["writer"]),
                identity_model,
                allowance,
                overhead=overhead,
            )["outcome"],
        }
        for capacity in (6, 7, 8)
        for identity_model in (replace(base, capacity=capacity),)
    ]


def screen(plan_path: Path, expected_sha256: str, table: Path, output: Path) -> dict[str, Any]:
    if sha256(plan_path) != expected_sha256:
        raise ValueError("Writer screen registration identity mismatch")
    plan = read_json(plan_path)
    if plan != freeze(plan["lane"], table):
        raise ValueError("Writer screen registration no longer binds actual source and inputs")
    selected = saved_lanes()[plan["lane"]]
    with np.load(table, allow_pickle=False) as data:
        slots = paired_slots(np.asarray(data["angle_words"], dtype=np.int64))
    output.mkdir(parents=True, exist_ok=False)
    results = []
    output_limit = plan["limits"]["retained_bytes"]
    try:
        for index, (slot, (frame, shear, archive_sha)) in enumerate(zip(slots, selected, strict=True)):
            started = time.monotonic()
            period = {}
            for label, encoding in (("control", None), ("candidate", shear)):
                file = output / f"slot-{index}-{label}.gates.json.gz"
                period[label] = prove_slot(slot, frame, encoding, ledger_file=file, output_limit=output_limit)
                output_limit -= file.stat().st_size
                if time.monotonic() - started > plan["limits"]["seconds_per_slot"]:
                    raise TimeoutError("registered wall-time limit for slot reached")
            results.append(
                {
                    "slot": index,
                    "selected_stream_sha256": archive_sha,
                    "selected_map_sha256": shear.map_sha256,
                    **period,
                }
            )
    except (TimeoutError, OverflowError, ValueError) as error:
        result = {
            "outcome": "rejected" if isinstance(error, ValueError) else "budget_limited",
            "reason": str(error),
            "slots_completed": results,
            "registration_sha256": expected_sha256,
            "promotion_eligible": False,
        }
        write_json(output / "result.json", result)
        return result
    totals = {
        role: sum(row[role]["counts"]["charged"] for row in results) for role in ("control", "candidate")
    }
    result = {
        "registration_sha256": expected_sha256,
        "table_sha256": plan["table_sha256"],
        "scope": "complete paired portable emission and exact static accounting of the registered source schedules",
        "outcome": "rejected"
        if 2 * totals["candidate"] > Fraction(plan["directional_allowance"])
        else "completed",
        "promotion_eligible": False,
        "native_verified": False,
        "candidate_fits_held_budget": 2 * totals["candidate"] <= Fraction(plan["directional_allowance"]),
        "per_traversal": totals,
        "combined": {role: 2 * cost for role, cost in totals.items()},
        "candidate_minus_matched_control": totals["candidate"] - totals["control"],
        "conditional_separated_bounds": _conditional_bounds(plan, results, selected)
        if plan["lane"] == "completed"
        else [],
        "held_combined_allowance": plan["directional_allowance"],
        "slots": results,
    }
    write_json(output / "result.json", result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    register = actions.add_parser("register")
    register.add_argument("--lane", choices=("original", "completed"), required=True)
    register.add_argument("--table", type=Path, required=True)
    register.add_argument("--output", type=Path, required=True)
    run = actions.add_parser("screen")
    run.add_argument("--plan", type=Path, required=True)
    run.add_argument("--expected-plan-sha256", required=True)
    run.add_argument("--table", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.action == "register":
        write_json(args.output, freeze(args.lane, args.table))
        print(sha256(args.output))
    else:
        screen(args.plan, args.expected_plan_sha256, args.table, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
