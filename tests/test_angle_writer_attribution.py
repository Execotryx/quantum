from dataclasses import replace
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools.chem_angle_writer_attribution import PRIMARY, _attempt, _validate_pair, analyze

ROOT = Path(__file__).resolve().parents[1]


def test_frozen_response_attribution():
    report = analyze(ROOT)
    assert report["raw_attempts"] == 708
    assert not report["historical_records_changed"]
    assert not any(
        report[field]
        for field in ("budget_admitted", "candidate_native_verified", "source_qualified", "release_verified")
    )
    for lane, result in report["lanes"].items():
        assert result["raw_attempts"] == 354
        assert result["logical_variants"] == 192
        assert result["equal_cost_allocation_pairs"] == 162
        assert result["natural_mask_xors"] == [(1, 2), (2, 1)]
        assert not result["recovered_coordinate_advantage"]
        assert result["basis_cost_response"]
        assert result["strongest_affine_control_combined"] == 12_470
        assert len({row["attempt"] for row in result["attempts"]}) == 354
        original = lane == "original"
        assert result["legacy_sharing_response"] == original
        assert result["capacity_cost_response"] == original
        basis = result["categories"]["basis"]
        capacity = result["categories"]["low_capacity"]
        assert (basis["matches"], basis["saves"], basis["maximum_saving"]) == (
            236,
            170 if original else 146,
            186 if original else 158,
        )
        assert (capacity["matches"], capacity["saves"], capacity["maximum_saving"]) == (
            162,
            12 if original else 0,
            40 if original else 0,
        )
        retained = result["families"]["retained232"]
        assert retained["same_backend_map_improvement"] == (3596 if original else -2216)
        assert retained["strongest_control_improvement"] < 0

    original = report["lanes"]["original"]
    capacity_example = original["weighted_examples"]["low_capacity"]
    completed = report["lanes"]["completed"]["weighted_examples"]["basis"]
    assert original["categories"]["basis"]["maximum_legacy_sharing_saving"] == 120
    assert (capacity_example["baseline"]["charge"], capacity_example["candidate"]["charge"]) == (91760, 91720)
    assert capacity_example["weighted_high_cost_saved"] == 40
    assert completed["weighted_high_cost_saved"] == 158
    for report, reuses, recreations in ((capacity_example, 25, 15), (completed, 0, 0)):
        for comparison in ("baseline", "candidate"):
            assert report[comparison]["high_reuses"] == reuses
            assert report[comparison]["high_recreations"] == recreations
        assert report["changed_high_function_lifetimes"]
    tie = original["recovery_control_replay"]
    assert tie["complete_charge_saved"] == 0
    assert tie["candidate"]["recovered_wires_serving_products"] == [27]
    assert tie["baseline"]["recovered_wires_used"] == []
    assert not tie["recovered_coordinate_advantage"]


@pytest.mark.parametrize("changed", ["wrapper", "map", "width"])
def test_basis_attribution_rejects_changed_control(changed):
    import json

    directory = ROOT / PRIMARY
    baseline = "completed/attempts/slot-0-000.json"
    switched = "completed/attempts/slot-0-002.json"
    with ZipFile(directory / "campaign.zip") as archive:
        base = _attempt(baseline, json.loads(archive.read(baseline)))
        candidate = _attempt(switched, json.loads(archive.read(switched)))
    _validate_pair(base, candidate, "basis")

    if changed == "map":
        candidate = replace(candidate, map_sha256="f" * 64)
    elif changed == "width":
        observation = candidate.observation
        choice = replace(observation.choice, allocation=replace(observation.choice.allocation, width=129))
        candidate = replace(candidate, observation=replace(observation, choice=choice))
    else:
        observation = candidate.observation
        stage_counts = {**observation.stage_counts, "encode": {"CX": 1, "charged": 0}}
        candidate = replace(candidate, observation=replace(observation, stage_counts=stage_counts))
    with pytest.raises(ValueError, match="matched evidence"):
        _validate_pair(base, candidate, "basis")
