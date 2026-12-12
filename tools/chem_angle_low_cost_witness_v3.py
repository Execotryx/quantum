"""Execute and independently check the registered ANGLE v3 witness phases."""

import gzip
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.chemistry.writer_composition import PreparedSlot
from qcompile.io import identity, read_json, sha256, write_json
from tools import chem_angle_low_cost_g1_v3 as g1
from tools import chem_angle_low_cost_g2_v3 as g2
from tools.chem_angle_low_cost_affine_v3 import (
    PlantedReduction,
    V3Cut,
    expose_affine,
    synthetic_fixture,
    synthetic_two_product_fixture,
)
from tools.chem_angle_low_cost_contract_v3 import (
    load_v3_policy,
    prefix_budget,
    reviewed_sources,
    seed_admitted,
)
from tools.chem_angle_low_cost_evidence_v3 import (
    archived_q22_cut,
    circuit_attribution,
    collect_prefix,
    physical_inputs,
    reopen_prefix,
)
from tools.chem_angle_low_cost_search_v3 import (
    Meter,
    envelope,
    grammar_search,
    rank_key,
    reopen_census,
    reopen_transition,
    trace,
)
from tools.chem_angle_selector_successor import verify_body, verify_historical_controls
from tools.chem_angle_successor_contract import (
    _wrapped,
    bind_lanes,
    member_rows,
    static_body,
    tape_rows,
    verify_wrapped_member,
)
from tools.chem_angle_writer_execution import ROOT

CONTROLS = "intake_controls"
COLLECTION = "family_prefix_collection"
PREFIX_VERIFY = "family_prefix_independent_verification"
GRAMMAR_PHASE = {"directional_weight_two": "g1", "two_product_targeted": "g2"}
BODY_SCHEMA = "angle-v3-saved-canonical-body"


def qualifications(policy: dict, **certified: bool) -> dict[str, bool]:
    flags = policy["qualification_flags"]
    if set(certified) - set(flags) or any(type(value) is not bool for value in certified.values()):
        raise ValueError("Unexpected ANGLE v3 qualification assertion")
    return dict.fromkeys(flags, False) | certified


def _body_record(prepared: PreparedSlot, source: dict, encoder: Sequence[GateEvent], limit: int) -> dict:
    if type(limit) is not int or not 0 < limit <= 250_000 or not 0 < 2 * len(encoder) + 1 <= limit:
        raise ValueError("Canonical body exceeds the registered full event cap")
    encoded = static_body(tape_rows(encoder))
    body = (*encoded, GateEvent("X", (22,)), *reversed(encoded))
    encoded_rows, body_rows = tape_rows(encoded), tape_rows(body)
    member = member_rows(_wrapped(prepared, body))
    costs = gate_counts(body)
    return {
        "schema": BODY_SCHEMA,
        "encoder": encoded_rows,
        "body": body_rows,
        "member": member,
        "event_limit": limit,
        "encoder_cost": gate_counts(encoded)["charged"],
        "complete_body_cost": costs["charged"],
        "counts": costs,
        "endpoint_cases": 2 * len(prepared.slot.physical_to_folded),
        "attribution": {
            "encoder": circuit_attribution(source, encoded_rows, "canonical_encoder"),
            "body": circuit_attribution(source, body_rows, "canonical_body"),
            "member": circuit_attribution(source, member, "wrapped_canonical_member", wrapped=True),
        },
    }


def save_body(
    prepared: PreparedSlot, source: dict, encoder: Sequence[GateEvent], output: Path, limit: int
) -> dict:
    """Save the actual encoder and its literal wrapped inverse construction."""
    record = _body_record(prepared, source, encoder, limit)
    write_json(output / "body.json", record)
    return record


def prove_body(prepared: PreparedSlot, source: dict, saved: dict, wrapper_sha256: str) -> dict:
    """Reopen the full literal body and independently verify the wrapped endpoint exchange."""
    encoder = static_body(saved["encoder"])
    expected = _body_record(prepared, source, encoder, saved["event_limit"])
    if identity(saved) != identity(expected):
        raise ValueError("Saved v3 body, wrapper composition, price or attribution changed")
    proof = verify_body(prepared, encoder, saved["body"])
    verify_wrapped_member(prepared, saved["body"], wrapper_sha256, saved_member=saved["member"])
    if (
        proof["encoder_cost"] != saved["encoder_cost"]
        or proof["complete_body_cost"] != saved["complete_body_cost"]
        or proof["endpoint_cases"] != saved["endpoint_cases"]
    ):
        raise ValueError("Independent v3 endpoint validation disagrees with the saved body ledger")
    return {
        **proof,
        "schema": "angle-v3-independent-wrapped-body",
        "source_qualified": True,
        "wrapper_sha256": wrapper_sha256,
        "wrapped_member_sha256": identity(saved["member"]),
        "saved_body_sha256": identity(saved),
    }


def _control_mask(cut: V3Cut, physical: int) -> int:
    mask = sum(1 << index for index, wire in enumerate(cut.controls) if physical & (1 << wire))
    if sum(1 << wire for index, wire in enumerate(cut.controls) if mask & (1 << index)) != physical:
        raise ValueError("Planted v3 reduction uses a wire outside the exact parity coordinates")
    return mask


def _planted_record(cut: V3Cut, step: PlantedReduction, transition: g1.G1Transition, source: dict) -> dict:
    proof = transition.record()
    operator = proof["operator_proof"]
    left, right, direction = (_control_mask(cut, mask) for mask in (step.left, step.right, step.direction))
    z = int(proof["known_witness"]["z"], 16)
    physical_relation = sum(1 << wire for i, wire in enumerate(cut.mutable) if z & (1 << i))
    if (operator["left"], operator["right"], operator["direction"]) != (
        hex(left),
        hex(right),
        hex(direction),
    ) or physical_relation != step.relation:
        raise ValueError("Saved G1 reduction departed from the frozen planted trajectory")
    return {
        "proof": proof,
        "attribution": circuit_attribution(source, tape_rows(transition.events), "planted_g1_reduction"),
    }


def _check_shape(cut: V3Cut, policy: dict) -> None:
    physical = policy["physical"]
    if (
        cut.pairs != physical["physical_addresses"]
        or len(set(cut.reference.physical_to_folded)) != physical["legal_folded_addresses"]
        or len(cut.controls) != physical["allowed_parity_coordinates"]
        or len(cut.reference.targets) != physical["active_word_bits"]
        or len(cut.reference.work) != physical["work_bits"]
        or len(cut.planes) != physical["allocated_width"]
    ):
        raise ValueError("The v3 capability no longer exercises the full physical configuration")


def _capability_shape(source: dict, policy: dict, output: Path) -> None:
    fixture = synthetic_fixture()
    paired = synthetic_two_product_fixture()
    cut = fixture.cut
    _check_shape(cut, policy)
    _check_shape(paired.cut, policy)
    expected_rank = policy["economics"]["post_selector_rank"]
    if (
        cut.rank != expected_rank
        or cut.columns != fixture.independent_columns
        or len(fixture.steps) != expected_rank
    ):
        raise ValueError("The planted trajectory lacks 94 independent initial quotient dimensions")

    left = _control_mask(cut, fixture.steps[0].left)
    caps = policy["continuation"]
    with (output / "meter.bin").open("xb") as meter_file:
        meter = Meter(
            meter_file,
            caps["max_oracle_queries_per_member_including_initialization"],
            caps["max_gf2_eliminations_per_member"],
        )
        cut = cut.tracked(meter.elimination)
        meter.query()
        one_oracle = g1.G1Oracle(cut, count_elimination=meter.elimination)
        one = g1.realize_g1(cut, one_oracle.query(left), count_elimination=meter.elimination)
        write_json(
            output / "searched-g1.json",
            envelope("g1", cut, one.after, one.events, one.record(), source, (left,)),
        )

        pair_cut, _, _ = expose_affine(paired.cut.tracked(meter.elimination))
        two_oracle = g2.G2Oracle(pair_cut)
        pair = (paired.target, *paired.left_pair)
        meter.query()
        system = two_oracle.system(*pair)
        two = g2.realize_g2(
            two_oracle, system, g2.solve_g2(system, count=meter.elimination), count=meter.elimination
        )
        write_json(
            output / "searched-g2.json",
            envelope("g2", pair_cut, two.cut, two.events, two.record(), source, pair),
        )
        write_json(
            output / "g2-joint-proof.json", g2.verify_g2_plant(two_oracle, two, count=meter.elimination)
        )

        encoder: list[GateEvent] = []
        for index, step in enumerate(fixture.steps):
            masks = tuple(_control_mask(cut, mask) for mask in (step.left, step.right, step.direction))
            realized = g1.realize_g1_known(cut, *masks, count_elimination=meter.elimination)
            write_json(
                output / "known_steps" / f"step-{index:03d}.json",
                _planted_record(cut, step, realized, source),
            )
            encoder.extend(realized.events)
            cut = realized.after
        if cut.rank or cut.mutable:
            raise ValueError("The full planted v3 trajectory did not reach the canonical cut")
        save_body(fixture.prepared, source, encoder, output, caps["max_complete_body_events"])
        write_json(
            output / "result.json",
            {
                "status": "capability_candidates_saved",
                "rank": expected_rank,
                "output_rank": cut.rank,
                "known_steps": len(fixture.steps),
                "searched_grammars": ["g1", "g2"],
                "actual_oracle_queries": meter.queries,
                "gf2_eliminations": meter.eliminations,
                "input_support_sha256": fixture.cut.support_sha256,
                "output_support_sha256": cut.support_sha256,
            },
        )


def _capability_verify(source: dict, policy: dict, staging: Path, output: Path) -> None:
    shape = staging / "production_shape"
    controls = read_json(staging / "controls" / "result.json")
    if (
        controls["status"] != "controls_pass"
        or controls["reduced_tests"]["exit_code"] != 0
        or sha256(staging / "controls" / "reduced-tests.log") != controls["reduced_tests"]["log_sha256"]
    ):
        raise ValueError("V3 capability verification lacks successful archival controls")
    fixture = synthetic_fixture()
    paired = synthetic_two_product_fixture()
    _check_shape(fixture.cut, policy)
    _check_shape(paired.cut, policy)
    rank, current = fixture.cut.rank, fixture.cut
    if rank != 94 or current.columns != fixture.independent_columns:
        raise ValueError("Independent capability verification lost the planted rank")
    solved_one = read_json(shape / "searched-g1.json")
    if solved_one["query"] != [_control_mask(current, fixture.steps[0].left)]:
        raise ValueError("Saved sparse compatibility case was solved at a different left anchor")
    reopen_transition(current, solved_one, source)

    pair_cut, _, _ = expose_affine(paired.cut)
    solved_two = read_json(shape / "searched-g2.json")
    if solved_two["query"] != [paired.target, *paired.left_pair]:
        raise ValueError("Saved two-product capability came from an unregistered system")
    oracle = g2.G2Oracle(pair_cut)
    system = oracle.system(*solved_two["query"])
    two = g2.verify_g2(oracle, system, solved_two["proof"], static_body(solved_two["events"]))
    reproduced = envelope(
        "g2", pair_cut, two.cut, two.events, two.record(), source, tuple(solved_two["query"])
    )
    if identity(reproduced) != identity(solved_two):
        raise ValueError("Independent G2 capability envelope disagrees")
    joint_proof = g2.verify_g2_plant(oracle, two)
    if identity(joint_proof) != identity(read_json(shape / "g2-joint-proof.json")):
        raise ValueError("Saved G2 joint cancellation proof disagrees")

    paths = sorted((shape / "known_steps").glob("step-*.json"))
    if len(paths) != rank or len(fixture.steps) != rank:
        raise ValueError("Independent verification did not reopen exactly 94 planted steps")
    encoder: list[GateEvent] = []
    step_hashes = []
    for index, (path, step) in enumerate(zip(paths, fixture.steps, strict=True)):
        if path.name != f"step-{index:03d}.json":
            raise ValueError("Planted step record order changed")
        saved = read_json(path)
        expected = g1.verify_g1_transition(current, saved["proof"], allow_known=True)
        if identity(saved) != identity(_planted_record(current, step, expected, source)):
            raise ValueError("Independent planted step binding or attribution changed")
        encoder.extend(expected.events)
        step_hashes.append(sha256(path))
        current = expected.after
    if current.rank or current.mutable:
        raise ValueError("Independent full trajectory failed to reach rank zero")

    saved_body = read_json(shape / "body.json")
    if tape_rows(encoder) != saved_body["encoder"]:
        raise ValueError("Reopened 94-step circuit does not match the serialized encoder")
    wrapper_sha256 = identity([(name, rows) for name, rows in saved_body["member"] if name != "writer"])
    proof = prove_body(fixture.prepared, source, saved_body, wrapper_sha256)
    if (
        proof["encoder_cost"] != 94
        or proof["complete_body_cost"] != 188
        or proof["canonical_cut_sha256"] != current.support_sha256
        or not proof["relative_baseline_is_nonconstant"]
    ):
        raise ValueError("Production-shape v3 fixture lost its literal price, replay or relative baseline")
    write_json(
        output / "result.json",
        {
            "status": "capability_pass",
            "rank": rank,
            "known_steps": len(paths),
            "searched_grammars": ["g1", "g2"],
            "g1_sha256": sha256(shape / "searched-g1.json"),
            "g2_sha256": sha256(shape / "searched-g2.json"),
            "step_sha256": step_hashes,
            "body_file_sha256": sha256(shape / "body.json"),
            "body_proof": proof,
            "qualifications": qualifications(
                policy,
                component_verified=True,
                complete_encoder_verified=True,
                portable_boolean_verified=True,
                coherent_phase_proved=True,
                source_qualified=True,
            ),
        },
    )


def _reduced_tests(output: Path) -> dict:
    # The systemd scope regressions spawn their own cgroups. The two
    # supervisor serialization/closeout tests stay inside this reservation.
    checks = (
        "tests/test_angle_low_cost_affine_v3.py",
        "tests/test_angle_low_cost_contract_v3.py",
        "tests/test_angle_low_cost_family_v3.py",
        "tests/test_angle_low_cost_g2_v3.py",
        "tests/test_angle_low_cost_member_v3.py",
        "tests/test_chem_angle_low_cost_g1_v3.py",
        "tests/test_angle_successor_supervisor.py::test_frozen_reservation_and_ordered_argv",
        "tests/test_angle_successor_supervisor.py::test_closeout_preserves_partial_artifacts_and_censors_output_overshoot",
    )

    # Pytest 9 normally makes a "current" alias for each numbered
    # tmp_path. This one local bootstrap suppresses only those aliases.
    no_current_links = """
import sys
import pytest
from _pytest import pathlib

create_alias = pathlib._force_symlink
def skip_current(root, name, target):
    if not str(name).endswith("current"):
        create_alias(root, name, target)

pathlib._force_symlink = skip_current
raise SystemExit(pytest.main(sys.argv[1:]))
"""
    log = output / "reduced-tests.log"
    with TemporaryDirectory(prefix="reduced-", dir=output) as workspace, log.open("xb") as stream:
        basetemp = Path(workspace) / "pytest-tmp"
        completed = subprocess.run(
            (
                sys.executable,
                "-c",
                no_current_links,
                "-q",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(basetemp),
                *checks,
            ),
            cwd=ROOT,
            env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if any(path.is_symlink() for path in basetemp.rglob("*")):
            raise ValueError(
                "Reduced v3 tests generated a symbolic link outside the convenience alias policy"
            )
    if completed.returncode:
        raise ValueError(f"Frozen v3 reduced tests failed; see retained {log.name}")
    return {
        "checks": checks,
        "exit_code": completed.returncode,
        "log_sha256": sha256(log),
        "temporary_fixture_scope": "monitored phase-local scratch removed after the reduced tests",
        "pytest_current_aliases": "convenience symlinks suppressed inside the test subprocess",
    }


def capability_phase(registered: dict, phase: str, staging: Path, output: Path) -> None:
    policy = load_v3_policy()
    source = registered["source"]
    if phase == "controls":
        write_json(
            output / "result.json",
            {
                "status": "controls_pass",
                "reduced_tests": _reduced_tests(output),
                "historical_controls": verify_historical_controls(ROOT),
                "reviewed_sources": reviewed_sources(ROOT),
            },
        )
    elif phase == "production_shape":
        _capability_shape(source, policy, output)
    elif phase == "independent_verification":
        _capability_verify(source, policy, staging, output)
    else:
        raise ValueError(f"Unknown ANGLE v3 capability phase: {phase}")


def _controls(fixtures: Path, policy: dict, output: Path) -> None:
    try:
        premises, lanes = bind_lanes(fixtures)
        write_json(output / "physical-premises.json", premises)
        original = lanes["original"]
        floors = [row["canonical_difference_rank_mod_constant"] for row in premises["lanes"]["original"]]
        if floors != policy["economics"]["canonical_decoder_floors"]:
            raise ValueError("Original v3 canonical rank premises changed")
        cut = archived_q22_cut(original[0], policy)
        _check_shape(cut, policy)
        control = policy["initial_screen"]["literal_control_replay"]
        if len(cut.controls) != control["anchors"]:
            raise ValueError("Archived literal control does not cover the registered 106 coordinates")
        observed = 0
        with gzip.GzipFile(output / "literal-control.jsonl.gz", mode="xb", mtime=0) as ledger:
            oracle = g1.G1Oracle(cut)
            for left in g1.g1_anchors(len(cut.controls), (1,)):
                record = oracle.query(left)
                trace(ledger, record.record())
                observed += int(record.witness is not None)
        if observed != control["expected_positive_anchors"]:
            raise ValueError("Exact 106-literal G1 negative control disagrees with archived evidence")
    except (ValueError, OSError) as error:
        write_json(output / "result.json", {"status": "intake_controls_invalid", "reason": str(error)})
        return

    write_json(
        output / "result.json",
        {
            "status": "intake_controls_pass",
            "primary_support_sha256": cut.support_sha256,
            "physical_premises_file_sha256": sha256(output / "physical-premises.json"),
            "literal_anchors": control["anchors"],
            "literal_positive_anchors": observed,
            "literal_ledger_sha256": sha256(output / "literal-control.jsonl.gz"),
            "decoder_floors": floors,
        },
    )


def _controls_result(staging: Path) -> dict:
    path = staging / CONTROLS / "result.json"
    return read_json(path) if path.is_file() else {"status": "intake_controls_censored"}


def _inputs(fixtures: Path, staging: Path) -> tuple[dict, tuple[PreparedSlot, ...]]:
    result = _controls_result(staging)
    path = staging / CONTROLS / "physical-premises.json"
    if result["status"] != "intake_controls_pass" or sha256(path) != result["physical_premises_file_sha256"]:
        raise ValueError("V3 intake did not retain its verified physical premises")
    premises, lanes = physical_inputs(fixtures, path)
    return premises, lanes["original"]


def _collect(fixtures: Path, source: dict, policy: dict, staging: Path, output: Path) -> None:
    controls = _controls_result(staging)
    if controls["status"] != "intake_controls_pass":
        write_json(output / "result.json", {"status": controls["status"], "collected": []})
        return
    _, slots = _inputs(fixtures, staging)
    indices = policy["initial_screen"]["family_prefix_intake"]["members"]
    if indices != list(range(len(slots))):
        raise ValueError("V3 intake requires all five original slots in the frozen order")
    write_json(
        output / "rules.json",
        {
            "schema": "angle-v3-frozen-family-prefix-rules",
            "lane": "original",
            "target": policy["physical"]["selector_wire"],
            "rule": policy["initial_screen"]["family_prefix_intake"]["policy"],
            "source": source,
            "slots": [{"slot": slot, "prepared": slots[slot].binding()} for slot in indices],
        },
    )
    observations = []
    for slot in indices:
        try:
            record = collect_prefix(slots[slot], policy, source, slot)
        except ValueError as error:
            record = {
                "status": "invalid_prefix",
                "lane": "original",
                "slot": slot,
                "reason": str(error),
            }
        path = output / f"slot-{slot}.json"
        write_json(path, record)
        observations.append({"slot": slot, "status": record["status"], "file_sha256": sha256(path)})
    write_json(
        output / "result.json",
        {
            "status": "prefix_collection_complete",
            "collected": observations,
            "rules_sha256": sha256(output / "rules.json"),
        },
    )


def _reopen_prefixes(fixtures: Path, source: dict, policy: dict, staging: Path, output: Path) -> None:
    controls = _controls_result(staging)
    if controls["status"] != "intake_controls_pass":
        write_json(
            output / "budget.json",
            {
                "status": controls["status"],
                "proofs": [],
                "slot_zero_ceiling": None,
            },
        )
        return
    _, slots = _inputs(fixtures, staging)
    proofs, failures = [], []
    collection = staging / COLLECTION
    result_path = collection / "result.json"
    collection_result = read_json(result_path) if result_path.is_file() else None
    if (
        collection_result is not None
        and sha256(collection / "rules.json") != collection_result["rules_sha256"]
    ):
        raise ValueError("V3 collected family prefix rule bytes changed")
    for slot, prepared in enumerate(slots):
        path = collection / f"slot-{slot}.json"
        if not path.is_file():
            failures.append({"slot": slot, "status": "missing_prefix", "censored": collection_result is None})
            continue
        raw_sha256 = sha256(path)
        record = read_json(path)
        if collection_result is not None and collection_result["collected"][slot] != {
            "slot": slot,
            "status": record["status"],
            "file_sha256": raw_sha256,
        }:
            failures.append({"slot": slot, "status": "changed_prefix_bytes"})
            continue
        if record["slot"] != slot or record["lane"] != "original":
            failures.append({"slot": slot, "status": "changed_prefix_identity"})
            continue
        if record["status"] != "collected":
            failures.append({"slot": slot, "status": record["status"], "reason": record.get("reason")})
            continue
        try:
            _, _, proof = reopen_prefix(prepared, policy, source, record)
        except (ValueError, OSError) as error:
            failures.append({"slot": slot, "status": "invalid_prefix_proof", "reason": str(error)})
            continue
        proof["prefix_file_sha256"] = raw_sha256
        write_json(output / f"proof-{slot}.json", proof)
        proofs.append(proof)
    if failures:
        failed = {row["status"] for row in failures}
        if failed == {"missing_prefix"} and collection_result is None:
            status = "fixed_prefix_collection_censored"
        elif failed == {"exact_prefix_inconsistent"}:
            status = "exact_prefix_inconsistent"
        else:
            status = "fixed_prefix_proof_blocked"
        budget = {"status": status, "slot_zero_ceiling": None, "failures": failures}
    else:
        try:
            budget = prefix_budget(policy, proofs)
        except ValueError as error:
            budget = {"status": "fixed_prefix_proof_blocked", "slot_zero_ceiling": None, "reason": str(error)}
    write_json(output / "budget.json", {**budget, "proofs": proofs})


def _budget(staging: Path) -> dict:
    path = staging / PREFIX_VERIFY / "budget.json"
    return (
        read_json(path)
        if path.is_file()
        else {
            "status": "fixed_prefix_verification_censored",
            "slot_zero_ceiling": None,
            "proofs": [],
        }
    )


def _primary_cut(fixtures: Path, policy: dict, source: dict, budget: dict, staging: Path) -> V3Cut:
    ledger = prefix_budget(policy, budget["proofs"])
    if ledger["status"] != "admitted" or any(ledger[name] != budget[name] for name in ledger):
        raise ValueError("Frozen v3 five-prefix gate changed before its consumer")
    _, slots = _inputs(fixtures, staging)
    path = staging / COLLECTION / "slot-0.json"
    proof = budget["proofs"][0]
    digest = sha256(path)
    if digest != proof["prefix_file_sha256"]:
        raise ValueError("The primary prefix no longer matches the independently verified bytes")
    cut, _, reproduced = reopen_prefix(slots[0], policy, source, read_json(path), recompute=False)
    if (
        identity({"prefix_file_sha256": digest, **reproduced}) != identity(proof)
        or cut.support_sha256 != policy["primary_cut_support_sha256"]
    ):
        raise ValueError("The v3 screened cut no longer equals the exact archived post-selector support")
    return cut


def _screen(fixtures: Path, source: dict, policy: dict, phase: str, staging: Path, output: Path) -> None:
    budget = _budget(staging)
    grammar = GRAMMAR_PHASE[phase]
    if budget["status"] != "admitted":
        write_json(
            output / "result.json",
            {
                "status": "blocked_at_prefix_gate",
                "grammar": grammar,
                "prefix_status": budget["status"],
                "queries_started": 0,
                "queries_completed": 0,
                "local_pass_candidates": 0,
                "complete_body_cost": None,
            },
        )
        return
    cut = _primary_cut(fixtures, policy, source, budget, staging)
    # The screen retains verified over-ceiling components. Eligibility is applied
    # only after the two reserved local censuses and independent tape replay.
    grammar_search(cut, grammar, source, policy, output, initial=True)


def _reopen_screen(fixtures: Path, source: dict, policy: dict, staging: Path, output: Path) -> None:
    budget = _budget(staging)
    result: dict[str, Any] = {
        "schema": "angle-v3-independently-verified-witness-screen",
        "status": budget["status"],
        "admitted": False,
        "prefix_budget": budget,
        "components": [],
        "seed_sha256": [],
        "complete_body_cost": None,
        "qualifications": qualifications(policy),
    }
    if budget["status"] != "admitted":
        write_json(output / "result.json", result)
        return

    cut = _primary_cut(fixtures, policy, source, budget, staging)
    prefix_ccx = budget["proofs"][0]["ccx"]
    ceiling = budget["slot_zero_ceiling"]
    censuses = {}
    components = []
    ranked = []
    invalid = False
    for phase, grammar in GRAMMAR_PHASE.items():
        try:
            census, candidates = reopen_census(cut, staging / phase, grammar, source)
        except (ValueError, OSError, KeyError, TypeError) as error:
            invalid = True
            censuses[grammar] = {"status": "independent_disagreement", "reason": str(error)}
            continue
        censuses[grammar] = census
        for index, row in enumerate(candidates):
            relpath = f"components/{grammar}-{index}.json"
            path = output / relpath
            write_json(path, row)
            actual_ccx, output_rank = row["counts"]["charged"], row["output_rank"]
            eligible = seed_admitted(prefix_ccx, actual_ccx, output_rank, ceiling)
            component = {
                "path": relpath,
                "grammar": grammar,
                "file_sha256": sha256(path),
                "transition_sha256": row["transition_sha256"],
                "verified": True,
                "budget_admitted": eligible,
                "actual_ccx": actual_ccx,
                "output_rank": output_rank,
                "prefix_plus_component_and_remaining_rank": prefix_ccx + actual_ccx + output_rank,
            }
            components.append(component)
            if eligible:
                ranked.append((rank_key(row), row["transition_sha256"]))

    seed_count = policy["initial_screen"]["primary_seed_limit"]
    seeds = [] if invalid else list(dict.fromkeys(digest for _, digest in sorted(ranked)))[:seed_count]
    if invalid:
        status = "independent_disagreement"
    elif seeds:
        status = "witness_screen_admitted"
    elif components:
        status = "no_budget_eligible_witness"
    elif any(census["status"] == "censored" for census in censuses.values()):
        status = "censored_no_verified_witness"
    else:
        status = "complete_no_witness"
    result.update(
        status=status,
        admitted=bool(seeds),
        censuses=censuses,
        components=components,
        seed_sha256=seeds,
        qualifications=qualifications(
            policy, component_verified=bool(components), source_qualified=bool(components)
        ),
    )
    write_json(output / "result.json", result)


def witness_phase(registered: dict, phase: str, staging: Path, output: Path) -> None:
    policy = load_v3_policy()
    source, fixtures = registered["source"], Path(registered["fixtures"])
    if phase == CONTROLS:
        _controls(fixtures, policy, output)
    elif phase == COLLECTION:
        _collect(fixtures, source, policy, staging, output)
    elif phase == PREFIX_VERIFY:
        _reopen_prefixes(fixtures, source, policy, staging, output)
    elif phase in GRAMMAR_PHASE:
        _screen(fixtures, source, policy, phase, staging, output)
    elif phase == "independent_verification":
        _reopen_screen(fixtures, source, policy, staging, output)
    else:
        raise ValueError(f"Unknown ANGLE v3 witness phase: {phase}")
