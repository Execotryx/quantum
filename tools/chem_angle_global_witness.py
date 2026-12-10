"""Reproduce the registered cross-block witness and screen its exact completion."""

import argparse
import gzip
import json
import resource
import time
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256 as sha_bytes
from pathlib import Path
from zipfile import ZipFile

from qcompile.io import sha256, write_json
from tools.chem_angle_block_campaign import CampaignBudget, CampaignStop
from tools.chem_angle_writer_execution import (
    FOLLOWUP_LIMITS,
    FOLLOWUP_OUTCOMES,
    FOLLOWUP_REVIEW,
    ROOT,
    CampaignOutput,
    freeze_followup,
    source_closure,
    trusted_registration,
)

VISIT_ORDER = (
    *(("forward", slot) for slot in range(5)),
    *(("return", slot) for slot in reversed(range(5))),
)
WITNESS_MEMBER = "original/families/affine/slot-0.json.gz"
WITNESS_SOURCE = "astra-followup-review-20261211/witness.py"
WITNESS_RECEIPT = "astra-followup-review-20261211/witness.json"
GLOBAL_POLICY = {
    "source_member": WITNESS_MEMBER,
    "pairs": 32,
    "directions_per_pair": 16,
    "perturbations_per_direction": 64,
    "seconds": 60,
    "workers": 1,
    "stop_at_first_witness": True,
    "charged_completion": "coalesced_slices",
}
PROBE_LIMITS = {
    "attempts_per_member": 32 * 16 * 64,
    "seconds_per_member": GLOBAL_POLICY["seconds"],
    "campaign_wall_seconds": GLOBAL_POLICY["seconds"],
}


@dataclass(frozen=True)
class ConstructiveVisit:
    direction: str
    member: int
    mixed_products: int
    wrapper_charge: int
    unavoidable_preparation: int = 0


def screen_constructive_counts(visits: tuple[ConstructiveVisit, ...], allowance: Fraction) -> dict:
    """Apply the exact allowance to ordered, disjoint charge contributions."""
    inventory = tuple((visit.direction, visit.member) for visit in visits)
    if len(set(inventory)) != len(inventory) or inventory != tuple(
        visit for visit in VISIT_ORDER if visit in inventory
    ):
        raise ValueError("Counts must identify a unique subset in actual visit order")
    if allowance < 0:
        raise ValueError("Constructive allowance must be nonnegative")
    total = 0
    for visit in visits:
        counts = (visit.mixed_products, visit.wrapper_charge, visit.unavoidable_preparation)
        if type(visit.member) is not int or any(type(cost) is not int or cost < 0 for cost in counts):
            raise ValueError("Expected nonnegative integer charge components and a registered member")
        total += sum(counts)
    complete = inventory == VISIT_ORDER
    if total > allowance:
        outcome = "rejected_constructive_completion"
    elif complete:
        outcome = "not_rejected_by_count"
    else:
        outcome = "inconclusive_incomplete_family"
    return {
        "visits": [asdict(visit) for visit in visits],
        "complete_family": complete,
        "optimistic_charge": total,
        "exact_allowance": str(allowance),
        "remaining_room": str(allowance - total),
        "outcome": outcome,
        "budget_admitted": False,
    }


def freeze_global(fixture_root: Path, asset_root: Path) -> dict:
    record = freeze_followup(ROOT, fixture_root, asset_root)
    record["schema"] = "angle-writer-global-execution-v1"
    record["policy"] = GLOBAL_POLICY
    record["probe_limits"] = PROBE_LIMITS
    record["limits"] = {
        **FOLLOWUP_LIMITS,
        "attempts_per_member": PROBE_LIMITS["attempts_per_member"],
    }
    record["ports"] = {
        entry: record["review"]["payloads"][entry] for entry in (WITNESS_SOURCE, WITNESS_RECEIPT)
    }
    return record


def _retain(records: CampaignOutput, name: str, data: dict, *, compressed: bool = False) -> str:
    if not records.write_json(name, data, compressed=compressed):
        raise CampaignStop("recording_limit")
    return sha256(records.root / name)


def _compare_review(actual: dict, expected: dict) -> None:
    changed = sorted(key for key, value in expected.items() if actual.get(key) != value)
    if changed:
        raise ValueError(f"Witness did not reproduce the pinned findings: {', '.join(changed)}")


def _observed_witness(plan: dict, records: CampaignOutput, budget: CampaignBudget) -> dict:
    from qcompile.chemistry.endpoint_frames import column_relations
    from qcompile.chemistry.global_tensor_writer import (
        DIRECTION_LIMIT,
        PAIR_LIMIT,
        PERTURBATION_LIMIT,
        PROBE_SECONDS,
        GlobalTensor,
        complete_tensor,
        crossed_blocks,
        probe_shared_dyad,
        verify_shared_dyad,
    )
    from qcompile.chemistry.writer_tensor_bounds import wrapper
    from tools.chem_angle_writer_bounds import read_recorded_member

    if (PAIR_LIMIT, DIRECTION_LIMIT, PERTURBATION_LIMIT, PROBE_SECONDS) != tuple(
        GLOBAL_POLICY[key]
        for key in ("pairs", "directions_per_pair", "perturbations_per_direction", "seconds")
    ):
        raise ValueError("Probe implementation differs from the frozen witness policy")
    review = plan["review"]
    with budget.compute("original", 0):
        with ZipFile(ROOT / review["campaign"]["path"]) as archive:
            raw = json.loads(gzip.decompress(archive.read(WITNESS_MEMBER)))
        source, stages = read_recorded_member(raw)
        boundary = wrapper(stages, raw["member"]["width"])
        tensor = GlobalTensor.from_input(source)

    probe_budget = CampaignBudget(PROBE_LIMITS)

    def begin_attempt(attempt: dict) -> None:
        index = probe_budget.begin_attempt("original", 0)
        budget.begin_attempt("original", 0)
        _retain(records, f"probe/{index:05d}-request.json", attempt)

    def record_attempt(attempt: dict) -> None:
        index = probe_budget.started_attempts["original/0"] - 1
        _retain(records, f"probe/{index:05d}-outcome.json", attempt)

    with probe_budget.compute("original", 0):
        probe = probe_shared_dyad(tensor, begin_attempt=begin_attempt, record_attempt=record_attempt)
    if probe.attempts != probe_budget.started_attempts.get("original/0", 0):
        raise ValueError("Probe and runner disagree on raw attempt coverage")
    observation = {
        "pairs_examined": probe.pairs_examined,
        "directions_examined": probe.directions_examined,
        "probe_disposition": probe.disposition,
        "probe_seconds": probe_budget.member_seconds["original/0"],
    }
    if probe.witness is None:
        return observation
    with budget.compute("original", 0):
        witness = probe.witness
        residual = verify_shared_dyad(tensor, witness)
        observation.update(
            banks=list(witness.banks),
            low_masks=list(witness.term.low_masks),
            output_direction=hex(witness.term.output_direction),
            old_blocks={key: list(blocks) for key, blocks in crossed_blocks(tensor, witness.term).items()},
            affected_ranks_before=[column_relations(tensor.slices[bank])[0] for bank in witness.banks],
            affected_ranks_after=[column_relations(residual[bank])[0] for bank in witness.banks],
            addresses_reconstructed=len(tensor.source.words),
            tensor_evidence_sha256=_retain(
                records,
                "tensor.json.gz",
                {"tensor": tensor.record(), "dyad": witness.record(), "residual_slices": residual},
                compressed=True,
            ),
        )
        for recipe in ("independent_slices", "coalesced_slices", "canonical_triples"):
            before = complete_tensor(tensor, recipe)
            after = complete_tensor(tensor, recipe, probe.witness)
            name = f"recipes/{recipe}.json.gz"
            observation[recipe] = {
                "before": before.mixed_terms,
                "after": after.mixed_terms,
                "sha256": _retain(
                    records, name, {"control": before.record(), "downdated": after.record()}, compressed=True
                ),
            }
    priced = observation[GLOBAL_POLICY["charged_completion"]]
    allowance = Fraction(plan["held_budget"]["sum_cap"])
    counts = tuple(
        ConstructiveVisit(direction, 0, priced["after"], boundary.charge)
        for direction in ("forward", "return")
    )
    return {
        **observation,
        "physical_tape_sha256": raw["tape_sha256"],
        "wrapper_sha256": boundary.stage_sha256,
        "wrapper_per_visit": boundary.charge,
        "count_gate": screen_constructive_counts(counts, allowance),
    }


def _confirm_count_rejection(plan: dict, observation: dict) -> None:
    expected = plan["review"]["numerical_contracts"]["global_witness"]
    with ZipFile(ROOT / FOLLOWUP_REVIEW / "astra-audit.zip") as archive:
        raw = archive.read(WITNESS_RECEIPT)
    if sha_bytes(raw).hexdigest() != plan["ports"][WITNESS_RECEIPT]:
        raise ValueError("Archived witness result changed")
    archived = json.loads(raw)
    _compare_review(
        observation,
        {
            key: expected[key]
            for key in (
                "banks",
                "low_masks",
                "output_direction",
                "affected_ranks_before",
                "affected_ranks_after",
                "addresses_reconstructed",
                "wrapper_per_visit",
            )
        },
    )
    _compare_review(
        observation["coalesced_slices"],
        {"before": expected["before_mixed_products"], "after": expected["after_mixed_products"]},
    )
    _compare_review(
        observation["independent_slices"],
        {"before": archived["baseline_slice_rank_sum"], "after": archived["new_constructive_terms"]},
    )
    _compare_review(
        observation,
        {key: archived[key] for key in ("old_blocks", "pairs_examined", "directions_examined")},
    )
    _compare_review(
        observation["count_gate"],
        {
            "optimistic_charge": expected["two_visits_mixed_plus_wrapper"],
            "outcome": "rejected_constructive_completion",
            "complete_family": False,
        },
    )


def run(registration: Path, digest: str, fixture_root: Path, asset_root: Path, output: Path) -> dict:
    from tools.chem_angle_global_primitive import price_and_verify
    from tools.chem_angle_writer_controls import load_lane, prepare_slot

    start = time.monotonic()
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < soft <= hard <= FOLLOWUP_LIMITS["worker_memory_bytes"]:
        raise ValueError("Global witness worker requires a hard address-space ceiling of at most 1 GiB")
    plan = trusted_registration(registration, digest)
    if plan != freeze_global(fixture_root, asset_root):
        raise ValueError("Global witness execution source, inputs or policy changed")
    budget = CampaignBudget(plan["limits"])
    records = CampaignOutput(
        output,
        limit=plan["limits"]["retained_output_bytes"],
        final_reserve=plan["limits"]["reserved_finalization_bytes"],
    )
    outcomes = dict.fromkeys(FOLLOWUP_OUTCOMES, False)
    result = {
        "schema": "angle-writer-global-feasibility-v1",
        "execution_sha256": digest,
        "source_closure_sha256": plan["source"]["closure_sha256"],
        "outcomes": outcomes,
        "full_certification": "no_counted_candidate",
    }
    try:
        if not records.write_bytes("registration.json", registration.read_bytes()):
            raise CampaignStop("recording_limit")
        observed = _observed_witness(plan, records, budget)
        result["witness_sha256"] = _retain(records, "witness.json", observed)
        if "count_gate" in observed:
            _confirm_count_rejection(plan, observed)
            result["count_gate"] = observed["count_gate"]
            result["full_certification"] = "blocked_by_constructive_count"
            with budget.compute("original", 0):
                slots, encodings = load_lane("original", fixture_root)
                prepared = prepare_slot(slots[0], encodings["affine"][0])
                primitive = price_and_verify(
                    prepared,
                    low_masks=observed["low_masks"],
                    banks=observed["banks"],
                    output_direction=int(observed["output_direction"], 16),
                )
                result["primitive_sha256"] = _retain(records, "primitive.json", primitive)
            with budget.compute("source_recheck"):
                if source_closure(ROOT) != plan["source"]["files"]:
                    raise ValueError("Global witness source closure changed during execution")
            outcomes["engineering_done"] = True
            outcomes["portable_functional"] = True
            result["outcome"] = "witness_verified_completion_rejected"
        else:
            result["outcome"] = observed["probe_disposition"]
    except CampaignStop as stop:
        result.update(outcome="budget_limited", stop_reason=str(stop))
    except MemoryError:
        result.update(outcome="budget_limited", stop_reason="worker_address_space")
    except (OSError, ValueError) as error:
        result.update(outcome="failed", failure=f"{type(error).__name__}: {error}")
    result.update(
        probe_attempts=budget.started_attempts.get("original/0", 0),
        elapsed_seconds=time.monotonic() - start,
        peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    return records.finish(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register", help="Freeze the exact witness reproduction")
    register.add_argument("registration", type=Path)
    reproduce = commands.add_parser("run", help="Run the bounded witness and primitive checks")
    reproduce.add_argument("registration", type=Path)
    reproduce.add_argument("sha256")
    reproduce.add_argument("output", type=Path)
    for command in (register, reproduce):
        command.add_argument("--fixture-root", required=True, type=Path)
        command.add_argument("--asset-root", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "register":
        if args.registration.exists():
            raise FileExistsError(args.registration)
        write_json(args.registration, freeze_global(args.fixture_root, args.asset_root))
    else:
        result = run(args.registration, args.sha256, args.fixture_root, args.asset_root, args.output)
        if not result["outcomes"]["engineering_done"]:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
