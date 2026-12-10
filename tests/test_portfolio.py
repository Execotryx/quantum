from copy import deepcopy
from importlib import import_module
from math import nextafter
from pathlib import Path
from types import SimpleNamespace

import pytest

from qcompile.component_confirmations import BENCHMARKS, HYBRID_COVERAGE, component_hashes
from qcompile.io import read_json, sha256, write_json
from qcompile.portfolio import (
    ABOVE_34,
    ABOVE_35,
    ABOVE_36,
    AT_LEAST_35,
    bind_lineage,
    clears_target,
    portfolio_target,
)


def test_portfolio_binds_two_builds_and_each_component(tmp_path):
    members = {
        "invsqrt.kmb": "1" * 64,
        "dqi.kmb": "2" * 64,
        "dfthcsos/submission.npz": "3" * 64,
        **{f"dfthcsos/angle_k_{k}.kmb": "4" * 64 for k in range(19)},
    }
    declaration = {}
    for name in BENCHMARKS:
        source = tmp_path / f"{name}-source.json"
        write_json(source, {"component": name})
        receipts = []
        for build in range(2):
            receipt = tmp_path / f"{name}-build-{build}.json"
            write_json(
                receipt,
                {
                    "build": build,
                    "source_sha256": sha256(source),
                    "members": component_hashes(members, name),
                },
            )
            receipts.append(receipt.name)
        declaration[name] = {"source": source.name, "builds": receipts}
    lineage = tmp_path / "lineage.json"
    write_json(lineage, declaration)
    record = {"artifact_hashes": members, **bind_lineage(lineage, members)}
    assert record["format"] == ABOVE_34
    assert portfolio_target(record) == 34
    assert len(record["components"]["dfthcsos"]["members"]) == 20

    for target, version in ((35, ABOVE_35), (36, ABOVE_36)):
        successor = {"artifact_hashes": members, **bind_lineage(lineage, members, minimum_score=target)}
        assert successor["format"] == version
        assert portfolio_target(successor) == target
    inclusive = {
        "artifact_hashes": members,
        **bind_lineage(lineage, members, minimum_score=35, inclusive=True),
    }
    assert inclusive["format"] == AT_LEAST_35
    assert portfolio_target(inclusive) == 35
    with pytest.raises(ValueError, match="score target"):
        portfolio_target({**inclusive, "minimum_score": 36})

    for key, value in (
        ("minimum_score", 20),
        ("minimum_score", 35),
        ("minimum_score", 36),
        ("format", "portfolio-v999"),
        ("components", {}),
    ):
        altered = {**record, key: value}
        with pytest.raises(ValueError):
            portfolio_target(altered)

    altered = deepcopy(record)
    altered["artifact_hashes"]["dfthcsos/angle_k_18.kmb"] = "0" * 64
    with pytest.raises(ValueError, match="lineage"):
        portfolio_target(altered)

    declaration["dqi"]["builds"][1] = declaration["dqi"]["builds"][0]
    write_json(lineage, declaration, replace=True)
    with pytest.raises(ValueError, match="build receipt"):
        bind_lineage(lineage, members)


def test_portfolio_legacy_registration_promotes_above_twenty():
    assert portfolio_target({"archive_sha256": "a" * 64}) == 20


def test_above_35_rejects_exact_break_even_despite_rounded_score():
    baselines = dict.fromkeys(BENCHMARKS, 35)
    costs = dict.fromkeys(BENCHMARKS, 1)
    assert not clears_target(nextafter(35, float("inf")), 35, baselines, costs)


def test_inclusive_35_accepts_exact_boundary_and_rejects_shortfall():
    baselines = dict.fromkeys(BENCHMARKS, 35)
    costs = dict.fromkeys(BENCHMARKS, 1.0)
    assert clears_target(nextafter(35, 0), 35, baselines, costs, inclusive=True)
    costs["dqi"] = nextafter(1, float("inf"))
    assert not clears_target(nextafter(35, float("inf")), 35, baselines, costs, inclusive=True)


def test_portfolio_preflight_reports_native_serialization_failure(project_root, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    angle_summary = import_module("hybrid_preflight").angle_summary
    for index in range(15):
        (tmp_path / f"angle_k_{index}.kmb").write_bytes(b"0" * (index + 1))
    layout = SimpleNamespace(batch_size=5, selection=range(11), brot=7)
    circuits = SimpleNamespace(register_layout=lambda _: layout, _reject_rotations=lambda _: None)
    chemistry = SimpleNamespace(QUBIT_CAP=128)
    calls = []

    def read_circuit(path, _cap):
        def serialize(_stream, **_kwargs):
            calls.append(path.name)
            raise ValueError("Failed to write to file.")

        return SimpleNamespace(num_qubits=128, to_file=serialize)

    with pytest.raises(ValueError, match="native ANGLE serialization"):
        angle_summary(tmp_path, 15, 9, 127, read_circuit, chemistry, circuits, check_serialization=True)
    assert calls == ["angle_k_14.kmb"]


def test_preflight_cli_serialization_opt_in(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    module = import_module("hybrid_preflight")
    calls = []

    def record(*paths, check_serialization):
        calls.append((paths, check_serialization))

    monkeypatch.setattr(module, "preflight", record)
    names = ["archive.zip", "backend.json", "output"]
    module.main(names)
    module.main([*names, "--check-serialization"])
    paths = tuple(map(Path, names))
    assert calls == [(paths, False), (paths, True)]


def test_comparison_storage_retry_keeps_raw_failure_and_development_salt(project_root, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    preflight = import_module("hybrid_preflight")
    comparison = import_module("measure_portfolio_reference")
    archive = tmp_path / "archive.zip"
    archive.write_bytes(b"registered archive")
    loader = tmp_path / "angle_k_0.kmb"
    loader.write_bytes(b"registered ANGLE family member")
    members = {f"dfthcsos/{loader.name}": sha256(loader)}
    backend = tmp_path / "backend.json"
    write_json(backend, {"metric_sha256": "m"})
    registration = tmp_path / "registration.json"
    salt = "d" * 64
    write_json(
        registration,
        {
            "public_comparison": {"archive_sha256": sha256(archive), "member_sha256": members},
            "development_salt": salt,
            "metric_sha256": "m",
        },
    )
    contract = SimpleNamespace(hash="c", require_ready=lambda _root: None)
    monkeypatch.setattr(comparison, "load_contract", lambda _path: contract)
    monkeypatch.setattr(preflight, "validate_backend", lambda _backend: None)
    first_scratch = tmp_path / "initial-tmp"
    repaired_scratch = tmp_path / "repaired-tmp"
    first_scratch.mkdir()
    repaired_scratch.mkdir()
    monkeypatch.setenv("TMPDIR", str(first_scratch))

    def archive_summary(_archive, _archive_hash, _output, _backend, serialization):
        def serialize(stream, *, format):
            assert format == "kmb"
            if Path(preflight.os.environ["TMPDIR"]) == first_scratch:
                raise OSError("temporary storage fixture")
            stream.write(b"native temporary file output")

        preflight.serialize_angle(SimpleNamespace(to_file=serialize), loader, serialization)
        return {"kind": "structural_preflight", "members": members}

    monkeypatch.setattr(preflight, "_archive_summary", archive_summary)
    first = tmp_path / "first"
    with pytest.raises(ValueError, match="native ANGLE serialization"):
        comparison.measure(registration, archive, backend, first)
    failure = first / preflight.DIAGNOSTICS
    original_digest = sha256(failure)
    original = read_json(failure)
    assert not (first / "preflight.json").exists()
    assert original["stage"] == "native_angle_serialization"
    assert "OSError: temporary storage fixture" in original["traceback"]
    assert original["serialization"]["temp_directory"] == str(first_scratch)
    assert original["serialization"]["completed"] is False
    attempt = original["development_attempt"]
    for changed in ({"development_salt": "other"}, {"source_sha256": {}}, {"members": {}}):
        with pytest.raises(ValueError, match="unchanged development inputs"):
            comparison.retry_link(failure, {**attempt, **changed})

    monkeypatch.setenv("TMPDIR", str(repaired_scratch))
    monkeypatch.setattr(
        comparison,
        "manifest",
        lambda *_args, **_kwargs: {name: {"sha256": digest} for name, digest in members.items()},
    )

    def benchmark(_members, _contract, tier, seed, *_args, **_kwargs):
        assert tier == "full"
        assert seed["role"] == "official_local"
        assert seed["salt"] == salt
        return {"status": "incomplete"}

    monkeypatch.setattr(comparison, "verify_candidate", benchmark)
    monkeypatch.setattr(comparison, "candidate_coverage", lambda _members: HYBRID_COVERAGE)
    monkeypatch.setattr(comparison, "has_full_hybrid_coverage", lambda _report, _coverage: False)
    retry = tmp_path / "retry"
    with pytest.raises(ValueError, match="did not complete full verification"):
        comparison.measure(registration, archive, backend, retry, retry_of=failure)
    diagnostic = read_json(retry / preflight.DIAGNOSTICS)
    assert sha256(failure) == original_digest
    assert diagnostic["retry_of"] == {"path": str(failure), "sha256": original_digest}
    assert diagnostic["development_attempt"] == attempt
    assert diagnostic["serialization"]["temp_directory"] == str(repaired_scratch)
    assert diagnostic["serialization"]["completed"] is True
    assert read_json(retry / "preflight.json") == {"kind": "structural_preflight", "members": members}
    assert not (retry / "comparison.json").exists()


@pytest.mark.parametrize(
    "minimum_score,version", [(34, ABOVE_34), (35, ABOVE_35), (36, ABOVE_36), (35, AT_LEAST_35)]
)
@pytest.mark.parametrize("margin", [-1, 0, 1])
def test_certificate_requires_both_role_scores_to_meet_registered_target(
    project_root, tmp_path, monkeypatch, minimum_score, version, margin
):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    audit = import_module("dqi_aggregate_audit").audit
    archive = tmp_path / "test.zip"
    archive.write_bytes(b"synthetic archive for the report audit only")
    members = {
        "invsqrt.kmb": "1" * 64,
        "dqi.kmb": "2" * 64,
        "dfthcsos/submission.npz": "3" * 64,
        "dfthcsos/angle_k_0.kmb": "4" * 64,
    }
    coverage = {**HYBRID_COVERAGE, "dfthcsos": (76 + 9 * 127) * 64}
    preflight = tmp_path / "preflight.json"
    shape = {
        "archive_sha256": sha256(archive),
        "members": members,
        "metric_sha256": "m",
        "checks": {"dfthcsos": {"shape": [9, 127, 46]}},
        "expected_full_coverage": coverage,
    }
    write_json(preflight, shape)
    registration = tmp_path / "registration.json"
    salts = {"metric": "metric", "confirmation": "confirmation"}
    write_json(
        registration,
        {
            "format": version,
            "minimum_score": minimum_score,
            "archive_sha256": shape["archive_sha256"],
            "metric_sha256": "m",
            "artifact_hashes": members,
            "salts": salts,
            "baseline_costs": dict.fromkeys(BENCHMARKS, minimum_score),
            "components": {
                name: {
                    "source_sha256": "a" * 64,
                    "build_receipt_sha256": ["b" * 64, "c" * 64],
                    "members": component_hashes(members, name),
                }
                for name in BENCHMARKS
            },
        },
    )
    for role, verification_role, score in (
        ("metric", "official_local", minimum_score + 1),
        ("confirmation", "confirmation", minimum_score + margin),
    ):
        root = tmp_path / role
        request = root / "verification/request.json"
        report = root / "verification/verification.json"
        costs = dict.fromkeys(BENCHMARKS, minimum_score / score)
        write_json(root / "preflight.json", shape)
        seed_policy = {"salt": salts[role]}
        write_json(
            request,
            {
                "backend": {"metric_sha256": "m"},
                "seed_policy": seed_policy,
                "tier": "full",
                "expected_coverage": coverage,
                "artifacts": {name: {"sha256": digest} for name, digest in members.items()},
            },
        )
        write_json(
            report,
            {
                "request_hash": sha256(request),
                "role": verification_role,
                "status": "passed",
                "complete": True,
                "tier": "full",
                "artifact_hashes": members,
                "seed_policy": seed_policy,
                "official_results": {
                    "completed": True,
                    "verification_shot_divisor": 1,
                    "coverage_counts": {
                        name: {"completed": count, "expected": count} for name, count in coverage.items()
                    },
                    "costs": costs,
                },
            },
        )
        write_json(
            root / "decision.json",
            {
                "registration_sha256": sha256(registration),
                "archive_sha256": sha256(archive),
                "metric_sha256": "m",
                "role": role,
                "verification_sha256": sha256(report),
                "status": "go",
                "aggregate": score,
                "costs": costs,
            },
        )
    certificate = tmp_path / "certificate.json"
    inclusive = version == AT_LEAST_35
    if margin < 0 or (margin == 0 and not inclusive):
        criterion = "at least" if inclusive else "above"
        with pytest.raises(ValueError, match=f"confirmation.*{criterion} {minimum_score}"):
            audit(registration, archive, preflight, tmp_path, certificate)
        assert not certificate.exists()
    else:
        audit(registration, archive, preflight, tmp_path, certificate)
        expected = "verified_at_least_35" if inclusive else f"verified_above_{minimum_score}"
        assert expected in certificate.read_text()
