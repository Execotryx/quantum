"""Screen Craig Gidney temporary-AND cache lifetimes on paired ANGLE endpoints."""

import time
from collections.abc import Mapping, Sequence
from fractions import Fraction
from io import BytesIO
from pathlib import Path
from typing import Any

from qcompile.chemistry.common_recovery import FOLDED_SELECTION
from qcompile.chemistry.endpoint_cache import (
    CACHE_CAPACITIES,
    ORIENTATION_ATTEMPTS,
    ORIENTATION_FORMS,
    RAW_LIMIT,
    SINGLE_PRODUCT_LIMIT,
    CachedWriter,
    lower_stable_cache,
    orientation_screen,
    stable_predicates,
    writer_endpoints,
)
from qcompile.chemistry.endpoint_composition import GateTape, gate_counts
from qcompile.chemistry.writer_composition import Member, compose_member
from qcompile.errors import BlockedError, ValidationError
from qcompile.io import identity, sha256
from tools.chem_angle_block_campaign import CampaignStop
from tools.chem_angle_comparison import LANES, ROOT, PilotSession, SlotInput
from tools.chem_angle_frontier import _native_backend
from tools.chem_angle_global_witness import VISIT_ORDER, ConstructiveVisit, screen_constructive_counts
from tools.chem_angle_writer_controls import route_b128

MEASUREMENT_RECIPE = "measurement-orientation"
PILOT_RECIPES = {f"cache-{capacity}": (None,) for capacity in CACHE_CAPACITIES} | {
    MEASUREMENT_RECIPE: (None,)
}
METHOD_POLICY = {
    "cache_capacities": list(CACHE_CAPACITIES),
    "raw_predicate_ceiling": RAW_LIMIT,
    "raw_single_product_ceiling": SINGLE_PRODUCT_LIMIT,
    "predicate_seconds": 120,
    "emission_seconds": 60,
    "measurement_seconds": 60,
    "quadratic_forms": ORIENTATION_FORMS,
    "quadratic_attempts": ORIENTATION_ATTEMPTS,
    "guarantee_scope": "endpoint_exchange",
}


def _capabilities(registration: dict) -> dict:
    config_state = registration["assets"]["backend_config"]
    config = Path(registration["asset_location"]) / config_state["original_repository_path"]
    if not registration["backend"] or config_state["outcome"] != "recovered_exact":
        return {
            "outcome": "native_capability_blocked",
            "reason": "exact_backend_inventory_unavailable",
            "stage_blockers": registration["stage_blockers"]["native"],
        }
    try:
        settings, km, circuits, _ = _native_backend(config)
        builder = km.CircuitBuilder()
        q0, q1 = builder.alloc_qubits(2)
        bit0, bit1 = builder.alloc_bits(2)
        builder.hmr(q0, bit0)
        builder.reset(q1)
        builder.cx(bit0, bit1)
        builder.push_condition(bit1)
        builder.z(q1)
        builder.pop_condition()
        abi_probe = builder.finish_circuit()
        buffer = BytesIO()
        abi_probe.to_file(buffer, format="kmb")
        buffer.seek(0)
        reopened = km.Circuit.from_file(buffer, format="kmb")
        text = BytesIO()
        reopened.to_file(text, format="kmx")
        opcodes = [line.split()[0] for line in text.getvalue().decode().splitlines() if line.strip()]
        required = ("HMR", "R", "BIT_INVERT", "PUSH_CONDITION", "Z", "POP_CONDITION")
        counter = km.Simulator.operation_statistics.__doc__ or ""
        if reopened != abi_probe or tuple(opcodes) != required or "num_toffoli_like" not in counter:
            raise ValueError(
                f"Native instruction round-trip or conditional counter not established: {opcodes}"
            )
    except (OSError, ValueError, TypeError, AttributeError, BlockedError, ValidationError) as error:
        return {
            "outcome": "native_capability_blocked",
            "reason": str(error),
            "backend": registration["backend"],
        }
    return {
        "outcome": "abi_supported_for_portable_feasibility",
        "opcodes": opcodes,
        "configuration_sha256": sha256(config),
        "kickmix_sha256": settings["kickmix_files"]["kickmix.so"],
        "verifier_circuits_sha256": sha256(Path(circuits.__file__)),
        "conditional_counter": "Simulator.operation_statistics.num_toffoli_like; executed branches",
        "capability_probe_serialized_and_reopened": True,
        "candidate_simulated": False,
    }


def _compose_cached(slot: SlotInput, lowered: CachedWriter) -> Member:
    expected = (*FOLDED_SELECTION, *slot.prepared.active, *slot.baseline.allocation.caches)

    def writer(
        tape: GateTape,
        addresses: Sequence[int],
        words: Sequence[int],
        work: Sequence[int],
        _delta: Mapping[int, int],
    ) -> None:
        if (*addresses, *words, *work) != expected:
            raise ValueError("Selected cache schedule uses a different writer ownership layout")
        tape.events.extend(lowered.events)

    return compose_member(slot.prepared, slot.baseline.allocation, writer, route_b128)


def _writer_descriptors(slot: SlotInput, lowered: CachedWriter) -> dict:
    return {
        "support_sha256": slot.prepared.support_sha256,
        "frame_sha256": slot.prepared.map_sha256,
        "inverse_entry_zero_proof_sha256": slot.prepared.zero_proof_sha256,
        "cache_lifetimes": lowered.lifetimes,
        "cache_charge": lowered.cache_charge,
        "replaced_charged_products": lowered.replaced_products,
        "complete_writer_charge_saved": lowered.charge_saved,
        "peak_simultaneous_clean_writer_work": lowered.peak_clean_work,
        "dirty_work": 0,
        "checked_writer_repayments": lowered.checked_repayments,
        "portable_phase_scope": "known-product erasure on both promised endpoints",
        "off_domain_guarantee": None,
    }


def _time_limit(start: float, key: str) -> None:
    if time.monotonic() - start > METHOD_POLICY[key]:
        raise CampaignStop(f"endpoint_{key}_subcap")


def _best_static(
    session: PilotSession, lane: str, index: int, capacities: tuple[int, ...]
) -> tuple[dict, tuple[tuple[int, ...], tuple[int, ...], int]]:
    slot = session.slot(lane, index)
    baseline = dict(slot.baseline.stages)["writer"]
    entry, exit, ones = writer_endpoints(slot.prepared, slot.baseline.allocation.width)
    try:
        predicates = stable_predicates(
            entry,
            exit,
            ones,
            FOLDED_SELECTION,
            slot.prepared.active,
            deadline=time.monotonic() + METHOD_POLICY["predicate_seconds"],
        )
    except TimeoutError as error:
        raise CampaignStop("endpoint_predicate_seconds_subcap") from error
    session.retain(
        f"endpoint/{lane}-{index}-stable-witnesses.json.gz",
        {
            "input": slot.binding,
            "raw_attempts": predicates.attempted,
            "rejected": predicates.rejected,
            "witnesses": [item.record() for item in predicates.predicates],
        },
        compressed=True,
    )
    start = time.monotonic()
    best: tuple[tuple[int, int, int], str, CachedWriter] | None = None
    for capacity in capacities:
        recipe = f"cache-{capacity}"
        session.begin(lane, index, recipe)
        lowered = lower_stable_cache(
            baseline,
            entry,
            ones,
            slot.work,
            predicates.predicates,
            capacity,
        )
        _time_limit(start, "emission_seconds")
        cost = gate_counts(lowered.events)["charged"]
        session.retain(
            f"endpoint/{lane}-{index}-{recipe}.json",
            {
                "recipe": recipe,
                "writer_charge": cost,
                "body_charge_saved": lowered.charge_saved,
                "cached_values": len(lowered.lifetimes),
                "writer_tape_sha256": identity([(event.operation, event.wires) for event in lowered.events]),
                "outcome": "improved_complete_writer" if lowered.charge_saved else "no_beneficial_schedule",
            },
        )
        rank = (cost, len(lowered.events), capacity)
        if best is None or rank < best[0]:
            best = (rank, recipe, lowered)
    if best is None:
        raise ValueError("Expected at least one endpoint cache capacity")
    _, recipe, lowered = best
    member = _compose_cached(slot, lowered)
    report = session.record_member(
        lane,
        index,
        recipe,
        member,
        source_ids=("temporary-and-2018",),
        guarantee_scope="endpoint_exchange",
        descriptors=_writer_descriptors(slot, lowered),
    )
    _time_limit(start, "emission_seconds")
    return report, (entry, exit, ones)


def _with_fixed_wrappers(session: PilotSession, lane: str, member: dict) -> dict:
    wrappers = {}
    for index in range(5):
        baseline = session.slot(lane, index).baseline
        wrappers[index] = sum(
            gate_counts(events)["charged"] for stage, events in baseline.stages if stage != "writer"
        )
    if any(charge != 16 for charge in wrappers.values()) or member["wrapper_charge"] != wrappers[0]:
        raise ValueError("Endpoint lowerings changed the verified fixed-wrapper schedule")
    visits = tuple(
        ConstructiveVisit(direction, index, member["body_charge"] if index == 0 else 0, wrappers[index])
        for direction, index in VISIT_ORDER
    )
    screen = screen_constructive_counts(visits, Fraction(session.registration["held_budget"]["sum_cap"]))
    # All wrappers are counted, but writers 1–4 have not been priced.
    screen["complete_family"] = False
    screen["budget_admitted"] = False
    screen["unpriced_writer_members"] = [1, 2, 3, 4]
    if screen["outcome"] == "not_rejected_by_count":
        screen["outcome"] = "inconclusive_incomplete_family"
    return screen


def _measurement(
    session: PilotSession,
    lane: str,
    support: tuple[tuple[int, ...], tuple[int, ...], int],
    capabilities: dict,
) -> dict:
    session.begin(lane, 0, MEASUREMENT_RECIPE)
    if capabilities["outcome"] == "native_capability_blocked":
        return {"outcome": capabilities["outcome"], "orientation_proved": False}
    start = time.monotonic()
    slot = session.slot(lane, 0)
    witness = orientation_screen(*support, FOLDED_SELECTION, slot.prepared.active)
    _time_limit(start, "measurement_seconds")
    if witness["orientation_proved"]:
        witness["pending_physical_costs"] = [
            "affine_or_quadratic_discriminator",
            "address_offset_and_noncoincidence",
            "per_outcome_phase_repair",
            "conditional_endpoint_reload",
            "orientation_clear",
        ]
    witness["adaptive_tape_emitted"] = False
    return witness


def pilot(session: PilotSession) -> dict:
    capabilities = _capabilities(session.registration)
    session.retain("native-capabilities.json", capabilities)
    session.retain(
        "boundary-contract.json",
        {
            "contract_sha256": sha256(ROOT / "contracts/contract.json"),
            "guarantee_scope": "endpoint_exchange",
            "same_member_forward_and_return": True,
            "public_scratch_clean_per_member": True,
            "raw_child": 7,
            "interior_work_limit": 21,
            "cross_member_external_scratch": "contract_incompatible",
        },
    )
    lanes = {}
    for lane in LANES:
        report, support = _best_static(session, lane, 0, CACHE_CAPACITIES)
        screen = _with_fixed_wrappers(session, lane, report)
        if screen["outcome"] != "rejected_constructive_completion":
            session.select_recipe(lane, report)
        measurement = _measurement(session, lane, support, capabilities)
        session.retain(f"endpoint/{lane}-measurement.json", measurement)
        lanes[lane] = {"selected_member": report, "screen": screen, "measurement": measurement}
    return {
        "lanes": lanes,
        "guarantee_scope": "endpoint_exchange",
        "native_capability": capabilities["outcome"],
    }


def expand(session: PilotSession, detail: dict[str, Any]) -> dict:
    tested = {}
    for lane, lane_pilot in detail["lanes"].items():
        if lane_pilot["screen"]["outcome"] == "rejected_constructive_completion":
            continue
        pilot_member = lane_pilot["selected_member"]
        capacity = int(pilot_member["recipe"].removeprefix("cache-"))
        members = [pilot_member]
        gate = session.screen(lane, tuple(members))
        for index in range(1, 5):
            with session.member_budget(lane, index):
                member, _ = _best_static(session, lane, index, (capacity,))
                members.append(member)
                gate = session.screen(lane, tuple(members))
            if gate["outcome"] == "rejected_constructive_completion":
                break
        tested[lane] = gate
    return tested
