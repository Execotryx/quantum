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
    bitplanes,
    gate_counts,
    replay,
)
from qcompile.chemistry.endpoint_frames import AffineFrame, column_relations
from qcompile.chemistry.endpoint_shear import SelectedShear
from qcompile.chemistry.writer_bounds import (
    FirstCreation,
    MemberPremises,
    ProjectedRanks,
    directional_writer_bound,
    legal_projected_ranks,
)
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_router_workspace import PairedSlot, emit_mapped_slot, encoded_delta, paired_slots

ROOT = Path(__file__).resolve().parents[1]
INPUT = Path("docs/evidence/angle-post-review-20261210/review-inputs.json")
AUDIT = INPUT.with_name("research-audit.zip")
AUDIT_SHA256 = "19a8e6470e68fa260fbeb03e6d7d98ec392ff8932803e1a5ed9a10a5fac29541"
SHEAR_PROBE = "quantum-results-review-2026-12-10/audit/synthesis/bank_shear_probe.json"
SHEAR_STREAMS = "research-investigator-review-2026-12-10/circuit_bounds"


def freeze(lane: str, table: Path) -> dict[str, Any]:
    from tools.chem_angle_writer_execution import LIMITS, source_closure

    if lane not in {"original", "completed"}:
        raise ValueError("An exact original or completed B128 lane is required")
    plan = read_json(ROOT / INPUT)
    role = "original_padded_npz" if lane == "original" else "completed_research_npz"
    asset = next(item for item in plan["missing_primary_inputs"] if item["role"] == role)
    if sha256(table) != asset["expected_sha256"] or sha256(ROOT / AUDIT) != AUDIT_SHA256:
        raise ValueError("Table or immutable research input differs from its registered identity")
    return {
        "format": "angle-selected-writer-screen-v2",
        "lane": lane,
        "table_repository_path": asset["original_repository_path"],
        "table_sha256": asset["expected_sha256"],
        "audit_sha256": AUDIT_SHA256,
        "held_inputs_sha256": sha256(ROOT / INPUT),
        "directional_allowance": plan["held_economics"]["directional_sum_cap_exact"],
        "source_files": source_closure(ROOT),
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
            "seconds_per_slot": LIMITS["seconds_per_member"],
            "campaign_wall_seconds": LIMITS["campaign_wall_seconds"],
            "retained_bytes": LIMITS["retained_output_bytes"],
            "reserved_finalization_bytes": LIMITS["reserved_finalization_bytes"],
            "process_tree_bytes": LIMITS["worker_memory_bytes"],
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
    slot: PairedSlot,
    frame: AffineFrame,
    shear: SelectedShear | None,
    *,
    table_sha256: str,
    ledger_file: str,
) -> tuple[dict[str, Any], ProjectedRanks, bytes]:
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

    projected = legal_projected_ranks(
        delta,
        table_sha256=table_sha256,
        map_sha256=identity({"frame": asdict(frame), "shear": shear.map_sha256 if shear else None}),
        output_wires=tuple(B128_WORDS[index] for index in active),
    )
    ranks = transition_ranks(delta)
    report = {
        "legal_projected_ranks": projected.record(),
        "width": width,
        "scope": "portable complete same-program Boolean replay; native phase not measured",
        "physical_addresses_per_visit": support,
        "native_verified": False,
        "both_visits_restore_selection": True,
        "phase_cleanup_evidence": "checked original repayment factor values; native phase not measured",
        "counts": gate_counts(events),
        "stages": stage_ledger,
        "gate_ledger": ledger_file,
        "gate_ledger_sha256": hashlib.sha256(compressed).hexdigest(),
        "transition_sha256": identity(delta),
        "writer_low6_ranks": ranks,
        "nonlinear_low6_rank_sum": sum(rank for low, rank in enumerate(ranks) if low.bit_count() >= 2),
    }
    return report, projected, compressed


def _conditional_bounds(
    plan: dict[str, Any],
    slots: Sequence[dict[str, Any]],
    certificates: Sequence[ProjectedRanks],
) -> list[dict[str, Any]]:
    allowance = Fraction(plan["directional_allowance"])
    models = []
    for index, (slot, ranks) in enumerate(zip(slots, certificates, strict=True)):
        candidate = slot["candidate"]
        overhead_stages = [stage for stage in candidate["stages"] if stage["start"] != "writer_entry"]
        models.append(
            MemberPremises(
                slot=index,
                ranks=ranks,
                capacity=8,
                overhead=sum(stage["charged"] for stage in overhead_stages),
                overhead_sha256=identity(
                    {"ledger": candidate["gate_ledger_sha256"], "stages": overhead_stages}
                ),
                low_creation=FirstCreation(57, "Require 57 separate low first creations per member"),
                high_creation=FirstCreation(
                    14, "Require 14 additional separate high first creations per member"
                ),
            )
        )
    results = []
    for capacity in (6, 7, 8):
        forward = tuple(replace(member, capacity=capacity) for member in models)
        reverse = forward[::-1]
        bound = directional_writer_bound(forward, reverse, allowance)
        prefix = tuple(replace(member, cache_grammar=plan["candidate"]["writer"]) for member in forward)
        transfer = directional_writer_bound(
            prefix, prefix[::-1], allowance, proof_forward=forward, proof_reverse=reverse
        )
        results.append({"capacity": capacity, **bound, "prefix_trie_transfer": transfer["outcome"]})
    return results


def screen(plan_path: Path, expected_sha256: str, table: Path, output: Path) -> dict[str, Any]:
    import resource

    from tools.chem_angle_writer_execution import CampaignOutput

    if sha256(plan_path) != expected_sha256:
        raise ValueError("Writer screen registration identity mismatch")
    plan = read_json(plan_path)
    if plan != freeze(plan["lane"], table):
        raise ValueError("Writer screen registration no longer binds actual source and inputs")
    memory_limit, _ = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < memory_limit <= plan["limits"]["process_tree_bytes"]:
        raise ValueError("Selected screen requires the registered Linux worker address-space cap")

    started = time.monotonic()
    selected = saved_lanes()[plan["lane"]]
    with np.load(table, allow_pickle=False) as data:
        slots = paired_slots(np.asarray(data["angle_words"], dtype=np.int64))
    recording = CampaignOutput(
        output,
        limit=plan["limits"]["retained_bytes"],
        final_reserve=plan["limits"]["reserved_finalization_bytes"],
    )
    results = []
    candidate_ranks: list[ProjectedRanks] = []

    def finish(details: dict[str, Any]) -> dict[str, Any]:
        report = {"registration_sha256": expected_sha256, "promotion_eligible": False, **details}
        retained = recording.write_json("result.json", report)
        state = {
            "registration_sha256": expected_sha256,
            "outcome": report["outcome"],
            "complete_slot_count": len(results),
            "result_sha256": sha256(output / "result.json") if retained else None,
            "worker_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        }
        if "stop_reason" in report:
            state["stop_reason"] = report["stop_reason"]
        closed = recording.finish(state)
        return {**report, **closed}

    try:
        for index, (slot, (frame, shear, archive_sha)) in enumerate(zip(slots, selected, strict=True)):
            member_started = time.monotonic()
            period = {}
            for label, encoding in (("control", None), ("candidate", shear)):
                file = f"slot-{index}-{label}.gates.json.gz"
                result, ranks, payload = prove_slot(
                    slot, frame, encoding, table_sha256=plan["table_sha256"], ledger_file=file
                )
                now = time.monotonic()
                if (
                    now - member_started > plan["limits"]["seconds_per_slot"]
                    or now - started > plan["limits"]["campaign_wall_seconds"]
                ):
                    raise TimeoutError("registered wall-time limit for selected replay reached")
                if not recording.write_bytes(file, payload, lane=plan["lane"], member=index, attempts=1):
                    raise OverflowError("registered aggregate output limit reached")
                period[label] = result
                if label == "candidate":
                    candidate_ranks.append(ranks)
            row = {
                "slot": index,
                "selected_stream_sha256": archive_sha,
                "selected_map_sha256": shear.map_sha256,
                **period,
            }
            if not recording.write_json(f"slot-{index}-proof.json.gz", row, compressed=True):
                raise OverflowError("registered aggregate output limit reached")
            results.append(row)
    except (TimeoutError, OverflowError, ValueError) as error:
        return finish(
            {
                "outcome": "rejected" if isinstance(error, ValueError) else "budget_limited",
                "stop_reason": (
                    "invalid_member"
                    if isinstance(error, ValueError)
                    else "time_limit"
                    if isinstance(error, TimeoutError)
                    else "recording_limit"
                ),
                "reason": str(error),
                "slots_completed": results,
            }
        )

    totals = {
        role: sum(row[role]["counts"]["charged"] for row in results) for role in ("control", "candidate")
    }
    admission = 2 * totals["candidate"] <= Fraction(plan["directional_allowance"])
    return finish(
        {
            "table_sha256": plan["table_sha256"],
            "scope": "complete paired portable emission and exact static accounting of the registered source schedules",
            "outcome": "completed" if admission else "rejected",
            "native_verified": False,
            "candidate_fits_held_budget": admission,
            "per_traversal": totals,
            "combined": {role: 2 * cost for role, cost in totals.items()},
            "candidate_minus_matched_control": totals["candidate"] - totals["control"],
            "conditional_separated_bounds": _conditional_bounds(plan, results, candidate_ranks),
            "held_combined_allowance": plan["directional_allowance"],
            "slots": results,
        }
    )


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
