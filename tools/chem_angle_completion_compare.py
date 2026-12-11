"""Run the registered ANGLE completion factorial on its isolated source branches."""

import argparse
from pathlib import Path

from qcompile.chemistry.circuit_attribution import catalog_index, make_sidecar, validate_sidecar
from qcompile.chemistry.completion_factorial import compose_verified_member, verify_full_table, writer_layout
from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.xag_schedule import replay_schedule, schedule_xag
from qcompile.chemistry.xag_writer import GraphLimitError, compile_completion_xag
from qcompile.errors import BlockedError, ValidationError
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_completion_limits import (
    DEFAULT_LIMITS,
    BoundedRun,
    CompletionRound,
    ExecutionStop,
    require_worker,
)
from tools.chem_angle_completion_registration import (
    CATALOG,
    CELLS,
    ROOT,
    backend_smoke,
    clean_head,
    external,
    prepare_cell,
    round_record,
    scientific_inputs,
)
from tools.chem_angle_endpoint_budget_intake import recover_intake
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import source_closure
from tools.degree35_budget import trusted_registration

VERIFICATION_FLAGS = (
    "arbitrary_output_proved",
    "complete_body_verified",
    "cost_within_allowance",
    "phase_proved",
    "native_verified",
    "complete_family_verified",
    "source_qualified",
    "portfolio_certified",
    "release_verified",
)


def _tape(events):
    return [[event.operation, list(event.wires)] for event in events]


def _attribution(registration: dict, tape_sha256: str, *, wrapped: bool) -> dict:
    catalog = read_json(ROOT / CATALOG)
    if sha256(ROOT / CATALOG) != registration["source_catalog_sha256"]:
        raise ValueError("Completion source catalog differs from the registration")
    sources = {
        "xag-oracle-2019": "comparison_only",
        "xag-compiler-2022": "comparison_only",
        "temporary-and-2018": "method_adapted" if wrapped else "comparison_only",
        "toffoli-jones-2013": "comparison_only",
    }
    sidecar = make_sidecar(
        circuit_sha256=tape_sha256,
        catalog_sha256=registration["source_catalog_sha256"],
        project_commit=registration["execution_source_sha"],
        sources=sources,
        adaptation="Project XAG static body with the existing Gidney/Jones affine wrappers"
        if wrapped
        else "Project XAG static guarded-prefix body using address-only controls",
    )
    index = catalog_index(catalog)
    sidecar["credited_authors"] = {key: index[key]["authors"] for key in sources}
    sidecar["project_backend_sha256"] = registration["backend_implementation_sha256"]
    sidecar["license_sha256"] = sha256(ROOT / "LICENSE")
    sidecar["notice_sha256"] = sha256(ROOT / "NOTICE")
    validate_sidecar(
        sidecar,
        catalog,
        circuit_sha256=tape_sha256,
        catalog_sha256=registration["source_catalog_sha256"],
        root=ROOT,
    )
    return sidecar


def _compile(args, decision, registration: dict, run: BoundedRun) -> dict:
    with run.phase("construction"):
        try:
            current, prepared, table = prepare_cell(
                args.round, args.round_sha256, args.cell, args.fixture_root, args.asset_root, decision
            )
            if identity(current) != identity(registration):
                raise ValidationError("Execution inputs differ from the independently digested registration")
        except (OSError, ValueError, BlockedError, ValidationError) as error:
            raise ExecutionStop("source_mismatch", f"{type(error).__name__}: {error}") from error
        layout = writer_layout(prepared)
        graph = compile_completion_xag(table.values, len(layout.output_wires), registration["factoring"])
        initial = graph.initial.record(table.sha256)
        canonical = graph.canonical.record(table.sha256)
        sizes = [item.descriptor() for item in (graph.initial, graph.canonical)]
        run.count("graph_nodes", max(row["unique_and_nodes"] + row["unique_xor_nodes"] for row in sizes))
        run.write_json("graph-metrics.json", sizes)
        initial_sha = run.write_json("initial-graph.json.gz", initial, compressed=True)
        canonical_sha = run.write_json("canonical-graph.json.gz", canonical, compressed=True)
        run.write_bytes("completion-table.json", table.canonical_bytes)
        run.write_json("rewrite.json", graph.rewrite)
    context = {
        "canonical_graph_sha256": canonical_sha,
        "policy": registration["policy"],
        "layout": layout.record(),
        "backend": registration["backend_implementation_sha256"],
    }
    observation = {
        "initial_graph_sha256": initial_sha,
        "canonical_graph_sha256": canonical_sha,
        "scheduler_context_sha256": identity(context),
        "shared_execution": None,
    }
    with run.phase("scheduling"):
        schedule = schedule_xag(
            graph.canonical,
            layout.address_wires,
            layout.output_wires,
            layout.work_wires,
            protected=(7,),
            charge_limit=None,
            event_limit=DEFAULT_LIMITS["retained_tape_events"],
            state_limit=DEFAULT_LIMITS["scheduler_states"],
        )
        run.count("retained_tape_events", len(schedule.events))
        ledger = schedule.record()
        run.count("scheduler_states", ledger["scheduler_states"])
        run.write_json("event-owners.json.gz", schedule.event_owners, compressed=True)
        run.write_json("factor-lifetimes.json.gz", schedule.lifetimes, compressed=True)
        observation["schedule_sha256"] = run.write_json("schedule.json.gz", ledger, compressed=True)
        if schedule.status != "complete":
            return {
                **observation,
                "status": "schedule_incomplete",
                "partial_schedule_status": schedule.status,
            }
        if len(schedule.events) != len(schedule.event_owners):
            raise ValueError("Every emitted gate needs one chronological schedule owner")
    with run.phase("verification"):
        scheduler_proof = replay_schedule(
            graph.canonical,
            schedule,
            layout.address_wires,
            layout.output_wires,
            layout.work_wires,
            protected=(7,),
        )
        proof = verify_full_table(table, layout, schedule.events)
        member = compose_verified_member(prepared, schedule.events, route_b128)
        body = gate_counts(schedule.events)
        charges = sum(event.charge for event in schedule.events)
        wrappers = gate_counts(member.events)["charged"] - charges
        if charges != schedule.charge or body["charged"] != charges or wrappers != 16:
            raise ValueError("Actual tape charge does not reconcile with the fixed writer/visit model")
        proof["scheduler_proof"] = scheduler_proof
        proof["physical_cases"] = 2 * len(prepared.slot.physical_to_folded)
        proof["allocated_width"] = member.allocation.width
        if proof["physical_cases"] != 4760 or member.allocation.width != 128:
            raise ValueError("Member falls outside the registered physical interface")
        body_sha = run.write_json("body-tape.json.gz", _tape(schedule.events), compressed=True)
        member_sha = run.write_json(
            "member-tape.json.gz",
            [[label, _tape(events)] for label, events in member.stages],
            compressed=True,
        )
        run.write_json("body-tape.sources.json", _attribution(registration, body_sha, wrapped=False))
        run.write_json("member-tape.sources.json", _attribution(registration, member_sha, wrapped=True))
        proof.update(body_tape_sha256=body_sha, member_tape_sha256=member_sha)
        proof_sha = run.write_json("proof.json", proof)
        if (
            clean_head() != registration["execution_source_sha"]
            or identity(source_closure(ROOT)) != registration["source_closure_sha256"]
        ):
            raise ValueError("Execution source changed before verification closeout")
    within = charges <= registration["body_ceiling"]
    return {
        **observation,
        "status": "complete_verified" if within else "complete_over_budget",
        "complete_body_cost": charges,
        "body_gate_counts": body,
        "peak_work": schedule.peak_clean_work,
        "fixed_wrapper_charge_per_visit": wrappers,
        "physical_cases": proof["physical_cases"],
        "proof_sha256": proof_sha,
        "body_tape_sha256": body_sha,
        "member_tape_sha256": member_sha,
        "arbitrary_output_proved": True,
        "complete_body_verified": True,
        "cost_within_allowance": within,
        "phase_proved": True,
        "phase_scope": "zero extra phase of the static X/CX/CCX body",
    }


def run_cell(args, decision) -> dict:
    require_worker()
    registration = trusted_registration(external(args.registration), args.registration_sha256)
    cell = args.cell
    if registration.get("cell") != cell or registration.get("round_registration_sha256") != args.round_sha256:
        raise ValidationError("Execution does not name the registered cell and round")
    base = {
        **registration,
        **dict.fromkeys(VERIFICATION_FLAGS, False),
        "schema": "angle-completion-factorial-receipt-v1",
        "registration_sha256": args.registration_sha256,
        "complete_body_cost": None,
    }
    output = external(args.output)
    if decision is None:
        intake = read_json(output / "intake/final.json")
        if (
            intake["status"] != "complete_verified"
            or intake["round_registration_sha256"] != args.round_sha256
        ):
            raise ValidationError("Run the shared custody check for this round before launching cells")
    with CompletionRound(output, ROOT, args.round_sha256).cell(cell, receipt_base=base) as run:
        run.write_bytes("registration.json", args.registration.read_bytes())
        try:
            report = _compile(args, decision, registration, run)
        except GraphLimitError as error:
            report = {"status": "schedule_incomplete", "failure": str(error)}
        except (OSError, ValueError, BlockedError, ValidationError) as error:
            report = {"status": "invalid", "failure": f"{type(error).__name__}: {error}"}
        run.finish({**base, **report})
    if run.result is None:
        raise RuntimeError("Completion worker exited without a terminal receipt")
    return run.result


def smoke(fixtures: Path, assets: Path) -> dict:
    """Prove the installed pair on a small coherent control and reproduce scientific input diagnostics."""
    data, _, _ = scientific_inputs(fixtures, assets)
    return {
        "schema": "angle-completion-factorial-smoke-v1",
        "outcome": "portable_backend_available",
        **backend_smoke(),
        "scientific_diagnostics": data["diagnostics"],
        "native_asset_blockers": data["backend_inventory"]["stage_blockers"]["native"],
    }


def check_intake(args) -> None:
    frozen = trusted_registration(external(args.round), args.round_sha256)
    with CompletionRound(external(args.output), ROOT, args.round_sha256).shared("intake") as run:
        run.write_bytes("round-registration.json", args.round.read_bytes())
        actual = round_record(
            frozen["round_id"], frozen["experiment_base_sha"], args.fixture_root, args.asset_root
        )
        if identity(frozen) != identity(actual):
            raise ExecutionStop("source_mismatch", "The shared intake differs from the frozen round")
        run.finish(
            {
                "status": "complete_verified",
                "scope": "scientific custody and shared source, before A–D synthesis",
                "round_id": frozen["round_id"],
                "scientific_diagnostics": frozen["scientific"]["diagnostics"],
                "complete_body_cost": None,
            }
        )


def closeout(args) -> None:
    frozen = trusted_registration(external(args.round), args.round_sha256)
    output = external(args.output)
    with CompletionRound(output, ROOT, args.round_sha256).shared("aggregate-closeout") as run:
        names = (*CELLS, "intake", "comparison")
        receipts = {}
        for name in names:
            path = output / name / "final.json"
            row = read_json(path)
            if row["round_registration_sha256"] != args.round_sha256:
                raise ExecutionStop("source_mismatch", f"Round receipt changed: {name}")
            receipts[name] = {
                "sha256": sha256(path),
                "status": row["status"],
                "complete_body_cost": row.get("complete_body_cost"),
                "resources": row["resources"],
            }
        run.write_json("primary-receipts.json", receipts)
        run.finish(
            {
                "status": "complete_verified",
                "scope": "primary bookkeeping, not a family or release result",
                "round_id": frozen["round_id"],
                "charged_seconds_before_closeout": sum(
                    row["resources"]["charged_seconds"] for row in receipts.values()
                ),
            }
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    recover = commands.add_parser("recover", help="Recover the three pinned ANGLE scientific fixtures")
    recover.add_argument("fixture_root", type=Path)
    capability = commands.add_parser("smoke", help="Demonstrate the portable backend on a control")
    capability.add_argument("output", type=Path)
    freeze = commands.add_parser("freeze", help="Freeze the merged common base and scientific inputs")
    freeze.add_argument("round_id")
    freeze.add_argument("experiment_base_sha")
    freeze.add_argument("output", type=Path)
    intake = commands.add_parser(
        "check-intake", help="Recheck the frozen round within the shared resource allowance"
    )
    final = commands.add_parser("closeout", help="Seal the primary campaign's bounded receipt inventory")
    for command in (intake, final):
        command.add_argument("round", type=Path)
        command.add_argument("round_sha256")
        command.add_argument("output", type=Path, help="Common external round output folder")
    register = commands.add_parser("register", help="Freeze this isolated cell and its treatment")
    execute = commands.add_parser("run", help="Execute a registered cell with inherited process limits")
    for command in (capability, freeze, intake, register, execute):
        command.add_argument("--fixture-root", required=True, type=Path)
        command.add_argument("--asset-root", required=True, type=Path)
    for command in (register, execute):
        command.add_argument("round", type=Path)
        command.add_argument("round_sha256")
        command.add_argument("cell", choices=CELLS)
        command.add_argument("registration", type=Path)
        command.add_argument("--decision", type=Path)
        command.add_argument("--decision-sha256")
    execute.add_argument("registration_sha256")
    execute.add_argument("output", type=Path, help="Common external round output folder")
    args = parser.parse_args()
    if args.command == "recover":
        recover_intake(ROOT, external(args.fixture_root))
    elif args.command == "smoke":
        write_json(external(args.output), smoke(args.fixture_root, args.asset_root))
    elif args.command == "freeze":
        record = round_record(args.round_id, args.experiment_base_sha, args.fixture_root, args.asset_root)
        write_json(external(args.output), record)
    elif args.command == "check-intake":
        check_intake(args)
    elif args.command == "closeout":
        closeout(args)
    else:
        if bool(args.decision) != bool(args.decision_sha256):
            parser.error("--decision and --decision-sha256 must be supplied together")
        decision = (args.decision, args.decision_sha256) if args.decision else None
        if args.command == "register":
            record, _, _ = prepare_cell(
                args.round, args.round_sha256, args.cell, args.fixture_root, args.asset_root, decision
            )
            write_json(external(args.registration), record)
        else:
            result = run_cell(args, decision)
            print(f"{result['cell']} {result['status']} {result['complete_body_cost']}")


if __name__ == "__main__":
    main()
