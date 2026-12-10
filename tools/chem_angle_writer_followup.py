"""Reproduce the registered ANGLE response, dictionary and certificate checkpoint."""

import argparse
import resource
import time
from fractions import Fraction
from pathlib import Path

from qcompile.io import sha256, write_json
from tools.chem_angle_block_campaign import CampaignBudget, CampaignStop
from tools.chem_angle_writer_execution import (
    FOLLOWUP_LIMITS,
    FOLLOWUP_OUTCOMES,
    ROOT,
    CampaignOutput,
    freeze_followup,
    verify_followup,
)


def run(registration: Path, digest: str, fixture_root: Path, asset_root: Path, output: Path) -> dict:
    from tools.chem_angle_high_dictionary import run as dictionary
    from tools.chem_angle_writer_attribution import analyze as attribution
    from tools.chem_angle_writer_bounds import analyze as bounds

    started = time.monotonic()
    soft_limit, hard_limit = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < soft_limit <= hard_limit <= FOLLOWUP_LIMITS["worker_memory_bytes"]:
        raise ValueError("Follow-up worker must run with a hard address-space ceiling of at most 1 GiB")
    budget = CampaignBudget(FOLLOWUP_LIMITS)
    with budget.compute("registration"):
        plan = verify_followup(ROOT, registration, digest, fixture_root, asset_root)
    records = CampaignOutput(
        output,
        limit=FOLLOWUP_LIMITS["retained_output_bytes"],
        final_reserve=FOLLOWUP_LIMITS["reserved_finalization_bytes"],
    )
    phases = {}
    outcomes = dict.fromkeys(FOLLOWUP_OUTCOMES, False)
    result = {
        "schema": "angle-writer-followup-checkpoint-v1",
        "execution_sha256": digest,
        "source_closure_sha256": plan["source"]["closure_sha256"],
        "prerequisite_blockers": plan["stage_blockers"],
        "outcomes": outcomes,
        "completed_phases": phases,
        "qualification": "no_competitive_or_budget_eligible_complete_writer",
    }

    def retain(phase: str, detail: dict, *, compressed: bool = False) -> None:
        path = f"{phase}.json.gz" if compressed else f"{phase}.json"
        if not records.write_json(path, detail, compressed=compressed):
            raise CampaignStop("recording_limit")
        phases[phase] = sha256(records.root / path)

    try:
        if not records.write_bytes("registration.json", registration.read_bytes()):
            raise CampaignStop("recording_limit")
        retain("P1-attribution", attribution(ROOT, budget=budget), compressed=True)
        outcomes["cost_response"] = True
        allowance = Fraction(plan["held_budget"]["sum_cap"])
        retain("P2-dictionary", dictionary(fixture_root, allowance, budget, records))
        outcomes["portable_functional"] = True
        retain("P3-certificates", bounds(ROOT, budget=budget), compressed=True)
        with budget.compute("source_recheck"):
            verify_followup(ROOT, registration, digest, fixture_root, asset_root)
        outcomes["engineering_done"] = True
    except CampaignStop as stop:
        result.update(outcome="budget_limited", stop_reason=str(stop))
    except (OSError, ValueError) as error:
        result.update(outcome="failed", failure=f"{type(error).__name__}: {error}")
    result.update(
        {
            "attempts_started": budget.started_attempts,
            "member_seconds": budget.member_seconds,
            "elapsed_seconds": time.monotonic() - started,
            "peak_process_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        }
    )
    return records.finish(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register", help="Freeze source, review, assets and limits")
    register.add_argument("registration", type=Path)
    reproduce = commands.add_parser("run", help="Replay P1–P3 in one bounded worker")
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
        write_json(args.registration, freeze_followup(ROOT, args.fixture_root, args.asset_root))
    else:
        result = run(args.registration, args.sha256, args.fixture_root, args.asset_root, args.output)
        if not result["outcomes"]["engineering_done"]:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
