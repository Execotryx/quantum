"""Verify writer intake, transitive pins and the cross-lane recording boundary."""

import gzip
import shutil
from pathlib import Path

import pytest

from qcompile.errors import BlockedError
from qcompile.io import canonical_json, identity, read_json, sha256, write_json
from tools.chem_angle_writer_execution import (
    EXECUTION_SCHEMA,
    FIXTURES,
    PLAN_SHA,
    REVIEW,
    REVIEW_BASE,
    ROOT,
    CampaignOutput,
    audit_intake,
    freeze_execution,
    source_closure,
    verify_execution,
)


def test_review_intake_verifies_all_payloads_and_extracts_only_needed_fixtures(tmp_path: Path):
    fixture_root = tmp_path / "fixtures"
    record = audit_intake(ROOT, fixture_root)
    assert record["review_inputs_sha256"] == PLAN_SHA
    assert record["verified_payloads"] == 57
    assert record["verified_readable_copies"] == 5
    assert set(record["selected_fixtures"]) == set(FIXTURES)
    assert record["selected_fixtures"] == {
        path.relative_to(fixture_root).as_posix(): sha256(path)
        for path in fixture_root.rglob("*")
        if path.is_file()
    }
    assert audit_intake(ROOT, fixture_root, verify_only=True) == record
    (fixture_root / FIXTURES[0]).write_text("{}")
    with pytest.raises(ValueError, match="Frozen bytes changed"):
        audit_intake(ROOT, fixture_root, verify_only=True)


def test_writer_intake_rejects_modified_archive_before_extraction(tmp_path: Path):
    checkout = tmp_path / "checkout"
    shutil.copytree(ROOT / REVIEW, checkout / REVIEW)
    path = checkout / REVIEW / "research-audit.zip"
    payload = path.read_bytes()
    path.write_bytes(payload[:-1] + bytes([payload[-1] ^ 1]))
    extraction = tmp_path / "fixtures"
    with pytest.raises(ValueError, match="Unexpected writer review input bytes"):
        audit_intake(checkout, extraction)
    assert not extraction.exists()


def test_writer_execution_separates_portable_evidence_from_missing_native_assets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    # The campaign checks real ancestry. This fixture also runs in depth-one CI checkouts.
    revisions = {
        ("merge-base", REVIEW_BASE, "HEAD"): REVIEW_BASE,
        ("rev-parse", "HEAD"): "8" * 40,
        ("diff", "--name-status", REVIEW_BASE, "HEAD"): "",
        ("rev-parse", "--abbrev-ref", "HEAD"): "codex/angle-writer-fixture",
        ("status", "--short"): "",
    }
    monkeypatch.setattr("tools.chem_angle_writer_execution.revision", lambda _, *args: revisions[args])
    fixture_root = tmp_path / "fixtures"
    intake = tmp_path / "intake.json"
    assets = tmp_path / "assets"
    write_json(intake, audit_intake(ROOT, fixture_root))
    plan_path = tmp_path / "execution.json"
    plan = freeze_execution(
        ROOT,
        intake,
        sha256(intake),
        fixture_root=fixture_root,
        asset_root=assets,
        methods={"purpose": "portable control", "allocations": [[14, 7], [13, 8]]},
    )
    write_json(plan_path, plan)
    assert plan["reviewed_commit"] == REVIEW_BASE
    assert plan["execution_commit"] != REVIEW_BASE
    assert plan["limits"]["retained_output_bytes"] == 64 << 20
    assert plan["angle_lanes"]["original"]["reviewed_reconstructed_words"]["shape"] == [2380, 75]
    assert plan["angle_lanes"]["completed"]["recovered_npz_words"] is None
    assert plan["assets"]["original_padded_npz"]["outcome"] == "missing"
    assert not any(plan["outcomes"].values())
    assert (
        verify_execution(ROOT, plan_path, sha256(plan_path), fixture_root=fixture_root, asset_root=assets)[
            "stage_blockers"
        ]["portable"]
        == []
    )
    with pytest.raises(BlockedError, match="Writer native stage blocked"):
        verify_execution(
            ROOT,
            plan_path,
            sha256(plan_path),
            fixture_root=fixture_root,
            asset_root=assets,
            stage="native",
        )
    promoted_path = tmp_path / "promoted.json"
    write_json(promoted_path, {**plan, "outcomes": {**plan["outcomes"], "native_verified": True}})
    with pytest.raises(ValueError, match="Writer registration cannot promote experiment outcomes"):
        verify_execution(
            ROOT, promoted_path, sha256(promoted_path), fixture_root=fixture_root, asset_root=assets
        )
    fake_table = assets / plan["assets"]["original_padded_npz"]["original_repository_path"]
    fake_table.parent.mkdir(parents=True)
    fake_table.write_text("not the pinned table")
    with pytest.raises(ValueError, match="Writer assets or their explicit locators changed"):
        verify_execution(ROOT, plan_path, sha256(plan_path), fixture_root=fixture_root, asset_root=assets)


@pytest.mark.parametrize(
    "dependency",
    [
        "tools/chem_b126_paired_channels.py",
        "tools/chem_b126_fold_address.py",
        "tools/chem_b128_endpoint_controls.py",
        "src/qcompile/reference/scoring.py",
    ],
)
def test_mutated_execution_dependency_rejects_rehashed_summary(tmp_path: Path, dependency: str):
    for name in (
        "uv.lock",
        "pyproject.toml",
        "contracts/contract.json",
        "contracts/sources.lock.json",
        "configs/release-zlib.json",
        dependency,
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("initial")
    source = source_closure(tmp_path)
    assert dependency in source
    (tmp_path / dependency).write_text("different")
    path = tmp_path / "execution.json"
    write_json(
        path,
        {
            "schema": EXECUTION_SCHEMA,
            "reviewed_commit": REVIEW_BASE,
            "source_files": source,
            "source_closure_sha256": identity(source),
            "outcomes": {"native_verified": True},
        },
    )
    with pytest.raises(ValueError, match="Writer source, constant, or dependency closure changed"):
        verify_execution(tmp_path, path, sha256(path), fixture_root=tmp_path, asset_root=tmp_path)


def test_campaign_output_uses_one_recording_budget_across_two_lanes(tmp_path: Path):
    output = CampaignOutput(tmp_path / "campaign", limit=4096, final_reserve=1024)
    assert output.write_bytes("original/0.bin", b"a" * 1400, lane="original", member=0, attempts=8)
    record = {"attempts": ["fixed attempt"] * 21}
    assert output.write_json(
        "completed/1.json.gz", record, compressed=True, lane="completed", member=1, attempts=21
    )
    folded = output.root / "completed/1.json.gz"
    assert gzip.decompress(folded.read_bytes()) == canonical_json(record)
    assert output.retained_bytes == 1400 + folded.stat().st_size
    assert not output.write_bytes("completed/2.bin", b"b" * 1700, lane="completed", member=2, attempts=2)
    assert not (output.root / "completed/2.bin").exists()
    assert not output.write_bytes("more.log", b"uncommitted")
    result = output.finish({"outcome": "completed", "stop_reason": "exhausted", "best": "original/0.bin"})
    assert result["outcome"] == "budget_limited"
    assert result["stop_reason"] == "recording_limit"
    assert result["best"] == "original/0.bin"
    assert result["recording"]["retained_attempts_by_member"] == {"original/0": 8, "completed/1": 21}
    assert result["recording"]["unretained_attempts_by_member"] == {"completed/2": 2}
    assert result["recording"]["bytes"] == sum(
        path.stat().st_size for path in output.root.rglob("*") if path.is_file()
    )
    assert result["recording"]["bytes"] <= output.limit
    assert result == read_json(output.root / "final.json")


def test_finalization_overflow_preserves_atomic_last_complete_output(tmp_path: Path):
    output = CampaignOutput(tmp_path / "campaign", limit=4096, final_reserve=1024)
    assert output.write_bytes("original/0.bin", b"data", lane="original", member=0, attempts=1)
    result = output.finish({"outcome": "completed", "too_large": "x" * output.limit})
    assert result["outcome"] == "budget_limited"
    assert result["stop_reason"] == "recording_limit"
    assert result["oversized_closeout"] is True
    assert result["recording"]["retained_attempts_by_member"] == {"original/0": 1}
    assert (output.root / "original/0.bin").read_bytes() == b"data"
    assert (output.root / "final.json").stat().st_size <= output.final_reserve
    assert {path.name for path in output.root.iterdir()} == {"original", "final.json"}


def test_failed_atomic_publication_does_not_consume_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    output = CampaignOutput(tmp_path / "campaign", limit=4096, final_reserve=1024)

    def publication_fails(self, target):
        raise OSError("test publication failure")

    with monkeypatch.context() as context:
        context.setattr(Path, "replace", publication_fails)
        with pytest.raises(OSError, match="test publication failure"):
            output.write_bytes("original.bin", b"record", lane="original", member=0, attempts=1)
    assert output.retained_bytes == 0
    assert output.attempts == {}
    assert not list(output.root.iterdir())
    assert output.write_bytes("original.bin", b"record", lane="original", member=0, attempts=1)
