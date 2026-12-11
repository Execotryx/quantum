"""Freeze exact input, dependency and branch identities for the ANGLE factorial."""

import platform
import re
import sys
from importlib.metadata import version
from pathlib import Path

from qcompile.chemistry.completion_factorial import (
    completion_tables,
    verify_reference_diagnostics,
    wrapper_record,
    writer_layout,
)
from qcompile.chemistry.xag_schedule import replay_schedule, schedule_xag
from qcompile.chemistry.xag_writer import compile_completion_xag
from qcompile.errors import ValidationError
from qcompile.io import identity, sha256
from tools.chem_angle_completion_limits import DEFAULT_LIMITS
from tools.chem_angle_endpoint_budget_intake import prepared_lanes, verify_review
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import ROOT, _inventory, revision, source_closure
from tools.degree35_budget import pinned_inputs, trusted_registration

PLAN = "74737ba1e21901b5962027ae0874d3895abeb107"
PLANNING_MAIN = "2e29752ad93772c6edcab675107f1004a489b264"
REVIEWED = "bfd82080a7404b5183b2a9109f23818353364ce8"
REVIEW = Path("docs/evidence/angle-completion-factorial-review-20261211")
REVIEW_SHA = "1e61df1c8ff8692600318c2ff183eb1bd45964bd5e4f67127ec8866b8093421a"
CONTRACT = Path("docs/angle-research/completion-factorial-contract.md")
CATALOG = Path("docs/angle-research/completion-circuit-sources.json")
BACKEND = (
    "src/qcompile/chemistry/xag_writer.py",
    "src/qcompile/chemistry/xag_schedule.py",
)
CELLS = {
    "A": ("zero", "shannon", "codex/angle-completion-a-zero-shannon"),
    "B": ("alternate", "shannon", "codex/angle-completion-b-alternate-shannon"),
    "C": ("zero", "positive-davio", "codex/angle-completion-c-zero-davio"),
    "D": ("alternate", "positive-davio", "codex/angle-completion-d-alternate-davio"),
}
SEED = 20261211
POLICY = {
    "backend": "project completion XAG with distributed top guards",
    "scheduler": "shared lower-monomial prefix traversal",
    "cofactor_bit_order": list(range(10)),
    "top_bit": 10,
    "gates": ["X", "CX", "CCX"],
    "body_charges": {"X": 0, "CX": 0, "CCX": 1},
    "threads": 1,
    "workers": 1,
    "seed": SEED,
    "limits": DEFAULT_LIMITS,
}


def external(path: Path) -> Path:
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT.resolve()):
        raise ValueError(f"ANGLE inputs, registrations and outputs must be outside source: {path}")
    return resolved


def clean_head() -> str:
    head = revision(ROOT, "rev-parse", "HEAD")
    if revision(ROOT, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Completion experiments require clean committed source")
    if revision(ROOT, "merge-base", PLAN, head) != PLAN:
        raise ValueError("Completion execution does not contain the pinned implementation plan")
    return head


def _review():
    manifest = trusted_registration(ROOT / REVIEW / "manifest.json", REVIEW_SHA)
    if manifest["planning_main_commit"] != PLANNING_MAIN or manifest["reviewed_source_commit"] != REVIEWED:
        raise ValueError("Completion review belongs to different source")
    if revision(ROOT, "rev-parse", PLANNING_MAIN + "^{tree}") != revision(
        ROOT, "rev-parse", REVIEWED + "^{tree}"
    ):
        raise ValueError("The reviewed and planning source trees differ")
    pinned_inputs(ROOT / REVIEW, {name: row["sha256"] for name, row in manifest["files"].items()})
    for name, row in manifest["files"].items():
        if (ROOT / REVIEW / name).stat().st_size != row["bytes"]:
            raise ValueError("Completion review payload length differs")
    return trusted_registration(ROOT / REVIEW / "findings.json", manifest["files"]["findings.json"]["sha256"])


def scientific_inputs(fixtures: Path, assets: Path):
    """Verify immutable evidence and derive the portable observations on both bound lanes."""
    fixtures, assets = external(fixtures), external(assets)
    findings = _review()
    predecessor = verify_review(ROOT)
    pinned_inputs(fixtures, {name: row["sha256"] for name, row in predecessor["fixture_bindings"].items()})
    prepared = {lane: slots[0] for lane, slots in prepared_lanes(fixtures).items()}
    tables = {lane: completion_tables(slot) for lane, slot in prepared.items()}
    diagnostic = verify_reference_diagnostics(tables, findings)
    lanes = {
        lane: {
            "binding": slot.binding(),
            "layout": writer_layout(slot).record(),
            "fixed_wrappers": wrapper_record(slot, route_b128),
            "tables": {
                "zero": tables[lane].zero.sha256,
                "alternate": tables[lane].alternate.sha256,
            },
        }
        for lane, slot in prepared.items()
    }
    return (
        {
            "fixtures": predecessor["fixture_bindings"],
            "predecessor_registration_sha256": predecessor["predecessor_registration_sha256"],
            "planning_review_sha256": REVIEW_SHA,
            "lanes": lanes,
            "diagnostics": diagnostic,
            "exact_allowance": predecessor["exact_family_allowance"],
            "body_rank_floors": [95, 90, 90, 90, 90],
            "fixed_family_wrapper_charge": 160,
            "symmetric_slot_zero_body_ceiling": 810,
            "backend_inventory": _inventory(ROOT, assets, fixtures),
        },
        prepared,
        tables,
    )


def _source(head: str) -> dict:
    if platform.system() != "Linux" or sys.version_info[:2] != (3, 13):
        raise ValueError("The frozen completion runtime is Linux Python 3.13")
    closure = source_closure(ROOT)
    backend = {path: closure[path] for path in BACKEND}
    return {
        "head": head,
        "closure_sha256": identity(closure),
        "files": closure,
        "backend_files": backend,
        "backend_implementation_sha256": identity(backend),
        "dependency_lock_sha256": sha256(ROOT / "uv.lock"),
        "python_sha256": sha256(Path(sys.executable).resolve()),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "numpy": version("numpy"),
        "machine": platform.machine(),
        "source_catalog_sha256": sha256(ROOT / CATALOG),
        "license_sha256": sha256(ROOT / "LICENSE"),
        "notice_sha256": sha256(ROOT / "NOTICE"),
        "contract_sha256": sha256(ROOT / CONTRACT),
    }


def backend_smoke() -> dict:
    """Prove both fronts on the same small control before admitting the backend."""
    address, outputs, work = tuple(range(11)), (12, 13), tuple(range(14, 35))
    sample = tuple(((value >> 10) & (value & 1)) | (((value >> 2) & 1) << 1) for value in range(2048))
    results = {}
    for factoring in ("shannon", "positive-davio"):
        graph = compile_completion_xag(sample, 2, factoring)
        tape = schedule_xag(graph.canonical, address, outputs, work, protected=(11,), charge_limit=None)
        if tape.status != "complete":
            raise ValueError(f"{factoring} failed the shared backend capability fixture")
        proof = replay_schedule(graph.canonical, tape, address, outputs, work, protected=(11,))
        results[factoring] = {
            "charged": tape.charge,
            "initial_graph_sha256": identity(graph.initial.record(identity(sample))),
            "canonical_graph_sha256": identity(graph.canonical.record(identity(sample))),
            "tape_sha256": tape.record()["body_event_sha256"],
            "proof": proof,
        }
    return {"sample_addresses": len(sample), "methods": results}


def _round_record(round_id: str, head: str, scientific: dict) -> dict:
    if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", round_id) is None:
        raise ValueError("Round identity must be a short lowercase branch-safe name")
    return {
        "schema": "angle-completion-factorial-round-v1",
        "round_id": round_id,
        "experiment_base_sha": head,
        "planning_commit": PLAN,
        "scientific": scientific,
        "source": _source(head),
        "primary_backend_status": "available",
        "portable_capability_control": backend_smoke(),
        "policy": POLICY,
        "cells": {key: list(value) for key, value in CELLS.items()},
    }


def round_record(round_id: str, experiment_base: str, fixtures: Path, assets: Path) -> dict:
    head = clean_head()
    if head != experiment_base or revision(ROOT, "merge-base", head, "origin/main") != head:
        raise ValueError("Freeze the independently merged scaffold SHA from main")
    scientific, _, _ = scientific_inputs(fixtures, assets)
    return _round_record(round_id, head, scientific)


def prepare_cell(
    round_path: Path,
    round_sha: str,
    cell: str,
    fixtures: Path,
    assets: Path,
    decision: tuple[Path, str] | None = None,
):
    """Bind this worktree and treatment to the independently frozen round."""
    frozen = trusted_registration(external(round_path), round_sha)
    head = clean_head()
    if frozen.get("experiment_base_sha") != head:
        raise ValueError("Cell HEAD differs from the frozen common experiment base")
    scientific, prepared, tables = scientific_inputs(fixtures, assets)
    if identity(frozen) != identity(_round_record(frozen["round_id"], head, scientific)):
        raise ValueError("Frozen experiment source, policy or scientific identity changed")
    extension, factoring, branch = CELLS[cell]
    lane = "original"
    if decision is not None:
        decision_path, decision_sha = decision
        comparison = trusted_registration(external(decision_path), decision_sha)
        if (
            comparison.get("schema") != "angle-completion-factorial-comparison-v1"
            or comparison["round_registration_sha256"] != round_sha
            or comparison["selected_cell"] != cell
        ):
            raise ValidationError("Robustness requires the frozen selected original configuration")
        lane, branch = "completed", "codex/angle-completion-robustness"
    if revision(ROOT, "symbolic-ref", "--short", "HEAD") != branch:
        raise ValueError(f"Run cell {cell} only in {branch}")
    item = frozen["scientific"]["lanes"][lane]
    record = {
        "schema": "angle-completion-factorial-cell-v1",
        "round_id": frozen["round_id"],
        "round_registration_sha256": round_sha,
        "experiment_base_sha": head,
        "execution_source_sha": head,
        "source_closure_sha256": frozen["source"]["closure_sha256"],
        "source_catalog_sha256": frozen["source"]["source_catalog_sha256"],
        "backend_implementation_sha256": frozen["source"]["backend_implementation_sha256"],
        "cell": cell,
        "branch": branch,
        "lane": lane,
        "member": 0,
        "extension": extension,
        "factoring": factoring,
        "decision_sha256": decision[1] if decision else None,
        "full_table_sha256": item["tables"][extension],
        "prepared_slot": item["binding"],
        "layout": item["layout"],
        "fixed_wrappers": item["fixed_wrappers"],
        "exact_allowance": frozen["scientific"]["exact_allowance"],
        "body_ceiling": frozen["scientific"]["symmetric_slot_zero_body_ceiling"],
        "native_asset_blockers": frozen["scientific"]["backend_inventory"]["stage_blockers"]["native"],
        "policy": POLICY,
    }
    return record, prepared[lane], tables[lane].select(extension)
