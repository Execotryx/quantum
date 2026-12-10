"""Preregister, complete and audit the pinned B128 zero-weight rows."""

import argparse
import platform
import subprocess
import sys
import tempfile
from dataclasses import asdict
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path, PurePosixPath
from time import monotonic
from typing import Any

import numpy as np

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.padding_completion import (
    FOLDED_ROWS,
    ORBITALS,
    PACKET,
    PHYSICAL_ROWS,
    SHAPE,
    WORD_BITS,
    Array,
    PaddingRejected,
    array_identity,
    coefficient_audit,
    complete_words,
    declaration,
    declaration_audit,
    endpoint_audit,
    fold_words,
    support,
)
from qcompile.errors import BlockedError, ValidationError
from qcompile.io import identity, read_json, sha256, write_json
from qcompile.official import compare_backend_inventories
from tools.banked_chemistry import backend
from tools.chem_angle_research import check_stage, verify_registration
from tools.chem_b128_pad_address import addresses
from tools.degree35_budget import CURRENT_FREEZE, CURRENT_SHA256, ROOT, pinned_inputs, trusted_registration

BASELINE = "f44a665641ca8962cac0b7382ee0900d1b82e3ce"
CONTROL = "c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca"
CHANGE = "complete-b128-zero-weight-rows"
FORMAT = "b128-padding-completion-v1"
ATOL = 1e-10
BACKEND_PATH = ROOT / "vendor/backend.json"
EVIDENCE = ROOT / "docs/evidence/aggregate36-20261126"
RANK = EVIDENCE / "chem-b128-six-cache-lifetimes-wsl.json"
ROUTER = EVIDENCE / "chem-b128-compact-header-cloud.json"
BASE_PINS = {
    CURRENT_FREEZE.relative_to(ROOT).as_posix(): CURRENT_SHA256,
    RANK.relative_to(ROOT).as_posix(): "97591d2885375f96b22b06bffcbe62c84851497b8672b2436a94f544965685f9",
    ROUTER.relative_to(ROOT).as_posix(): "95ef4529c062684ddb40417fa563b41b6bcf5cd18b503d9504d5635d0e12a795",
}
SOURCE = tuple(Path(path) for path in (
    "src/qcompile/chemistry/padding_completion.py", "src/qcompile/chemistry/representation.py",
    "src/qcompile/artifacts.py", "src/qcompile/official.py", "tools/banked_chemistry.py",
    "tools/chem_angle_research.py", "tools/chem_b128_complete_padding.py", "tools/chem_b128_pad_address.py",
    "contracts/contract.json",
    "contracts/sources.lock.json", "uv.lock",
))


def _revision() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def _source() -> dict[str, str]:
    return {path.as_posix(): sha256(ROOT / path) for path in SOURCE}


def _asset_path(name: str) -> Path:
    relative = PurePosixPath(name)
    if (relative.as_posix() != name or relative.is_absolute() or ".." in relative.parts or "\\" in name
            or ":" in name or not (ROOT / name).resolve().is_relative_to(ROOT)):
        raise ValueError("invalid padded asset path")
    return ROOT / name


def _require_asset(asset: Path) -> None:
    if not asset.is_file():
        raise FileNotFoundError(f"missing_padded_npz: {asset} requires SHA-256 {CONTROL}")
    if sha256(asset) != CONTROL:
        raise ValueError("padded NPZ SHA-256 mismatch")


def _backend_identity() -> str:
    settings = read_json(BACKEND_PATH)
    return compare_backend_inventories(settings, settings)["inventory_sha256"]


def registration(asset: Path, shared_path: Path, shared_sha256: str) -> dict[str, Any]:
    relative = asset.resolve().relative_to(ROOT).as_posix()
    _require_asset(_asset_path(relative))
    pinned_inputs(ROOT, BASE_PINS)
    return {"schema_version": 1, "format": FORMAT, "change_id": CHANGE, "reviewed_baseline": BASELINE,
            "execution_revision": _revision(), "execution_sources": _source(), "baseline_inputs": BASE_PINS,
            "asset": relative, "control_sha256": CONTROL, "backend_inventory_sha256": _backend_identity(),
            "shared_registration": {"path": shared_path.resolve().relative_to(ROOT).as_posix(),
                                    "sha256": shared_sha256},
            "layout": {"shape": list(SHAPE), "N": ORBITALS, "brot": WORD_BITS, "J": PACKET,
                       "physical_addresses": PHYSICAL_ROWS, "folded_rows": FOLDED_ROWS, "shots_per_address": 64},
            "limits": {"controls": 1, "completions": 1, "threads": 1, "decoded_comparison_atol": ATOL}}


def _preflight(plan: dict[str, Any], stage: str) -> dict[str, Any]:
    parent = plan["shared_registration"]
    reviewed = verify_registration(ROOT, _asset_path(parent["path"]), parent["sha256"])
    if (reviewed["requested_stage"] != "decoded" or reviewed["execution_inputs"]["table"] != {plan["asset"]: CONTROL}
            or any(reviewed["reviewed_baseline"]["evidence"].get(path.relative_to(ROOT).as_posix())
                   != BASE_PINS[path.relative_to(ROOT).as_posix()] for path in (RANK, ROUTER))):
        raise ValueError("the shared decoded registration must bind the exact padded asset and archived evidence")
    return check_stage(ROOT, reviewed, stage)


def _attachment(path: Path) -> dict[str, str]:
    return {"path": path.resolve().relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def _claim(receipt: dict[str, Any], name: str, path: Path, value: Any) -> None:
    write_json(path, value, replace=True)
    receipt["evidence_claims"][name] = _attachment(path)


def _raw_arrays(path: Path) -> dict[str, Array]:
    with np.load(path, allow_pickle=False) as archive:
        if len(archive.files) != len(set(archive.files)):
            raise ValueError("duplicate NPZ entries")
        return {key: archive[key] for key in archive.files}


def _bounds(slots: list[dict[str, Any]], historical: dict[str, Any]) -> dict[str, Any]:
    supports = []
    for slot in slots:
        entries = slot["coefficients"]
        ranks = [entry["candidate_legal"]["rank"] for entry in entries]
        old_bound = historical["slots"][slot["slot"]]["legal_prefix_six_cache"]
        unchanged_high_rank = sum(rank >= 18 for rank in ranks[:-1])
        capacity = 6
        incidence = (sum(ranks) + capacity - 1) // capacity
        repeat_and_mixed = min(repeats + max(incidence, 18 * (
            (max(0, unchanged_high_rank - repeats) + capacity - 1) // capacity
        )) for repeats in range(len(ranks) + 1))
        overhead = len(ranks) + old_bound["required_high_first_creations"] + old_bound["routing_gates"]
        supports.append({"slot": slot["slot"], "coefficient_rank_sum": sum(ranks),
                         "unchanged_rank_at_least_18": unchanged_high_rank, "incidence_floor": incidence,
                         "repeat_and_mixed_floor": repeat_and_mixed, "mandatory_overhead": overhead,
                         "slot_floor": overhead + repeat_and_mixed})
    return {"slots": supports, "family_floor": sum(item["slot_floor"] for item in supports),
            "scope": historical["scope"], "scope_kind": "separated_six_cache_lower_bound",
            "other_writer_basis_coding_or_native_schedule_screens": "not_evaluated"}


def _metrics(api: Any, path: Path, arrays: dict[str, Array]) -> dict[str, Any]:
    measured = api.evaluate_words(api.load_inputs(path), arrays["angle_words"], arrays["tree_edges"], WORD_BITS)
    finite = all(np.isfinite(value) for value in measured.values())
    valid = bool(finite and api.passes_accuracy(measured) and measured["lambda_eff"] > 0)
    values = {key: (value if np.isfinite(value) else None) for key, value in measured.items()}
    slack = ({"error_1": api.ERROR_1_THRESHOLD - measured["error_1"],
              "error_2": api.ERROR_2_THRESHOLD - measured["error_2"],
              "Lambda": measured["Lambda"] - api.LAMBDA_FLOOR,
              "E_gap": measured["E_gap"] - api.E_GAP_FLOOR} if finite else {})
    return {"official_numeric_pass": valid, "metrics": values, "slack": slack}


def _complete(asset: Path, output: Path, arrays: dict[str, Array], mapping: Array, routed: Array,
              receipt: dict[str, Any]) -> None:
    rows = support(arrays["W"], arrays["U"], arrays["angle_words"], mapping)
    completed = complete_words(fold_words(arrays["angle_words"], mapping), rows)[mapping]
    original_words = arrays["angle_words"]
    historical = read_json(RANK)
    slots = coefficient_audit(fold_words(original_words, mapping), fold_words(completed, mapping), rows, historical)
    endpoint_checks = endpoint_audit(original_words, completed, routed)
    algebra = {
        "slot_audits": slots, "physical_endpoint_relations": endpoint_checks,
        "scope": {"data_kind": "registered_table", "endpoint_frame": "compact_router_with_raw_child_low_and_borrow",
                  "endpoint_directions": ["previous_packet", "next_packet"], "physical_rows": len(mapping)},
        "lower_bound": {**_bounds(slots, historical),
                        "table": array_identity(fold_words(completed, mapping))},
    }
    _claim(receipt, "algebra", output / "algebra.json", algebra)

    settings, _, _, _, api = backend()
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    decoder_path = math.__file__
    pinned_decoder = Path(settings["verifiers_root"]).resolve() / "dfthcsos/scoreinfra/dfthc_math.py"
    if decoder_path is None or Path(decoder_path).resolve() != pinned_decoder:
        raise ValueError("the loaded angle decoder differs from the pinned backend")
    control = _metrics(api, asset, arrays)
    decoded = {"control": control}
    receipt["decoded"] = decoded
    if not control["official_numeric_pass"]:
        raise PaddingRejected("decoded_control_rejected")
    expected = declaration(arrays, completed, rows, math.reconstruct_u_vectors)
    research_file = output / "candidate-table.npz"
    submission_file = output / "submission.npz"
    reference = import_module("dfthcsos.scoreinfra.reference")
    submission = {name: expected[name] for name in (*reference.FACTORIZATION_KEYS, "tree_edges")}
    deterministic_npz(research_file, expected)
    deterministic_npz(submission_file, submission)
    with tempfile.TemporaryDirectory(dir=output, prefix=".repeat-") as directory:
        for path, inputs in ((research_file, expected), (submission_file, submission)):
            repeat = Path(directory) / path.name
            deterministic_npz(repeat, inputs)
            if sha256(path) != sha256(repeat):
                raise PaddingRejected("repeat_build_digest_mismatch", artifact=path.name)
    reloaded = _raw_arrays(research_file)
    ledger = declaration_audit(arrays, reloaded, expected, rows, mapping)
    if {key: array_identity(value) for key, value in _raw_arrays(submission_file).items()} != {
        key: array_identity(value) for key, value in submission.items()
    }:
        raise PaddingRejected("serialized_submission_fields_changed")
    if not np.array_equal(api.load_tree_edges(submission_file, output), expected["tree_edges"]):
        raise PaddingRejected("official_tree_differs")
    observed = _metrics(api, submission_file, reloaded)
    receipt["decoded"]["candidate"] = observed
    receipt["artifacts"] = {
        "research_npz": {"filename": research_file.name, "sha256": sha256(research_file)},
        "submission_npz": {"filename": submission_file.name, "sha256": sha256(submission_file)},
        "changed_fields": [name for name in sorted(arrays) if array_identity(arrays[name]) != array_identity(reloaded[name])],
        "array_inventory": {name: array_identity(array) for name, array in reloaded.items()},
        "changed_cells": ledger,
        "candidate_folded_table": array_identity(fold_words(completed, mapping)),
        "repeat_build_identical": True,
    }
    if not observed["official_numeric_pass"]:
        raise PaddingRejected("decoded_candidate_rejected")
    differences = {name: observed["metrics"][name] - value for name, value in control["metrics"].items()
                   if not isinstance(value, bool)}
    receipt["decoded"]["metric_differences"] = differences
    if any(abs(value) > ATOL for value in differences.values()):
        raise PaddingRejected("decoded_preservation_mismatch", differences=differences, tolerance=ATOL)
    _claim(receipt, "decoded", output / "decoded.json", decoded)
    receipt["evidence_claims"]["table"] = _attachment(research_file)
    receipt["scope"]["table_sha256"] = receipt["artifacts"]["candidate_folded_table"]["sha256"]
    receipt["slot_rank_63"] = [slot["coefficients"][-1]["candidate_full"]["rank"] for slot in slots]
    receipt["scoped_family_gate_lower_bound"] = algebra["lower_bound"]["family_floor"]
    receipt["evidence_level"] = "decoded_pass"
    receipt["diagnostic_code"] = "verified_b128_padding_table"


def qualified_handoff(receipt: dict[str, Any], artifact: Path, registration_sha256: str,
                      receipt_sha256: str, receipt_path: Path) -> dict[str, Any]:
    """Return a decoded table handoff only after checking independently pinned receipts."""
    if (sha256(receipt_path) != receipt_sha256 or read_json(receipt_path) != receipt
            or receipt.get("format") != FORMAT or receipt.get("requested_stage") != "complete"
            or receipt.get("registration_sha256") != registration_sha256
            or receipt.get("control_sha256") != CONTROL or receipt.get("outcome") != "completed"
            or receipt.get("evidence_level") != "decoded_pass"
            or receipt.get("scope", {}).get("data_kind") != "registered_table"
            or not all(receipt.get("decoded", {}).get(key, {}).get("official_numeric_pass") is True
                       for key in ("control", "candidate"))
            or "metric_differences" not in receipt["decoded"]
            or not {"table", "decoded", "algebra", "proof"} <= receipt.get("evidence_claims", {}).keys()
            or receipt.get("artifacts", {}).get("research_npz", {}).get("sha256") != sha256(artifact)):
        raise ValueError("padding decoded handoff gate not satisfied")
    return {"candidate_npz_sha256": sha256(artifact), "registration_sha256": registration_sha256,
            "decoded_receipt_sha256": receipt_sha256, "physical_rows": PHYSICAL_ROWS,
            "address_shots_required_for_native_family": PHYSICAL_ROWS * 64,
            "open_parent_tasks": ["3.8", "3.9", "3.12"], "qualification": "decoded_table"}


def run(stage: str, plan_file: Path, plan_sha256: str, output: Path, *,
        decoded_receipt: Path | None = None, decoded_receipt_sha256: str | None = None) -> int:
    try:
        plan = trusted_registration(plan_file, plan_sha256)
        if plan["format"] != FORMAT or plan.get("control_sha256") != CONTROL:
            raise ValueError("unexpected padding registration")
        asset = _asset_path(plan["asset"])
        output.mkdir(parents=True, exist_ok=False)
    except (OSError, KeyError, ValueError, ValidationError) as error:
        print(str(error), file=sys.stderr)
        return 2
    started = monotonic()
    receipt: dict[str, Any] = {"schema_version": 1, "format": FORMAT, "change_id": CHANGE,
               "registration_sha256": plan_sha256, "requested_stage": stage, "reviewed_baseline": BASELINE,
               "execution_revision": _revision(), "execution_sources": _source(), "control_sha256": CONTROL,
               "run_id": output.name, "attempt_id": output.name, "scope": {"data_kind": "registered_table"},
               "started_utc": datetime.now(timezone.utc).isoformat(), "cwd": str(Path.cwd()),
               "environment": {"python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform()},
               "command": sys.argv, "limits": plan.get("limits"), "implementation_status": "complete",
               "outcome": "running", "evidence_level": "none", "evidence_claims": {}, "blockers": [],
               "counterexamples": []}
    write_json(output / "started.json", receipt, replace=True)
    exit_code = 0
    try:
        _require_asset(asset)
        shared = plan["shared_registration"]
        if registration(asset, _asset_path(shared["path"]), shared["sha256"]) != plan:
            raise ValueError("stale registration or changed execution inputs")
        preflight = _preflight(plan, "decoded" if stage == "complete" else "table")
        write_json(output / "preflight.json", preflight, replace=True)
        receipt["preflight"] = _attachment(output / "preflight.json")
        if preflight["outcome"] != "completed":
            raise BlockedError(str(preflight["blockers"]))
        parent, local = addresses(compact_header=True)
        mapping = parent * SHAPE[1] + local
        raw = np.arange(PHYSICAL_ROWS, dtype=np.int64)
        borrow = (local < ORBITALS) & ((raw // SHAPE[1] & 1) == 0)
        routed = local | (raw & SHAPE[1]) | (parent << 8) | (borrow.astype(np.int64) << 12)
        arrays = _raw_arrays(asset)
        rows = support(arrays["W"], arrays["U"], arrays["angle_words"], mapping)
        receipt.update({"inputs": {"control_tables": {key: array_identity(value) for key, value in arrays.items()},
                                   "folded_mapping": array_identity(mapping), "endpoint_frame": array_identity(routed),
                                   "registered_backend_inventory_sha256": plan["backend_inventory_sha256"],
                                   "historical_inputs": BASE_PINS},
                        "editable_rows": [asdict(row) for row in rows]})
        receipt["diagnostic_code"] = "verified_b128_padding_support"
        receipt["evidence_level"] = "portable_algebra"
        _claim(receipt, "proof", output / "support.json",
               {"data_kind": "registered_table", "control_sha256": CONTROL, "editable_rows": receipt["editable_rows"]})
        if stage == "complete":
            _complete(asset, output, arrays, mapping, routed, receipt)
        if stage == "audit":
            if decoded_receipt is None or decoded_receipt_sha256 is None:
                raise ValueError("audit requires a decoded receipt and expected receipt SHA-256")
            try:
                receipt["handoff"] = qualified_handoff(read_json(decoded_receipt),
                    decoded_receipt.parent / "candidate-table.npz", plan_sha256, decoded_receipt_sha256, decoded_receipt)
            except (ValueError, KeyError, FileNotFoundError) as error:
                receipt.update(outcome="rejected", diagnostic_code="decoded_handoff_gate_failed",
                               counterexamples=[str(error)])
                exit_code = 5
        if not exit_code:
            receipt["outcome"] = "completed"
    except PaddingRejected as error:
        receipt.update(outcome="rejected", diagnostic_code=error.code, counterexamples=[error.witness])
    except (BlockedError, FileNotFoundError) as error:
        receipt.update(outcome="blocked", diagnostic_code="missing_padded_npz" if not asset.is_file() else
                       "missing_registered_backend_or_asset", blockers=[str(error)])
        exit_code = 3
    except (ValidationError, ValueError, KeyError) as error:
        receipt.update(outcome="rejected", diagnostic_code="invalid_registered_inputs", counterexamples=[str(error)])
        exit_code = 2
    except KeyboardInterrupt:
        receipt.update(outcome="budget_limited", diagnostic_code="interrupted")
        exit_code = 4
    except Exception as error:
        receipt.update(outcome="blocked", diagnostic_code="unexpected_execution_error",
                       blockers=[f"{type(error).__name__}: {error}"])
        exit_code = 4
    receipt.update(ended_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=monotonic() - started)
    receipt["receipt_id"] = identity(receipt)
    write_json(output / "receipt.json", receipt, replace=True)
    return exit_code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="stage", required=True)
    register = commands.add_parser("register")
    register.add_argument("asset", type=Path)
    register.add_argument("output", type=Path)
    register.add_argument("shared_registration", type=Path)
    register.add_argument("shared_registration_sha256")
    for stage in ("inspect", "complete", "audit"):
        command = commands.add_parser(stage)
        command.add_argument("registration", type=Path)
        command.add_argument("registration_sha256")
        command.add_argument("output", type=Path)
        if stage == "audit":
            command.add_argument("decoded_receipt", type=Path)
            command.add_argument("decoded_receipt_sha256")
    args = parser.parse_args()
    if args.stage == "register":
        try:
            plan = registration(args.asset, args.shared_registration, args.shared_registration_sha256)
            _preflight(plan, "table")
            write_json(args.output, plan)
        except (BlockedError, FileNotFoundError) as error:
            print(str(error), file=sys.stderr)
            return 3
        except (OSError, KeyError, ValueError, ValidationError) as error:
            print(str(error), file=sys.stderr)
            return 2
        print(sha256(args.output))
        return 0
    return run(args.stage, args.registration, args.registration_sha256, args.output,
               decoded_receipt=getattr(args, "decoded_receipt", None),
               decoded_receipt_sha256=getattr(args, "decoded_receipt_sha256", None))


if __name__ == "__main__":
    raise SystemExit(main())
