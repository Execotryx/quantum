"""Reproduce the reviewed proof-bound shared high-row writer on its ten frozen members."""

import gzip
import json
from collections.abc import Mapping, Sequence
from fractions import Fraction
from hashlib import sha256 as sha256_bytes
from pathlib import Path
from random import Random
from typing import Any
from zipfile import ZipFile

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from qcompile.chemistry.high_dictionary import emit_high_dictionary, verify_equality_primitive
from qcompile.chemistry.writer_bounds import workspace_allocations
from qcompile.chemistry.writer_composition import (
    Allocation,
    Member,
    PreparedSlot,
    compose_member,
    prepare_slot,
    verify_family,
    verify_member,
)
from qcompile.io import identity, sha256
from tools.chem_angle_block_campaign import (
    CampaignBudget,
    CampaignStop,
    _paired_affine,
    _tape_bytes,
    _tape_id,
)
from tools.chem_angle_writer_controls import load_lane, route_b128
from tools.chem_angle_writer_execution import CampaignOutput

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = "docs/evidence/angle-writer-block-20261211/campaign.zip"
PRIMARY_SHA = "09eeaf954d530200a724f580fe60a2fafc225fd53271d39c3c5510a730bc9001"
AUDIT = "docs/evidence/angle-writer-followup-review-20261211/research-audit.zip"
AUDIT_MEMBER = "followup-review-20261211/emission/onehot-results.json"
AUDIT_MEMBER_SHA = "9744078254ec662ecfff65130c7c0049121ed84e636b0ec1078c98939c2700fc"
WINNERS = {"original": "retained232", "completed": "affine"}
PAIRED_COMBINED = 12_470


def _reference(prepared: PreparedSlot, archive: ZipFile, relative: str) -> tuple[Member, dict]:
    row = json.loads(gzip.decompress(archive.read(relative)))
    data = row["member"]
    prepared.check_binding({key: data[key] for key in prepared.binding()})
    if row["portable_writer"]["transition_sha256"] != prepared.transition_sha256:
        raise ValueError("Frozen dictionary low schedule binds a different transition")
    allocation = Allocation(data["width"], tuple(data["high"]), tuple(data["low"]))
    allocation.validate(prepared)
    stages = tuple(
        (name, tuple(GateEvent(operation, tuple(wires)) for operation, wires in row["gate_tape"][name]))
        for name in row["stage_order"]
    )
    member = Member(prepared, allocation, stages)
    if _tape_id(member) != row["tape_sha256"]:
        raise ValueError("Frozen dictionary predecessor tape differs from its stored identity")
    return member, row["portable_writer"]


def _emit(reference: Member, schedule: dict) -> tuple[Member, dict[str, Any]]:
    allocation = reference.allocation
    ledger: dict[str, Any] = {}
    row_xor = schedule["row_xor"]

    def writer(
        tape: GateTape,
        addresses: Sequence[int],
        outputs: Sequence[int],
        work: Sequence[int],
        delta: Mapping[int, int],
    ) -> None:
        if tuple(work) != allocation.caches:
            raise ValueError("Dictionary writer received stale physical cache leases")
        ledger.update(
            emit_high_dictionary(
                tape,
                addresses,
                outputs,
                allocation.high,
                allocation.low,
                delta,
                order=schedule["order"],
                row_xor=None if row_xor is None else (row_xor[0], row_xor[1], row_xor[2]),
            )
        )

    member = compose_member(reference.prepared, allocation, writer, route_b128)
    if identity(ledger["block_masks"]) != identity(schedule["block_masks"]):
        raise ValueError("Dictionary block schedule differs from the frozen review")
    for (stage, events), (old_stage, old_events) in zip(member.stages, reference.stages, strict=True):
        if stage != old_stage or (stage != "writer" and events != old_events):
            raise ValueError("Dictionary changed a frozen route or encoding wrapper")
    return member, ledger


def _verify_folded(member: Member, reference: Member, rng: Random) -> int:
    prepared = member.prepared
    writer = dict(member.stages)["writer"]
    old_writer = dict(reference.stages)["writer"]
    incoming, outgoing = [], []
    for dirty in (False, True):
        for address in range(1 << len(FOLDED_SELECTION)):
            selection = sum((address >> i & 1) << q for i, q in enumerate(FOLDED_SELECTION))
            # Carry both raw-child values on both dirty-output groups.
            selection |= (address >> 3 & 1) << RAW_CHILD
            word = (rng.getrandbits(len(prepared.active)) or 1) if dirty and prepared.active else 0
            difference = prepared.delta.get(address, 0)
            incoming.append(selection | sum((word >> i & 1) << q for i, q in enumerate(prepared.active)))
            outgoing.append(
                selection | sum(((word ^ difference) >> i & 1) << q for i, q in enumerate(prepared.active))
            )
    initial = bitplanes(incoming, member.allocation.width)
    expected = bitplanes(outgoing, member.allocation.width)
    ones = (1 << len(incoming)) - 1
    computed = replay(writer, initial, ones)
    if (
        computed != expected
        or replay(writer, computed, ones) != initial
        or replay(old_writer, initial, ones) != expected
    ):
        raise ValueError("Dictionary failed full folded transition or repeated application")
    return len(incoming)


def _verify_ordered_stages(members: Sequence[Member], references: Sequence[Member]) -> int:
    addresses = len(members[0].prepared.slot.physical_to_folded)
    width = members[0].allocation.width
    initial = bitplanes(tuple(range(addresses)), width)
    candidate, expected = initial, initial
    ones = (1 << addresses) - 1
    for new, old in zip((*members, *reversed(members)), (*references, *reversed(references)), strict=True):
        for (stage, events), (_, old_events) in zip(new.stages, old.stages, strict=True):
            candidate = replay(events, candidate, ones)
            expected = replay(old_events, expected, ones)
            if candidate != expected:
                raise ValueError(f"Dictionary family differs from its frozen reference after {stage}")
    if candidate != initial:
        raise ValueError("Dictionary failed ordered physical restoration")
    return addresses


def _frozen_audit() -> dict:
    with ZipFile(ROOT / AUDIT) as bundle:
        payload = bundle.read(AUDIT_MEMBER)
    if sha256_bytes(payload).hexdigest() != AUDIT_MEMBER_SHA:
        raise ValueError("Dictionary reproduction targets differ from the pinned audit")
    return json.loads(payload)["lanes"]


def _lane(
    lane: str,
    archive: ZipFile,
    fixtures: Path,
    audit: dict,
    allowance: Fraction,
    budget: CampaignBudget,
    records: CampaignOutput,
) -> dict:
    encoding = WINNERS[lane]
    members, references, controls = [], [], []
    observed: list[dict] = []
    rng = Random(11122026)
    with budget.compute(lane):
        slots, encodings = load_lane(lane, fixtures)
    for index, slot in enumerate(slots):
        with budget.compute(lane, index):
            budget.begin_attempt(lane, index)
            affine = prepare_slot(slot, encodings["affine"][index])
            control = _paired_affine(affine)
            verify_member(control)
            controls.append(control)
            control_detail = {
                "complete": gate_counts(control.events),
                "tape_sha256": _tape_id(control),
                "width": control.allocation.width,
            }
        if not records.write_json(
            f"dictionary/{lane}/control-slot-{index}.json",
            control_detail,
            lane=lane,
            member=index,
            attempts=1,
        ):
            raise CampaignStop("recording_limit")
        with budget.compute(lane, index):
            budget.begin_attempt(lane, index)
            prepared = affine if encoding == "affine" else prepare_slot(slot, encodings[encoding][index])
            frozen_path = f"{lane}/families/{encoding}/slot-{index}.json.gz"
            reference, schedule = _reference(prepared, archive, frozen_path)
            member, ledger = _emit(reference, schedule)
            folded_cases = _verify_folded(member, reference, rng)
            verify_member(member)

            # A legal affine allocation may match the live requirement with a smaller unused high pool.
            wire_needs = len(ledger["used_high_wires"]), len(ledger["used_low_wires"])
            affine_opportunities = workspace_allocations(
                affine.active, tuple(lease.wire for lease in affine.leases)
            )
            adequate = tuple(
                (len(variant.high), len(variant.low))
                for variant in affine_opportunities
                if len(variant.high) >= wire_needs[0] and len(variant.low) == wire_needs[1]
            )
            if not adequate:
                raise ValueError("Frozen dictionary intervention lacks a fair affine cache opportunity")

            writer_charge = gate_counts(dict(member.stages)["writer"])["charged"]
            total = gate_counts(member.events)["charged"]
            reference_total = gate_counts(reference.events)["charged"]
            review = audit["members"][index]
            digest = _tape_id(member)
            actual = {
                "complete": total,
                "wrapper": total - writer_charge,
                "complete_tape_sha256": digest,
                "counts": {key: value for key, value in ledger["counts"].items() if key != "charged"},
                **{
                    key: ledger[key]
                    for key in (
                        "high_preparations",
                        "mixed_products",
                        "coefficient_rank_sum",
                        "dictionary_terms",
                        "dictionary_extra_terms_over_rank",
                        "low_preparation_and_cleanup",
                    )
                },
            }
            mismatches = {
                key: {"actual": value, "reviewed": review[key]}
                for key, value in actual.items()
                if value != review[key]
            }
            if mismatches:
                raise ValueError(
                    f"{lane} dictionary slot {index} differs from its reviewed receipt: {mismatches}"
                )

            detail = {
                "predecessor_tape_sha256": _tape_id(reference),
                "predecessor_campaign_slot": frozen_path,
                "tape_sha256": digest,
                "complete_charge": total,
                "predecessor_complete_charge": reference_total,
                "wrapper_charge": total - writer_charge,
                "folded_dirty_and_clean_cases": folded_cases,
                "physical_addresses_per_endpoint": len(slot.physical_to_folded),
                "affine_workspace_opportunities": adequate,
                "paired_child_affine": control_detail,
            }
            relative = f"dictionary/{lane}/slot-{index}.json.gz"
            payload = _tape_bytes(member, {**detail, "portable_writer": ledger})
        if not records.write_bytes(relative, payload, lane=lane, member=index, attempts=1):
            raise CampaignStop("recording_limit")
        members.append(member)
        references.append(reference)
        observed.append({"receipt": relative, **detail})

    with budget.compute(lane):
        verify_family(controls)
        addresses = _verify_ordered_stages(members, references)
    forward = sum(row["complete_charge"] for row in observed)
    reverse = sum(row["complete_charge"] for row in reversed(observed))
    paired = 2 * sum(gate_counts(control.events)["charged"] for control in controls)
    if (forward, forward + reverse, paired) != (audit["forward"], audit["combined"], PAIRED_COMBINED):
        raise ValueError("Replayed full dictionary/control prices differ from the reviewed results")
    return {
        "encoding": encoding,
        "width": members[0].allocation.width,
        "forward": forward,
        "reverse": reverse,
        "combined": forward + reverse,
        "paired_child_affine_combined": paired,
        "predecessor_combined": 2 * sum(row["predecessor_complete_charge"] for row in observed),
        "ordered_physical_addresses": addresses,
        "same_member_all_stages_restored": True,
        "strongest_control_improvement": forward + reverse < paired,
        "budget_admitted": Fraction(forward + reverse) <= allowance,
        "members": observed,
    }


def run(fixtures: Path, allowance: Fraction, budget: CampaignBudget, records: CampaignOutput) -> dict:
    """Run only the pinned dictionary substitution and paired-child affine control."""
    with budget.compute("original"):
        if sha256(ROOT / PRIMARY) != PRIMARY_SHA:
            raise ValueError("Dictionary reproduction requires the frozen predecessor campaign")
        audit = _frozen_audit()
        primitive_cases = verify_equality_primitive()
    with ZipFile(ROOT / PRIMARY) as archive:
        lanes = {
            lane: _lane(lane, archive, fixtures, audit[lane], allowance, budget, records) for lane in WINNERS
        }
    return {
        "schema": "angle-writer-dictionary-control-v1",
        "scope": "frozen portable high-row dictionary control",
        "primary_campaign_sha256": PRIMARY_SHA,
        "audit_member_sha256": AUDIT_MEMBER_SHA,
        "held_allowance_exact": str(allowance),
        "primitive_cases": primitive_cases,
        "lanes": lanes,
        "portable_functional": True,
        "native_verified": False,
        "source_qualified": False,
        "release_accepted": False,
    }
