"""Run the registered, separate ANGLE relative-selector component diagnostic."""

import argparse
import platform
import sys
import time
from hashlib import sha256 as sha_bytes
from importlib.metadata import version
from pathlib import Path
from subprocess import CalledProcessError, check_output

from qcompile.chemistry.circuit_attribution import catalog_index, make_sidecar, validate_sidecar
from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.relative_selector import RelativeCut, physical_cut, solve_target
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_completion_limits import BoundedRun, require_worker
from tools.chem_angle_endpoint_budget_intake import prepared_lanes
from tools.chem_angle_writer_execution import ROOT, revision, source_closure
from tools.degree35_budget import pinned_inputs, trusted_registration

BASE = "867d731ea893f36a9575d066fcc8295bdcc8c127"
BRANCH = "codex/angle-relative-selector"
COMPARISON_COMMIT = "e076f826a58eb5774638497bd992d0eb9407b297"
EVIDENCE = "docs/evidence/angle-completion-factorial-20261211"
ROUND_PATH = f"{EVIDENCE}/round-registration.json"
COMPARISON_PATH = f"{EVIDENCE}/comparison/comparison.json"
ROUND_SHA256 = "7883ffc118be152e1abc5b6770c54d0f39ba23cf0f27b3b7888176b2dc57da2f"
COMPARISON_SHA256 = "93b20a1187a65f8f866394d6363c894ce196091fa9036d749e4c4ecd8d31d909"
CATALOG = "docs/angle-research/completion-circuit-sources.json"
REGISTRATION_SCHEMA = "angle-relative-selector-registration-v1"
MAX_TARGETS = 4
CONTROL_COUNT = 105
FEATURE_COUNT = 5566
PAIRS = 2380
MAX_EVENTS = 250_000
LIMITS = {
    "wall_seconds": 600,
    "construction_rewrite_seconds": 570,
    "cell_closeout_seconds": 30,
    "worker_process_tree_memory_bytes": 4 << 30,
    "retained_bytes": 64 << 20,
    "closeout_reserve_bytes": 1 << 20,
    "target_attempts": MAX_TARGETS,
    "feature_columns_per_target": FEATURE_COUNT,
    "physical_pairs_per_target": PAIRS,
    "matrix_columns_total": MAX_TARGETS * FEATURE_COUNT,
    "coset_attempts": 0,
    "component_schedule_attempts": MAX_TARGETS,
    "retained_tape_events": MAX_EVENTS,
}
STATUS = ("no_solution_in_grammar", "realization_blocked", "verified_component")
COMPONENT_ONLY = {
    "complete_body_cost": None,
    "complete_body_verified": False,
    "cost_within_allowance": False,
    "native_verified": False,
    "complete_family_verified": False,
    "source_qualified": False,
    "portfolio_certified": False,
    "release_verified": False,
}


def _external(path: Path) -> Path:
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT.resolve()):
        raise ValueError(f"Selector input and output artifacts must be outside source: {path}")
    return resolved


def _output_path(path: Path) -> Path:
    output = _external(path)
    if any((parent / "round.json").is_file() for parent in output.parents):
        raise ValueError("Selector evidence must not enter a primary round output directory")
    return output


def _read_committed_pin(path: Path, expected: str, supplied: str, location: str) -> dict:
    if supplied != expected:
        raise ValueError("Selector prerequisite digest is outside the frozen continuation")
    record = trusted_registration(_external(path), supplied)
    blob = check_output(("git", "show", f"{COMPARISON_COMMIT}:{location}"), cwd=ROOT)
    if sha_bytes(blob).hexdigest() != expected:
        raise ValueError("Selector prerequisite sha differs from its immutable comparison-commit blob")
    return record


def _decision_scope(comparison: dict) -> dict:
    if (
        comparison.get("schema") != "angle-completion-factorial-comparison-v1"
        or comparison.get("round_registration_sha256") != ROUND_SHA256
        or comparison.get("experiment_base_sha") != BASE
        or comparison.get("family_expansion_admitted") is not False
        or comparison.get("matched_complete_cells") != 4
    ):
        raise ValueError("Selector requires the completed, bounded negative primary decision")
    ceiling = comparison["symmetric_slot_zero_body_ceiling"]
    costs = {cell: row["complete_body_cost"] for cell, row in comparison["cells"].items()}
    if (
        ceiling != 810
        or set(costs) != set("ABCD")
        or any(type(cost) is not int or cost <= ceiling for cost in costs.values())
        or comparison["selected_body_cost"] != min(costs.values())
    ):
        raise ValueError("Selector entry requires all four matched complete bodies over the primary ceiling")
    return {
        "kind": "scoped_negative_primary_comparison",
        "comparison_commit": COMPARISON_COMMIT,
        "comparison_path": COMPARISON_PATH,
        "comparison_sha256": COMPARISON_SHA256,
        "primary_round_sha256": ROUND_SHA256,
        "primary_complete_body_costs": costs,
        "primary_slot_zero_body_ceiling": ceiling,
        "scope": "The primary tested schedules exceed their family gate. This supplies no selector cost bound.",
    }


def _target_requests(addresses: tuple[int, ...], active: tuple[int, ...]) -> dict[str, dict]:
    if addresses != FOLDED_SELECTION or len(active) != 95:
        raise ValueError("Selector requires the fixed 11 address and 95 active output coordinates")
    if len(set((*addresses, *active))) != len(addresses) + len(active) or RAW_CHILD in active:
        raise ValueError("Selector target and control inventory has overlapping ownership")
    requests = {}
    for target in active[:MAX_TARGETS]:
        controls = (*addresses, *(wire for wire in active if wire != target))
        if len(controls) != CONTROL_COUNT or 1 + len(controls) * (len(controls) + 1) // 2 != FEATURE_COUNT:
            raise ValueError("Selector controls differ from the complete registered grammar size")
        requests[str(target)] = {
            "target": target,
            "control_order": controls,
            "feature_count": FEATURE_COUNT,
            "physical_pairs": PAIRS,
        }
    return requests


def _source() -> dict:
    head = revision(ROOT, "rev-parse", "HEAD")
    if (
        head == BASE
        or revision(ROOT, "merge-base", BASE, head) != BASE
        or revision(ROOT, "symbolic-ref", "--short", "HEAD") != BRANCH
        or revision(ROOT, "status", "--porcelain", "--untracked-files=all")
    ):
        raise ValueError(
            "Selector requires clean, committed source on its isolated branch from the frozen base"
        )
    if platform.system() != "Linux" or sys.version_info[:2] != (3, 13):
        raise ValueError("Selector requires the registered Linux Python 3.13 runtime")
    files = source_closure(ROOT)
    return {
        "head": head,
        "closure_sha256": identity(files),
        "files": files,
        "dependency_lock_sha256": sha256(ROOT / "uv.lock"),
        "platform": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_sha256": sha256(Path(sys.executable).resolve()),
        "numpy": version("numpy"),
        "source_catalog_sha256": sha256(ROOT / CATALOG),
        "license_sha256": sha256(ROOT / "LICENSE"),
        "notice_sha256": sha256(ROOT / "NOTICE"),
    }


def _prepare(
    round_path: Path, round_sha: str, decision_path: Path, decision_sha: str, fixtures: Path
) -> tuple[dict, RelativeCut, dict[str, object]]:
    source = _source()
    frozen = _read_committed_pin(round_path, ROUND_SHA256, round_sha, ROUND_PATH)
    comparison = _read_committed_pin(decision_path, COMPARISON_SHA256, decision_sha, COMPARISON_PATH)
    scope = _decision_scope(comparison)
    if (
        frozen.get("schema") != "angle-completion-factorial-round-v1"
        or frozen.get("experiment_base_sha") != BASE
        or source["dependency_lock_sha256"] != frozen["source"]["dependency_lock_sha256"]
    ):
        raise ValueError("Selector prerequisite does not bind the frozen scientific and dependency baseline")
    fixtures = _external(fixtures)
    science = frozen["scientific"]
    fixture_bindings = science["fixtures"]
    pinned_inputs(fixtures, {name: row["sha256"] for name, row in fixture_bindings.items()})
    for name, row in fixture_bindings.items():
        if (fixtures / name).stat().st_size != row["bytes"]:
            raise ValueError(f"Selector fixture size differs: {name}")
    prepared = prepared_lanes(fixtures)["original"][0]
    original = science["lanes"]["original"]
    prepared.check_binding(original["binding"])
    cut = physical_cut(prepared)
    cut_record = cut.record()
    layout = original["layout"]
    requests = _target_requests(tuple(layout["address_wires"]), tuple(cut.targets))
    if (
        len(prepared.slot.physical_to_folded) != PAIRS
        or tuple(layout["output_wires"]) != tuple(cut.targets)
        or tuple(layout["work_wires"]) != cut.work
        or tuple(layout["lease_wires"]) != tuple(lease.wire for lease in prepared.leases)
        or layout["raw_child"] != RAW_CHILD
        or layout["width"] != 128
    ):
        raise ValueError("Selector cut changed the original slot-zero physical interface")
    registration = {
        "schema": REGISTRATION_SCHEMA,
        "experiment_base_sha": BASE,
        "execution_source_sha": source["head"],
        "source": source,
        "branch": BRANCH,
        "lane": "original",
        "member": 0,
        "entry": scope,
        "fixture_bindings": fixture_bindings,
        "prepared_binding": original["binding"],
        "layout": layout,
        "cut_identity_sha256": identity(cut_record),
        "target_requests": requests,
        "grammar": {
            "features": "constant, singleton controls in registered order, lexicographic unordered pairs",
            "equation": "Delta(p) = Delta(target) XOR 1 for every physical pair",
            "coset_search": False,
            "model": "static-X-CX-CCX",
            "charge": {"X": 0, "CX": 0, "CCX": 1},
        },
        "limits": LIMITS,
    }
    return registration, cut, cut_record


def _target_scope(request: dict, result: dict, *, tape: bool) -> str:
    status = result.get("status")
    if (
        not isinstance(status, str)
        or status not in STATUS
        or result.get("target") != request["target"]
        or tuple(result.get("control_order", ())) != tuple(request["control_order"])
        or result.get("feature_count") != request["feature_count"]
        or result.get("matrix_rows") != request["physical_pairs"]
        or tape != (status == "verified_component")
        or result.get("complete_body_cost") is not None
        or result.get("native_verified") is not False
    ):
        raise ValueError("Selector solver result differs from the frozen target or component proof scope")
    if status == "no_solution_in_grammar" and result.get("dual_verified") is not True:
        raise ValueError("Selector inconsistency lacks an independently checked dual")
    return status


def _sidecar(source: dict, digest: str) -> dict:
    catalog = read_json(ROOT / CATALOG)
    catalog_sha = sha256(ROOT / CATALOG)
    if catalog_sha != source["source_catalog_sha256"]:
        raise ValueError("Selector circuit catalog changed")
    credits = {
        "xag-oracle-2019": "comparison_only",
        "xag-compiler-2022": "comparison_only",
        "temporary-and-2018": "comparison_only",
        "toffoli-jones-2013": "comparison_only",
    }
    record = make_sidecar(
        circuit_sha256=digest,
        catalog_sha256=catalog_sha,
        project_commit=source["head"],
        sources=credits,
        adaptation="Project target-excluded quadratic shear and restored-polar-pivot static lowering",
    )
    index = catalog_index(catalog)
    record.update(
        credited_authors={key: index[key]["authors"] for key in credits},
        project_implementation="Execotryx/quantum",
        execution_closure_sha256=source["closure_sha256"],
        dependency_lock_sha256=source["dependency_lock_sha256"],
        solver_sha256=source["files"]["src/qcompile/chemistry/relative_selector.py"],
        compiler_sha256=source["files"]["src/qcompile/chemistry/quadratic_compiler.py"],
        license_sha256=source["license_sha256"],
        notice_sha256=source["notice_sha256"],
    )
    validate_sidecar(record, catalog, circuit_sha256=digest, catalog_sha256=catalog_sha, root=ROOT)
    return record


def _retain_verified(run: BoundedRun, name: str, path: Path, digest: str) -> None:
    data = _external(path).read_bytes()
    if sha_bytes(data).hexdigest() != digest:
        raise ValueError(f"Selector bytes changed before retention: {name}")
    run.write_bytes(name, data)


def run_probe(args: argparse.Namespace) -> dict:
    require_worker(LIMITS["worker_process_tree_memory_bytes"])
    started = time.monotonic()
    registration = trusted_registration(_external(args.registration), args.registration_sha256)
    if registration.get("schema") != REGISTRATION_SCHEMA:
        raise ValueError("Unknown selector probe registration schema")
    output = _output_path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    outcomes: list[dict] = []
    started_targets: list[int] = []
    base = {
        "schema": "angle-relative-selector-receipt-v1",
        "registration_sha256": args.registration_sha256,
        "execution_source_sha": registration["execution_source_sha"],
        "entry": registration["entry"],
        "lane": registration["lane"],
        "member": registration["member"],
        "registered_targets": [row["target"] for row in registration["target_requests"].values()],
        "started_targets": started_targets,
        "target_outcomes": outcomes,
        "probe_complete": False,
        "scope": "relative-selector component diagnostic",
        **COMPONENT_ONLY,
    }
    reserve = LIMITS["closeout_reserve_bytes"]
    run = BoundedRun(
        path=output,
        name="relative-selector",
        digest=args.registration_sha256,
        limits=LIMITS,
        started=started,
        seconds=LIMITS["wall_seconds"],
        body_bytes=LIMITS["retained_bytes"] - reserve,
        final_bytes=reserve,
        receipt_base=base,
    )
    with run.supervise():
        try:
            _retain_verified(run, "registration.json", args.registration, args.registration_sha256)
            _retain_verified(run, "primary-round.json", args.round, ROUND_SHA256)
            _retain_verified(run, "primary-comparison.json", args.comparison, COMPARISON_SHA256)
            current, cut, cut_record = _prepare(
                args.round, args.round_sha256, args.comparison, args.comparison_sha256, args.fixture_root
            )
            if identity(current) != identity(registration):
                raise ValueError(
                    "Current selector inputs differ from the independently digested registration"
                )
        except (OSError, ValueError, CalledProcessError) as error:
            run.finish({"status": "source_mismatch", "failure": f"{type(error).__name__}: {error}"})
        else:
            run.write_json("physical-cut.json.gz", cut_record, compressed=True)
            total_events = 0
            with run.phase("construction"):
                for request in current["target_requests"].values():
                    target = request["target"]
                    path = f"targets/{target}"
                    run.write_json(f"{path}/request.json", request)
                    started_targets.append(target)
                    result = solve_target(cut, target)
                    observation = result.record()
                    status = _target_scope(request, observation, tape=result.events is not None)
                    algebra = run.write_json(f"{path}/result.json", observation)
                    row = {"target": target, "status": status, "result_sha256": algebra}
                    if result.events is not None:
                        events = result.events
                        body = gate_counts(events)
                        if (
                            observation.get("phase_proved") is not True
                            or observation.get("body_counts") != body
                        ):
                            raise ValueError(
                                "A retained selector component must prove its static phase and cost"
                            )
                        total_events += len(events)
                        run.count("retained_tape_events", total_events)
                        digest = run.write_json(
                            f"{path}/component-tape.json.gz",
                            [[event.operation, list(event.wires)] for event in events],
                            compressed=True,
                        )
                        run.write_json(
                            f"{path}/component-tape.sources.json", _sidecar(current["source"], digest)
                        )
                        row.update(component_tape_sha256=digest, component_charge=body["charged"])
                    outcomes.append(row)
            if identity(_source()) != identity(current["source"]):
                raise ValueError("Selector execution source changed before closeout")
            run.finish({"status": "complete_verified", "probe_complete": True, "target_outcomes": outcomes})
    if run.result is None:
        raise RuntimeError("Selector worker exited without a terminal receipt")
    return run.result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser(
        "register", help="Freeze the isolated selector source and target inventory"
    )
    execute = commands.add_parser("run", help="Execute one independently digested selector registration")
    for command in (register, execute):
        command.add_argument("round", type=Path)
        command.add_argument("round_sha256")
        command.add_argument("comparison", type=Path)
        command.add_argument("comparison_sha256")
        command.add_argument("registration", type=Path)
        command.add_argument("--fixture-root", required=True, type=Path)
    execute.add_argument("registration_sha256")
    execute.add_argument("output", type=Path, help="New external selector evidence directory")
    args = parser.parse_args()
    if args.command == "register":
        record, _, _ = _prepare(
            args.round, args.round_sha256, args.comparison, args.comparison_sha256, args.fixture_root
        )
        write_json(_external(args.registration), record)
    else:
        result = run_probe(args)
        print(result["status"], result.get("target_outcomes", []))
        if result["status"] in {"invalid", "source_mismatch"}:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
