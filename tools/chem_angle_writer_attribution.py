"""Reconcile the frozen block campaign's response and allocation evidence."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from qcompile.chemistry.block_bilinear import emit_block_bilinear
from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from qcompile.chemistry.writer_bounds import WorkspaceAllocation, workspace_allocations
from qcompile.io import identity, read_json, write_json
from tools.chem_angle_block_campaign import (
    OPCODES,
    CampaignBudget,
    Choice,
    Observation,
    matched_contrasts,
)
from tools.chem_angle_writer_native import TABLES

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = "docs/evidence/angle-writer-block-20261211"
CAMPAIGN_SHA256 = "09eeaf954d530200a724f580fe60a2fafc225fd53271d39c3c5510a730bc9001"
CAMPAIGN_MANIFEST_SHA256 = "89f6ad7b4e5865257e157e7c8d0b8f74e68ee847f837c98c86394a4f55e4e274"
LANES = ("original", "completed")
BACKEND = "block-bilinear"
STAGES = ("route", "encode", "writer", "decode", "unroute")
MECHANISMS = ("basis", "low_capacity")


def _match(record: Any, expected: Any, label: str) -> None:
    if record != expected:
        raise ValueError(f"{label} differs from its matched evidence")


class Campaign:
    """Read verified originals without unpacking or overwriting their receipts."""

    def __init__(self, manifest: dict[str, dict[str, Any]], archive: ZipFile):
        self.manifest = manifest
        self.archive = archive

    def read(self, member: str) -> Any:
        raw = self.archive.read(member)
        _match({"bytes": len(raw), "sha256": sha256(raw).hexdigest()}, self.manifest[member], member)
        if member.endswith(".gz"):
            raw = gzip.decompress(raw)
        return json.loads(raw)


@dataclass(frozen=True)
class Attempt:
    path: str
    member: int
    encoding: str
    map_sha256: str
    observation: Observation


def _attempt(path: str, record: dict[str, Any]) -> Attempt:
    raw_choice = record["choice"]
    raw_allocation = raw_choice["allocation"]
    allocation = WorkspaceAllocation(
        raw_allocation["name"],
        tuple(raw_allocation["high"]),
        tuple(raw_allocation["low"]),
        tuple(raw_allocation["unused"]),
        raw_allocation["width"],
    )
    row_xor = raw_choice["row_xor"]
    choice = Choice(
        allocation, raw_choice["order"], raw_choice["proposal"], tuple(row_xor) if row_xor else None
    )
    observation = Observation(
        choice,
        record["identity"],
        record["complete_charge"],
        record["gates"],
        record["stage_counts"],
        record["high_preparation"],
        record["high_reuses"],
        record["high_recreations"],
        tuple(record["used_high_wires"]),
        tuple(record["used_low_wires"]),
        record["maximum_high_live"],
        tuple(record["recovery_products"]),
        tuple(record["used_recovery_wires"]),
        record["rank_sum"],
        record["emitted_terms"],
    )
    _match(set(observation.stage_counts), set(STAGES), "Attempt stages")
    _match(
        sum(counts["charged"] for counts in observation.stage_counts.values()),
        observation.complete_charge,
        "Complete attempt charge",
    )
    _match(
        sum(
            amount
            for counts in observation.stage_counts.values()
            for op, amount in counts.items()
            if op != "charged"
        ),
        observation.gates,
        "Complete operation count",
    )
    return Attempt(
        path, int(Path(path).name.split("-")[1]), record["encoding"], record["map_sha256"], observation
    )


def _wrappers(obs: Observation) -> dict:
    return {stage: obs.stage_counts[stage] for stage in STAGES if stage != "writer"}


def _partition(order: str, capacity: int) -> tuple[tuple[int, ...], ...]:
    masks = list(range(1, 64))
    if order == "degree":
        masks.sort(key=lambda mask: (mask.bit_count(), mask))
    elif order != "mask":
        raise ValueError("Unknown frozen partition order")
    return tuple(tuple(masks[start : start + capacity]) for start in range(0, len(masks), capacity))


def _signature(attempt: Attempt, model: dict[str, Any]) -> str:
    choice = attempt.observation.choice
    block_masks = _partition(choice.order, len(choice.allocation.low))
    active = tuple(model["output_wires"])
    _match(attempt.map_sha256, model["map_sha256"], "Logical map")
    clean = tuple(wire for wire in B128_WORDS if wire not in active)
    if choice.allocation not in workspace_allocations(active, clean):
        raise ValueError("Attempt allocation is not in the matched legal workspace")
    return identity(
        {
            "table": model["table_sha256"],
            "map": attempt.map_sha256,
            "encoded_transition": model["transition_sha256"],
            "member": attempt.member,
            "backend": BACKEND,
            "chart": model["chart"],
            "partition": block_masks,
            "low_capacity": len(choice.allocation.low),
            "ordered_basis_changes": () if choice.row_xor is None else (choice.row_xor,),
            "output_order": active,
        }
    )


def _validate_pair(base: Attempt, candidate: Attempt, mechanism: str) -> None:
    left, right = base.observation.choice, candidate.observation.choice
    _match(
        (base.member, base.encoding, base.map_sha256, left.order, left.allocation.width),
        (candidate.member, candidate.encoding, candidate.map_sha256, right.order, right.allocation.width),
        "Controlled intervention",
    )
    _match(_wrappers(base.observation), _wrappers(candidate.observation), "Controlled wrapper costs")
    if mechanism == "basis":
        if left.allocation != right.allocation or left.row_xor is not None or right.row_xor is None:
            raise ValueError("Basis control changed workspace or did not match the natural basis")
    elif mechanism == "low_capacity":
        if (
            left.allocation.high != right.allocation.high
            or left.row_xor != right.row_xor
            or len(left.allocation.low) != 7
            or right.allocation.low[:7] != left.allocation.low
            or len(right.allocation.low) != 8
        ):
            raise ValueError("Capacity control changed the basis or an already available cache")
    else:
        raise ValueError("Unknown response intervention")


def _recount(stages: dict[str, list], expected_sha256: str) -> dict[str, dict[str, int]]:
    digest = sha256()
    counts = {}
    _match(set(stages), set(STAGES), "Serialized stages")
    for stage in STAGES:
        digest.update(stage.encode() + b"\0")
        events = stages[stage]
        digest.update(b"".join(bytes((OPCODES[op], *wires)) for op, wires in events))
        count = dict(Counter(op for op, _ in events))
        counts[stage] = {**count, "charged": count.get("CCX", 0) + count.get("INIT_AND", 0)}
    _match(digest.hexdigest(), expected_sha256, "Physical tape identity")
    return counts


def _decode_transition(record: dict[str, Any]) -> dict[int, int]:
    writer = record["portable_writer"]
    member = record["member"]
    chart = FOLDED_SELECTION
    domain = writer["synthesis_extension"]["domain_size"]
    supplied = writer["synthesis_extension"]["supplied_rows"]
    states = [sum((address >> j & 1) << wire for j, wire in enumerate(chart)) for address in range(domain)]
    initial = bitplanes(states, member["width"])
    raw = record["gate_tape"]["writer"]
    result = replay([GateEvent(op, tuple(wires)) for op, wires in raw], initial, (1 << domain) - 1)
    outputs = member["active"]
    _match(
        [bits for wire, bits in enumerate(result) if wire not in outputs],
        [bits for wire, bits in enumerate(initial) if wire not in outputs],
        "Writer workspace restoration",
    )
    if any(result[w] >> supplied for w in outputs):
        raise ValueError("Writer replay disagrees with frozen zero extension")
    delta = {i: sum((result[w] >> i & 1) << j for j, w in enumerate(outputs)) for i in range(supplied)}
    _match(identity(delta), member["transition_sha256"], "Decoded transition")
    return delta


def _trace(events: list[GateEvent], ledger: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    functions: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in ledger["high_lifetimes"]:
        start, write, repay, end = row["prepare_write_repay_cuts"]
        _match(sum(event.charge for event in events[start:write]), row["prepare_charge"], "Preparation cut")
        _match(sum(event.charge for event in events[repay:end]), row["cleanup_charge"], "Repayment cut")
        _match(row["recreated"], bool(functions[row["truth"]]), "Recreation lifetime")
        functions[row["truth"]].append(row)
    traces = list(ledger["high_lifetimes"])
    _match(sum(len(row["products"]) - 1 for row in traces), ledger["high_reuses"], "High function uses")
    _match(sum(row["recreated"] for row in traces), ledger["high_recreations"], "High function recreations")
    for field in ("prepare_charge", "cleanup_charge"):
        _match(sum(row[field] for row in traces), ledger[f"high_{field}"], "High weighted costs")
    return dict(functions)


def _reemission(record: dict[str, Any], attempt: Attempt, delta: dict[int, int]) -> dict[str, Any]:
    observation = attempt.observation
    choice = observation.choice
    member = record["member"]
    _match(member["map_sha256"], attempt.map_sha256, "Replayed map")
    tape = GateTape()
    ledger = emit_block_bilinear(
        tape,
        FOLDED_SELECTION,
        member["active"],
        choice.allocation.high,
        choice.allocation.low,
        delta,
        order=choice.order,
        row_xor=choice.row_xor,
        details=True,
    )
    raw = {**record["gate_tape"], "writer": [(op.operation, op.wires) for op in tape.events]}
    _match(_recount(raw, observation.identity), observation.stage_counts, "Rebuilt physical stage prices")
    _match(gate_counts(tape.events), ledger["counts"], "Rebuilt writer")
    _match(
        ledger["high_prepare_charge"] + ledger["high_cleanup_charge"],
        observation.high_preparation,
        "High complete charge",
    )
    _match(ledger["emitted_terms"], observation.emitted_terms, "Rebuilt writer terms")
    _match(
        tuple(ledger["block_masks"]),
        _partition(choice.order, len(choice.allocation.low)),
        "Frozen natural mask partition",
    )
    recovered = {w for w in B128_WORDS[10:] if w not in member["active"]}
    touched = {w for event in tape.events for w in event.wires}
    products = {
        w
        for event in tape.events
        if event.operation == "CCX" and event.wires[-1] in member["active"]
        for w in event.wires[:-1]
    }
    _match(sorted(touched & recovered), sorted(observation.used_recovery_wires), "Recovery wire touches")
    _match(sorted(products & recovered), sorted(observation.recovery_products), "Recovery product role")
    return {
        "attempt": attempt.path,
        "tape_sha256": observation.identity,
        "stage_counts": observation.stage_counts,
        "charge": observation.complete_charge,
        "high_preparation_and_cleanup": observation.high_preparation,
        "low_preparation_and_cleanup": ledger["low_prepare_charge"] + ledger["low_cleanup_charge"],
        "products": ledger["emitted_terms"]["bilinear"],
        "high_first_creations": ledger["high_first_creations"],
        "high_reuses": observation.high_reuses,
        "high_recreations": observation.high_recreations,
        "allocated": asdict(choice.allocation),
        "touched_wires": sorted(touched),
        "product_serving_wires": sorted(products),
        "recovered_wires_used": sorted(touched & recovered),
        "recovered_wires_serving_products": sorted(products & recovered),
        "high_function_lifetimes": _trace(tape.events, ledger),
    }


def _detail(
    campaign: Campaign,
    lane: str,
    base: Attempt,
    candidate: Attempt,
    budget: CampaignBudget | None,
) -> dict[str, Any]:
    with budget.compute(lane, base.member) if budget else nullcontext():
        record = campaign.read(f"{lane}/families/{base.encoding}/slot-{base.member}.json.gz")
        delta = _decode_transition(record)
        before = _reemission(record, base, delta)
        after = _reemission(record, candidate, delta)
    original, changed = before.pop("high_function_lifetimes"), after.pop("high_function_lifetimes")
    functions = {
        truth: {"baseline": original.get(truth, []), "candidate": changed.get(truth, [])}
        for truth in sorted(original.keys() | changed.keys())
        if original.get(truth, []) != changed.get(truth, [])
    }
    high_saved = before["high_preparation_and_cleanup"] - after["high_preparation_and_cleanup"]
    low_saved = before["low_preparation_and_cleanup"] - after["low_preparation_and_cleanup"]
    products_saved = before["products"] - after["products"]
    complete_saved = before["charge"] - after["charge"]
    _match(complete_saved, high_saved + low_saved + products_saved, "Weighted match complete difference")
    return {
        "baseline": before,
        "candidate": after,
        "changed_high_function_lifetimes": functions,
        "weighted_high_cost_saved": high_saved,
        "weighted_low_cost_saved": low_saved,
        "mixed_products_saved": products_saved,
        "complete_charge_saved": complete_saved,
    }


def _family(
    campaign: Campaign, lane: str, encoding: str, summary: dict[str, Any], budget: CampaignBudget | None
) -> dict[str, Any]:
    totals: Counter[str] = Counter()
    operation_counts: Counter[str] = Counter()
    for member_index in range(5):
        with budget.compute(lane, member_index) if budget else nullcontext():
            record = campaign.read(f"{lane}/families/{encoding}/slot-{member_index}.json.gz")
            _match(record["stage_order"], list(STAGES), "Archived stage order")
            _match(record["member"]["width"], summary["width"], "Family allocation width")
            tape_id = summary["tape_ids"][member_index]
            _match(record["tape_sha256"], tape_id, "Ordered family tape")
            counts = _recount(record["gate_tape"], tape_id)
            _match(counts, record["member"]["stages"], "Recounted stage charges")
            for stage_counts in counts.values():
                operation_counts.update(stage_counts)
            if encoding == "paired-child-affine":
                continue
            writer = record["portable_writer"]
            _match(
                tuple(map(tuple, writer["block_masks"])),
                _partition(writer["order"], len(record["member"]["low"])),
                "Recounted natural partition",
            )
            mixed = writer["emitted_terms"]["bilinear"]
            high = writer["high_prepare_charge"] + writer["high_cleanup_charge"]
            low = writer["low_prepare_charge"] + writer["low_cleanup_charge"]
            _match(mixed + high + low, counts["writer"]["charged"], "Block stage charge split")
            totals.update(
                {
                    "high": high,
                    "low": low,
                    "mixed": mixed,
                    "wrappers": sum(row["charged"] for stage, row in counts.items() if stage != "writer"),
                }
            )
    forward = operation_counts["charged"]
    if encoding != "paired-child-affine":
        _match(sum(totals.values()), forward, "Family complete charge split")
    _match(
        (forward, forward, 2 * forward),
        (summary["forward"], summary["reverse"], summary["combined"]),
        "Two-visit portable family",
    )
    return {
        "forward": forward,
        "reverse": forward,
        "combined": 2 * forward,
        "ordered_tape_ids": summary["tape_ids"],
        "stage_split_per_direction": dict(totals),
        "operations_per_direction": dict(operation_counts),
    }


def _opportunities(group: list[Attempt]) -> dict[str, Any]:
    ordered = sorted(group, key=lambda a: a.observation.choice.allocation_key[0])
    clean = [a for a in ordered if not a.observation.used_recovery_wires]
    if not clean:
        raise ValueError("No verified ordinary-workspace control")
    best_clean = min(clean, key=lambda a: a.observation.price_key)
    advantages = [
        a.path
        for a in ordered
        if a.observation.recovery_products
        and a.observation.complete_charge < best_clean.observation.complete_charge
    ]
    n_equal = 0
    if len(ordered) == 2:
        first, second = ordered
        _match(
            [a.observation.choice.allocation_key[0] for a in ordered],
            [5, 14],
            "Workspace allocation rebalance",
        )
        _match(_wrappers(first.observation), _wrappers(second.observation), "Workspace rebalance wrappers")
        _match(first.observation.rank_sum, second.observation.rank_sum, "Workspace rebalance rank")
        if first.observation.used_recovery_wires:
            raise ValueError("Five-position workspace control used a recovered wire")
        n_equal = int(first.observation.complete_charge == second.observation.complete_charge)
    elif len(ordered) != 1:
        raise ValueError("Unexpected registered allocation multiplicity")
    return {"best_no_recovered_coordinate": best_clean, "advantages": advantages, "equal_pairs": n_equal}


def _lane(campaign: Campaign, lane: str, summary: dict[str, Any], budget: CampaignBudget | None) -> dict:
    by_group: dict[tuple[str, int], list[Attempt]] = defaultdict(list)
    for path in sorted(campaign.manifest):
        if path.startswith(f"{lane}/attempts/"):
            attempt = _attempt(path, campaign.read(path))
            if budget is not None:
                budget.begin_attempt(lane, attempt.member)
            by_group[attempt.encoding, attempt.member].append(attempt)
    families = {
        label: _family(campaign, lane, label, family, budget) for label, family in summary["families"].items()
    }

    logical: dict[str, list[Attempt]] = defaultdict(list)
    transforms = set()
    observations = []
    matches = []
    strongest: dict[str, tuple[Attempt, Attempt]] = {}
    counts: dict[str, Counter[str]] = {mechanism: Counter() for mechanism in MECHANISMS}
    for (encoding, slot), attempts in sorted(by_group.items()):
        model = campaign.read(f"{lane}/ranks/{encoding}-{slot}.json.gz")
        _match(model["table_sha256"], TABLES[lane][1], "Lane table")
        by_observation = {id(a.observation): a for a in attempts}
        for attempt in attempts:
            signature = _signature(attempt, model)
            logical[signature].append(attempt)
            obs = attempt.observation
            if row_xor := obs.choice.row_xor:
                block, source, target = row_xor
                masks = _partition(obs.choice.order, len(obs.choice.allocation.low))[block]
                transforms.add((masks[source], masks[target]))
            observations.append(
                {
                    "attempt": attempt.path,
                    "logical_signature": signature,
                    "tape_sha256": obs.identity,
                    "complete_charge": obs.complete_charge,
                    "allocated": asdict(obs.choice.allocation),
                    "used_high_wires": obs.used_high_wires,
                    "used_low_wires": obs.used_low_wires,
                    "recovered_wires_used": obs.used_recovery_wires,
                    "recovered_wires_serving_products": obs.recovery_products,
                }
            )
        historical = []
        for match in matched_contrasts([a.observation for a in attempts]):
            mechanism = match.mechanism
            base, candidate = by_observation[id(match.baseline)], by_observation[id(match.candidate)]
            _validate_pair(base, candidate, mechanism)
            old = {
                "mechanism": mechanism,
                "baseline": match.baseline.identity,
                "candidate": match.candidate.identity,
                "high_charge_saved": match.high_charge_saved,
                "complete_charge_saved": match.complete_charge_saved,
                "additional_recovery_products": list(match.additional_recovery_products),
                "responsive": match.responsive,
            }
            historical.append(old)
            matches.append(
                {
                    "mechanism": mechanism,
                    "baseline_attempt": base.path,
                    "candidate_attempt": candidate.path,
                    "complete_charge_saved": match.complete_charge_saved,
                    "archived_high_charge_delta": match.high_charge_saved,
                    "legacy_sharing_response": match.responsive,
                    "basis_cost_response": mechanism == "basis" and match.complete_charge_saved > 0,
                    "capacity_cost_response": mechanism == "low_capacity" and match.complete_charge_saved > 0,
                }
            )
            count = counts[mechanism]
            count["matches"] += 1
            count["saves"] += match.complete_charge_saved > 0
            count["legacy_sharing_responses"] += match.responsive
            if mechanism not in strongest or count["maximum_saving"] < match.complete_charge_saved:
                strongest[mechanism] = (base, candidate)
                count["maximum_saving"] = match.complete_charge_saved
            if match.responsive:
                count["maximum_legacy_sharing_saving"] = max(
                    count["maximum_legacy_sharing_saving"], match.complete_charge_saved
                )
        _match(
            historical, campaign.read(f"{lane}/matches/{encoding}-{slot}.json.gz"), "Original match receipt"
        )

    opportunities = {signature: _opportunities(group) for signature, group in logical.items()}
    paired = families["paired-child-affine"]["combined"]
    affine = families["affine"]
    strongest_affine = min(paired, affine["combined"])
    for label, family in families.items():
        family["strongest_control_improvement"] = strongest_affine - family["combined"]
        if label == "paired-child-affine":
            continue
        family["same_backend_map_improvement"] = affine["combined"] - family["combined"]
        split = family["stage_split_per_direction"]
        baseline = affine["stage_split_per_direction"]
        family["same_backend_savings_per_direction"] = {key: baseline[key] - split[key] for key in baseline}

    q27 = None
    if lane == "original":
        retained = families["retained232"]
        found = [
            a for a in by_group["retained232", 0] if a.observation.identity == retained["ordered_tape_ids"][0]
        ]
        _match(len(found), 1, "Selected retained member")
        candidate = found[0]
        signature = _signature(candidate, campaign.read(f"{lane}/ranks/retained232-0.json.gz"))
        control = opportunities[signature]["best_no_recovered_coordinate"]
        q27 = _detail(campaign, lane, control, candidate, budget)
        q27["recovered_coordinate_advantage"] = bool(opportunities[signature]["advantages"])

    details = {}
    for mechanism, (base, candidate) in strongest.items():
        if counts[mechanism]["maximum_saving"] > 0:
            details[mechanism] = _detail(campaign, lane, base, candidate, budget)

    return {
        "raw_attempts": len(observations),
        "weighted_examples": details,
        "attempts": observations,
        "matches": matches,
        "logical_variants": len(logical),
        "natural_mask_xors": sorted(transforms),
        "scope": "bounded original proposal sample; equivalent controls included",
        "equal_cost_allocation_pairs": sum(item["equal_pairs"] for item in opportunities.values()),
        "recovered_coordinate_advantage": any(item["advantages"] for item in opportunities.values()),
        "recovery_control_replay": q27,
        "basis_cost_response": bool(counts["basis"]["saves"]),
        "capacity_cost_response": bool(counts["low_capacity"]["saves"]),
        "legacy_sharing_response": summary["responsive"],
        "categories": {key: dict(value) for key, value in counts.items()},
        "families": families,
        "strongest_affine_control_combined": strongest_affine,
    }


def analyze(root: Path, budget: CampaignBudget | None = None) -> dict:
    """Derive successor fields without changing the historical archive or performing a new search."""
    directory = root / PRIMARY
    from qcompile.io import sha256 as file_sha256

    manifest_path = directory / "campaign-manifest.json"
    _match(file_sha256(manifest_path), CAMPAIGN_MANIFEST_SHA256, "Campaign manifest")
    manifest = read_json(manifest_path)
    archive_path = directory / "campaign.zip"
    _match(file_sha256(archive_path), CAMPAIGN_SHA256, "Campaign archive")
    with ZipFile(archive_path) as archive:
        campaign = Campaign(manifest, archive)
        final = campaign.read("final.json")
        lanes = {lane: _lane(campaign, lane, final["lanes"][lane], budget) for lane in LANES}

    cap = Fraction(final["held_allowance"])
    return {
        "schema": "angle-writer-response-attribution-v1",
        "campaign_sha256": CAMPAIGN_SHA256,
        "campaign_manifest_sha256": CAMPAIGN_MANIFEST_SHA256,
        "raw_attempts": sum(record["raw_attempts"] for record in lanes.values()),
        "historical_records_changed": False,
        "held_allowance_exact": str(cap),
        "budget_admitted": any(
            family["combined"] <= cap for report in lanes.values() for family in report["families"].values()
        ),
        "candidate_native_verified": False,
        "source_qualified": False,
        "release_verified": False,
        "lanes": lanes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from tools.chem_angle_writer_execution import verified_followup_inputs

    verified_followup_inputs(args.root)
    write_json(args.output, analyze(args.root))


if __name__ == "__main__":
    main()
