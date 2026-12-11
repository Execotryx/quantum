"""Run the endpoint-aware ANGLE pilot with Gidney/Jones orientation primitives."""

import argparse
import os
import resource
import time
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256 as sha_bytes
from pathlib import Path

from qcompile.chemistry.circuit_attribution import make_sidecar, validate_sidecar
from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.endpoint_erasure import ERASED_SIZES, sketch_slot_erasure
from qcompile.chemistry.writer_composition import (
    EXTERNAL,
    WRITER_WIDTH,
    Allocation,
    Member,
    PreparedSlot,
    compose_member,
    verify_family,
    verify_member,
)
from qcompile.errors import BlockedError, ValidationError
from qcompile.io import canonical_json, identity, read_json, sha256, write_json
from tools.chem_angle_block_campaign import CampaignBudget, CampaignStop, _paired_affine, _tape_bytes
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import (
    ROOT,
    CampaignOutput,
    _inventory,
    revision,
    source_closure,
)
from tools.degree35_budget import pinned_inputs, trusted_registration

BASELINE = "d23a6cbecba7b76e1b0d65c6701b11d91bf9b91f"
SCIENTIFIC_BASELINE = "14d65c109018e299742e45580e423c5443888683"
PLAN_COMMIT = "60b2448dec45b0da4d37612703210362ca3c9950"
REVIEW = Path("docs/evidence/angle-endpoint-budget-review-20261211")
CATALOG = Path("docs/angle-research/circuit-sources.json")
LANES = ("original", "completed")
FLAG = 127
COMPLETE_ROWS = 2380
LIMITS = {
    "workers": 1,
    "threads": 1,
    "worker_memory_bytes": 1 << 30,
    "retained_output_bytes": 64 << 20,
    "reserved_finalization_bytes": 64 << 10,
    "pilot_wall_seconds": 600,
    "seconds_per_member": 600,
    "campaign_wall_seconds": 5400,
    "primary_proposals": 12,
    "recipes": 6,
    "attempts_per_member": 256,
    "beam": 8,
    "kernel_moves": 32,
    "internal_nodes": 65536,
    "tape_events": 250000,
}
CALIBRATION = {"worker_memory_bytes": 4 << 30, "wall_seconds": 120, "workers": 1, "threads": 1}
OUTCOMES = (
    "portable_correct",
    "complete_family",
    "cost_within_allowance",
    "phase_proved",
    "budget_admitted",
    "native_verified",
    "source_qualified",
    "portfolio_certified",
    "release_verified",
)


def register(
    phase: str,
    fixtures: Path,
    assets: Path,
    calibration: tuple[Path, str] | None = None,
) -> dict:
    from qcompile.chemistry.endpoint_normal_form import STATIC_POLICY, STATIC_RECIPES
    from tools.chem_angle_endpoint_budget_intake import verify_review

    if phase not in {"calibrate", "pilot"} or (phase == "calibrate" and calibration):
        raise ValueError("Invalid endpoint-budget stage or calibration input")
    head = revision(ROOT, "rev-parse", "HEAD")
    if revision(ROOT, "merge-base", PLAN_COMMIT, head) != PLAN_COMMIT:
        raise ValueError("Execution must descend from the pinned endpoint-budget plan")
    if revision(ROOT, "status", "--porcelain"):
        raise ValueError("Endpoint-budget execution requires clean committed source")
    reviewed = verify_review(ROOT)
    pinned_inputs(fixtures, {name: row["sha256"] for name, row in reviewed["fixture_bindings"].items()})
    if not 1 <= len(STATIC_RECIPES) or len(STATIC_RECIPES) + len(ERASED_SIZES) > LIMITS["recipes"]:
        raise ValueError("Endpoint-budget recipe inventory exceeds the shared limit")
    inventory = _inventory(ROOT, assets, fixtures)
    prior = None
    if calibration:
        path, digest = calibration
        receipt = trusted_registration(path, digest)
        if (
            receipt["schema"] != "angle-endpoint-budget-calibration-v1"
            or receipt["source"]["head"] != head
            or receipt["backend"] != inventory["backend"]
        ):
            raise ValueError("Calibration did not execute from this frozen source and native backend")
        if receipt["outcome"] == "passed":
            observed_sha = receipt.get("calibration_sha256")
            if not isinstance(observed_sha, str):
                raise ValueError("Passed calibration lacks an observation digest")
            observed = trusted_registration(path.parent / "calibration.json", observed_sha)
            if (
                observed["schema"] != "angle-endpoint-budget-native-calibration-v1"
                or not observed["passed"]
                or observed["configuration_sha256"] != inventory["backend"]["configuration_sha256"]
                or {row["operation"] for row in observed["circuits"]} != {"ccx", "init_and", "dirty_reset"}
            ):
                raise ValueError("Native capability receipt lacks the complete executed calibration")
            pinned_inputs(
                path.parent,
                {row["artifact"]: row["kmb_sha256"] for row in observed["circuits"]},
            )
        prior = {"path": str(path.resolve()), "sha256": digest, "outcome": receipt["outcome"]}
    sources = source_closure(ROOT)
    return {
        "schema": "angle-endpoint-budget-execution-v1",
        "phase": phase,
        "baseline_commit": BASELINE,
        "scientific_input_baseline": SCIENTIFIC_BASELINE,
        "planning_commit": PLAN_COMMIT,
        "review": reviewed,
        "catalog_sha256": sha256(ROOT / CATALOG),
        "fixture_location": str(fixtures.resolve()),
        "source": {"head": head, "files": sources, "closure_sha256": identity(sources)},
        "held_budget": reviewed["held_budget"],
        "inventory": inventory,
        "static_recipes": list(STATIC_RECIPES),
        "static_policy": STATIC_POLICY,
        "erasure_sketch_sizes": list(ERASED_SIZES),
        "limits": LIMITS,
        "calibration_limits": CALIBRATION,
        "prior_calibration": prior,
        "initial_outcomes": dict.fromkeys(OUTCOMES, False),
    }


def _retain(records: CampaignOutput, path: str, data, *, compressed: bool = False) -> str:
    if not records.write_json(path, data, compressed=compressed):
        raise CampaignStop("recording_limit")
    return sha256(records.root / path)


def _retain_bytes(records: CampaignOutput, path: str, data: bytes) -> str:
    if not records.write_bytes(path, data):
        raise CampaignStop("recording_limit")
    return sha_bytes(data).hexdigest()


def _attributed_tape(records: CampaignOutput, plan: dict, path: str, data: bytes, adaptation: str) -> str:
    digest = _retain_bytes(records, path, data)
    attribution = make_sidecar(
        circuit_sha256=digest,
        catalog_sha256=plan["catalog_sha256"],
        project_commit=plan["source"]["head"],
        sources={"temporary-and-2018": "method_adapted", "toffoli-jones-2013": "comparison_only"},
        adaptation=adaptation,
    )
    attribution["dependency_hashes"] = {
        "source_closure": plan["source"]["closure_sha256"],
        "native_backend": (plan["inventory"]["backend"] or {}).get("configuration_sha256"),
    }
    validate_sidecar(
        attribution,
        read_json(ROOT / CATALOG),
        circuit_sha256=digest,
        catalog_sha256=plan["catalog_sha256"],
        root=ROOT,
    )
    _retain(records, f"{path}.sources.json", attribution)
    return digest


def exact_cost_gate(forward: tuple, reverse: tuple, allowance: Fraction, *, phase_proved: bool) -> dict:
    """Keep ordered exact means and the required phase proof separate."""
    if len(forward) != len(reverse) or len(forward) > 5:
        raise ValueError("Both visits need a matched ordered family inventory")
    if any(type(value) not in (int, str, Fraction) for value in (*forward, *reverse)):
        raise ValueError("Gate costs must be exact integer or rational values")
    there, back = tuple(map(Fraction, forward)), tuple(map(Fraction, reverse))
    if allowance < 0 or any(value < 0 for value in (*there, *back)):
        raise ValueError("Costs and allowance must be nonnegative")
    total = sum((*there, *back), Fraction())
    complete = len(there) == 5
    numeric = complete and total <= allowance
    return {
        "forward": list(map(str, there)),
        "return": list(map(str, back)),
        "counted_visit_sum": str(total),
        "allowance": str(allowance),
        "complete_family": complete,
        "counted_subset_rejected": total > allowance,
        "cost_within_allowance": numeric,
        "phase_proved": complete and phase_proved,
        "budget_admitted": numeric and phase_proved,
    }


def _new_output(output: Path) -> CampaignOutput:
    return CampaignOutput(
        output,
        limit=LIMITS["retained_output_bytes"],
        final_reserve=LIMITS["reserved_finalization_bytes"],
    )


def _check_worker(memory: int) -> None:
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < soft <= hard <= memory:
        raise ValueError(f"Run under the registered hard address-space ceiling of {memory} bytes")
    if any(
        os.environ.get(key) != "1" for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
    ):
        raise ValueError("Set all numerical runtime thread limits to one before starting the worker")


def _check_registration(path: Path, digest: str, fixtures: Path, assets: Path, expected_phase: str) -> dict:
    record = trusted_registration(path, digest)
    if record.get("schema") != "angle-endpoint-budget-execution-v1" or record.get("phase") != expected_phase:
        raise ValueError("Unsupported endpoint-budget registration or phase")
    prior = record["prior_calibration"]
    calibration = (Path(prior["path"]), prior["sha256"]) if prior else None
    if record != register(expected_phase, fixtures, assets, calibration):
        raise ValueError("Endpoint-budget execution identity or registered policy changed")
    return record


def run_calibration(path: Path, digest: str, fixtures: Path, assets: Path, output: Path) -> dict:
    from tools.chem_angle_endpoint_budget_native import calibrate

    start = time.monotonic()
    _check_worker(CALIBRATION["worker_memory_bytes"])
    plan = _check_registration(path, digest, fixtures, assets, "calibrate")
    records = _new_output(output)
    result = {
        "schema": "angle-endpoint-budget-calibration-v1",
        "source": {"head": plan["source"]["head"], "closure_sha256": plan["source"]["closure_sha256"]},
        "backend": plan["inventory"]["backend"],
        "registration_sha256": digest,
        "limits": CALIBRATION,
        "outcome": "native_capability_blocked",
        "candidate_native_verified": False,
    }
    try:
        _retain_bytes(records, "registration.json", path.read_bytes())
        blockers = plan["inventory"]["stage_blockers"]["native"]
        if blockers:
            result["blockers"] = blockers
        else:
            remaining = CALIBRATION["wall_seconds"] - (time.monotonic() - start)
            budget = CampaignBudget({**LIMITS, "campaign_wall_seconds": remaining})
            config = assets / plan["inventory"]["assets"]["backend_config"]["original_repository_path"]
            with budget.compute("native-calibration"):
                observation = calibrate(config)
                for circuit in observation["circuits"]:
                    data = b64decode(circuit.pop("kmb_base64"), validate=True)
                    if sha_bytes(data).hexdigest() != circuit["kmb_sha256"]:
                        raise ValueError("Reopened calibration artifact identity changed")
                    name = f"circuits/{circuit['operation']}.kmb"
                    _attributed_tape(
                        records, plan, name, data, "Pinned native conditional counter calibration"
                    )
                    circuit["artifact"] = name
                result["calibration_sha256"] = _retain(records, "calibration.json", observation)
                result["outcome"] = "passed" if observation["passed"] else "native_capability_blocked"
    except CampaignStop as stop:
        result.update(outcome="budget_limited", stop_reason=str(stop))
    except MemoryError:
        result.update(outcome="budget_limited", stop_reason="worker_address_space")
    except (OSError, ValueError, BlockedError, ValidationError) as error:
        result["failure"] = f"{type(error).__name__}: {error}"
    result["elapsed_seconds"] = time.monotonic() - start
    return records.finish(result)


def _orientation_evidence(plan: dict, records: CampaignOutput, prepared) -> dict:
    from qcompile.chemistry.endpoint_orientation import verify_orientations

    witness = "investigator-results.json"
    expected = next(
        row["sha256"] for row in read_json(ROOT / REVIEW / "manifest.json")["files"] if row["path"] == witness
    )
    observed = verify_orientations(prepared, ROOT / REVIEW / witness, expected)
    circuits = observed.pop("circuits")
    bindings = []
    selected_charges = dict.fromkeys(LANES, 0)
    for row in circuits:
        pathname = f"orientation/{row['lane']}-{row['slot']}-{row['recipe']}.tape.json"
        digest = _attributed_tape(
            records,
            plan,
            pathname,
            canonical_json(row),
            "Endpoint orientation primitive on the pinned affine frame with restored controls",
        )
        bindings.append({"path": pathname, "sha256": digest})
        recipe = "absolute_quadratic" if row["slot"] else "or5_temporary_and"
        if row["recipe"] == recipe:
            selected_charges[row["lane"]] += 2 * row["per_compute_and_clear"]
    return {**observed, "attributed_tapes": bindings, "orientation_charge_ten_visits": selected_charges}


def _work(prepared: PreparedSlot) -> tuple[int, ...]:
    work = (*range(EXTERNAL, WRITER_WIDTH), *(lease.wire for lease in prepared.leases))
    if len(work) != 21 or len(set(work)) != 21:
        raise ValueError("Endpoint-budget pilot needs the exact 21-wire affine interior allocation")
    return work


def _staged_candidate(prepared: PreparedSlot, work: tuple[int, ...], writer_events) -> Member:
    def writer(tape, _address, _active, _work_bits, _delta) -> None:
        tape.events.extend(writer_events)

    member = compose_member(prepared, Allocation(WRITER_WIDTH, work, ()), writer, route_b128)
    if len(member.events) > LIMITS["tape_events"]:
        raise CampaignStop("emitted_event_limit")
    # Check the literal unchanged wrappers before transferring the per-member rank budget.
    left = tuple(stage for stage in member.stages if stage[0] != "writer")
    right = tuple(stage for stage in _paired_affine(prepared).stages if stage[0] != "writer")
    if left != right:
        raise ValueError("Candidate wrappers differ from the reproduced rank-budget premises")
    verify_member(member)
    return member


def _static_proposal(
    plan: dict,
    records: CampaignOutput,
    prepared: PreparedSlot,
    lane: str,
    index: int,
    recipe: str,
    allowance: Fraction,
    decoder_ceiling: int | None,
) -> tuple[dict, Member | None]:
    from qcompile.chemistry.endpoint_normal_form import search_normal_form

    name = f"static/{lane}-{index}-{recipe}"
    _retain(
        records,
        f"{name}/request.json",
        {
            "lane": lane,
            "member_index": index,
            "recipe": recipe,
            "scoped_body_ceiling": str(allowance),
            "canonical_literal_inverse_decoder_ceiling": decoder_ceiling,
            "binding": prepared.binding(),
        },
    )
    attempted = 0

    def retain_attempt(record: dict) -> None:
        nonlocal attempted
        prefix = f"{name}/trace/{attempted:04d}.json"
        attempted += 1
        if not records.write_json(
            prefix, record, lane=lane, member=index, attempts=int(record["kind"] == "target_trial")
        ):
            raise CampaignStop("recording_limit")

    work = _work(prepared)
    search = search_normal_form(
        prepared,
        work=work,
        allowance=allowance,
        recipe=recipe,
        on_attempt=retain_attempt,
        decoder_ceiling=decoder_ceiling,
    )
    observed = {
        "lane": lane,
        "member_index": index,
        "recipe": recipe,
        "trace_records": attempted,
        **search.record(),
    }
    member = None
    if search.writer_events:
        member = _staged_candidate(prepared, work, search.writer_events)
        stages = {label: gate_counts(events) for label, events in member.stages}
        body = stages["writer"]["charged"]
        observed.update(
            body_charge=body,
            wrapper_charge=sum(counts["charged"] for label, counts in stages.items() if label != "writer"),
            scoped_body_budget_passed=body <= allowance,
            member_charge=gate_counts(member.events)["charged"],
            physical_cases_per_endpoint=COMPLETE_ROWS,
            allocated_width=member.allocation.width,
            highest_touched_wire=max(wire for event in member.events for wire in event.wires),
            portable_correct=True,
            stages=stages,
        )
        observed["circuit_sha256"] = _attributed_tape(
            records,
            plan,
            f"{name}/member.json.gz",
            _tape_bytes(member, {}),
            "Target-free reversible endpoint recoding with a newly constructed middle residual",
        )
    _retain(records, f"{name}/result.json", observed)
    return observed, member


def _pilot_slots(
    plan: dict, records: CampaignOutput, prepared, baseline: dict, orientation: dict
) -> tuple[dict, dict]:
    result: dict[str, dict] = {}
    selected = {}
    calibration = plan["prior_calibration"]
    calibrated = calibration and calibration["outcome"] == "passed"
    allowance = Fraction(plan["held_budget"]["sum_cap"])
    for lane in LANES:
        scope = baseline["bounds"][lane]
        fixed_charge = scope["fixed_wrappers"] + orientation["orientation_charge_ten_visits"][lane]
        residual_room = allowance - fixed_charge
        body_cap = Fraction(scope["general_static_slot_zero_ceiling"])
        decoder_cap = scope["canonical_literal_inverse_slot_zero_decoder_ceiling"]
        rows = []
        candidates = []
        for recipe in plan["static_recipes"]:
            report, member = _static_proposal(
                plan, records, prepared[lane][0], lane, 0, recipe, body_cap, decoder_cap
            )
            rows.append(report)
            if member is not None and report["scoped_body_budget_passed"]:
                candidates.append((report, member))
        if candidates:
            selected[lane] = min(candidates, key=lambda row: (row[0]["body_charge"], row[0]["recipe"]))
        sketches = []
        if calibrated:
            for size in plan["erasure_sketch_sizes"]:
                part = sketch_slot_erasure(prepared[lane][0], size, FLAG, WRITER_WIDTH)
                if part["proved_phase_coefficients"] != size or part["reload_cliffords"] is None:
                    disposition = "guarded_phase_or_reload_needs_nonlinear_synthesis"
                elif part["complete_affine_resource_sketch"]:
                    disposition = "affine_sketch_requires_separately_registered_lowering"
                else:
                    disposition = "retained_update_has_no_complete_qualified_lowering"
                part.update(
                    comparison_control_per_visit=baseline["lanes"][lane][0]["body_charge"]
                    + baseline["lanes"][lane][0]["wrapper_charge"],
                    merged_cache_control_per_visit=plan["review"]["predecessor_selected_charges"][lane],
                    flag_owner_change="Drop the previous q127 cache before reserving it for orientation",
                    fixed_family_wrappers_and_orientation_charge=fixed_charge,
                    remaining_exact_family_allowance=str(residual_room),
                    outcome=disposition,
                )
                _retain(records, f"erasure/{lane}-{size}.json", part)
                sketches.append(part)
        result[lane] = {
            "static_slot_zero": rows,
            "slot_zero_body_ceiling": str(body_cap),
            "literal_inverse_slot_zero_decoder_ceiling": decoder_cap,
            "best_passing_static": selected[lane][0] if lane in selected else None,
            "selective_erasure": {
                "status": "incomplete_resource_sketch" if calibrated else "native_capability_blocked",
                "sketches": sketches,
                "full_adaptive_member_emitted": False,
            },
        }
    return result, selected


def _expand(
    plan: dict, records: CampaignOutput, prepared, baseline: dict, selected: dict, campaign: CampaignBudget
) -> dict:
    if "original" not in selected:
        return {}
    allowance = Fraction(plan["held_budget"]["sum_cap"])
    expanded = {}
    for lane, (chosen, first_member) in selected.items():
        scope = baseline["bounds"][lane]
        body_sum_limit = (allowance - scope["fixed_wrappers"]) // 2
        ranks = [row["physical_delta_rank"] for row in baseline["lanes"][lane]]
        paid = chosen["body_charge"]
        members = [first_member]
        reports = [chosen]
        for index in range(1, 5):
            ceiling = Fraction(body_sum_limit - paid - sum(ranks[index + 1 :]))
            if ceiling < ranks[index]:
                break
            with campaign.compute(lane, index):
                row, member = _static_proposal(
                    plan, records, prepared[lane][index], lane, index, chosen["recipe"], ceiling, None
                )
            reports.append(row)
            if member is None or not row["scoped_body_budget_passed"]:
                break
            members.append(member)
            paid += row["body_charge"]
        if len(members) == 5:
            verify_family(tuple(members))
        costs = tuple(gate_counts(member.events)["charged"] for member in members)
        expanded[lane] = {
            "members": reports,
            "cost_gate": exact_cost_gate(costs, costs[::-1], allowance, phase_proved=False),
        }
    return expanded


def _manifest(records: CampaignOutput) -> str:
    inventory = {
        entry.relative_to(records.root).as_posix(): {"bytes": entry.stat().st_size, "sha256": sha256(entry)}
        for entry in sorted(records.root.rglob("*"))
        if entry.is_file()
    }
    return _retain(records, "manifest.json.gz", inventory, compressed=True)


def run_pilot(path: Path, digest: str, fixtures: Path, assets: Path, output: Path) -> dict:
    from tools.chem_angle_endpoint_budget_intake import prepared_lanes, reproduce_baseline

    start = time.monotonic()
    _check_worker(LIMITS["worker_memory_bytes"])
    plan = _check_registration(path, digest, fixtures, assets, "pilot")
    records = _new_output(output)
    remaining = LIMITS["campaign_wall_seconds"] - (time.monotonic() - start)
    campaign = CampaignBudget({**LIMITS, "campaign_wall_seconds": remaining})
    result: dict = {
        "schema": "angle-endpoint-budget-pilot-v1",
        "source": {"head": plan["source"]["head"], "closure_sha256": plan["source"]["closure_sha256"]},
        "reviewed_baseline": BASELINE,
        "scientific_input_baseline": SCIENTIFIC_BASELINE,
        "registration_sha256": digest,
        "held_allowance": plan["held_budget"]["sum_cap"],
        "control_family_charge": plan["review"]["legacy_family_charge"],
        "prior_calibration": plan["prior_calibration"],
        "limits": LIMITS,
        "outcomes": dict.fromkeys(OUTCOMES, False),
        "outcome": "pilot_incomplete",
        "certification": "pilot_incomplete",
    }
    try:
        _retain_bytes(records, "registration.json", path.read_bytes())
        with campaign.compute("historical-replay"):
            prepared = prepared_lanes(fixtures)
            historical = reproduce_baseline(fixtures, plan["review"], prepared=prepared)
            result["baseline_sha256"] = _retain(
                records, "baseline-replay.json.gz", historical, compressed=True
            )
        with campaign.compute("orientation"):
            orientation = _orientation_evidence(plan, records, prepared)
            result["orientation_sha256"] = _retain(
                records, "orientation.json.gz", orientation, compressed=True
            )
        pilot_remaining = max(0.0, LIMITS["campaign_wall_seconds"] - (time.monotonic() - start))
        pilot = CampaignBudget(
            {**LIMITS, "campaign_wall_seconds": min(LIMITS["pilot_wall_seconds"], pilot_remaining)}
        )
        with pilot.compute("two-lane-pilot"):
            summary, selected = _pilot_slots(plan, records, prepared, historical, orientation)
            result["pilot_sha256"] = _retain(records, "pilot.json", summary)
        result["certification"] = "blocked_at_original_slot_zero_economic_screen"
        expanded = _expand(plan, records, prepared, historical, selected, campaign)
        if expanded:
            result["expanded_sha256"] = _retain(records, "expanded.json", expanded)
            result["certification"] = "blocked_without_complete_family_phase_and_native_admission"
        primary = expanded.get("original", {}).get("cost_gate", {})
        for key in ("complete_family", "cost_within_allowance", "phase_proved", "budget_admitted"):
            result["outcomes"][key] = bool(primary.get(key))
        result["outcomes"]["portable_correct"] = bool(primary.get("complete_family"))
        with campaign.compute("closeout"):
            if source_closure(ROOT) != plan["source"]["files"]:
                raise ValueError("Endpoint-budget execution sources changed during replay")
            result["manifest_sha256"] = _manifest(records)
        result["outcome"] = "bounded_pilot_complete"
    except CampaignStop as stop:
        result.update(outcome="budget_limited", stop_reason=str(stop))
    except MemoryError:
        result.update(outcome="budget_limited", stop_reason="worker_address_space")
    except (OSError, ValueError, BlockedError, ValidationError) as error:
        result.update(outcome="failed", failure=f"{type(error).__name__}: {error}")
    result.update(
        primary_proposals=sum(1 for _ in records.root.glob("static/*-0-*/request.json")),
        adaptive_sketches=sum(1 for _ in records.root.glob("erasure/*.json")),
        later_proposals=sum(1 for _ in records.root.glob("static/*-[1-4]-*/request.json")),
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        elapsed_seconds=time.monotonic() - start,
    )
    return records.finish(result)


def main() -> None:
    from tools.chem_angle_endpoint_budget_intake import recover_intake

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    recover = commands.add_parser("recover", help="Extract the three verified historical JSON fixtures")
    recover.add_argument("fixture_root", type=Path)
    freeze = commands.add_parser("register", help="Pin a clean calibration or synthesis execution")
    freeze.add_argument("phase", choices=("calibrate", "pilot"))
    freeze.add_argument("registration", type=Path)
    freeze.add_argument("--calibration", type=Path)
    freeze.add_argument("--calibration-sha")
    execute = commands.add_parser("run", help="Run the already registered bounded stage")
    execute.add_argument("registration", type=Path)
    execute.add_argument("sha256")
    execute.add_argument("output", type=Path)
    for command in (freeze, execute):
        command.add_argument("--fixture-root", required=True, type=Path)
        command.add_argument("--asset-root", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "recover":
        recover_intake(ROOT, args.fixture_root)
    elif args.command == "register":
        if bool(args.calibration) != bool(args.calibration_sha):
            parser.error("--calibration and --calibration-sha are required together")
        if args.registration.exists():
            raise FileExistsError(args.registration)
        prior = (args.calibration, args.calibration_sha) if args.calibration else None
        write_json(args.registration, register(args.phase, args.fixture_root, args.asset_root, prior))
    else:
        phase = trusted_registration(args.registration, args.sha256)["phase"]
        runner = run_calibration if phase == "calibrate" else run_pilot
        result = runner(args.registration, args.sha256, args.fixture_root, args.asset_root, args.output)
        if result["outcome"] not in {"passed", "native_capability_blocked", "bounded_pilot_complete"}:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
