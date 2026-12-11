"""Register, supervise and independently verify the ANGLE selector capability and member."""

import argparse
import gzip
import json
import os
import sys
from pathlib import Path

from qcompile.chemistry.circuit_attribution import catalog_index, make_sidecar, validate_sidecar
from qcompile.chemistry.completion_factorial import wrapper_record
from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.writer_composition import PreparedSlot
from qcompile.io import identity, read_json, sha256, write_json
from tools import chem_angle_selector_successor as selector
from tools.chem_angle_relative_selector import CATALOG
from tools.chem_angle_successor_contract import (
    POLICY_SHA256,
    _wrapped,
    bind_lanes,
    external,
    load_policy,
    member_rows,
    pilot_gate,
    source_record,
    static_body,
    tape_rows,
    verify_wrapped_member,
)
from tools.chem_angle_successor_supervisor import reservation, supervise
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import ROOT
from tools.degree35_budget import trusted_registration

MODULE = "tools.chem_angle_selector_run"
SCHEMA = "angle-selector-execution-v2"
PROOF = "verification/result.json"
PHASES = {
    "selector_capability": ("build_controls", "production_shape_synthetic", "verification"),
    "selector_member": ("construction_search", "final_schedule", "verification"),
}


def _commands(name: str, registration: Path) -> dict[str, list[str]]:
    return {
        phase: [sys.executable, "-m", MODULE, "_phase", str(registration), phase] for phase in PHASES[name]
    }


def _verified_capability(path: Path, digest: str, source: dict) -> dict:
    run = external(path)
    final = trusted_registration(run / "final.json", digest)
    if final["status"] != "completed" or final["reservation_name"] != "selector_capability":
        raise ValueError("The original pilot requires the completed selector capability reservation")
    index = trusted_registration(run / "manifest.json", final["manifest_sha256"])
    registration = trusted_registration(run / "registration.json", index["registration.json"]["sha256"])
    proof = trusted_registration(run / PROOF, index[PROOF]["sha256"])
    if (
        registration["schema"] != SCHEMA
        or registration["source"] != source
        or registration["policy_sha256"] != POLICY_SHA256
        or proof["status"] != "capability_pass"
        or proof["payload_layers"] != 94
    ):
        raise ValueError("Selector capability did not pass under the original pilot source and policy")
    return {"path": str(run), "sha256": digest, "proof_sha256": index[PROOF]["sha256"]}


def _register(args: argparse.Namespace) -> str:
    name = args.reservation
    output = external(args.output)
    path = external(args.registration)
    if output.exists() or path.is_relative_to(output):
        raise ValueError("Selector registration needs an unused output path and a separate registration file")
    policy = load_policy()
    source = source_record(args.base, policy["selector"]["branch"])
    prior = fixtures = None
    if name == "selector_member":
        if not (args.capability and args.capability_sha256 and args.fixtures):
            raise ValueError("The original pilot needs its exact fixtures and verified capability")
        prior = _verified_capability(args.capability, args.capability_sha256, source)
        fixtures = str(external(args.fixtures))
    elif args.capability or args.capability_sha256 or args.fixtures:
        raise ValueError("The capability uses only registered synthetic and committed historical controls")
    record = {
        "schema": SCHEMA,
        "policy_sha256": POLICY_SHA256,
        "reservation_name": name,
        "reservation": reservation(ROOT, name),
        "phase_commands": _commands(name, path),
        "output": str(output),
        "source": source,
        "fixtures": fixtures,
        "capability": prior,
        "route": "selector",
        "lane": "original" if fixtures else "synthetic",
        "slot": 0,
        "settings": policy["selector"],
        "encoder_ceiling": policy["economics"]["canonical"]["slot_zero_encoder_ceiling"],
    }
    write_json(path, record)
    return sha256(path)


def _execute(path: Path, digest: str) -> dict:
    path = external(path)
    registered = trusted_registration(path, digest)
    policy = load_policy()
    source = source_record(registered["source"]["successor_base_sha"], policy["selector"]["branch"])
    if (
        registered["schema"] != SCHEMA
        or registered["source"] != source
        or registered["settings"] != policy["selector"]
        or registered["encoder_ceiling"] != policy["economics"]["canonical"]["slot_zero_encoder_ceiling"]
        or registered["slot"] != 0
    ):
        raise ValueError("Selector registration differs from the frozen source, slot or policy")
    name = registered["reservation_name"]
    if name == "selector_member":
        prior = registered["capability"]
        if (
            not registered["fixtures"]
            or registered["lane"] != "original"
            or prior != _verified_capability(Path(prior["path"]), prior["sha256"], source)
        ):
            raise ValueError("Selector pilot capability or original fixture binding changed")
    elif registered["lane"] != "synthetic" or registered["fixtures"] is not None:
        raise ValueError("Selector capability is restricted to its own synthetic input")
    return supervise(
        ROOT,
        path,
        digest,
        name,
        Path(registered["output"]),
        _commands(name, path),
        environment={"QCOMPILE_SELECTOR_REGISTRATION_SHA256": digest},
    )


def _attribution(source: dict, tape_digest: str, *, wrapped: bool) -> dict:
    catalog_path = ROOT / CATALOG
    catalog = read_json(catalog_path)
    catalog_sha = sha256(catalog_path)
    if catalog_sha != source["catalog_sha256"]:
        raise ValueError("Selector source catalog changed")
    scopes: dict[str, str] = dict.fromkeys(
        ("xag-oracle-2019", "xag-compiler-2022", "temporary-and-2018", "toffoli-jones-2013"),
        "comparison_only",
    )
    if wrapped:
        scopes.update({"temporary-and-2018": "method_adapted", "toffoli-jones-2013": "method_adapted"})
    record = make_sidecar(
        circuit_sha256=tape_digest,
        catalog_sha256=catalog_sha,
        project_commit=source["execution_source_sha"],
        sources=scopes,
        adaptation="Project target-excluded quadratic encoder, invariant payload and literal inverse",
    )
    index = catalog_index(catalog)
    record.update(
        credited_authors={key: index[key]["authors"] for key in scopes},
        project_implementation="Execotryx/quantum",
        execution_closure_sha256=source["closure_sha256"],
        dependency_lock_sha256=source["uv_lock_sha256"],
        license_sha256=source["license_sha256"],
        notice_sha256=source["notice_sha256"],
    )
    validate_sidecar(record, catalog, circuit_sha256=tape_digest, catalog_sha256=catalog_sha, root=ROOT)
    return record


def _prepared(registered: dict) -> tuple[PreparedSlot, dict | None]:
    if registered["lane"] == "synthetic":
        return selector.synthetic_slot(), None
    ledger, lanes = bind_lanes(Path(registered["fixtures"]))
    return lanes["original"][0], ledger


def _search(registered: dict, output: Path, *, synthetic: bool) -> None:
    prepared, premises = _prepared(registered)
    if premises is not None:
        write_json(output / "physical-premises.json", premises)
    pin = None if synthetic else selector.historical_selector(ROOT)
    with gzip.GzipFile(output / "attempts.jsonl.gz", mode="xb", mtime=0) as attempts:

        def retain(name: str, record: dict) -> None:
            if "gates" in record:
                digest = identity(record["gates"])
                if digest != record["component"]["ordered_tape_sha256"]:
                    raise ValueError("Selector accepted component tape differs from its proof")
                record = {**record, "attribution": _attribution(registered["source"], digest, wrapped=False)}
            row = json.dumps([name, record], sort_keys=True, separators=(",", ":"), allow_nan=False)
            attempts.write(row.encode() + b"\n")
            attempts.flush()

        try:
            result = selector.search_payload(
                prepared,
                load_policy(),
                encoder_ceiling=registered["encoder_ceiling"],
                selector_pin=pin,
                retain=retain,
            )
        except selector.SelectorResourceLimit as error:
            write_json(
                output / "search.json",
                {
                    "status": "resource_censored",
                    "reason": str(error),
                    "complete_body_cost": None,
                },
            )
            return
    write_json(output / "search.json", result.record())
    if result.encoder is not None:
        write_json(output / "encoder.json", tape_rows(result.encoder))


def _schedule(registered: dict, search: Path, output: Path) -> None:
    path = search / "encoder.json"
    if not path.is_file():
        return
    prepared, _ = _prepared(registered)
    encoder = static_body(read_json(path))
    target = registered["settings"]["selector_wire"]
    rows = tape_rows(encoder) + [["X", [target]]] + tape_rows(tuple(reversed(encoder)))
    if len(rows) > registered["settings"]["complete_body_event_cap"]:
        raise ValueError("Complete selector body exceeded the registered event cap")
    write_json(output / "body.json", rows)
    member = _wrapped(prepared, static_body(rows))
    write_json(output / "member.json", member_rows(member))
    for tape, wrapped in (("body", False), ("member", True)):
        write_json(
            output / f"{tape}-attribution.json",
            _attribution(
                registered["source"],
                sha256(output / f"{tape}.json"),
                wrapped=wrapped,
            ),
        )


def _verify(registered: dict, search: Path, schedule: Path, output: Path) -> None:
    synthetic = registered["lane"] == "synthetic"
    record = read_json(search / "search.json")
    result = {
        "schema": "angle-selector-run-result-v2",
        "lane": registered["lane"],
        "slot": registered["slot"],
        "search_sha256": sha256(search / "search.json"),
        "attempts_sha256": sha256(search / "attempts.jsonl.gz"),
        "portable_boolean_verified": False,
        "coherent_phase_proved": False,
        "native_verified": False,
        "complete_family_verified": False,
        "cost_within_allowance": False,
        "source_qualified": False,
        "portfolio_certified": False,
        "release_verified": False,
        "complete_body_cost": None,
        "status": record["status"],
    }
    if (schedule / "body.json").is_file():
        prepared, premises = _prepared(registered)
        encoder = static_body(read_json(search / "encoder.json"))
        rows = read_json(schedule / "body.json")
        proof = selector.verify_body(prepared, encoder, rows)
        if synthetic and record["depth"] != 94:
            raise ValueError("Production-shape capability did not traverse all 94 payload layers")
        wrapper = (
            wrapper_record(prepared, route_b128)
            if premises is None
            else premises["lanes"]["original"][0]["wrapper"]
        )
        verify_wrapped_member(
            prepared,
            rows,
            str(wrapper["ordered_stage_sha256"]),
            saved_member=read_json(schedule / "member.json"),
        )
        for tape, wrapped in (("body", False), ("member", True)):
            path = schedule / f"{tape}.json"
            if read_json(schedule / f"{tape}-attribution.json") != _attribution(
                registered["source"], sha256(path), wrapped=wrapped
            ):
                raise ValueError("Saved selector attribution differs from actual tape and source")
        result.update(
            complete_body_cost=gate_counts(static_body(rows))["charged"],
            encoder_cost=gate_counts(encoder)["charged"],
            body_sha256=sha256(schedule / "body.json"),
            member_sha256=sha256(schedule / "member.json"),
            canonical_proof=proof,
            payload_layers=record["depth"],
            portable_boolean_verified=True,
            coherent_phase_proved=True,
            source_qualified=True,
            status="capability_pass" if synthetic else "member_verified",
        )
    if not synthetic:
        result["pilot_gate"] = pilot_gate(
            load_policy(),
            "selector",
            body=result["complete_body_cost"],
            encoder=result.get("encoder_cost"),
            premises=True,
        )
    write_json(output / "result.json", result)


def _phase(path: Path, phase: str) -> None:
    registered = trusted_registration(path, os.environ["QCOMPILE_SELECTOR_REGISTRATION_SHA256"])
    if phase != os.environ["QCOMPILE_SUCCESSOR_PHASE"]:
        raise ValueError("Selector phase does not match the supervised worker")
    staging = Path(os.environ["QCOMPILE_SUCCESSOR_OUTPUT"])
    output = Path(os.environ["QCOMPILE_SUCCESSOR_PHASE_OUTPUT"])
    synthetic = registered["reservation_name"] == "selector_capability"
    search = staging / ("production_shape_synthetic" if synthetic else "construction_search")
    schedule = search if synthetic else staging / "final_schedule"
    if phase == "build_controls":
        write_json(output / "historical-controls.json", selector.verify_historical_controls(ROOT))
    elif phase == "production_shape_synthetic":
        _search(registered, output, synthetic=True)
        _schedule(registered, search, output)
    elif phase == "construction_search":
        _search(registered, output, synthetic=False)
    elif phase == "final_schedule":
        _schedule(registered, search, output)
    elif phase == "verification":
        _verify(registered, search, schedule, output)
    else:
        raise ValueError(f"Unknown selector phase {phase}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    register = sub.add_parser("register")
    register.add_argument("reservation", choices=PHASES)
    register.add_argument("base")
    register.add_argument("registration", type=Path)
    register.add_argument("output", type=Path)
    register.add_argument("--fixtures", type=Path)
    register.add_argument("--capability", type=Path)
    register.add_argument("--capability-sha256")
    execute = sub.add_parser("execute")
    execute.add_argument("registration", type=Path)
    execute.add_argument("sha256")
    worker = sub.add_parser("_phase")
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
