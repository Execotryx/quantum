"""Exercise the shared ANGLE evidence boundary without native assets."""

import subprocess
from pathlib import Path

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
