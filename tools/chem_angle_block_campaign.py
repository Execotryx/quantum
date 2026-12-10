"""Run the registered matched block-bilinear ANGLE writer comparison."""

import argparse
import gzip
import hashlib
import json
import resource
import signal
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from qcompile.chemistry.block_bilinear import basis_proposals, emit_block_bilinear
from qcompile.chemistry.common_recovery import B128_WORDS
from qcompile.chemistry.endpoint_composition import GateTape, gate_counts
from qcompile.chemistry.writer_bounds import (
    CODED_CACHE,
    NATURAL_CACHE,
    WORKSPACE_VARIANTS,
    MemberPremises,
    ProjectedRanks,
    WorkspaceAllocation,
    directional_writer_bound,
    legal_projected_ranks,
    workspace_allocations,
)
from qcompile.chemistry.writer_composition import (
    Allocation,
    Member,
    PreparedSlot,
    compose_member,
    emit_paired_child,
    prepare_slot,
    verify_family,
    verify_member,
)
from qcompile.io import sha256
from tools.chem_angle_writer_common_slot import common_slot0_encoding
from tools.chem_angle_writer_controls import load_lane, route_b128
from tools.chem_angle_writer_execution import CampaignOutput, verify_execution
from tools.chem_angle_writer_foundation import EXPECTED, stage_identity
from tools.chem_angle_writer_native import TABLES

ROOT = Path(__file__).resolve().parents[1]
ORDERS = ("mask", "degree")
MAPS = ("affine", "selected560", "retained232", "common_slot0")
SCHEDULE_CHOICES = 3
POLICY = {
    "scope": "bounded actual-table block-bilinear writer comparison",
    "synthesis_extension": "zero outside legal addresses",
    "block_orders": list(ORDERS),
    "allocation_high_low": [list(variant) for variant in WORKSPACE_VARIANTS],
    "width": 128,
    "members": 5,
    "map_encodings": list(MAPS),
    "common_slot0_remaining_slots": "affine",
    "schedule_families": ["natural", "single elementary row XOR"],
    "proposals_per_order_and_allocation": SCHEDULE_CHOICES,
    "proposal_rule": "identity, first valid row XOR in compiler order, then its swapped-wire counterpart",
    "paired_child_control_per_traversal": EXPECTED["affine"]["paired-child"],
    "worker_count": 1,
    "tie_break": "complete charge, total gates, registered allocation, block order and proposal order",
    "retention_rule": "each attempt, best complete family per map, paired-child affine control, strongest matched mechanism contrasts",
}
OPCODES = {name: index for index, name in enumerate(("X", "CX", "CCX", "INIT_AND", "DEL_AND"), start=1)}
COMMON_RECEIPTS = "docs/evidence/angle-post-review-execution-20261210/common-slot0"


class CampaignStop(Exception):
    """A cap was reached before the registered comparison could complete."""


class CampaignBudget:
    """Track one Linux worker, with cumulative member and campaign deadlines."""

    def __init__(self, limits: dict):
        self.limits = limits
        self.started = time.monotonic()
        self.member_seconds: dict[str, float] = {}
        self.started_attempts: dict[str, int] = {}

    def begin_attempt(self, lane: str, slot: int) -> int:
        key = f"{lane}/{slot}"
        number = self.started_attempts.get(key, 0)
        if number >= self.limits["attempts_per_member"]:
            raise CampaignStop("attempt_limit")
        self.started_attempts[key] = number + 1
        return number

    @contextmanager
    def compute(self, lane: str, slot: int | None = None) -> Iterator[None]:
        key = f"{lane}/{slot}"
        started = time.monotonic()
        remaining = self.limits["campaign_wall_seconds"] - (started - self.started)
        reason = "campaign_time_limit"
        if slot is not None:
            member_remaining = self.limits["seconds_per_member"] - self.member_seconds.get(key, 0)
            if member_remaining < remaining:
                remaining, reason = member_remaining, "member_time_limit"
        if remaining <= 0:
            raise CampaignStop(reason)

        def stop(_signum, _frame):
            raise CampaignStop(reason)

        previous = signal.signal(signal.SIGALRM, stop)
        signal.setitimer(signal.ITIMER_REAL, remaining)
        try:
            yield
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)
            if slot is not None:
                self.member_seconds[key] = self.member_seconds.get(key, 0) + time.monotonic() - started


@dataclass(frozen=True)
class Choice:
    allocation: WorkspaceAllocation
    order: str
    proposal: int
    row_xor: tuple[int, int, int] | None

    @property
    def allocation_key(self) -> tuple[int, int]:
        return len(self.allocation.high), len(self.allocation.low)


@dataclass(frozen=True)
class Observation:
    choice: Choice
    identity: str
    complete_charge: int
    gates: int
    stage_counts: dict
    high_preparation: int
    high_reuses: int
    high_recreations: int
    used_high_wires: tuple[int, ...]
    used_low_wires: tuple[int, ...]
    maximum_high_live: int
    recovery_products: tuple[int, ...]
    used_recovery_wires: tuple[int, ...]
    rank_sum: int
    emitted_terms: dict[str, int]

    @property
    def price_key(self) -> tuple[int, ...]:
        return (
            self.complete_charge,
            self.gates,
            WORKSPACE_VARIANTS.index(self.choice.allocation_key),
            ORDERS.index(self.choice.order),
            self.choice.proposal,
        )


def choices(prepared: PreparedSlot) -> Iterator[Choice]:
    for allocation in workspace_allocations(prepared.active, tuple(lease.wire for lease in prepared.leases)):
        for order in ORDERS:
            proposals = basis_proposals(prepared.delta, len(allocation.low), order=order)
            if next(proposals) is not None:
                raise ValueError("Block proposal generator omitted its identity control")
            yield Choice(allocation, order, 0, None)
            if first := next(proposals, None):
                block, source, target = first
                yield Choice(allocation, order, 1, first)
                yield Choice(allocation, order, 2, (block, target, source))


def _compose(prepared: PreparedSlot, choice: Choice, *, details: bool) -> tuple[Member, dict]:
    declared = choice.allocation
    allocation = Allocation(declared.width, declared.high, declared.low)
    ledger = {}

    def writer(
        tape: GateTape,
        addresses: Sequence[int],
        outputs: Sequence[int],
        work: Sequence[int],
        delta: Any,
    ) -> None:
        if tuple(work) != allocation.caches:
            raise ValueError("Block writer workspace differs from its registered allocation")
        ledger.update(
            emit_block_bilinear(
                tape,
                addresses,
                outputs,
                allocation.high,
                allocation.low,
                delta,
                order=choice.order,
                row_xor=choice.row_xor,
                details=details,
            )
        )

    return compose_member(prepared, allocation, writer, route_b128), ledger


def _tape_id(member: Member) -> str:
    """Hash ordered physical stage bytes without materializing another event table."""
    digest = hashlib.sha256()
    for stage, events in member.stages:
        digest.update(stage.encode() + b"\0")
        for event in events:
            digest.update(bytes((OPCODES[event.operation], *event.wires)))
    return digest.hexdigest()


def _observe(member: Member, choice: Choice, ledger: dict) -> Observation:
    stage_counts = {name: gate_counts(events) for name, events in member.stages}
    writer = dict(member.stages)["writer"]
    if stage_counts["writer"] != ledger["counts"]:
        raise ValueError("Block writer charge fails emitted-tape reconciliation")
    clean = {B128_WORDS[index] for index in member.prepared.encoding.frame.clean_indices}
    recovered = {lease.wire for lease in member.prepared.leases} - clean
    outputs = set(member.prepared.active)
    touches = set()
    products = set()
    if recovered:
        for event in writer:
            if not recovered.isdisjoint(event.wires):
                touches.update(recovered.intersection(event.wires))
                if event.operation == "CCX" and event.wires[-1] in outputs:
                    products.update(recovered.intersection(event.wires[:-1]))
    return Observation(
        choice,
        _tape_id(member),
        sum(count["charged"] for count in stage_counts.values()),
        sum(len(events) for _, events in member.stages),
        stage_counts,
        ledger["high_prepare_charge"] + ledger["high_cleanup_charge"],
        ledger["high_reuses"],
        ledger["high_recreations"],
        tuple(ledger["used_high_wires"]),
        choice.allocation.low[: max(ledger["natural_monomials_per_block"], default=0)],
        ledger["maximum_high_live"],
        tuple(sorted(products)),
        tuple(sorted(touches)),
        ledger["rank_sum"],
        ledger["emitted_terms"],
    )


@dataclass(frozen=True)
class Contrast:
    mechanism: str
    baseline: Observation
    candidate: Observation
    additional_recovery_products: tuple[int, ...]
    high_charge_saved: int
    complete_charge_saved: int

    @property
    def responsive(self) -> bool:
        return bool(
            self.complete_charge_saved > 0
            and self.high_charge_saved > 0
            and (
                self.candidate.high_reuses > self.baseline.high_reuses
                or self.candidate.high_recreations < self.baseline.high_recreations
            )
        )


def matched_contrasts(rows: Sequence[Observation]) -> Iterator[Contrast]:
    """Pair only one changed basis or low-cache allocation at a time."""
    keyed = {(*row.choice.allocation_key, row.choice.order, row.choice.row_xor): row for row in rows}
    for candidate in rows:
        high, low = candidate.choice.allocation_key
        order, transform = candidate.choice.order, candidate.choice.row_xor
        for mechanism, baseline in (
            ("low_capacity", keyed.get((high, 7, order, transform)) if low == 8 else None),
            ("basis", keyed.get((high, low, order, None)) if transform is not None else None),
        ):
            if baseline is None:
                continue
            new_low = set(candidate.choice.allocation.low) - set(baseline.choice.allocation.low)
            extras = tuple(sorted(new_low.intersection(candidate.recovery_products)))
            yield Contrast(
                mechanism,
                baseline,
                candidate,
                extras,
                baseline.high_preparation - candidate.high_preparation,
                baseline.complete_charge - candidate.complete_charge,
            )


def _save(records: CampaignOutput, path: str, record: Any, **kwargs: Any) -> None:
    if not records.write_json(path, record, **kwargs):
        raise CampaignStop("recording_limit")


def _attempts(
    lane: str,
    slot: int,
    encoding: str,
    prepared: PreparedSlot,
    records: CampaignOutput,
    budget: CampaignBudget,
) -> list[Observation]:
    observed = []
    for choice in choices(prepared):
        with budget.compute(lane, slot):
            ordinal = budget.begin_attempt(lane, slot)
            member, ledger = _compose(prepared, choice, details=False)
            result = _observe(member, choice, ledger)
        del member, ledger
        _save(
            records,
            f"{lane}/attempts/slot-{slot}-{ordinal:03d}.json",
            {"encoding": encoding, "map_sha256": prepared.map_sha256, **asdict(result)},
            lane=lane,
            member=slot,
            attempts=1,
        )
        observed.append(result)
    if not observed:
        raise ValueError("No registered block-bilinear observations for member")
    return observed


def _tape_bytes(member: Member, detail: dict) -> bytes:
    tape = {name: [(event.operation, event.wires) for event in events] for name, events in member.stages}
    record = {**detail, "member": member.report(), "stage_order": list(tape), "gate_tape": tape}
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return gzip.compress(payload, compresslevel=5, mtime=0)


def _save_tape(records: CampaignOutput, path: str, payload: bytes) -> None:
    if not records.write_bytes(path, payload):
        raise CampaignStop("recording_limit")


def _paired_affine(prepared: PreparedSlot) -> Member:
    variant = workspace_allocations(prepared.active, tuple(lease.wire for lease in prepared.leases))[0]
    return compose_member(
        prepared, Allocation(variant.width, variant.high, variant.low), emit_paired_child, route_b128
    )


def _bound_model(
    slot: int, rank: ProjectedRanks, member: Member, ledger: dict, choice: Choice
) -> MemberPremises:
    return MemberPremises(
        slot,
        rank,
        len(choice.allocation.low),
        *stage_identity(member),
        cache_grammar=CODED_CACHE if choice.row_xor is not None else NATURAL_CACHE,
        live_natural_monomials=tuple(tuple(group) for group in ledger["block_masks"]),
    )


def _replay_family(
    lane: str,
    label: str,
    prepared: Sequence[PreparedSlot],
    rank_certificates: Sequence[ProjectedRanks],
    winners: Sequence[Observation] | None,
    allowance: Fraction,
    budget: CampaignBudget,
    records: CampaignOutput,
) -> dict:
    family = []
    models = []
    tape_ids = []
    total = 0
    for index, slot in enumerate(prepared):
        with budget.compute(lane, index):
            if winners is None:
                member = _paired_affine(slot)
                ledger = {}
                member_cost = gate_counts(member.events)["charged"]
            else:
                winner = winners[index]
                member, ledger = _compose(slot, winner.choice, details=True)
                if _observe(member, winner.choice, ledger) != winner:
                    raise ValueError("Selected block-bilinear member differs on exact re-emission")
                member_cost = winner.complete_charge
                models.append(_bound_model(index, rank_certificates[index], member, ledger, winner.choice))
            verify_member(member)
            tape_ids.append(_tape_id(member))
            payload = _tape_bytes(member, {"portable_writer": ledger, "tape_sha256": tape_ids[-1]})
        _save_tape(records, f"{lane}/families/{label}/slot-{index}.json.gz", payload)
        family.append(member)
        total += member_cost
    with budget.compute(lane):
        verify_family(family)
    bound = (
        directional_writer_bound(models, tuple(reversed(models)), allowance)
        if models
        else {"outcome": "not_applicable", "achieved_candidate": False}
    )
    if models:
        floor = bound.get("cases", {}).get("all_preparation_free", {}).get("combined")
        if floor is not None and 2 * total < floor:
            raise ValueError("Emitted schedule is inconsistent with its applicable incidence bound")
        _save(records, f"{lane}/families/{label}/bound.json.gz", bound, compressed=True)
    return {
        "width": family[0].allocation.width,
        "addresses_per_visit_per_member": len(family[0].prepared.slot.physical_to_folded),
        "forward": total,
        "reverse": total,
        "combined": 2 * total,
        "same_member_family_restoration": True,
        "budget_fits": Fraction(2 * total) <= allowance,
        "bound_outcome": bound["outcome"],
        "tape_ids": tape_ids,
    }


def _replay_contrast(
    lane: str,
    encoding: str,
    slot: int,
    kind: str,
    prepared: PreparedSlot,
    contrast: Contrast,
    budget: CampaignBudget,
    records: CampaignOutput,
) -> dict:
    base = f"{lane}/contrasts/{kind}"
    for label, recorded in (("baseline", contrast.baseline), ("candidate", contrast.candidate)):
        with budget.compute(lane, slot):
            member, ledger = _compose(prepared, recorded.choice, details=True)
            if _observe(member, recorded.choice, ledger) != recorded:
                raise ValueError("Matched resource comparison differs on exact re-emission")
            verify_member(member)
            payload = _tape_bytes(member, {"portable_writer": ledger, "tape_sha256": recorded.identity})
        _save_tape(records, f"{base}/{label}.json.gz", payload)
    return {"encoding": encoding, "slot": slot, "path": base, **asdict(contrast)}


def _lane(
    lane: str,
    plan: dict,
    fixtures: Path,
    assets: Path,
    allowance: Fraction,
    budget: CampaignBudget,
    records: CampaignOutput,
) -> dict:
    relative, npz_sha = TABLES[lane]
    asset = plan["assets"][plan["angle_lanes"][lane]["role"]]
    table = assets / relative if asset["outcome"] == "recovered_exact" else None
    if table is not None and sha256(table) != npz_sha:
        raise ValueError(f"{lane} writer table differs from its registered NPZ")
    table_sha = npz_sha if table else plan["angle_lanes"][lane]["reviewed_reconstructed_words"]["sha256"]
    with budget.compute(lane):
        slots, encodings = load_lane(lane, fixtures, table=table)
        common = common_slot0_encoding(
            lane, slots[0], receipt_sha256=plan["parent_inputs"][f"{COMMON_RECEIPTS}/{lane}.json"]
        )
    maps: dict[str, list[PreparedSlot]] = {name: [] for name in MAPS}
    ranks: dict[str, list[ProjectedRanks]] = {name: [] for name in MAPS}
    winners: dict[str, list[Observation]] = {name: [] for name in MAPS}
    responsiveness = []
    recovery_use = []
    rank_proxy_failures = 0

    for index, slot in enumerate(slots):
        for encoding in MAPS:
            if encoding == "common_slot0" and index:
                maps[encoding].append(maps["affine"][index])
                ranks[encoding].append(ranks["affine"][index])
                winners[encoding].append(winners["affine"][index])
                continue
            with budget.compute(lane, index):
                model = common if encoding == "common_slot0" else encodings[encoding][index]
                prepared = prepare_slot(slot, model)
                rank = legal_projected_ranks(
                    prepared.delta,
                    table_sha256=table_sha,
                    map_sha256=prepared.map_sha256,
                    output_wires=prepared.active,
                )
            maps[encoding].append(prepared)
            ranks[encoding].append(rank)
            _save(records, f"{lane}/ranks/{encoding}-{index}.json.gz", rank.record(), compressed=True)
            observed = _attempts(lane, index, encoding, prepared, records, budget)
            winners[encoding].append(min(observed, key=lambda row: row.price_key))
            comparisons = list(matched_contrasts(observed))
            _save(
                records,
                f"{lane}/matches/{encoding}-{index}.json.gz",
                [
                    {
                        "mechanism": match.mechanism,
                        "baseline": match.baseline.identity,
                        "candidate": match.candidate.identity,
                        "high_charge_saved": match.high_charge_saved,
                        "complete_charge_saved": match.complete_charge_saved,
                        "additional_recovery_products": match.additional_recovery_products,
                        "responsive": match.responsive,
                    }
                    for match in comparisons
                ],
                compressed=True,
            )
            clean_control = min(
                (row.complete_charge for row in observed if not row.used_recovery_wires),
                default=None,
            )
            for match in comparisons:
                rank_proxy_failures += int(
                    match.candidate.rank_sum < match.baseline.rank_sum and match.complete_charge_saved < 0
                )
                if match.responsive:
                    responsiveness.append((encoding, index, match))
                    if (
                        match.additional_recovery_products
                        and clean_control is not None
                        and match.candidate.complete_charge < clean_control
                    ):
                        recovery_use.append((encoding, index, match))

    families = {}
    for encoding in MAPS:
        families[encoding] = _replay_family(
            lane, encoding, maps[encoding], ranks[encoding], winners[encoding], allowance, budget, records
        )
    paired = _replay_family(
        lane, "paired-child-affine", maps["affine"], ranks["affine"], None, allowance, budget, records
    )
    if paired["forward"] != POLICY["paired_child_control_per_traversal"]:
        raise ValueError("Paired-child affine cost differs from the frozen portable control")
    families["paired-child-affine"] = paired

    contrasts = {}
    for label, matches in (("responsive", responsiveness), ("attributed_recovery", recovery_use)):
        if matches:
            encoding, index, match = max(matches, key=lambda item: item[2].complete_charge_saved)
            contrasts[label] = _replay_contrast(
                lane, encoding, index, label, maps[encoding][index], match, budget, records
            )

    fair_affine = families["affine"]["combined"]
    strong_affine = min(fair_affine, paired["combined"])
    for encoding, result in families.items():
        result["versus_block_affine"] = result["combined"] - fair_affine
        result["versus_paired_child_affine"] = result["combined"] - paired["combined"]
        result["versus_strongest_affine"] = result["combined"] - strong_affine
        result["source_map_by_slot"] = (
            ["common_slot0", "affine", "affine", "affine", "affine"]
            if encoding == "common_slot0"
            else [encoding.replace("paired-child-affine", "affine")] * 5
        )
    net = any(families[label]["combined"] < strong_affine for label in MAPS if label != "affine")
    budget_admitted = any(result["budget_fits"] for result in families.values())
    if budget_admitted:
        disposition = "budget_admitted"
    elif net:
        disposition = "net_improvement_above_budget"
    elif responsiveness:
        disposition = "responsive_but_uneconomic"
    elif rank_proxy_failures:
        disposition = "rank_proxy_failure"
    else:
        disposition = "correct_but_insensitive"
    return {
        "disposition": disposition,
        "rank_proxy_failures": rank_proxy_failures,
        "table_kind": "exact_npz" if table else "reconstructed_angle_words",
        "table_sha256": table_sha,
        "families": families,
        "contrasts": contrasts,
        "paired_child_affine": paired["combined"],
        "fair_block_affine": fair_affine,
        "functional": True,
        "responsive": bool(responsiveness),
        "net_improvement": net,
        "budget_admitted": budget_admitted,
        "p4_consumer_use_gate": bool(recovery_use),
    }


def run(registration: Path, expected_sha: str, fixtures: Path, assets: Path, output: Path) -> dict:
    plan = verify_execution(ROOT, registration, expected_sha, fixture_root=fixtures, asset_root=assets)
    if plan["methods"].get("block_bilinear") != POLICY:
        raise ValueError("Block-bilinear comparison differs from its registered method")
    limits = plan["limits"]
    cap, _ = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < cap <= limits["worker_memory_bytes"]:
        raise ValueError("Block comparison requires its registered Linux worker address-space cap")

    budget = CampaignBudget(limits)
    records = CampaignOutput(
        output,
        limit=limits["retained_output_bytes"],
        final_reserve=limits["reserved_finalization_bytes"],
    )
    allowance = Fraction(plan["held_budget"]["sum_cap"])
    result: dict[str, Any] = {
        "registration_sha256": expected_sha,
        "held_allowance": str(allowance),
        "outcome": "completed",
        "lanes": {},
        "functional": False,
        "responsive": False,
        "net_improvement": False,
        "budget_admitted": False,
        "p4_consumer_use_gate": False,
        "native_verified": False,
        "source_qualified": False,
        "release_verified": False,
    }
    try:
        for lane in limits["lanes"]:
            summary = _lane(lane, plan, fixtures, assets, allowance, budget, records)
            _save(records, f"{lane}/summary.json", summary)
            result["lanes"][lane] = {
                "families": summary["families"],
                "disposition": summary["disposition"],
                **{
                    key: summary[key]
                    for key in (
                        "functional",
                        "responsive",
                        "net_improvement",
                        "budget_admitted",
                        "p4_consumer_use_gate",
                    )
                },
            }
    except CampaignStop as error:
        result.update(outcome="budget_limited", stop_reason=str(error))
    except MemoryError:
        result.update(outcome="budget_limited", stop_reason="memory_limit")
    except ValueError as error:
        result.update(outcome="rejected", stop_reason="portable_validation_failed", reason=str(error))

    complete = result["outcome"] == "completed"
    result["engineering_done"] = complete
    for field in ("functional", "responsive", "net_improvement", "budget_admitted", "p4_consumer_use_gate"):
        result[field] = complete and (
            all(lane[field] for lane in result["lanes"].values())
            if field == "functional"
            else any(lane[field] for lane in result["lanes"].values())
        )
    result["member_compute_seconds"] = budget.member_seconds
    result["evaluated_attempts_started"] = budget.started_attempts
    result["peak_worker_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result["worker_address_space_cap"] = cap
    result["campaign_seconds"] = time.monotonic() - budget.started
    return records.finish(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registration", type=Path)
    parser.add_argument("registration_sha256")
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = run(args.registration, args.registration_sha256, args.fixtures, args.assets, args.output)
    if result["outcome"] == "rejected":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
