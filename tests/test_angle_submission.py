"""Portable regression fixtures for delivery of a certified portfolio."""

from pathlib import Path
from typing import Any
from zipfile import ZipFile

import numpy as np
import pytest

from qcompile.artifacts import deterministic_npz, deterministic_zip
from qcompile.component_confirmations import BENCHMARKS, HYBRID_COVERAGE, component_hashes
from qcompile.contract import load_contract
from qcompile.io import identity, read_json, sha256, write_json
from qcompile.official import METRIC_V10_SHA256
from qcompile.portfolio import ABOVE_35, AT_LEAST_35
from qcompile.reference.scoring import aggregate
from tools.angle_submission import publish

BASE = Path("docs/evidence/v8/v8.0")


def _make_archive(directory: Path) -> tuple[Path, dict[str, str]]:
    files: dict[str, Path] = {}
    for artifact in ("invsqrt.kmb", "dqi.kmb", "dfthcsos/angle_k_0.kmb"):
        path = directory / artifact
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"Synthetic fixture, not a native circuit: {artifact}")
        files[artifact] = path

    npz = directory / "dfthcsos/submission.npz"
    deterministic_npz(
        npz,
        {
            "U": np.zeros((1, 1, 76)),
            "W": np.ones((1, 1, 1)),
            "H2_I": np.zeros((1, 1)),
            "H1_I": np.array(0.0),
            "Hsym_lower": np.zeros(2926),
            "tree_edges": np.column_stack((np.arange(75), np.arange(1, 76))),
        },
    )
    files["dfthcsos/submission.npz"] = npz
    archive = directory / "submission.zip"
    deterministic_zip(archive, files)
    return archive, {name: sha256(path) for name, path in files.items()}


def _write_role(
    directory: Path,
    registration: Path,
    record: dict[str, Any],
    preflight: dict[str, Any],
    backend: dict[str, Any],
    contract_hash: str,
    *,
    failed: bool,
) -> None:
    role = directory.name
    verification_role = "official_local" if role == "metric" else role
    coverage = preflight["expected_full_coverage"]
    request = {
        "backend": {**backend, "project_root": f"/synthetic/{role}"},
        "seed_policy": {
            "role": verification_role,
            "salt": record["salts"][role],
            "distribution": "Synthetic full coverage fixture",
        },
        "contract_hash": contract_hash,
        "environment": {"git_commit": "a" * 40, "git_dirty": False},
        "tier": "full",
        "expected_coverage": coverage,
        "artifacts": {name: {"sha256": digest} for name, digest in record["artifact_hashes"].items()},
    }
    write_json(directory / "preflight.json", preflight)
    request_path = directory / "verification/request.json"
    write_json(request_path, request)
    baselines = record["baseline_costs"]
    costs = {name: cost / (34 if failed else 36) for name, cost in baselines.items()}
    report = {
        "kind": "official_metric_execution",
        "request_hash": sha256(request_path),
        "backend_hash": identity(request["backend"]),
        "role": verification_role,
        "status": "passed",
        "complete": True,
        "artifact_hashes": record["artifact_hashes"],
        **{key: request[key] for key in ("seed_policy", "contract_hash", "environment", "tier")},
        "official_results": {
            "completed": True,
            "verification_shot_divisor": 1,
            "coverage_counts": {
                name: {"completed": count, "expected": count} for name, count in coverage.items()
            },
            "costs": costs,
        },
    }
    report_path = directory / "verification/verification.json"
    write_json(report_path, report)
    write_json(
        directory / "decision.json",
        {
            "role": role,
            "status": "no_go" if failed else "go",
            "registration_sha256": sha256(registration),
            "archive_sha256": record["archive_sha256"],
            "metric_sha256": record["metric_sha256"],
            "verification_sha256": sha256(report_path),
            "aggregate": aggregate(baselines, costs),
            "costs": costs,
        },
    )


def _make_handoff(directory: Path, root: Path, *, defect: str = "") -> tuple[Path, Path, Path]:
    evidence = directory / "evidence"
    archive, members = _make_archive(evidence / "candidate")
    if defect == "wrong_member":
        # All receipts agree with the registration, but the body differs.
        members["dqi.kmb"] = "0" * 64

    backend = {
        "metric_version": 10,
        "metric_sha256": METRIC_V10_SHA256,
        "kickmix_files": {"kickmix.so": "1" * 64},
        "verifiers_files": {"verify.py": "2" * 64},
    }
    baseline_registration = root / BASE / "registration.json"
    baseline = read_json(baseline_registration)
    baselines = baseline["baseline_costs"]
    if defect == "baseline":
        baselines["dqi"] *= 2
    contract = root / "contracts/contract.json"
    salts = {"metric": "a" * 64, "confirmation": "b" * 64}
    if defect in {"same_salt", "same_salt_extra"}:
        salts["confirmation"] = salts["metric"]
    if defect == "same_salt_extra":
        salts["unrelated"] = "b" * 64
    if defect == "baseline_salt":
        salts["metric"] = baseline["metric_salt"]
    record = {
        "format": ABOVE_35 if defect == "legacy" else AT_LEAST_35,
        "minimum_score": 35,
        "archive_sha256": sha256(archive),
        "metric_sha256": METRIC_V10_SHA256,
        "backend_inventory_sha256": "0" * 64 if defect == "backend" else identity(backend),
        "baseline_costs": baselines,
        "baseline_registration_sha256": sha256(baseline_registration),
        "baseline_metric_report_sha256": sha256(root / BASE / "metric/verification/verification.json"),
        "contract_sha256": sha256(contract),
        "driver_sha256": sha256(root / "tools/dqi_open_portfolio.py"),
        "artifact_hashes": members,
        "salts": salts,
        "components": {
            benchmark: {
                "source_sha256": "c" * 64,
                "build_receipt_sha256": ["d" * 64, "e" * 64],
                "members": component_hashes(members, benchmark),
            }
            for benchmark in BENCHMARKS
        },
    }
    registration = evidence / "registration.json"
    write_json(registration, record)
    r = 2 if defect == "wrong_shape" else 1
    preflight = {
        "kind": "structural_preflight",
        "archive_sha256": record["archive_sha256"],
        "members": members,
        "metric_sha256": METRIC_V10_SHA256,
        "checks": {
            "dfthcsos": {
                "shape": [r, 1, 1],
                "angle_count": 1,
                "brot": 7,
                "batch_size": 75,
                "max_angle_qubits": 128,
            },
        },
        "expected_full_coverage": {**HYBRID_COVERAGE, "dfthcsos": (76 + r) * 64},
    }
    write_json(evidence / "structural/preflight.json", preflight)
    for role in ("metric", "confirmation"):
        _write_role(
            evidence / role,
            registration,
            record,
            preflight,
            backend,
            load_contract(contract).hash,
            failed=defect == role,
        )
    if defect == "changed_zip":
        # Replace the actual ZIP with a valid alternative after receipt creation.
        with ZipFile(archive, "a") as changed:
            changed.comment = b"changed after certification"
    if defect == "malformed":
        (evidence / "registration.json").write_text("{")
    if defect == "missing":
        (evidence / "confirmation/decision.json").unlink()

    bundle = directory / "handoff.zip"
    with ZipFile(bundle, "x") as package:
        package.write(archive, "submission.zip")
        for path in sorted(evidence.rglob("*.json")):
            package.write(path, path.relative_to(evidence).as_posix())
        if defect == "extra_file":
            package.writestr("unexpected.txt", b"unreviewed data")
    handoff = directory / "handoff.json"
    write_json(handoff, {"bundle_sha256": "f" * 64 if defect == "wrong_bundle" else sha256(bundle)})
    return bundle, handoff, archive


def test_delivery_preserves_the_certified_archive_bytes(tmp_path: Path, project_root: Path):
    bundle, handoff, archive = _make_handoff(tmp_path, project_root)
    output = tmp_path / "out"

    publish(bundle, handoff, output, root=project_root)

    assert {file.name for file in output.iterdir()} == {"submission.zip", "certificate.json"}
    assert (output / "submission.zip").read_bytes() == archive.read_bytes()
    certificate = read_json(output / "certificate.json")
    assert certificate["status"] == "verified_at_least_35"
    assert certificate["archive_sha256"] == sha256(archive)
    assert set(certificate["verifications"]) == {"metric", "confirmation"}


@pytest.mark.parametrize(
    ("defect", "error"),
    [
        ("metric", "metric did not independently"),
        ("confirmation", "confirmation did not independently"),
        ("legacy", "portfolio-v5"),
        ("same_salt", "independent metric and confirmation salts"),
        ("same_salt_extra", "independent metric and confirmation salts"),
        ("baseline_salt", "independent metric and confirmation salts"),
        ("baseline", "tracked contract, baseline, or metric"),
        ("backend", "registered backend inventory"),
        ("missing", "exactly the required archive and receipts"),
        ("malformed", "Expecting property name"),
        ("extra_file", "exactly the required archive and receipts"),
        ("wrong_bundle", "trusted SHA-256"),
        ("changed_zip", "Archive, structural preflight or salt identities differ"),
        ("wrong_member", "members differ from the audited certificate"),
        ("wrong_shape", "actual archive factorization"),
    ],
)
def test_delivery_rejects_bad_evidence_without_output(
    tmp_path: Path, project_root: Path, defect: str, error: str
):
    bundle, handoff, _ = _make_handoff(tmp_path, project_root, defect=defect)
    output = tmp_path / "out"

    with pytest.raises(ValueError, match=error):
        publish(bundle, handoff, output, root=project_root)

    assert not output.exists()
