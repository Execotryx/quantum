"""Coverage for the external matched BASE registration boundary."""

from pathlib import Path

import pytest

from qcompile.chemistry.completion_factorial import completion_tables, writer_layout
from qcompile.io import sha256, write_json
from tools.chem_angle_base_run import COMPLETIONS, SCHEMA, _pair_registrations, _synthetic


def test_matched_pair_allows_only_completion_treatment(tmp_path: Path) -> None:
    registrations = {}
    records = {}
    for completion in COMPLETIONS:
        path = tmp_path / f"{completion}.json"
        record = {
            "schema": SCHEMA,
            "reservation_name": "base_member",
            "completion": completion,
            "source": {"branch": f"codex/angle-base-{completion}-v2", "execution_source_sha": "a" * 40},
            "fixtures": "/inputs",
            "output": f"/runs/{completion}",
            "phase_commands": [],
        }
        write_json(path, record)
        registrations[completion] = {"path": str(path), "sha256": sha256(path)}
        records[completion] = record

    assert _pair_registrations(registrations) == records
    path = tmp_path / "alternate.json"
    changed = {**records["alternate"], "fixtures": "/other-inputs"}
    write_json(path, changed, replace=True)
    registrations["alternate"]["sha256"] = sha256(path)
    with pytest.raises(ValueError, match="treatment"):
        _pair_registrations(registrations)


def test_combined_synthetic_uses_real_aliases_and_matching_legal_completions() -> None:
    prepared = _synthetic()
    tables = completion_tables(prepared)
    assert len(prepared.slot.physical_to_folded) == 2380
    assert len(writer_layout(prepared).work_wires) == 21
    assert tables.zero.values[:1228] == tables.alternate.values[:1228]
    assert tables.zero.values != tables.alternate.values
    assert any(value >> 94 == 1 for value in tables.zero.values)
