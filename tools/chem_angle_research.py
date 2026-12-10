"""Bind ANGLE experiments to independently pinned inputs and scoped evidence."""

import argparse
import math
import os
import platform
import secrets
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from qcompile.io import identity, positive_int, read_json, sha256, write_json
from qcompile.portfolio import is_digest
from tools.degree35_budget import (
    CURRENT_FREEZE,
    CURRENT_SHA256,
    ROOT,
    check_input_paths,
    trusted_registration,
    verify_current_freeze,
)

REVIEWED = "f44a665641ca8962cac0b7382ee0900d1b82e3ce"
FORMAT = "angle-research-v1"
STAGES = {
    "portable": ("source",),
    "table": ("source", "table"),
    "decoded": ("source", "table", "decoded"),
    "native": ("source", "native"),
    "native_fragment": ("source", "native"),
    "native_slot": ("source", "table", "native"),
    "native_family": ("source", "table", "decoded", "native"),
}
LEVELS = {
    "none", "portable_algebra", "decoded_pass", "native_fragment_pass", "native_slot_pass",
    "native_family_pass", "source_qualified", "release_verified",
}
OUTCOMES = {"planned", "running", "blocked", "rejected", "budget_limited", "completed"}
LIMITS = {"candidates", "wall_seconds", "memory_bytes", "threads", "output_bytes"}
PREPARE = "vendor/official/verifiers/dfthcsos/scoreinfra/costs_prepare.py"
DECODER = "vendor/official/verifiers/dfthcsos/verify.py"
BACKEND_CONFIG = "vendor/backend.json"
METRIC = "vendor/metric/google-quantum-ai-metric.ipynb"
KICKMIX = "vendor/official/kickmix/kickmix.so"
CONTRACT = "contracts/contract.json"


def official_angle_inputs(contract: dict) -> dict[str, str]:
    """Collect the hash-locked chemistry source closure from the current contract."""
    def sources(value):
        if isinstance(value, dict):
            path = value.get("path")
            if isinstance(path, str) and path.startswith("vendor/official/verifiers/dfthcsos/"):
                yield path, value["sha256"]
            for child in value.values():
                yield from sources(child)
        elif isinstance(value, list):
            for child in value:
                yield from sources(child)

    return dict(sources(contract))


def revision(root: Path) -> str:
    return subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=root, text=True).strip()


def verify_registration(root: Path, path: Path, expected_sha256: str) -> dict:
    if not is_digest(expected_sha256):
        raise ValueError("An independently pinned registration SHA-256 is required")
    registration = trusted_registration(path, expected_sha256)
    reviewed = registration["reviewed_baseline"]
    current_rel = CURRENT_FREEZE.relative_to(ROOT).as_posix()
    if (registration["format"] != FORMAT or reviewed["commit"] != REVIEWED
            or reviewed["optimization_freeze"] != CURRENT_SHA256):
        raise ValueError("Incorrect ANGLE research baseline or schema")
    baseline = verify_current_freeze(root, root / current_rel)
    execution = registration["execution_inputs"]
    if execution["commit"] != revision(root):
        raise ValueError("Execution commit must match the registration")
    ancestry = subprocess.run(("git", "merge-base", "--is-ancestor", REVIEWED, execution["commit"]),
                              cwd=root, check=False, capture_output=True)
    if ancestry.returncode:
        raise ValueError("Execution revision does not descend from the reviewed baseline")
    if not {CONTRACT, "contracts/sources.lock.json", "uv.lock", "tools/chem_angle_research.py"} <= execution["source"].keys():
        raise ValueError("Execution source lacks mandatory contract or dependency pins")
    for group in ("source", "table", "decoded", "native"):
        check_input_paths(root, execution[group])
    if identity(execution["source"]) != execution["source_inventory_sha256"]:
        raise ValueError("Execution source inventory digest differs")
    original = read_json(root / current_rel)["runtime_inputs"]
    official = {item["path"]: item["sha256"] for item in
                read_json(root / "contracts/sources.lock.json")["sources"].values()}
    native = execution["native"]
    for asset, digest in ((BACKEND_CONFIG, original[BACKEND_CONFIG]), (METRIC, original[METRIC]),
                          (KICKMIX, official[KICKMIX])):
        if native.get(asset) != digest:
            raise ValueError(f"Native registration differs from the original pin: {asset}")
    official_angle = official_angle_inputs(read_json(root / CONTRACT))
    if (not {DECODER, PREPARE} <= official_angle.keys()
            or any(execution["decoded"].get(name) != digest for name, digest in official_angle.items())):
        raise ValueError("Decoded registration differs from the original verifier pins")
    companion_names = registration["companions"]
    if len(companion_names) != len(set(companion_names)) or set(companion_names) - baseline["components"].keys():
        raise ValueError("Unknown or duplicate companion observation")
    limits = registration["limits"]
    if set(limits) != LIMITS:
        raise ValueError("Incomplete search limits")
    for name in LIMITS:
        positive_int(limits[name], name)
    if registration["requested_stage"] not in STAGES:
        raise ValueError("Unknown registered stage")
    return registration


def check_stage(root: Path, registration: dict, stage: str) -> dict:
    if stage not in STAGES:
        raise ValueError("Unknown preflight stage")
    execution = registration["execution_inputs"]
    issues = []
    checked = {}
    if "native" in STAGES[stage] and platform.system() != "Linux":
        issues.append({"group": "native", "expected": "Linux", "reason": "unsupported_native_platform"})
    for group in STAGES[stage]:
        pins = execution[group]
        if not pins:
            issues.append({"group": group, "reason": "unregistered_inputs"})
        for name, digest in pins.items():
            asset = root / name
            if not asset.is_file():
                issues.append({"path": name, "expected": digest, "reason": "missing"})
            else:
                actual = sha256(asset)
                if actual == digest:
                    checked[name] = digest
                else:
                    issues.append({"path": name, "actual": actual, "expected": digest, "reason": "hash_mismatch"})
    return {"scope": {"stage": stage}, "verified_inputs": checked, "blockers": issues,
            "outcome": "blocked" if issues else "completed",
            "diagnostic_code": "missing_or_changed_inputs" if issues else "prerequisites_checked",
            "evidence_level": "none"}


def reference_registration(root: Path, asset: Path, expected_asset: str, stage: str) -> dict:
    """Freeze the original B128 banked reference before simulation."""
    if not is_digest(expected_asset) or sha256(asset) != expected_asset:
        raise ValueError("Factorization differs from the independent expected identity")
    relative = asset.resolve().relative_to(root.resolve()).as_posix()
    source_paths = (
        CONTRACT, "contracts/sources.lock.json", "uv.lock", "src/qcompile/chemistry/loaders.py",
        "src/qcompile/chemistry/representation.py", "src/qcompile/io.py", "src/qcompile/official.py",
        "tools/banked_chemistry.py", "tools/chem_angle_frontier.py", "tools/chem_angle_research.py",
        "tools/degree35_budget.py",
    )
    source = {key: sha256(root / key) for key in source_paths}
    decoded = official_angle_inputs(read_json(root / CONTRACT))
    locked = read_json(root / CURRENT_FREEZE.relative_to(ROOT))["runtime_inputs"]
    official = read_json(root / "contracts/sources.lock.json")["sources"]
    native = {BACKEND_CONFIG: locked[BACKEND_CONFIG], METRIC: locked[METRIC], KICKMIX: official["backend"]["sha256"]}
    return {
        "format": FORMAT, "reviewed_baseline": {"commit": REVIEWED, "optimization_freeze": CURRENT_SHA256},
        "execution_inputs": {"commit": revision(root), "source": source, "source_inventory_sha256": identity(source),
                             "table": {relative: expected_asset}, "decoded": decoded, "native": native},
        "companions": ["q36-retuned", "tony-dqi"], "requested_stage": stage,
        "layout": {"brot": 7, "batch": 15, "low_bits": 7}, "development_salt": secrets.token_hex(32),
        "limits": {"candidates": 1, "wall_seconds": 1800, "memory_bytes": 6 * 2**30, "threads": 1,
                   "output_bytes": 134217728},
    }


def paired_values(before: tuple[int, ...], after: tuple[int, ...], program) -> None:
    """Check both legal values for each address with the same value evaluator."""
    if len(before) != len(after) or not before:
        raise ValueError("Paired endpoint address domains differ")
    for address, (left, right) in enumerate(zip(before, after, strict=True)):
        if program(address, left) != (address, right, 0) or program(address, right) != (address, left, 0):
            raise ValueError(f"Paired endpoint mismatch at address {address}")


def check_product_repayment(rows: tuple[tuple[int, int, int, int, bool, bool], ...]) -> None:
    """Check phase repayment exponents for both X outcomes on guarded support."""
    if not rows:
        raise ValueError("No guarded product support")
    for left, right, saved_left, saved_right, guard, saved_guard in rows:
        if any(value not in (0, 1) for value in (left, right, saved_left, saved_right)):
            raise ValueError("Expected Boolean product factors")
        if guard != saved_guard or (guard and left * right != saved_left * saved_right):
            raise ValueError("Measurement phase repayment differs on legal support")


def write_attempt(directory: Path, receipt: dict) -> Path:
    """Publish the final receipt atomically inside a newly reserved directory."""
    directory.mkdir(parents=True, exist_ok=False)
    temporary = directory / ".result.json"
    final = directory / "result.json"
    write_json(temporary, receipt)
    os.replace(temporary, final)
    return final


def verify_continuation(parent: Path, expected_sha256: str, receipt: dict) -> None:
    previous = trusted_registration(parent, expected_sha256)
    if (previous["registration_sha256"] != receipt["registration_sha256"]
            or previous["run_id"] != receipt["run_id"]
            or previous["attempt_id"] == receipt["attempt_id"]
            or previous["outcome"] not in {"running", "blocked", "budget_limited"}):
        raise ValueError("Unrelated, stale, or completed attempt cannot be resumed")


def check_receipt(root: Path, record: dict, require_level: str) -> None:
    """Check typed evidence and the hashes of the records that supply it."""
    level = record["evidence_level"]
    if (require_level not in LEVELS or level not in LEVELS or record["outcome"] not in OUTCOMES
            or record["registration_sha256"] is None or not is_digest(record["registration_sha256"])):
        raise ValueError("Invalid ANGLE receipt vocabulary or registration")
    if require_level == "none":
        return
    if require_level in {"source_qualified", "release_verified"}:
        raise ValueError("Evaluate source qualification and release with the existing portfolio lineage and paired auditor")
    scope = record.get("scope", {})
    claims = record.get("evidence_claims", {})
    if (record["outcome"] != "completed" or record.get("blockers") or record.get("skipped")
            or require_level != level or not claims):
        raise ValueError("Requested evidence level has not been established")
    required = {
        "portable_algebra": {"proof"},
        "decoded_pass": {"table", "decoded"},
        "native_fragment_pass": {"members", "native", "phase"},
        "native_slot_pass": {"members", "native", "phase", "endpoint_support"},
        "native_family_pass": {"members", "native", "phase", "endpoint_support", "decoded", "resources"},
    }[level]
    if not required <= claims.keys():
        raise ValueError("Receipt is missing required evidence references")
    references = {}
    for ref in claims.values():
        if ref["path"] in references:
            raise ValueError("Evidence references must identify distinct records")
        references[ref["path"]] = ref["sha256"]
    check_input_paths(root, references)
    for name, digest in references.items():
        if sha256(root / name) != digest:
            raise ValueError(f"Evidence changed: {name}")
    if level == "decoded_pass":
        decoded = read_json(root / claims["decoded"]["path"])
        expected = record["artifacts"]
        if (scope.get("data_kind") != "registered_table"
                or not is_digest(record.get("control_sha256"))
                or not is_digest(scope.get("table_sha256"))
                or scope["table_sha256"] != expected["candidate_folded_table"]["sha256"]
                or claims["table"]["sha256"] != expected["research_npz"]["sha256"]
                or decoded != record.get("decoded")):
            raise ValueError("Decoded evidence differs from the frozen control and candidate")
        bounds = read_json(root / CONTRACT)["fields"]["chemistry.residual_bound"]["value"]
        for item in (decoded["control"], decoded["candidate"]):
            metrics = item["metrics"]
            if (item["official_numeric_pass"] is not True or metrics["gap_in_domain"] is not True
                    or not all(math.isfinite(value) for value in metrics.values())
                    or not (0 <= metrics["error_1"] <= bounds["error_1_max"])
                    or not (0 <= metrics["error_2"] <= bounds["error_2_max"])
                    or metrics["Lambda"] <= bounds["Lambda_floor"]
                    or not bounds["E_gap_floor"] < metrics["E_gap"] < 2 * metrics["Lambda"]
                    or metrics["lambda_eff"] <= 0):
                raise ValueError("Decoded evidence fails the pinned chemistry accuracy contract")
    if level in {"native_slot_pass", "native_family_pass"}:
        native = read_json(root / claims["native"]["path"])
        if (native.get("status") != "PASS" or not is_digest(scope.get("table_sha256"))
                or native.get("table_sha256") != scope["table_sha256"]
                or native.get("registration_sha256") != record["registration_sha256"]
                or native.get("paired_visits") is not True or native.get("phase_ok") is not True
                or native.get("scratch_ok") is not True or native.get("selection_ok") is not True):
            raise ValueError("Native evidence must prove both visits with clean phase, scratch and selection")
        if level == "native_family_pass":
            addresses = positive_int(scope["legal_addresses"], "legal addresses")
            if native.get("address_shots") != addresses * 64 or native.get("clean_return") is not True:
                raise ValueError("Native family coverage or clean return is incomplete")


def limit_outcome(observed: dict[str, int], limits: dict[str, int]) -> dict:
    reached = sorted(key for key, value in observed.items() if value >= limits[key])
    return {"outcome": "budget_limited" if reached else "completed", "limits_reached": reached}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    register = commands.add_parser("register-reference")
    register.add_argument("--factorization", type=Path, required=True)
    register.add_argument("--factorization-sha256", required=True)
    register.add_argument("--output", type=Path, required=True)
    preflight = commands.add_parser("preflight")
    preflight.add_argument("--registration", type=Path, required=True)
    preflight.add_argument("--expected-sha256", required=True)
    preflight.add_argument("--stage", choices=tuple(STAGES), required=True)
    preflight.add_argument("--output", type=Path, required=True)
    receipt = commands.add_parser("check-receipt")
    receipt.add_argument("path", type=Path)
    receipt.add_argument("--expected-sha256", required=True)
    receipt.add_argument("--require-level", choices=sorted(LEVELS), required=True)
    args = parser.parse_args(argv)
    if args.action == "register-reference":
        try:
            record = reference_registration(ROOT, args.factorization, args.factorization_sha256, "native_family")
            write_json(args.output, record)
        except (KeyError, ValueError, OSError) as error:
            parser.exit(2, f"{error}\n")
        print(sha256(args.output))
        return 0
    if args.action == "check-receipt":
        try:
            record = trusted_registration(args.path, args.expected_sha256)
        except (OSError, ValueError) as error:
            parser.exit(2, f"{error}\n")
        try:
            check_receipt(ROOT, record, args.require_level)
        except (KeyError, TypeError, ValueError, OSError) as error:
            parser.exit(5, f"{error}\n")
        return 0
    try:
        started = datetime.now(UTC)
        registration = verify_registration(ROOT, args.registration, args.expected_sha256)
        result = check_stage(ROOT, registration, args.stage)
        record: dict[str, Any] = {
            **result, "schema_version": 1, "change_id": "freeze-angle-research-contract",
            "registration_sha256": args.expected_sha256, "implementation_status": "complete",
            "reviewed_baseline": registration["reviewed_baseline"],
            "execution_inputs": registration["execution_inputs"], "limits": registration["limits"],
            "run_id": args.output.parent.name, "attempt_id": args.output.name,
            "evidence_claims": {}, "qualifies_for_promotion": False,
            "command": {"action": args.action, "stage": args.stage, "registration": str(args.registration)},
            "environment": {"platform": platform.platform(), "python": platform.python_version()},
            "started": started.isoformat(), "finished": datetime.now(UTC).isoformat(),
        }
        record["receipt_id"] = identity(record)
        write_attempt(args.output, record)
    except (KeyError, TypeError, ValueError, FileExistsError, FileNotFoundError) as error:
        parser.exit(2, f"{error}\n")
    except (OSError, subprocess.SubprocessError) as error:
        parser.exit(4, f"{error}\n")
    return 3 if result["outcome"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
