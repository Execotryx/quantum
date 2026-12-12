"""Register and supervise separate bounded ANGLE v3 experiment reservations."""

import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

from qcompile.io import read_json, sha256, write_json
from tools.chem_angle_low_cost_contract_v3 import (
    PLAN_HEAD,
    POLICY_SHA256,
    frozen_source,
    load_v3_policy,
    prefix_budget,
    retained,
    validate_reservations,
    verified_run,
)
from tools.chem_angle_low_cost_witness_v3 import capability_phase, witness_phase
from tools.chem_angle_successor_contract import external
from tools.chem_angle_successor_supervisor import supervise_registered_policy
from tools.chem_angle_writer_execution import ROOT
from tools.degree35_budget import trusted_registration

MODULE = "tools.chem_angle_low_cost_run"
SCHEMA = "angle-v3-registered-execution"
RESULT = "independent_verification/result.json"
RECOVERABLE = ("directional_weight_two", "two_product_targeted")
CONSUMER_SHA256 = "c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca"
CONSUMER_MATH_SHA256 = "ae82898d47a7a86b96378fb906e0f8a9f46003065cf19c7c09952a123b5b5af8"


def _commands(path: Path, reservation: dict) -> dict[str, list[str]]:
    return {
        phase: [sys.executable, "-m", MODULE, "_phase", str(path), phase]
        for phase in reservation["phases_seconds"]
        if phase != "closeout"
    }


def reference(
    approved: str, campaign: str, values: list[str], name: str, status: str
) -> tuple[dict, dict, dict]:
    run = external(Path(values[0]))
    final, index, registered = verified_run(run, values[1], name)
    proof_path = retained(run, index, RESULT)
    proof = read_json(proof_path)
    if (
        final["status"] not in {"completed", "completed_with_censorship"}
        or final.get("omitted_artifact_count", 0)
        or registered["source"]["v3_implementation_sha"] != approved
        or registered["campaign"] != campaign
        or proof["status"] != status
    ):
        raise ValueError(f"V3 prerequisite {name} did not satisfy {status} for this frozen campaign")
    return (
        {
            "path": str(run),
            "sha256": values[1],
            "result_sha256": sha256(proof_path),
            "reservation": name,
            "status": status,
        },
        proof,
        registered,
    )


def stored(reference_: dict, registered: dict) -> tuple[dict, dict, dict]:
    rebuilt, proof, prior = reference(
        registered["source"]["v3_implementation_sha"],
        registered["campaign"],
        [reference_["path"], reference_["sha256"]],
        reference_["reservation"],
        reference_["status"],
    )
    if rebuilt != reference_:
        raise ValueError("V3 referenced phase receipt changed")
    final, manifest, _ = verified_run(
        Path(reference_["path"]), reference_["sha256"], reference_["reservation"]
    )
    return proof, prior, {"final": final, "manifest": manifest}


def _previous(
    args: argparse.Namespace, campaign: str, pair, name: str, status: str
) -> tuple[dict, dict, dict]:
    if pair is None:
        raise ValueError(f"V3 needs a frozen {name} prerequisite")
    return reference(args.approved, campaign, pair, name, status)


def _dependencies(args: argparse.Namespace, policy: dict, campaign: str) -> tuple[str, dict]:
    name, lane, slot = args.reservation, args.lane, args.slot
    branches = policy["branches"]
    previous: list[dict] = []
    details: dict = {
        "capability": None,
        "witness": None,
        "fixtures": None,
        "prefix_budget": None,
        "member_ceiling": None,
        "consumer": None,
        "previous_members": previous,
    }
    if name == "capability":
        if (
            args.capability
            or args.witness
            or args.prior
            or args.fixtures
            or args.consumer
            or args.official_math
            or slot
            or lane != "original"
        ):
            raise ValueError("Only synthetic inputs belong in V3 capability registration")
        return branches["implementation"], details
    if name == "witness_screen":
        ref, proof, _ = _previous(args, campaign, args.capability, "capability", "capability_pass")
        if (
            not args.fixtures
            or args.witness
            or args.prior
            or args.consumer
            or args.official_math
            or slot
            or lane != "original"
        ):
            raise ValueError("Witness screening only uses the registered original member and capability")
        shape = proof.get("body_proof", {})
        if (
            proof.get("rank") != 94
            or proof.get("known_steps") != 94
            or proof.get("searched_grammars") != ["g1", "g2"]
            or shape.get("endpoint_cases") != 4760
            or shape.get("complete_body_cost") != 188
        ):
            raise ValueError("Witness screen requires both planted grammar recoveries")
        details.update(capability=ref, fixtures=str(external(args.fixtures)))
        return branches["witness_screen"], details
    if args.capability or args.fixtures:
        raise ValueError("Continuation uses the already-bound witness fixtures")
    witness, proof, prior = _previous(
        args, campaign, args.witness, "witness_screen", "witness_screen_admitted"
    )
    if not proof["admitted"] or not proof["seed_sha256"]:
        raise ValueError("Continuation has no independently verified affordable seed")
    bound = proof["prefix_budget"]
    exact = prefix_budget(policy, bound["proofs"])
    if any(bound[key] != value for key, value in exact.items()) or bound["status"] != "admitted":
        raise ValueError("Continuation replaced the five-prefix gate or its operative ceiling")
    details.update(witness=witness, fixtures=prior["fixtures"], prefix_budget=bound)
    for index, values in enumerate(args.prior or []):
        ref, result, old = _previous(args, campaign, values, "member", "member_admitted")
        if old["slot"] != index or old["lane"] != "original" or old["witness"] != witness:
            raise ValueError("Prior member sequence changed")
        if not all(
            result["qualifications"][key]
            for key in (
                "complete_encoder_verified",
                "portable_boolean_verified",
                "cost_within_allowance",
            )
        ):
            raise ValueError("Prior member did not pass its portable and budget gates")
        previous.append({**ref, "slot": index, "encoder_cost": result["encoder_cost"]})
    if name == "family_verification":
        if len(previous) != 5 or lane != "original" or slot or not args.consumer or not args.official_math:
            raise ValueError("Family verification needs five admitted originals and the real consumer file")
        consumer = external(args.consumer)
        if sha256(consumer) != CONSUMER_SHA256:
            raise ValueError("Original ANGLE consumer bytes differ from the pinned receipt")
        decoder = external(args.official_math)
        if sha256(decoder) != CONSUMER_MATH_SHA256:
            raise ValueError("Original ANGLE decoder bytes differ from the pinned consumer")
        details["consumer"] = {
            "path": str(consumer),
            "sha256": CONSUMER_SHA256,
            "math_path": str(decoder),
            "math_sha256": CONSUMER_MATH_SHA256,
        }
        return branches["original_family"], details
    if args.consumer or args.official_math:
        raise ValueError("Consumer composition has a separate reservation")
    if lane == "completed" and slot == 0 and len(previous) == 1:
        branch, ceiling = branches["completed_slot_zero"], bound["slot_zero_ceiling"]
    elif lane == "original" and slot == 0 and not previous:
        branch, ceiling = branches["original_pilot"], bound["slot_zero_ceiling"]
    elif lane == "original" and 1 <= slot < 5 and len(previous) == slot:
        branch = branches["original_family"]
        ceiling = (
            policy["economics"]["encoder_sum_ceiling"]
            - sum(row["encoder_cost"] for row in previous)
            - sum(bound["fixed_prefix_floors"][slot + 1 :])
        )
    else:
        raise ValueError("Member registration must use its admitted ordered predecessors")
    details["member_ceiling"] = ceiling
    return branch, details


def _register(args: argparse.Namespace) -> str:
    path, output = external(args.registration), external(args.output)
    if path.suffix != ".json" or output.exists() or path.is_relative_to(output):
        raise ValueError("V3 needs a new JSON registration and a separate empty output path")
    policy = load_v3_policy()
    branch, details = _dependencies(args, policy, str(path.parent))
    source = frozen_source(PLAN_HEAD, args.approved, branch)
    if args.reservation == "capability" and source["execution_source_sha"] != args.approved:
        raise ValueError("Capability must use the approved implementation commit")
    limits = policy["reservations"][args.reservation]
    record = {
        **details,
        "schema": SCHEMA,
        "policy_sha256": POLICY_SHA256,
        "campaign": str(path.parent),
        "source": source,
        "lane": args.lane,
        "slot": args.slot,
        "output": str(output),
        "reservation_name": args.reservation,
        "reservation": limits,
        "phase_commands": _commands(path, limits),
        "recoverable_phases": list(RECOVERABLE) if args.reservation == "witness_screen" else [],
        "prefix_rule": {
            "slots": list(range(5)),
            "lane": "original",
            "selector": 22,
            "solution": "v2 target-excluded canonical particular with free variables zero",
            "closure": policy["solver"]["deterministic_frames"]["affine_closure"],
            "compiler_sha256": source["files"]["src/qcompile/chemistry/quadratic_compiler.py"],
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with (path.parent / ".angle-v3-registration.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        counts: dict[str, int] = {}
        for candidate in path.parent.glob("*.json"):
            prior = read_json(candidate)
            if not isinstance(prior, dict) or prior.get("schema") != SCHEMA:
                continue
            if prior["source"]["v3_implementation_sha"] != args.approved:
                raise ValueError("A different approved implementation requires a separate campaign")
            key = prior["reservation_name"]
            if (key, prior["lane"], prior["slot"]) == (args.reservation, args.lane, args.slot) or prior[
                "output"
            ] == str(output):
                raise ValueError("This route, lane and slot already reserved a run")
            if prior["lane"] != "completed":
                counts[key] = counts.get(key, 0) + 1
        if args.lane != "completed":
            counts[args.reservation] = counts.get(args.reservation, 0) + 1
        validate_reservations(policy, counts)
        write_json(path, record)
    return sha256(path)


def _execute(path: Path, digest: str) -> dict:
    path = external(path)
    record = trusted_registration(path, digest)
    policy = load_v3_policy()
    name = record["reservation_name"]
    branch = record["source"]["branch"]
    source = frozen_source(PLAN_HEAD, record["source"]["v3_implementation_sha"], branch)
    roles = policy["branches"]
    expected = {
        "capability": roles["implementation"],
        "witness_screen": roles["witness_screen"],
        "family_verification": roles["original_family"],
        "member": roles["completed_slot_zero"]
        if record["lane"] == "completed"
        else (roles["original_pilot"] if record["slot"] == 0 else roles["original_family"]),
    }
    if (
        record["schema"] != SCHEMA
        or record["policy_sha256"] != POLICY_SHA256
        or record["campaign"] != str(path.parent)
        or source != record["source"]
        or branch != expected[name]
    ):
        raise ValueError("V3 execution registration changed its source, worktree or policy")
    for key in ("capability", "witness"):
        if record[key]:
            stored(record[key], record)
    for ref in record["previous_members"]:
        exact = {key: value for key, value in ref.items() if key not in {"slot", "encoder_cost"}}
        stored(exact, record)
    limits = policy["reservations"][name]
    return supervise_registered_policy(
        ROOT,
        path,
        digest,
        name,
        Path(record["output"]),
        _commands(path, limits),
        limits=limits,
        policy_sha256=POLICY_SHA256,
        recoverable_phases=RECOVERABLE if name == "witness_screen" else (),
        environment={"QCOMPILE_V3_REGISTRATION_SHA256": digest},
    )


def _phase(path: Path, phase: str) -> None:
    record = trusted_registration(path, os.environ["QCOMPILE_V3_REGISTRATION_SHA256"])
    if phase != os.environ["QCOMPILE_SUCCESSOR_PHASE"]:
        raise ValueError("Requested V3 phase does not match its external reservation")
    staging = Path(os.environ["QCOMPILE_SUCCESSOR_OUTPUT"])
    output = Path(os.environ["QCOMPILE_SUCCESSOR_PHASE_OUTPUT"])
    if record["reservation_name"] == "capability":
        capability_phase(record, phase, staging, output)
    elif record["reservation_name"] == "witness_screen":
        witness_phase(record, phase, staging, output)
    else:
        from tools.chem_angle_low_cost_continuation_v3 import continuation_phase

        continuation_phase(record, phase, staging, output, load_v3_policy())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    add = subs.add_parser("register")
    add.add_argument("reservation", choices=("capability", "witness_screen", "member", "family_verification"))
    add.add_argument("approved")
    add.add_argument("registration", type=Path)
    add.add_argument("output", type=Path)
    add.add_argument("--fixtures", type=Path)
    add.add_argument("--capability", nargs=2, metavar=("RUN", "SHA256"))
    add.add_argument("--witness", nargs=2, metavar=("RUN", "SHA256"))
    add.add_argument("--prior", nargs=2, action="append", metavar=("RUN", "SHA256"))
    add.add_argument("--slot", type=int, default=0)
    add.add_argument("--lane", choices=("original", "completed"), default="original")
    add.add_argument("--consumer", type=Path)
    add.add_argument("--official-math", type=Path)
    execute = subs.add_parser("execute")
    execute.add_argument("registration", type=Path)
    execute.add_argument("sha256")
    worker = subs.add_parser("_phase")
    worker.add_argument("registration", type=Path)
    worker.add_argument("phase")
    args = parser.parse_args()
    if args.action == "register":
        print(_register(args))
    elif args.action == "execute":
        print(json.dumps(_execute(args.registration, args.sha256), sort_keys=True))
    else:
        _phase(args.registration, args.phase)


if __name__ == "__main__":
    main()
