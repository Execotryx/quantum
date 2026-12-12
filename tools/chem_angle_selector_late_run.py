"""Register and supervise the bounded selector-late ANGLE v4 campaign."""

import argparse
import fcntl
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from qcompile.io import read_json, sha256, write_json
from tools.chem_angle_low_cost_run import CONSUMER_MATH_SHA256, CONSUMER_SHA256
from tools.chem_angle_selector_late_capability_v4 import capability_phase
from tools.chem_angle_selector_late_contract_v4 import (
    ARCHIVE,
    CAMPAIGN_COUNTS,
    POLICY_SHA256,
    cell_comparison,
    frozen_source,
    load_policy,
    reservation,
    terminal,
)
from tools.chem_angle_selector_late_phases_v4 import experiment_phase
from tools.chem_angle_selector_late_search_v4 import MODULE, node_phase
from tools.chem_angle_successor_contract import external
from tools.chem_angle_successor_supervisor import supervise_registered_policy
from tools.chem_angle_writer_execution import ROOT
from tools.degree35_budget import trusted_registration

SCHEMA = "angle-v4-registered-execution"
DECISION = "angle-v4-matched-screen-decision"
DIGEST_ENV = "QCOMPILE_V4_REGISTRATION_SHA256"
SEARCH_RECOVERY = ("search",)


def _commands(path: Path, limits: dict) -> dict[str, list[str]]:
    return {
        phase: [sys.executable, "-m", MODULE, "_phase", str(path), phase]
        for phase in limits["phases_seconds"]
        if phase != "closeout"
    }


def _capability(pair: Sequence[str], approved: str, campaign: str) -> tuple[dict, str]:
    ref, proof, record = terminal(pair, "capability", approved, campaign)
    if (
        proof["status"] != "capability_pass"
        or proof["rank"] != 95
        or proof["endpoint_cases"] != 4760
        or proof["recovered"] != ["single", "pair"]
        or proof["control_queries"] != 5671
        or proof["control_witnesses"] != 0
        or proof["body_proof"]["complete_body_cost"] != 192
    ):
        raise ValueError(
            "V4 matched screening requires both actual capability recoveries and the pinned negative"
        )
    return ref, record["fixtures"]


def _cell_refs(
    pairs: Sequence[Sequence[str]], approved: str, campaign: str, policy: dict
) -> tuple[list[dict], list[dict], str]:
    order = [tuple(item) for item in policy["search"]["cell_order"]]
    if len(pairs) > len(order):
        raise ValueError("V4 received too many matched cells")
    refs = []
    results = []
    fixtures = ""
    for index, pair in enumerate(pairs):
        ref, proof, old = terminal(pair, "cell", approved, campaign)
        if (
            (old["slot"], old["arm"]) != order[index]
            or (proof["slot"], proof["arm"]) != order[index]
            or old["earlier_cells"] != refs
            or (fixtures and old["fixtures"] != fixtures)
        ):
            raise ValueError("V4 cell order, source inputs or related receipts changed")
        fixtures = old["fixtures"]
        prefix = Path(ref["path"]) / "independent/prefix.json"
        if sha256(prefix) != proof["prefix_sha256"]:
            raise ValueError("V4 independently verified cell prefix bytes changed")
        refs.append(ref)
        results.append(proof)
    return refs, results, fixtures


def _decision(pairs: Sequence[Sequence[str]], approved: str, campaign: str, policy: dict) -> dict:
    refs, results, fixtures = _cell_refs(pairs, approved, campaign, policy)
    comparison = cell_comparison(results, policy)
    return {
        **comparison,
        "schema": DECISION,
        "approved_sha": approved,
        "campaign": campaign,
        "fixtures": fixtures,
        "cells": refs,
        "cell_results": results,
    }


def _pairs(refs: Sequence[dict]) -> list[list[str]]:
    return [[row["path"], row["sha256"]] for row in refs]


def _screen(pair: Sequence[str], approved: str, campaign: str, policy: dict) -> tuple[dict, dict]:
    path = external(Path(pair[0]))
    record = trusted_registration(path, pair[1])
    exact = _decision(_pairs(record["cells"]), approved, campaign, policy)
    if record != exact or not exact["admitted"]:
        raise ValueError("V4 pilot requires an unchanged independently verified open matched gate")
    return {"path": str(path), "sha256": pair[1]}, exact


def _previous(
    pairs: Sequence[Sequence[str]], screen: dict, fixtures: str, approved: str, campaign: str
) -> list[dict]:
    members = []
    for slot, pair in enumerate(pairs):
        ref, result, old = terminal(pair, "member", approved, campaign)
        if (
            old["slot"] != slot
            or old["screen"] != screen
            or old["fixtures"] != fixtures
            or result["status"] != "member_admitted"
            or type(result["encoder_cost"]) is not int
            or not result["body_proof"]["complete_encoder_verified"]
            or result["complete_body_cost"] != 2 * result["encoder_cost"]
        ):
            raise ValueError("V4 later member requires prior admitted bodies from the same ordered campaign")
        body = Path(ref["path"]) / "serialize/body.json"
        if sha256(body) != result["body_sha256"]:
            raise ValueError("V4 prior member body differs from its independent price")
        members.append(
            {
                **ref,
                "slot": slot,
                "encoder_cost": result["encoder_cost"],
                "body_sha256": result["body_sha256"],
            }
        )
    return members


def _details(args: argparse.Namespace, policy: dict, campaign: str) -> tuple[str, dict]:
    name, slot, arm = args.reservation, args.slot, args.arm
    roles = policy["branches"]
    cap = policy["economics"]["encoder_sum_ceiling"]
    floors = policy["economics"]["raw_rank_floors"]
    data: dict = {
        "slot": slot,
        "arm": arm,
        "capability": None,
        "earlier_cells": [],
        "screen": None,
        "seed": None,
        "consumer": None,
        "previous_members": [],
        "ceiling": None,
        "archive": str(ARCHIVE),
    }
    if name == "capability":
        if (
            slot
            or arm != "late"
            or not args.fixtures
            or any((args.capability, args.cell, args.screen, args.prior, args.consumer, args.official_math))
        ):
            raise ValueError("V4 capability requires only the frozen original fixtures")
        data["fixtures"] = str(external(args.fixtures))
        return roles["implementation"], data
    if name == "cell":
        if not args.capability or any(
            (args.fixtures, args.screen, args.prior, args.consumer, args.official_math)
        ):
            raise ValueError("V4 cells require the capability and the earlier matched cells")
        reference, fixtures = _capability(args.capability, args.approved, campaign)
        earlier, _, earlier_fixtures = _cell_refs(args.cell, args.approved, campaign, policy)
        order = policy["search"]["cell_order"]
        if (
            len(earlier) >= len(order)
            or [slot, arm] != order[len(earlier)]
            or (earlier_fixtures and earlier_fixtures != fixtures)
        ):
            raise ValueError("V4 registration changed the frozen matched cell order")
        if arm == "q22":
            floors = [107, 102, 102, 102, 102]
        data.update(
            fixtures=fixtures,
            capability=reference,
            earlier_cells=earlier,
            ceiling=cap - sum(value for i, value in enumerate(floors) if i != slot),
        )
        return roles["screen"], data
    if not args.screen or arm != "late" or any((args.fixtures, args.capability, args.cell)):
        raise ValueError("V4 continuation needs the independently verified matched decision")
    screen, decision = _screen(args.screen, args.approved, campaign, policy)
    fixtures = decision["fixtures"]
    previous = _previous(args.prior, screen, fixtures, args.approved, campaign)
    data.update(screen=screen, fixtures=fixtures, previous_members=previous)
    if name == "family":
        if slot != 0 or len(previous) != 5 or not args.consumer or not args.official_math:
            raise ValueError("V4 family requires five ordered admitted members and the original consumer")
        consumer, decoder = external(args.consumer), external(args.official_math)
        if sha256(consumer) != CONSUMER_SHA256 or sha256(decoder) != CONSUMER_MATH_SHA256:
            raise ValueError("V4 family must use the pinned original consumer and decoder bytes")
        data["consumer"] = {"path": str(consumer), "math_path": str(decoder)}
        return roles["family"], data
    if not 0 <= slot < 5 or slot != len(previous) or args.consumer or args.official_math:
        raise ValueError("V4 member registration disagrees with the ordered prior member ledger")
    data["ceiling"] = cap - sum(row["encoder_cost"] for row in previous) - sum(decision["floors"][slot + 1 :])
    if slot in (0, 1):
        index = 2 * slot
        prefix = Path(decision["cells"][index]["path"]) / "independent/prefix.json"
        data["seed"] = {"path": str(prefix), "sha256": decision["cell_results"][index]["prefix_sha256"]}
    return roles["pilot" if slot == 0 else "family"], data


def _register(args: argparse.Namespace) -> str:
    path, output = external(args.registration), external(args.output)
    if path.suffix != ".json" or output.exists() or path.is_relative_to(output):
        raise ValueError("V4 needs an unused registration and a separate empty output")
    policy = load_policy()
    campaign = str(path.parent)
    branch, details = _details(args, policy, campaign)
    name = args.reservation
    source = frozen_source(args.approved, branch)
    if name == "capability" and source["execution_source_sha"] != args.approved:
        raise ValueError("V4 capability shall execute the approved implementation itself")
    limits = reservation(policy, name)
    record = {
        **details,
        "schema": SCHEMA,
        "policy_sha256": POLICY_SHA256,
        "campaign": campaign,
        "source": source,
        "output": str(output),
        "reservation_name": name,
        "reservation": limits,
        "phase_commands": _commands(path, limits),
        "recoverable_phases": list(SEARCH_RECOVERY) if name == "cell" else [],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with (path.parent / ".angle-v4-registration.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        count = 0
        key = (name, record["slot"], record["arm"])
        for candidate in path.parent.glob("*.json"):
            earlier = read_json(candidate)
            if not isinstance(earlier, dict) or earlier.get("schema") != SCHEMA:
                continue
            if earlier["source"]["approved_sha"] != args.approved:
                raise ValueError("Changed V4 source requires a separate campaign")
            if (earlier["reservation_name"], earlier["slot"], earlier["arm"]) == key or earlier[
                "output"
            ] == str(output):
                raise ValueError("V4 cell or member already reserved")
            count += int(earlier["reservation_name"] == name)
        if count >= CAMPAIGN_COUNTS[name]:
            raise ValueError("V4 campaign reservation count is exhausted")
        write_json(path, record)
    return sha256(path)


def _execute(path: Path, digest: str) -> dict:
    path = external(path)
    record = trusted_registration(path, digest)
    policy = load_policy()
    name = record["reservation_name"]
    source = record["source"]
    consumer = record["consumer"]
    capability = record["capability"]
    screen = record["screen"]
    settings = argparse.Namespace(
        approved=source["approved_sha"],
        reservation=name,
        slot=record["slot"],
        arm=record["arm"],
        fixtures=Path(record["fixtures"]) if name == "capability" else None,
        capability=_pairs([capability])[0] if capability else None,
        cell=_pairs(record["earlier_cells"]),
        screen=_pairs([screen])[0] if screen else None,
        prior=_pairs(record["previous_members"]),
        consumer=Path(consumer["path"]) if consumer else None,
        official_math=Path(consumer["math_path"]) if consumer else None,
    )
    branch, rebuilt = _details(settings, policy, str(path.parent))
    if (
        record["schema"] != SCHEMA
        or record["policy_sha256"] != POLICY_SHA256
        or record["campaign"] != str(path.parent)
        or any(record[key] != value for key, value in rebuilt.items())
        or source != frozen_source(settings.approved, branch)
    ):
        raise ValueError("V4 execution source or registered dependencies changed")
    limits = reservation(policy, name)
    return supervise_registered_policy(
        ROOT,
        path,
        digest,
        name,
        Path(record["output"]),
        _commands(path, limits),
        limits=limits,
        policy_sha256=POLICY_SHA256,
        recoverable_phases=SEARCH_RECOVERY if name == "cell" else (),
        environment={DIGEST_ENV: digest},
    )


def _phase(path: Path, phase: str) -> None:
    record = trusted_registration(path, os.environ[DIGEST_ENV])
    if phase != os.environ["QCOMPILE_SUCCESSOR_PHASE"]:
        raise ValueError("V4 worker phase does not match its supervisor")
    staging = Path(os.environ["QCOMPILE_SUCCESSOR_OUTPUT"])
    output = Path(os.environ["QCOMPILE_SUCCESSOR_PHASE_OUTPUT"])
    if record["reservation_name"] == "capability":
        capability_phase(record, phase, staging, output)
    else:
        experiment_phase(record, phase, staging, output, load_policy())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    add = subs.add_parser("register")
    add.add_argument("reservation", choices=tuple(CAMPAIGN_COUNTS))
    add.add_argument("approved")
    add.add_argument("registration", type=Path)
    add.add_argument("output", type=Path)
    add.add_argument("--fixtures", type=Path)
    add.add_argument("--slot", default=0, type=int)
    add.add_argument("--arm", default="late", choices=("late", "q22"))
    add.add_argument("--capability", nargs=2, metavar=("RUN", "SHA256"))
    add.add_argument("--cell", nargs=2, action="append", default=[], metavar=("RUN", "SHA256"))
    add.add_argument("--screen", nargs=2, metavar=("DECISION", "SHA256"))
    add.add_argument("--prior", nargs=2, action="append", default=[], metavar=("RUN", "SHA256"))
    add.add_argument("--consumer", type=Path)
    add.add_argument("--official-math", type=Path)
    execute = subs.add_parser("execute")
    execute.add_argument("registration", type=Path)
    execute.add_argument("sha256")
    decide = subs.add_parser("decide")
    decide.add_argument("approved")
    decide.add_argument("decision", type=Path)
    decide.add_argument("--cell", nargs=2, action="append", required=True, metavar=("RUN", "SHA256"))
    worker = subs.add_parser("_phase")
    worker.add_argument("registration", type=Path)
    worker.add_argument("phase")
    node = subs.add_parser("_node")
    node.add_argument("request", type=Path)
    node.add_argument("sha256")
    args = parser.parse_args()
    if args.action == "register":
        print(_register(args))
    elif args.action == "execute":
        result = _execute(args.registration, args.sha256)
        print(json.dumps(result, sort_keys=True))
        if result["status"] not in {"completed", "completed_with_censorship"}:
            raise SystemExit(1)
    elif args.action == "decide":
        policy = load_policy()
        path = external(args.decision)
        result = _decision(args.cell, args.approved, str(path.parent), policy)
        write_json(path, result)
        print(sha256(path))
    elif args.action == "_phase":
        _phase(args.registration, args.phase)
    else:
        node_phase(args.request, args.sha256)


if __name__ == "__main__":
    main()
