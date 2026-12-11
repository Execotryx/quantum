"""Pin endpoint-budget inputs and replay the old writer's scoped rank witnesses."""

import gzip
import json
from collections.abc import Collection, Sequence
from fractions import Fraction
from hashlib import sha256 as sha_bytes
from pathlib import Path
from zipfile import ZipFile

from qcompile.chemistry.common_recovery import RAW_CHILD, RAW_SELECTION
from qcompile.chemistry.endpoint_cache import check_trace
from qcompile.chemistry.endpoint_composition import bitplanes, gate_counts, replay
from qcompile.chemistry.endpoint_frames import column_relations
from qcompile.chemistry.writer_composition import (
    EXTERNAL,
    WRITER_WIDTH,
    Member,
    PreparedSlot,
    prepare_slot,
    verify_member,
)
from qcompile.io import identity
from tools.chem_angle_block_campaign import _paired_affine
from tools.chem_angle_writer_controls import load_lane
from tools.chem_angle_writer_execution import ROOT, _verified_payloads
from tools.degree35_budget import check_input_paths, pinned_inputs, trusted_registration, unique_object

PLANNING_COMMIT = "60b2448dec45b0da4d37612703210362ca3c9950"
REVIEWED_BASELINE = "d23a6cbecba7b76e1b0d65c6701b11d91bf9b91f"
SCIENTIFIC_BASELINE = "14d65c109018e299742e45580e423c5443888683"
REVIEW = Path("docs/evidence/angle-endpoint-budget-review-20261211")
REVIEW_MANIFEST = "62bf346e16f51651f22d552ae3506327afc7c3e74512b762f1ba77500f5b4b40"
REVIEW_PREFIX = "endpoint-family-budget-review-20261211/"
PREDECESSOR = Path("docs/evidence/angle-endpoint-cache-20261211")
PREDECESSOR_SOURCE = "fa951e48f55fcd792f3a43ef8a51a3d9b5d93a00"
PREDECESSOR_REGISTRATION = "9d8d8b95864fa439364a6536ecd3ff6d3d23010e56817b1fa6817e45981594e6"
WRITER_REVIEW = Path("docs/evidence/angle-writer-review-20261210")
WRITER_PREFIX = "writer-state-review-20261210/"
FIXTURES = (
    "emission/all-writer-deltas.json",
    "evidence/cheapest-witnesses.json",
    "focused-232/composition/composition-232-results.json",
)
LANES = ("original", "completed")
MEMBERS = 5
MEMBER_ADDRESS_COUNT = 2380
FOLDED_ADDRESS_COUNT = 1228
WORD_BITS = 95
WORK_BITS = 21
FIXED_CONTROL_CHARGE = 12_470
STATIC_BASE = frozenset(
    {"physical_joint_support", "static_scalar", "disjoint_fixed_wrappers", "equal_static_visits"}
)
BOUND_PREMISES = {
    "old_interval_replacement": STATIC_BASE | {"same_writer", "only_replace_matching_product_intervals"},
    "old_exposed_fanout": STATIC_BASE | {"materializes_all_reviewed_fanout_functions"},
    "static_endpoint_delta": STATIC_BASE | {"same_required_endpoint_deltas"},
    "canonical_decoder": STATIC_BASE
    | {"same_required_endpoint_deltas", "literal_unitary_inverse", "constant_one_selector_difference"},
}


def _rows(files: list[dict]) -> dict[str, dict]:
    by_path = {row["path"]: {"bytes": row["bytes"], "sha256": row["sha256"]} for row in files}
    if len(by_path) != len(files):
        raise ValueError("Duplicate endpoint-budget evidence path")
    return by_path


def _json(raw: bytes) -> dict:
    record = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(record, dict):
        raise ValueError("Expected an object in endpoint-budget evidence")
    return record


def _pins(root: Path, rows: dict[str, dict]) -> None:
    pinned_inputs(root, {name: row["sha256"] for name, row in rows.items()})
    for name, row in rows.items():
        if (root / name).stat().st_size != row["bytes"]:
            raise ValueError(f"Unexpected endpoint-budget evidence length: {name}")


def _require_payload(raw: bytes, entry: dict, label: str) -> None:
    if len(raw) != entry["bytes"] or sha_bytes(raw).hexdigest() != entry["sha256"]:
        raise ValueError(f"Unexpected endpoint-budget payload bytes: {label}")


def verify_review(root: Path = ROOT) -> dict:
    """Verify all review payloads and recover only metadata from prior registrations."""
    review = root / REVIEW
    directory_manifest = trusted_registration(review / "manifest.json", REVIEW_MANIFEST)
    if directory_manifest["schema"] != "angle-endpoint-budget-evidence-directory-v1":
        raise ValueError("Unexpected endpoint-budget review manifest")
    review_entries = _rows(directory_manifest["files"])
    _pins(review, review_entries)
    audit_bytes = (review / "research-audit.manifest.json").read_bytes()
    audit = _json(audit_bytes)
    if audit["baseline_commit"] != REVIEWED_BASELINE:
        raise ValueError("Endpoint-budget review has the wrong baseline")
    audit_entries = _rows(audit["files"])
    with ZipFile(review / "research-audit.zip") as archive:
        fixture_bindings = _json(archive.read(REVIEW_PREFIX + "fixture-bindings.json"))
    _verified_payloads(
        review / "research-audit.zip",
        {REVIEW_PREFIX + path: row for path, row in audit_entries.items()},
        (REVIEW_PREFIX + "manifest.json", audit_bytes),
    )
    for name in (review_entries.keys() & audit_entries.keys()) - {"README.md"}:
        if review_entries[name] != audit_entries[name]:
            raise ValueError(f"Review directory and archive disagree: {name}")
    certificate = gzip.decompress((review / "investigator-factor-certificates.json.gz").read_bytes())
    original_name = "investigator-factor-certificates.json"
    _require_payload(certificate, audit_entries[original_name], original_name)

    sources = _json((review / "input-bindings.json").read_bytes())
    if sources["baseline_commit"] != REVIEWED_BASELINE or fixture_bindings["baseline"] != REVIEWED_BASELINE:
        raise ValueError("Endpoint-budget source or fixture belongs to the wrong baseline")
    source_entries = _rows(sources["files"])
    _pins(root, source_entries)
    fixture_entries = _rows(fixture_bindings["files"])
    if set(fixture_entries) != set(FIXTURES):
        raise ValueError("Endpoint-budget fixture inventory differs from the reviewed inputs")
    writer_manifest = _json((root / WRITER_REVIEW / "research-audit.manifest.json").read_bytes())
    writer_entries = _rows(writer_manifest["files"])
    if any(fixture_entries[name] != writer_entries[name] for name in FIXTURES):
        raise ValueError("Endpoint-budget fixture pins differ from the original writer review")

    predecessor = root / PREDECESSOR
    predecessor_entries = _json((predecessor / "manifest.json").read_bytes())
    _verified_payloads(predecessor / "registered-pilot.zip", predecessor_entries)
    with ZipFile(predecessor / "registered-pilot.zip") as archive:
        registration_bytes = archive.read("registration.json")
        registration = _json(registration_bytes)
        final = _json(archive.read("final.json"))
        pilot = _json(archive.read("pilot.json"))
    bound = _json((review / "findings.json").read_bytes())["budget"]
    held = registration["held_budget"]
    if (
        sha_bytes(registration_bytes).hexdigest() != PREDECESSOR_REGISTRATION
        or registration["source"]["head"] != PREDECESSOR_SOURCE
        or identity(registration["source"]["files"]) != registration["source"]["closure_sha256"]
        or registration["scientific_baseline"] != SCIENTIFIC_BASELINE
        or final["execution_sha256"] != PREDECESSOR_REGISTRATION
        or final["outcomes"]["budget_admitted"]
        or held["sum_cap"] != bound["exact_family_allowance"]
    ):
        raise ValueError("Endpoint-budget predecessor or exact held allowance differs from frozen review")
    probes = _json((review / "astra-probe.json").read_bytes())["lanes"]
    return {
        "schema": "angle-endpoint-budget-intake-v1",
        "planning_commit": PLANNING_COMMIT,
        "reviewed_baseline": REVIEWED_BASELINE,
        "scientific_baseline": SCIENTIFIC_BASELINE,
        "manifest_sha256": REVIEW_MANIFEST,
        "audit_verified_entries": len(audit_entries),
        "sources": source_entries,
        "catalog_sha256": registration["source_catalog_sha256"],
        "fixture_bindings": fixture_entries,
        "predecessor_registration_sha256": PREDECESSOR_REGISTRATION,
        "predecessor_verified_entries": len(predecessor_entries),
        "held_budget": held,
        "exact_family_allowance": held["sum_cap"],
        "legacy_family_charge": FIXED_CONTROL_CHARGE,
        "predecessor_selected_charges": {
            lane: pilot["lanes"][lane]["selected_member"]["charge"] for lane in LANES
        },
        "expected_physical": _json((review / "astra-physical.json").read_bytes()),
        "expected_intervals": {
            lane: [slot["interval_count"] for slot in slots] for lane, slots in probes.items()
        },
        "expected_interval_diversity": {
            lane: [slot["interval_distinct"] for slot in slots] for lane, slots in probes.items()
        },
    }


def recover_intake(root: Path, fixtures: Path) -> dict:
    """Recover the three known files by exact hash, preserving existing bytes."""
    intake = verify_review(root)
    bindings = intake["fixture_bindings"]
    check_input_paths(fixtures, {name: row["sha256"] for name, row in bindings.items()})
    payloads = {}
    with ZipFile(root / WRITER_REVIEW / "research-audit.zip") as archive:
        for name, entry in bindings.items():
            raw = archive.read(WRITER_PREFIX + name)
            _require_payload(raw, entry, name)
            payloads[name] = raw
    for name, entry in bindings.items():
        path = fixtures / name
        if path.is_symlink():
            raise ValueError(f"Endpoint-budget fixture cannot be a symbolic link: {name}")
        if path.exists():
            _require_payload(path.read_bytes(), entry, name)
    for name, raw in payloads.items():
        path = fixtures / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
    return intake


def _slot_receipt(archive: ZipFile, lane: str, index: int, prepared: PreparedSlot) -> dict:
    receipt = _json(archive.read(f"inputs/{lane}-{index}.json"))
    binding = prepared.binding()
    prepared.check_binding({key: receipt[key] for key in binding})
    slot = prepared.slot
    work = (*range(EXTERNAL, WRITER_WIDTH), *(lease.wire for lease in prepared.leases))
    if (
        receipt["lane"] != lane
        or receipt["member_index"] != index
        or identity(slot.physical_to_folded) != receipt["physical_alias_sha256"]
        or identity(tuple(prepared.delta.get(address, 0) for address in range(2048)))
        != receipt["zero_extended_words_sha256"]
        or tuple(receipt["certified_interior_work"]) != work
        or len(slot.folded) != FOLDED_ADDRESS_COUNT
        or len(slot.physical_to_folded) != MEMBER_ADDRESS_COUNT
        or len(prepared.active) != WORD_BITS
        or len(set(work)) != WORK_BITS
    ):
        raise ValueError(f"Endpoint slot disagrees with predecessor binding: {lane}/{index}")
    return receipt


def prepared_lanes(fixtures: Path, *, root: Path = ROOT) -> dict[str, tuple[PreparedSlot, ...]]:
    """Reconstruct the original paired lanes and bind them to all predecessor slots."""
    results = {}
    with ZipFile(root / PREDECESSOR / "registered-pilot.zip") as archive:
        for lane in LANES:
            slots, maps = load_lane(lane, fixtures)
            members = tuple(
                prepare_slot(slot, encoding) for slot, encoding in zip(slots, maps["affine"], strict=True)
            )
            if len(members) != MEMBERS:
                raise ValueError(f"Expected all {MEMBERS} frozen endpoint members: {lane}")
            for index, prepared in enumerate(members):
                _slot_receipt(archive, lane, index, prepared)
            results[lane] = members
    return results


def quotient_rank(free: Sequence[int], targets: Sequence[int]) -> int:
    return column_relations((*free, *targets))[0] - column_relations(free)[0]


def applicable_bounds(proved: Collection[str]) -> tuple[str, ...]:
    """List exclusions with every registered model/event premise established."""
    return tuple(name for name, premises in BOUND_PREMISES.items() if premises <= set(proved))


def _physical_entry(member: Member) -> tuple[tuple[int, ...], int, dict[str, int]]:
    slot = member.prepared.slot
    pairs = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    width = member.allocation.width
    states = tuple(
        raw | (pairs[address][endpoint] << len(RAW_SELECTION))
        for endpoint in (0, 1)
        for raw, address in enumerate(slot.physical_to_folded)
    )
    ones = (1 << len(states)) - 1
    stages = dict(member.stages)
    routed = replay(stages["route"], bitplanes(states, width), ones)
    entry = tuple(replay(stages["encode"], routed, ones))
    aliases = dict.fromkeys(slot.folded, 0)
    for raw, address in enumerate(slot.physical_to_folded):
        child = (entry[RAW_CHILD] >> raw) & 1
        if child != (raw >> RAW_CHILD) & 1:
            raise ValueError(f"Old physical routing changed child at address {raw}")
        aliases[address] |= 1 << child
    if not all(value & 1 for value in aliases.values()):
        raise ValueError("A frozen folded address lacks its child-zero representative")
    counts = {
        name: sum(value == mask for value in aliases.values())
        for name, mask in (("zero", 1), ("one", 2), ("both", 3))
    }
    return entry, ones, counts


def _member_witness(member: Member, index: int) -> dict:
    verify_member(member)
    entry, ones, aliases = _physical_entry(member)
    writer = dict(member.stages)["writer"]
    trace = check_trace(writer, entry, ones)
    active = member.prepared.active
    active_set = set(active)
    state = list(entry)
    fanout: set[int] = set()
    for event in writer:
        *controls, target = event.wires
        update = ones
        for wire in controls:
            update &= state[wire]
        if target in active_set and event.operation == "CX":
            fanout.add(update)
        state[target] ^= update
    if tuple(state) != trace.final:
        raise ValueError("Fanout witness trace disagrees with known-product replay")

    free = (ones, *entry)
    delta = tuple(entry[wire] ^ trace.final[wire] for wire in active)
    stable = member.prepared.slot
    return {
        "slot": index,
        "q7_values": aliases,
        "physical_cases": ones.bit_count(),
        "physical_delta_rank": quotient_rank(free, delta),
        "physical_fanout_rank": quotient_rank(free, tuple(fanout)),
        "difference_rank_mod_constant": quotient_rank((ones,), delta),
        "zero_delta_rows": sum(a == b for a, b in zip(stable.before, stable.after, strict=True)),
        "fanout_distinct_truths": len(fanout),
        "interval_count": len(trace.matching_products),
        "interval_distinct": len({interval.truth for interval in trace.matching_products}),
        "checked_repayments": trace.checked_repayments,
        "body_charge": gate_counts(writer)["charged"],
        "wrapper_charge": sum(
            event.charge for stage, events in member.stages if stage != "writer" for event in events
        ),
        "input_span_columns_sha256": identity(tuple(hex(value) for value in free)),
        "fanout_columns_sha256": identity(tuple(hex(value) for value in sorted(fanout))),
        "delta_columns_sha256": identity(tuple(hex(value) for value in delta)),
        "matching_intervals_sha256": identity(
            tuple(
                (interval.creation, interval.repayment, hex(interval.truth))
                for interval in trace.matching_products
            )
        ),
    }


def _control_member(archive: ZipFile, lane: str, index: int, prepared: PreparedSlot) -> tuple[Member, str]:
    receipt = _slot_receipt(archive, lane, index, prepared)
    control = receipt["control"]
    raw = archive.read(control["artifact"])
    if sha_bytes(raw).hexdigest() != control["circuit_sha256"]:
        raise ValueError(f"Archived old writer hash disagrees with predecessor receipt: {lane}/{index}")
    data = _json(gzip.decompress(raw))
    member = _paired_affine(prepared)
    if data["stage_order"] != [stage for stage, _ in member.stages]:
        raise ValueError("Old writer stage schedule changed")
    for stage, events in member.stages:
        archived = data["gate_tape"][stage]
        if len(archived) != len(events) or any(
            operation != event.operation or tuple(wires) != event.wires
            for (operation, wires), event in zip(archived, events, strict=True)
        ):
            raise ValueError(f"Rebuilt control tape differs from archive: {lane}/{index}/{stage}")
    return member, control["circuit_sha256"]


def _bounds(rows: Sequence[dict], allowance: Fraction) -> dict:
    wrappers = 2 * sum(row["wrapper_charge"] for row in rows)
    body = sum(row["body_charge"] for row in rows)
    interval = sum(row["interval_count"] for row in rows)
    fanout = sum(row["physical_fanout_rank"] for row in rows)
    scalar = [row["physical_delta_rank"] for row in rows]
    decoder = [row["difference_rank_mod_constant"] for row in rows]
    body_sum_ceiling = (allowance - wrappers) // 2
    decoder_sum_ceiling = (allowance - wrappers) // 4
    return {
        "exact_family_allowance": str(allowance),
        "fixed_wrappers": wrappers,
        "old_combined": wrappers + 2 * body,
        "maximum_eligible_intervals_per_member": max(row["interval_count"] for row in rows),
        "old_ideal_free_cache_floor": wrappers + 2 * (body - interval),
        "old_exposed_fanout_floor": wrappers + 2 * fanout,
        "general_static_scalar_floor": wrappers + 2 * sum(scalar),
        "general_static_slot_zero_ceiling": body_sum_ceiling - sum(scalar[1:]),
        "static_symmetric_body_sum_ceiling": body_sum_ceiling,
        "canonical_literal_inverse_floor": wrappers + 4 * sum(decoder),
        "canonical_literal_inverse_decoder_sum_ceiling": decoder_sum_ceiling,
        "canonical_literal_inverse_slot_zero_decoder_ceiling": decoder_sum_ceiling - sum(decoder[1:]),
        "canonical_literal_inverse_decoder_ranks": decoder,
        "scope_predicates": {name: sorted(premises) for name, premises in BOUND_PREMISES.items()},
        "passing_bound_establishes_candidate": False,
    }


def reproduce_baseline(
    fixtures: Path,
    intake: dict,
    *,
    prepared: dict[str, tuple[PreparedSlot, ...]] | None = None,
    root: Path = ROOT,
) -> dict:
    """Replay the legacy paired-child schedule and its physical support certificates."""
    lanes = prepared_lanes(fixtures, root=root) if prepared is None else prepared
    if set(lanes) != set(LANES) or any(len(lanes[lane]) != MEMBERS for lane in LANES):
        raise ValueError("Endpoint-budget replay requires all five slots in both lanes")
    allowance = Fraction(intake["exact_family_allowance"])
    results = {}
    evidence = {}
    with ZipFile(root / PREDECESSOR / "registered-pilot.zip") as archive:
        for lane in LANES:
            observations = []
            for index, slot in enumerate(lanes[lane]):
                member, tape_sha256 = _control_member(archive, lane, index, slot)
                row = _member_witness(member, index)
                expected = intake["expected_physical"][lane][index]
                if (
                    any(row[name] != value for name, value in expected.items())
                    or row["interval_count"] != intake["expected_intervals"][lane][index]
                    or row["interval_distinct"] != intake["expected_interval_diversity"][lane][index]
                    or row["physical_cases"] != 2 * MEMBER_ADDRESS_COUNT
                    or row["fanout_distinct_truths"] != FOLDED_ADDRESS_COUNT
                ):
                    raise ValueError(
                        f"Physical endpoint rank or interval certificate changed: {lane}/{index}"
                    )
                observations.append({**row, "control_tape_sha256": tape_sha256, "binding": slot.binding()})
            results[lane] = observations
            evidence[lane] = _bounds(observations, allowance)
            if evidence[lane]["old_combined"] != intake["legacy_family_charge"]:
                raise ValueError(f"The measured complete predecessor family charge changed: {lane}")
    return {
        "schema": "angle-endpoint-budget-baseline-v1",
        "scope": "exact portable replay of reconstructed historical static paired-child control",
        "reviewed_baseline": REVIEWED_BASELINE,
        "predecessor_registration_sha256": intake["predecessor_registration_sha256"],
        "lanes": results,
        "bounds": evidence,
        "candidate_phase_or_native_evidence": False,
    }
