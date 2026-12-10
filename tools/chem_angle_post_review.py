"""Freeze post-review ANGLE inputs, replay recovered table evidence, and price the held tuple."""

import argparse
import hashlib
import json
import platform
import stat
import subprocess
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import numpy as np

from qcompile.chemistry.padding_completion import (
    PHYSICAL_ROWS,
    WORD_BITS,
    array_identity,
    coefficient_audit,
    complete_words,
    endpoint_audit,
    fold_words,
    support,
)
from qcompile.io import identity, read_json, sha256, write_json
from qcompile.portfolio import cost_product_ceiling
from tools.banked_chemistry import backend
from tools.chem_b128_pad_address import PADDED_ROWS, addresses
from tools.degree35_budget import (
    CURRENT_FREEZE,
    DEFAULT_MARGIN,
    ROOT,
    check_input_paths,
    pinned_inputs,
    receipt_cost,
    trusted_registration,
    unique_object,
    verify_current_freeze,
)

REVIEW_BASE = "7036b8fb57c495807b6c766a41fb0a8f03201a38"
PLAN = Path("docs/evidence/angle-post-review-20261210/review-inputs.json")
PLAN_SHA = "ab2a316232d460aacc080664a7e1281aa92ff7f4c71baed5413d36374fb66b51"
EXECUTION_SCHEMA = "angle-post-review-execution-v1"
AUDIT_MANIFEST = "quantum-postplan-synthesis-audit-2026-12-10.manifest.json"
COMPANION_ROOT = Path("docs/evidence/angle-research-20261210")
COMPANION_PLAN = COMPANION_ROOT / "frontier-companions-registration.json"
COMPANION_PLAN_SHA = "b9e1636e5bc7e2c7ce5c676b37503dcce95ea3e81a014d267a68367e9d0622aa"
RANK = Path("docs/evidence/aggregate36-20261126/chem-b128-six-cache-lifetimes-wsl.json")
PAYLOAD_PREFIXES = (
    "focused-research-investigator-2026-12-10/compiler/",
    "postplan-synthesis-2026-12-10/challenge/recovery/",
    "postplan-synthesis-2026-12-10/challenge/capacity/",
    "research-investigator-review-2026-12-10/evidence_economics/",
    "research-investigator-review-2026-12-10/circuit_bounds/",
)
PAYLOAD_FILES = {
    "quantum-postplan-findings-2026-12-10.json",
    "postplan-synthesis-2026-12-10/challenge/adjudication.json",
}
SMALL_RECOVERED = {"completion_attempt", "completion_algebra", "completion_decoded", "completion_audit"}
CLOSURE_FILES = (
    "uv.lock",
    "pyproject.toml",
    "contracts/contract.json",
    "contracts/sources.lock.json",
    "configs/release-zlib.json",
)
TABLE_ROLES = {"original_padded_npz", "completed_research_npz", "completed_official_npz"}
NATIVE_ROLES = {"official_circuits", "native_kickmix", "backend_config", "official_metric"}
COMPANION_LABELS = {"dqi": "dqi", "invsqrt": "q37"}
COMPANION_EXECUTIONS = {
    "dqi": "eddf228923fdb27a8e54ffa840d7c2a52ec5fa1446cde5bea6fcb77dcea80ea5",
    "invsqrt": "c0bd1e0acf0168aec584cf900d967e3362cd68dd84fb7532760fe73997f49e2e",
}
CHEMISTRY_OBSERVATION = COMPANION_ROOT / "b128-reference-official-bound.json"
CHEMISTRY_OBSERVATION_SHA256 = "8e9b2784c7c5b479c5a65f718f0cbd0033bef3dde3e55d89fcdf00d5eaf08901"
INPUT_GROUPS = {"table": TABLE_ROLES, "native": NATIVE_ROLES, "positive_recovery": SMALL_RECOVERED}


def review_inputs(root: Path) -> dict:
    record = trusted_registration(root / PLAN, PLAN_SHA)
    if (
        record.get("schema") != "angle-post-review-planning-inputs-v1"
        or record.get("reviewed_repository_commit") != REVIEW_BASE
    ):
        raise ValueError("Unexpected review provenance")
    pins = {item["path"]: item["sha256"] for item in record["files"]}
    pinned_inputs(root, pins)
    if any((root / item["path"]).stat().st_size != item["bytes"] for item in record["files"]):
        raise ValueError("Planning asset size differs")
    return record


def audit_intake(root: Path, extraction: Path) -> dict:
    extraction_relative = extraction.resolve().relative_to(root.resolve()).as_posix()
    plan = review_inputs(root)
    manifest_path = root / plan["basis"]["archive_manifest"]
    manifest = json.loads(manifest_path.read_bytes(), object_pairs_hook=unique_object)
    if (
        manifest.get("repository_commit") != REVIEW_BASE
        or manifest.get("schema") != "quantum-postplan-audit-manifest-v1"
    ):
        raise ValueError("Unexpected audit manifest")
    entries = {item["path"]: item for item in manifest["files"]}
    if len(entries) != len(manifest["files"]):
        raise ValueError("Duplicate manifest paths")
    check_input_paths(extraction, {name: item["sha256"] for name, item in entries.items()})
    report = next(item for item in plan["files"] if "source_archive_entry" in item)
    if entries[report["source_archive_entry"]]["sha256"] != report["source_sha256"]:
        raise ValueError("The readable report refers to a different archived original")
    keep = {}
    archive = root / plan["basis"]["archive"]
    with ZipFile(archive) as source:
        infos = source.infolist()
        names = {item.filename for item in infos}
        if len(infos) != len(names) or names != {*entries, AUDIT_MANIFEST}:
            raise ValueError("The ZIP file list differs from the payload manifest")
        if source.read(AUDIT_MANIFEST) != manifest_path.read_bytes():
            raise ValueError("Embedded audit manifest differs")
        for info in infos:
            if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError("Audit payload contains a directory or link entry")
            if info.filename == AUDIT_MANIFEST:
                continue
            entry = entries[info.filename]
            if info.file_size != entry["bytes"]:
                raise ValueError(f"Unexpected payload size: {info.filename}")
            raw = source.read(info)
            if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise ValueError(f"Unexpected payload bytes: {info.filename}")
            if info.filename in PAYLOAD_FILES or info.filename.startswith(PAYLOAD_PREFIXES):
                keep[info.filename] = raw
    extraction.mkdir(parents=True, exist_ok=False)
    for name, raw in keep.items():
        target = extraction / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    return {
        "schema": "angle-post-review-intake-v1",
        "reviewed_commit": REVIEW_BASE,
        "review_inputs_sha256": PLAN_SHA,
        "archive_sha256": sha256(archive),
        "manifest_sha256": sha256(manifest_path),
        "verified_zip_entries": len(infos),
        "selected_fixture_root": extraction_relative,
        "selected_fixtures": {name: entries[name]["sha256"] for name in sorted(keep)},
        "original_report_sha256": report["source_sha256"],
        "implementation_state": "implemented",
        "outcome": "completed",
        "evidence_level": "artifact_inventory",
        "promotion_eligible": False,
    }


def recovered_inputs(root: Path, origin: Path, retained: Path | None = None) -> dict:
    if retained is not None:
        retained.resolve().relative_to(root.resolve())
    records = {}
    for item in review_inputs(root)["missing_primary_inputs"]:
        role, relative, expected = (
            item[key] for key in ("role", "original_repository_path", "expected_sha256")
        )
        check_input_paths(origin, {relative: expected})
        candidate = origin / relative
        observed = sha256(candidate) if candidate.is_file() else None
        row = {
            "original_repository_path": relative,
            "expected_sha256": expected,
            "observed_sha256": observed,
            "outcome": "recovered_exact"
            if observed == expected
            else "missing"
            if observed is None
            else "mismatch",
        }
        if observed == expected and retained is not None and role in SMALL_RECOVERED:
            saved = retained / f"{role}.json"
            saved.parent.mkdir(parents=True, exist_ok=True)
            if saved.exists():
                if sha256(saved) != expected:
                    raise ValueError(f"Existing recovery differs: {role}")
            else:
                with saved.open("xb") as stream:
                    stream.write(candidate.read_bytes())
            row["retained_copy"] = saved.resolve().relative_to(root.resolve()).as_posix()
        records[role] = row
    return records


def source_closure(root: Path) -> dict[str, str]:
    files = [root / name for name in CLOSURE_FILES]
    files.extend(path for prefix in ("src/qcompile", "tools") for path in (root / prefix).rglob("*.py"))
    pins = {path.relative_to(root).as_posix(): sha256(path) for path in sorted(files)}
    check_input_paths(root, pins)
    return pins


def revision(root: Path, *args: str) -> str:
    return subprocess.check_output(("git", *args), cwd=root, text=True).strip()


def freeze_execution(root: Path, intake: Path, intake_sha: str) -> dict:
    intake_record = trusted_registration(intake, intake_sha)
    if intake_record["review_inputs_sha256"] != PLAN_SHA:
        raise ValueError("The intake belongs to a different review")
    reviewed = revision(root, "merge-base", REVIEW_BASE, "HEAD")
    if reviewed != REVIEW_BASE:
        raise ValueError("The execution revision does not descend from review")
    origin = recovered_inputs(root, root)
    sources = source_closure(root)
    official = (
        read_json(root / "vendor/backend.json")
        if origin["backend_config"]["outcome"] == "recovered_exact"
        else {}
    )
    companions = measured_companions(root)
    inputs = {group: {role: origin[role] for role in sorted(roles)} for group, roles in INPUT_GROUPS.items()}
    return {
        "schema": EXECUTION_SCHEMA,
        "reviewed_commit": REVIEW_BASE,
        "execution_commit": revision(root, "rev-parse", "HEAD"),
        "reviewed_to_execution_changes": revision(
            root, "diff", "--name-only", REVIEW_BASE, "HEAD"
        ).splitlines(),
        "intake": {"path": intake.resolve().relative_to(root.resolve()).as_posix(), "sha256": intake_sha},
        "source_files": sources,
        "source_closure_sha256": identity(sources),
        "inputs_by_stage": inputs,
        "companion_registration_sha256": COMPANION_PLAN_SHA,
        "companion_observations": companions,
        "backend_auxiliary_inventory": {
            key: official.get(key) for key in ("kickmix_files", "verifiers_files")
        },
        "environments": {
            "host_platform": platform.platform(),
            "python": platform.python_version(),
            "native": "Ubuntu-Quantum-E / Python 3.13",
        },
        "limits": {
            "recovery_relations_per_slot": 4096,
            "recovery_slots_per_table": 5,
            "tables": 2,
            "changed_writer_schedules_per_table": 4,
            "threads": 1,
            "wall_seconds": 1800,
            "output_bytes": 64 * 2**20,
        },
        "stage_blockers": {
            group: [role for role, record in items.items() if record["outcome"] != "recovered_exact"]
            for group, items in inputs.items()
        },
        "implementation_state": "implemented",
        "outcome": "completed",
        "evidence_level": "registration",
        "promotion_eligible": False,
    }


def verify_execution(root: Path, plan_path: Path, expected_sha: str, stage: str) -> dict:
    plan = trusted_registration(plan_path, expected_sha)
    groups = {"portable": (), "table": ("table", "positive_recovery"), "native": ("table", "native")}
    if (
        plan.get("schema") != EXECUTION_SCHEMA
        or stage not in groups
        or plan["reviewed_commit"] != REVIEW_BASE
    ):
        raise ValueError("Unsupported post-review execution schema or stage")
    current = source_closure(root)
    if current != plan["source_files"] or identity(current) != plan["source_closure_sha256"]:
        raise ValueError("Execution dependency closure changed")
    if revision(root, "rev-parse", "HEAD") != plan["execution_commit"]:
        raise ValueError("Execution commit changed")
    intake = plan["intake"]
    pinned_inputs(root, {intake["path"]: intake["sha256"]})
    if (
        plan["companion_registration_sha256"] != COMPANION_PLAN_SHA
        or measured_companions(root) != plan["companion_observations"]
    ):
        raise ValueError("Measured companion identities changed")
    trusted_inputs = {item["role"]: item for item in review_inputs(root)["missing_primary_inputs"]}
    for group in groups[stage]:
        items = plan["inputs_by_stage"][group]
        if set(items) != INPUT_GROUPS[group]:
            raise ValueError(f"{stage} registration lacks required {group} inputs")
        for role, record in items.items():
            pinned = trusted_inputs[role]
            for field in ("original_repository_path", "expected_sha256"):
                if record[field] != pinned[field]:
                    raise ValueError(f"{stage} registration changed the historical {role} pin")
            if record["outcome"] != "recovered_exact":
                raise FileNotFoundError(f"{stage} is blocked by {role}")
            pinned_inputs(root, {record["original_repository_path"]: record["expected_sha256"]})
    return plan


def measured_companions(root: Path) -> dict:
    plan = trusted_registration(root / COMPANION_PLAN, COMPANION_PLAN_SHA)
    observed = {}
    for task, label in COMPANION_LABELS.items():
        wrapper = root / COMPANION_ROOT / f"{label}-companion-cloud-execution.json"
        execution = trusted_registration(wrapper, COMPANION_EXECUTIONS[task])
        raw = root / COMPANION_ROOT / f"{label}-companion-cloud-raw.json"
        result = trusted_registration(raw, execution["result_sha256"])
        component = plan["components"][task]
        if (
            execution["registration_sha256"] != COMPANION_PLAN_SHA
            or execution["role"] != "development"
            or execution["component"] != task
            or execution["backend_inventory_sha256"] != plan["backend_inventory_sha256"]
            or execution["circuit_sha256"] != component["circuit_sha256"]
            or result["circuit_sha256"] != component["circuit_sha256"]
            or result["verified_shots"] != component["shots"]
            or result["num_qubits"] != component["qubits"]
            or result["status"] != "PASS"
        ):
            raise ValueError(f"Incomplete or unbound measured companion: {task}")
        receipt_cost(result["score"])
        observed[task] = {
            "artifact_sha256": component["circuit_sha256"],
            "raw_sha256": sha256(raw),
            "execution_sha256": sha256(wrapper),
            "cost": result["score"],
            "coverage": component["shots"],
            "role": execution["role"],
            "backend_inventory_sha256": execution["backend_inventory_sha256"],
        }
    return observed


def directional_budget(
    baselines: dict, companions: dict, width: int, normalization: Any, fixed: Any, forward: Any, reverse: Any
) -> dict:
    """Preserve both directional means until applying the complete official model."""
    if type(width) is not int or width < 1:
        raise ValueError("Positive declared whole-task width is required")
    norm = receipt_cost(normalization)
    fixed_cost, mean_forward, mean_reverse = map(Fraction, (fixed, forward, reverse))
    if min(fixed_cost, mean_forward, mean_reverse) < 0:
        raise ValueError("Resource charges must be nonnegative")
    if set(companions) != {"dqi", "invsqrt"}:
        raise ValueError("Expected the two held companion costs")
    held_product = receipt_cost(companions["dqi"]) * receipt_cost(companions["invsqrt"])
    ceiling = cost_product_ceiling(baselines, 35)
    scale = held_product * width * norm
    total_mean = mean_forward + mean_reverse
    exact_cap = ceiling / scale - fixed_cost
    reserve_cap = (1 - DEFAULT_MARGIN) * ceiling / scale - fixed_cost
    exact_product = scale * (fixed_cost + total_mean)
    return {
        "forward": str(mean_forward),
        "reverse": str(mean_reverse),
        "directional_sum": str(total_mean),
        "sum_cap": str(exact_cap),
        "reserve_sum_cap": str(reserve_cap),
        "equal_integer_cap": exact_cap // 2,
        "reserve_equal_integer_cap": reserve_cap // 2,
        "threshold_met": exact_product <= ceiling,
        "reserve_met": exact_product <= (1 - DEFAULT_MARGIN) * ceiling,
        "cost_product": str(exact_product),
        "chemistry_cost": str(width * norm * (fixed_cost + total_mean)),
        "remaining_sum_room": str(exact_cap - total_mean),
        "whole_task_width": width,
        "normalization": str(norm),
        "fixed_non_angle_charge": str(fixed_cost),
        "source_eligible": False,
    }


def bound_budget(root: Path, forward: Any, reverse: Any) -> dict:
    plan = review_inputs(root)
    layout = plan["held_economics"]
    chemistry = trusted_registration(root / CHEMISTRY_OBSERVATION, CHEMISTRY_OBSERVATION_SHA256)
    if (
        chemistry["status"] != "PASS"
        or chemistry["verified_shots"] != 152320
        or chemistry["resources"]["qubits"] != layout["whole_task_Q"]
        or chemistry["resources"]["heuristic_toffoli"] != layout["fixed_non_ANGLE_T"]
    ):
        raise ValueError("Historical B128 chemistry observation does not match the held model")
    companions = measured_companions(root)
    baseline = verify_current_freeze(root, root / CURRENT_FREEZE.relative_to(ROOT))["baseline_costs"]
    result = directional_budget(
        baseline,
        {task: observation["cost"] for task, observation in companions.items()},
        layout["whole_task_Q"],
        chemistry["metrics"]["lambda_eff"],
        layout["fixed_non_ANGLE_T"],
        forward,
        reverse,
    )
    if result["sum_cap"] != layout["directional_sum_cap_exact"]:
        raise ValueError("Replayed prices differ from the bound exact held sum")
    return {
        "schema": "angle-post-review-held-budget-v1",
        "companion_registration_sha256": COMPANION_PLAN_SHA,
        "companions": companions,
        "chemistry_observation_sha256": CHEMISTRY_OBSERVATION_SHA256,
        **result,
    }


def replay_table(root: Path, plan_path: Path, expected_sha: str) -> dict:
    plan = verify_execution(root, plan_path, expected_sha, "table")
    verified = {
        role: root / record["original_repository_path"]
        for group in ("table", "positive_recovery")
        for role, record in plan["inputs_by_stage"][group].items()
    }
    original_path, completed_path = verified["original_padded_npz"], verified["completed_research_npz"]
    with np.load(original_path, allow_pickle=False) as archive:
        original = {key: archive[key] for key in archive.files}
    with np.load(completed_path, allow_pickle=False) as archive:
        completed = {key: archive[key] for key in archive.files}
    parent, local = addresses(compact_header=True)
    folded = parent * PADDED_ROWS + local
    raw = np.arange(PHYSICAL_ROWS, dtype=np.int64)
    borrow = (local < original["U"].shape[-1]) & (raw // PADDED_ROWS % 2 == 0)
    routed = local | (raw & PADDED_ROWS) | (parent << 8) | (borrow.astype(np.int64) << 12)
    editable = support(original["W"], original["U"], original["angle_words"], folded)
    parent_words = fold_words(original["angle_words"], folded)
    updated_words = fold_words(completed["angle_words"], folded)
    if not np.array_equal(complete_words(parent_words, editable), updated_words):
        raise ValueError("Recovered zero-weight completion does not reproduce")
    if original.keys() != completed.keys() or {
        key for key in original if array_identity(original[key]) != array_identity(completed[key])
    } != {"U", "angle_words"}:
        raise ValueError("Protected chemistry arrays changed")
    coefficients = coefficient_audit(parent_words, updated_words, editable, read_json(root / RANK))
    endpoints = endpoint_audit(original["angle_words"], completed["angle_words"], routed)
    historical = read_json(verified["completion_algebra"])
    if coefficients != historical["slot_audits"] or endpoints != historical["physical_endpoint_relations"]:
        raise ValueError(
            "Actual coefficient or physical endpoint witnesses differ from the recovered evidence"
        )
    verify_execution(root, plan_path, expected_sha, "native")
    _, _, _, _, decoder = backend()
    old = decoder.evaluate_words(
        decoder.load_inputs(original_path), original["angle_words"], original["tree_edges"], WORD_BITS
    )
    new = decoder.evaluate_words(
        decoder.load_inputs(verified["completed_official_npz"]),
        completed["angle_words"],
        completed["tree_edges"],
        WORD_BITS,
    )
    archived = read_json(verified["completion_decoded"])
    if (
        not decoder.passes_accuracy(old)
        or not decoder.passes_accuracy(new)
        or old != archived["control"]["metrics"]
        or new != archived["candidate"]["metrics"]
    ):
        raise ValueError("The pinned official decoded observations do not reproduce")
    return {
        "schema": "angle-post-review-table-replay-v1",
        "registration_sha256": expected_sha,
        "implementation_state": "implemented",
        "outcome": "completed",
        "evidence_level": "decoded_comparison",
        "promotion_eligible": False,
        "editable_rows": [asdict(item) for item in editable],
        "physical_addresses": PHYSICAL_ROWS,
        "original_table_sha256": sha256(original_path),
        "completed_table_sha256": sha256(completed_path),
        "folded_address_map": array_identity(folded),
        "routed_physical_map": array_identity(routed),
        "before_packet_words": array_identity(original["angle_words"]),
        "after_packet_words": array_identity(completed["angle_words"]),
        "coefficients": coefficients,
        "endpoint_relations": endpoints,
        "control": old,
        "completion": new,
    }


def compare_native(
    root: Path,
    plan_path: Path,
    expected_sha: str,
    original: tuple[Path, str],
    completed: tuple[Path, str],
) -> dict:
    """Compare two complete development families under the same measured companions."""
    from tools.chem_angle_frontier import measured_family

    plan = verify_execution(root, plan_path, expected_sha, "native")
    companions = measured_companions(root)
    protocol = companions["invsqrt"]["backend_inventory_sha256"]
    if companions["dqi"]["backend_inventory_sha256"] != protocol:
        raise ValueError("Measured companions use different verifier inventories")
    baselines = verify_current_freeze(root, root / CURRENT_FREEZE.relative_to(ROOT))["baseline_costs"]
    costs = {task: item["cost"] for task, item in companions.items()}
    observations = {}
    for (lane, role), (folder, receipt_sha) in zip(
        (("original", "original_padded_npz"), ("completed", "completed_research_npz")),
        (original, completed),
        strict=True,
    ):
        family = trusted_registration(folder / "family-receipt.json", receipt_sha)
        if family["factorization_sha256"] != plan["inputs_by_stage"]["table"][role]["expected_sha256"]:
            raise ValueError(f"{lane} native family differs from its registered table")
        observation = measured_family(
            folder, receipt_sha, protocol, backend_config=root / "vendor/backend.json"
        )
        raw = trusted_registration(folder / "official-verification.json", family["official_receipt_sha256"])
        resources, metrics = raw["resources"], raw["metrics"]
        price = directional_budget(
            baselines,
            costs,
            resources["qubits"],
            metrics["lambda_eff"],
            resources["heuristic_toffoli"],
            family["forward_charge"],
            family["reverse_charge"],
        )
        observations[lane] = {
            "official_score_cost": observation.cost,
            "official_submission_sha256": observation.artifact_sha256,
            "family_receipt_sha256": receipt_sha,
            "address_shots": family["address_shots"],
            "physical_addresses": family["legal_addresses"],
            "metrics": metrics,
            "serialized_members": family["members"],
            "resource_comparison": price,
            "member_width": resources["angles_qubits"],
            "whole_task_width": resources["qubits"],
            "mean_angle_forward": family["forward_charge"],
            "mean_angle_reverse": family["reverse_charge"],
            "source_eligible": False,
        }
    first, second = observations["original"], observations["completed"]
    if (
        first["physical_addresses"] != second["physical_addresses"]
        or first["address_shots"] != second["address_shots"]
    ):
        raise ValueError("Native development controls do not have matched complete coverage")
    return {
        "schema": "angle-post-review-native-comparison-v1",
        "registration_sha256": expected_sha,
        "backend_inventory_sha256": protocol,
        "observations": observations,
        "companion_registration_sha256": COMPANION_PLAN_SHA,
        "cost_delta_exact": str(
            receipt_cost(second["official_score_cost"]) - receipt_cost(first["official_score_cost"])
        ),
        "metric_deltas": {
            key: value - first["metrics"][key]
            for key, value in second["metrics"].items()
            if type(value) in (float, int)
        },
        "implementation_state": "implemented",
        "outcome": "completed",
        "evidence_level": "native_reference_comparison",
        "promotion_eligible": False,
        "scope": "complete development references with the banked XOR writer",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    intake = commands.add_parser("intake")
    intake.add_argument("extraction", type=Path)
    intake.add_argument("output", type=Path)
    recovery = commands.add_parser("recover")
    recovery.add_argument("origin", type=Path)
    recovery.add_argument("retained", type=Path)
    recovery.add_argument("output", type=Path)
    freeze = commands.add_parser("freeze")
    freeze.add_argument("intake", type=Path)
    freeze.add_argument("intake_sha256")
    freeze.add_argument("output", type=Path)
    replay = commands.add_parser("replay-table")
    replay.add_argument("registration", type=Path)
    replay.add_argument("registration_sha256")
    replay.add_argument("output", type=Path)
    comparison = commands.add_parser("compare-native")
    comparison.add_argument("registration", type=Path)
    comparison.add_argument("registration_sha256")
    for lane in ("original", "completed"):
        comparison.add_argument(lane, type=Path)
        comparison.add_argument(f"{lane}_sha256")
    comparison.add_argument("output", type=Path)
    budget = commands.add_parser("budget")
    budget.add_argument("forward")
    budget.add_argument("reverse")
    budget.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "intake":
        record = audit_intake(ROOT, args.extraction)
    elif args.action == "recover":
        record = recovered_inputs(ROOT, args.origin, args.retained)
    elif args.action == "freeze":
        record = freeze_execution(ROOT, args.intake, args.intake_sha256)
    elif args.action == "replay-table":
        record = replay_table(ROOT, args.registration, args.registration_sha256)
    elif args.action == "compare-native":
        record = compare_native(
            ROOT,
            args.registration,
            args.registration_sha256,
            (args.original, args.original_sha256),
            (args.completed, args.completed_sha256),
        )
    else:
        record = bound_budget(ROOT, args.forward, args.reverse)
    write_json(args.output, record)
    print(sha256(args.output))


if __name__ == "__main__":
    main()
