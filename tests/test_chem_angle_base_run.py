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


def test_partial_pair_preserves_body_cost_and_scopes_family_gate(tmp_path: Path) -> None:
    import argparse

    from qcompile.io import read_json
    from tools.chem_angle_base_run import PROOF, _compare
    from tools.chem_angle_successor_contract import POLICY_SHA256

    entries = {}
    final_digests = {}
    for completion in COMPLETIONS:
        output = tmp_path / completion
        reg = tmp_path / f"{completion}.json"
        write_json(
            reg,
            {
                "schema": SCHEMA,
                "reservation_name": "base_member",
                "completion": completion,
                "source": {"branch": f"codex/angle-base-{completion}-v2", "execution_source_sha": "a" * 40},
                "fixtures": "/inputs",
                "output": str(output),
                "phase_commands": [],
            },
        )
        digest = sha256(reg)
        entries[completion] = {"path": str(reg), "sha256": digest}
        premises_path = "tensor/physical-premises.json"
        write_json(
            output / premises_path,
            {
                "policy_sha256": POLICY_SHA256,
                "lanes": {"original": [{"general_scalar_output_delta_rank": 90}] * 5},
            },
        )
        cost = {
            "complete_body_cost": 7335,
            "peak_work": 18,
            "cx": 190250,
            "tape_sha256": "b" * 64,
            "candidate_sha256": "c" * 64,
        }
        if completion == "zero":
            result_path = PROOF
            proof = {"status": "complete_arm", "arm": {"verified_snapshots": 64, "observed_best": cost}}
        else:
            result_path = "verification/verification-000000.json"
            proof = {"status": "verified_complete", **cost}
        write_json(output / result_path, proof)
        write_json(
            output / "manifest.json",
            {name: {"sha256": sha256(output / name)} for name in (premises_path, result_path)},
        )
        final = output / "final.json"
        write_json(
            final,
            {
                "status": "completed" if completion == "zero" else "timeout",
                "registration_sha256": digest,
                "manifest_sha256": sha256(output / "manifest.json"),
            },
        )
        final_digests[f"{completion}_final"] = sha256(final)

    pair = tmp_path / "pair.json"
    output = tmp_path / "comparison.json"
    write_json(pair, {"schema": "angle-base-matched-freeze-v2", "registrations": entries})
    _compare(argparse.Namespace(pair=pair, pair_sha256=sha256(pair), output=output, **final_digests))
    result = read_json(output)
    assert result["pilot_gate"]["status"] == "blocked_incomplete_matched_pair"
    assert result["arms"]["alternate"]["observed_best"]["complete_body_cost"] == 7335
    assert result["alternate_minus_zero"] is None
    assert result["selected_completion"] is None
