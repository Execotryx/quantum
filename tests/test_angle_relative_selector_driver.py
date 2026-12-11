"""Verify the conditional selector driver's evidence and scope checks."""

import argparse
from hashlib import sha256
from pathlib import Path

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION
from qcompile.chemistry.relative_selector import SelectorResult
from qcompile.io import read_json, write_json
from tools import chem_angle_relative_selector as driver


def test_selector_activation_is_bound_to_negative_complete_primary_record() -> None:
    comparison = {
        "schema": "angle-completion-factorial-comparison-v1",
        "round_registration_sha256": driver.ROUND_SHA256,
        "experiment_base_sha": driver.BASE,
        "family_expansion_admitted": False,
        "matched_complete_cells": 4,
        "symmetric_slot_zero_body_ceiling": 810,
        "selected_body_cost": 820,
        "cells": {cell: {"complete_body_cost": 820} for cell in "ABCD"},
    }
    entry = driver._decision_scope(comparison)
    assert entry["comparison_commit"] == driver.COMPARISON_COMMIT
    with pytest.raises(ValueError, match="negative primary decision"):
        driver._decision_scope({**comparison, "family_expansion_admitted": True})
    comparison["cells"]["B"]["complete_body_cost"] = None
    with pytest.raises(ValueError, match="over the primary ceiling"):
        driver._decision_scope(comparison)


def test_target_scope_is_exact_and_excludes_raw_child() -> None:
    words = tuple(range(22, 117))
    requests = driver._target_requests(FOLDED_SELECTION, words)
    assert tuple(requests) == ("22", "23", "24", "25")
    for row in requests.values():
        assert row["target"] not in row["control_order"] and 7 not in row["control_order"]
        assert len(row["control_order"]) == 105 and row["feature_count"] == 5566
    request = requests["22"]
    result = {
        **request,
        "matrix_rows": request["physical_pairs"],
        "complete_body_cost": None,
        "native_verified": False,
        "status": "no_solution_in_grammar",
        "dual_verified": True,
    }
    assert driver._target_scope(request, result, tape=False) == "no_solution_in_grammar"
    with pytest.raises(ValueError, match="independently checked dual"):
        driver._target_scope(request, {**result, "dual_verified": False}, tape=False)
    with pytest.raises(ValueError, match="frozen target"):
        driver._target_scope(request, {**result, "matrix_rows": 2379}, tape=False)


def test_probe_closeout_preserves_raw_registered_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    registration = tmp_path / "registration.json"
    round_path = tmp_path / "round-input.json"
    comparison = tmp_path / "comparison.json"
    output = tmp_path / "probe"
    requests = driver._target_requests(FOLDED_SELECTION, tuple(range(22, 117)))
    record = {
        "schema": driver.REGISTRATION_SCHEMA,
        "execution_source_sha": driver.BASE,
        "entry": {},
        "lane": "original",
        "member": 0,
        "target_requests": requests,
        "source": {},
    }
    for artifact, payload in ((registration, record), (round_path, {}), (comparison, {})):
        write_json(artifact, payload)
    digest = sha256(registration.read_bytes()).hexdigest()
    prerequisite_digest = sha256(round_path.read_bytes()).hexdigest()
    monkeypatch.setattr(driver, "ROUND_SHA256", prerequisite_digest)
    monkeypatch.setattr(driver, "COMPARISON_SHA256", prerequisite_digest)
    monkeypatch.setattr(driver, "require_worker", lambda _memory: None)
    monkeypatch.setattr(driver, "_prepare", lambda *_args: (record, None, {}))
    monkeypatch.setattr(driver, "_source", lambda: {})

    def solve(_cut: object, target: int) -> SelectorResult:
        return SelectorResult(
            {
                **requests[str(target)],
                "matrix_rows": driver.PAIRS,
                "status": "no_solution_in_grammar",
                "dual_verified": True,
                "native_verified": False,
                "complete_body_cost": None,
            }
        )

    monkeypatch.setattr(driver, "solve_target", solve)
    args = argparse.Namespace(
        round=round_path,
        round_sha256=prerequisite_digest,
        comparison=comparison,
        comparison_sha256=prerequisite_digest,
        fixture_root=tmp_path,
        registration=registration,
        registration_sha256=digest,
        output=output,
    )
    result = driver.run_probe(args)
    assert result["status"] == "complete_verified" and result["probe_complete"]
    assert result["started_targets"] == [22, 23, 24, 25]
    assert result["complete_body_cost"] is None and not result["complete_family_verified"]
    inventory = read_json(output / "manifest.json")
    assert inventory["registration.json"]["sha256"] == digest
    assert inventory["primary-round.json"]["sha256"] == prerequisite_digest
    for target in requests:
        assert f"targets/{target}/request.json" in inventory
        assert f"targets/{target}/result.json" in inventory


def test_selector_output_cannot_enter_the_primary_round(tmp_path: Path) -> None:
    write_json(tmp_path / "round.json", {})
    with pytest.raises(ValueError, match="primary round"):
        driver._output_path(tmp_path / "selector")
