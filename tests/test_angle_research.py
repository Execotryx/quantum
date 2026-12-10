"""Exercise the shared ANGLE evidence boundary without native assets."""

import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

from qcompile.io import identity, sha256, write_json
from tools import chem_angle_research as research


def commit(root: Path, label: str) -> str:
    subprocess.run(
        (
            "git",
            "-c",
            "user.name=ANGLE Test",
            "-c",
            "user.email=test@example.test",
            "commit",
            "--quiet",
            "--allow-empty",
            "-m",
            label,
        ),
        cwd=root,
        check=True,
        capture_output=True,
    )
    return research.revision(root)


def test_registration_binds_later_revision_and_inventories(tmp_path, monkeypatch):
    root = tmp_path / "project"
    root.mkdir()
    subprocess.run(("git", "init", "--quiet"), cwd=root, check=True, capture_output=True)
    reviewed = commit(root, "reviewed baseline")
    actual = commit(root, "later emitter")
    monkeypatch.setattr(research, "REVIEWED", reviewed)
    monkeypatch.setattr(research, "verify_current_freeze", lambda *_: {"components": {"tony-dqi": {}}})
    file_pins = {research.BACKEND_CONFIG: "d" * 64, research.METRIC: "e" * 64, research.KICKMIX: "f" * 64}
    closure = {research.DECODER: "a" * 64, research.PREPARE: "b" * 64}
    write_json(
        root / research.CONTRACT,
        {"assets": [{"path": name, "sha256": digest} for name, digest in closure.items()]},
    )
    write_json(
        root / "contracts/sources.lock.json",
        {"sources": {"binary": {"path": research.KICKMIX, "sha256": "f" * 64}}},
    )
    write_json(root / research.CURRENT_FREEZE.relative_to(research.ROOT), {"runtime_inputs": file_pins})
    paths = (research.CONTRACT, "contracts/sources.lock.json", "uv.lock", "tools/chem_angle_research.py")
    for path in paths[2:]:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(path)
    source = {path: sha256(root / path) for path in paths}
    table_path = root / "padded.npz"
    table_path.write_bytes(b"first table")
    plan = {
        "format": research.FORMAT,
        "companions": ["tony-dqi"],
        "requested_stage": "table",
        "reviewed_baseline": {"commit": reviewed, "optimization_freeze": research.CURRENT_SHA256},
        "execution_inputs": {
            "commit": actual,
            "source": source,
            "source_inventory_sha256": identity(source),
            "table": {"padded.npz": sha256(table_path)},
            "decoded": closure,
            "native": file_pins,
        },
        "limits": dict.fromkeys(research.LIMITS, 5),
    }
    file = tmp_path / "registration.json"
    write_json(file, plan)
    digest = sha256(file)
    verified = research.verify_registration(root, file, digest)
    assert research.check_stage(root, verified, "table")["outcome"] == "completed"
    assert research.check_stage(root, verified, "native")["outcome"] == "blocked"
    table_path.write_bytes(b"substitute")
    assert research.check_stage(root, verified, "portable")["outcome"] == "completed"
    assert research.check_stage(root, verified, "table")["blockers"][0]["reason"] == "hash_mismatch"
    (root / "tools/chem_angle_research.py").write_text("changed generator")
    assert research.check_stage(root, verified, "portable")["blockers"][0]["reason"] == "hash_mismatch"
    with pytest.raises(ValueError, match="trusted digest"):
        research.verify_registration(root, file, "1" * 64)
    changed = {**plan, "companions": ["unsupported"]}
    other = tmp_path / "invalid.json"
    write_json(other, changed)
    with pytest.raises(ValueError, match="companion"):
        research.verify_registration(root, other, sha256(other))


def test_same_program_and_guarded_product_proofs():
    before, after = (0, 3), (2, 1)
    research.paired_values(before, after, lambda address, word: (address, word ^ 2, 0))
    with pytest.raises(ValueError, match="endpoint"):
        research.paired_values(before, after, lambda address, _: (address, after[address], 0))
    research.check_product_repayment(((1, 1, 1, 1, True, True), (1, 0, 0, 0, True, True)))
    with pytest.raises(ValueError, match="phase repayment"):
        research.check_product_repayment(((1, 1, 0, 1, True, True),))
    with pytest.raises(ValueError, match="phase repayment"):
        research.check_product_repayment(((0, 0, 0, 0, False, True),))


def test_attempt_publication_and_stale_continuation(tmp_path):
    record = {
        "outcome": "budget_limited",
        "run_id": "same",
        "attempt_id": "first",
        "registration_sha256": "a" * 64,
    }
    first = research.write_attempt(tmp_path / "first", record)
    with pytest.raises(FileExistsError):
        research.write_attempt(first.parent, record)
    research.verify_continuation(first, sha256(first), {**record, "attempt_id": "second"})
    with pytest.raises(ValueError, match="stale"):
        research.verify_continuation(first, sha256(first), record)
    with pytest.raises(ValueError, match="trusted digest"):
        research.verify_continuation(first, "b" * 64, {**record, "attempt_id": "second"})
    interrupted = tmp_path / "interrupted"
    interrupted.mkdir()
    (interrupted / ".result.json").write_text("{")
    with pytest.raises(FileExistsError):
        research.write_attempt(interrupted, record)
    assert not (interrupted / "result.json").exists()
    assert research.limit_outcome({"candidates": 4}, {"candidates": 4}) == {
        "outcome": "budget_limited",
        "limits_reached": ["candidates"],
    }


def test_portable_and_capped_results_cannot_claim_native_family(tmp_path):
    path = tmp_path / "proof.json"
    write_json(path, {"identity": "synthetic"})
    record = {
        "schema_version": 1,
        "registration_sha256": "a" * 64,
        "evidence_level": "portable_algebra",
        "outcome": "completed",
        "evidence_claims": {"proof": {"path": path.name, "sha256": sha256(path)}},
    }
    research.check_receipt(tmp_path, record, "portable_algebra")
    with pytest.raises(ValueError, match="has not been established"):
        research.check_receipt(tmp_path, record, "native_family_pass")
    for mutation in ({"outcome": "rejected"}, {"skipped": True}, {"outcome": "budget_limited"}):
        with pytest.raises(ValueError, match="has not been established"):
            research.check_receipt(tmp_path, {**record, **mutation}, "portable_algebra")
    with pytest.raises(ValueError, match="required evidence"):
        research.check_receipt(
            tmp_path, {**record, "evidence_level": "native_family_pass"}, "native_family_pass"
        )


def receipt_cli(path: Path, level: str, expected_digest: str | None = None):
    return subprocess.run(
        (
            sys.executable,
            "-m",
            "tools.chem_angle_research",
            "check-receipt",
            str(path),
            "--expected-sha256",
            expected_digest or sha256(path),
            "--require-level",
            level,
        ),
        cwd=research.ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_retained_portable_as_native_cli_fixture(tmp_path):
    audit = research.ROOT / "docs/evidence/angle-post-review-20261210/research-audit.zip"
    name = "research-investigator-review-2026-12-10/evidence_economics/unredirected_cli_envelope.json"
    path = tmp_path / "receipt.json"
    with ZipFile(audit) as archive:
        path.write_bytes(archive.read(name))
    assert sha256(path) == "3acca51ae3112b3b50bf30afd2c7f6059b9b3f85fb4f64ab2937d4e14918f9b6"
    assert receipt_cli(path, "native_fragment_pass").returncode == 5
    error = receipt_cli(path, "native_fragment_pass", expected_digest="0" * 64)
    assert error.returncode == 2 and "trusted digest" in error.stderr


def test_historical_native_router_cli_keeps_fragment_scope(tmp_path):
    folder = Path("docs/evidence/angle-research-20261210")
    claims = {
        role: {"path": (folder / f"router-native-original-{name}.json").as_posix(), "sha256": digest}
        for role, name, digest in (
            ("native", "results", research.HISTORICAL_ROUTER["native"]),
            ("phase", "execution", research.HISTORICAL_ROUTER["phase"]),
            ("members", "registration", research.HISTORICAL_ROUTER["members"]),
        )
    }
    receipt = {
        "schema_version": 1,
        "registration_sha256": claims["phase"]["sha256"],
        "evidence_level": "native_fragment_pass",
        "outcome": "completed",
        "evidence_claims": claims,
        "scope": {
            "adapter": "router-native-original-v1",
            "mode": "clean-compact",
            "legal_addresses": 2380,
            "table_sha256": "c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca",
            "backend_sha256": "4767a68584b091b64d88e96e665930a5bf413fe23625322b86c48d1a40087a49",
        },
    }
    path = tmp_path / "historical-envelope.json"
    write_json(path, receipt)
    accepted = receipt_cli(path, "native_fragment_pass")
    assert accepted.returncode == 0, accepted.stderr
    for level in ("native_family_pass", "source_qualified", "release_verified"):
        refused = receipt_cli(path, level)
        assert refused.returncode == 5
        if level != "native_family_pass":
            assert "existing portfolio lineage" in refused.stderr
    for mutation in ({"schema_version": 2}, {"scope": {**receipt["scope"], "legal_addresses": 1}}):
        write_json(path, {**receipt, **mutation}, replace=True)
        assert receipt_cli(path, "native_fragment_pass").returncode == 5


@pytest.mark.parametrize(
    ("level", "role", "mutation", "message"),
    [
        ("native_slot_pass", "phase", {"outcome": "budget_limited"}, "phase dependency"),
        ("native_slot_pass", "endpoint_support", {"skipped": True}, "endpoint_support dependency"),
        ("native_slot_pass", "endpoint_support", {"same_serialized_members": False}, "both visits"),
        ("native_family_pass", "decoded", {"status": "FAIL"}, "decoded dependency"),
        ("native_family_pass", "members", {"format": "angle-native-members-v2"}, "members dependency"),
        ("native_family_pass", "resources", {"outcome": "rejected"}, "resources dependency"),
        (
            "native_family_pass",
            "resources",
            {"binding": {"registration_sha256": "9" * 64}},
            "resources dependency",
        ),
    ],
)
def test_stronger_attachment_mutations_are_rejected_after_rehash(tmp_path, level, role, mutation, message):
    members = {"angle_k_0.kmb": {"declared_width": 17, "sha256": "9" * 64}}
    scope = {
        "kind": research.NATIVE_SCOPES[level],
        "legal_addresses": 2,
        "slots": 1,
        "table_sha256": "2" * 64,
        "backend_inventory_sha256": "3" * 64,
        "member_inventory_sha256": identity(members),
    }
    regional = {"registration_sha256": "1" * 64}
    binding = {**regional, **{name: scope[name] for name in research.NATIVE_IDENTITY}}
    row_values = {
        "members": {"members": members},
        "phase": {"phase_ok": True, "verified_trajectories": 128},
        "native": {
            "shots_per_address": 64,
            "address_shots": 128,
            "phase_ok": True,
            "scratch_ok": True,
            "selection_ok": True,
            "paired_visits": True,
            "clean_return": True,
        },
        "endpoint_support": {
            "physical_coverage": 2,
            "same_serialized_members": True,
            "all_words_verified": True,
        },
        "decoded": {},
        "resources": {},
    }
    claims = {}
    for key in research.RECEIPT_PREREQUISITES[level]:
        attachment = {
            "format": f"angle-native-{key}-v1",
            "evidence_level": level,
            "outcome": "completed",
            "scope": scope,
            "binding": binding,
            **row_values[key],
            **(mutation if key == role else {}),
        }
        path = tmp_path / f"{key}.json"
        write_json(path, attachment)
        claims[key] = {"path": path.name, "sha256": sha256(path)}
    receipt = {
        **regional,
        "schema_version": 1,
        "evidence_level": level,
        "outcome": "completed",
        "scope": scope,
        "evidence_claims": claims,
    }
    with pytest.raises(ValueError, match=message):
        research.check_receipt(tmp_path, receipt, level)
