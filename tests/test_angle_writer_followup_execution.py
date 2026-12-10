"""Verify the successor intake and cumulative output accounting."""

import hashlib
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools.chem_angle_writer_execution import CampaignOutput, _verified_payloads, verified_followup_inputs


def test_pinned_followup_intake() -> None:
    intake = verified_followup_inputs(Path(__file__).resolve().parents[1])
    assert intake["campaign"]["verified_payloads"] == 835
    assert len(intake["payloads"]) == 32


def test_same_size_payload_edit_fails(tmp_path: Path) -> None:
    archive = tmp_path / "audit.zip"
    expected = b"expected"
    pins = {"record": {"bytes": len(expected), "sha256": hashlib.sha256(expected).hexdigest()}}
    with ZipFile(archive, "w") as bundle:
        bundle.writestr("record", b"modified")
    with pytest.raises(ValueError, match="Payload bytes differ"):
        _verified_payloads(archive, pins)


def test_later_followup_stage_keeps_previous_receipt_at_shared_cap(tmp_path: Path) -> None:
    records = CampaignOutput(tmp_path / "run", limit=4096, final_reserve=1024)
    assert records.write_bytes("P1/result.bin", b"x" * 2048)
    assert not records.write_bytes("P2/attempt.bin", b"y" * 1025, lane="original", member=0, attempts=1)
    result = records.finish({"completed_phases": ["P1"]})
    assert result["completed_phases"] == ["P1"]
    assert result["stop_reason"] == "recording_limit"
    assert result["recording"]["unretained_attempts_by_member"] == {"original/0": 1}
    assert (records.root / "P1/result.bin").read_bytes() == b"x" * 2048
    assert not (records.root / "P2/attempt.bin").exists()
