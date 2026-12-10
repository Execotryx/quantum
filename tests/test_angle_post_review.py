from fractions import Fraction
from pathlib import Path

import pytest

from qcompile.io import identity, sha256, write_json
from tools import chem_angle_post_review as review


def test_directional_sum_at_exact_threshold_and_reserve():
    baselines = dict.fromkeys(("dqi", "invsqrt", "dfthcsos"), 35)
    companions = {"dqi": 1, "invsqrt": 1}
    fit = review.directional_budget(baselines, companions, 1, 0.125, 1, "3/2", "11/2")
    assert fit["sum_cap"] == "7"
    assert fit["directional_sum"] == "7"
    assert fit["threshold_met"] and not fit["reserve_met"]
    miss = review.directional_budget(
        baselines, companions, 1, 0.125, 1, "3/2", Fraction("11/2") + Fraction(1, 10**30)
    )
    assert not miss["threshold_met"]
    changed = review.directional_budget(baselines, companions, 2, 0.125, 1, "3/2", "11/2")
    assert changed["sum_cap"] == "3" and not changed["threshold_met"]
    with pytest.raises(ValueError, match="nonnegative"):
        review.directional_budget(baselines, companions, 2, 0.125, 1, -1, 0)


def test_held_budget_replays_archived_binary64_values():
    result = review.bound_budget(review.ROOT, "1251", "1249")
    assert (
        result["sum_cap"] == review.review_inputs(review.ROOT)["held_economics"]["directional_sum_cap_exact"]
    )
    assert Fraction(result["remaining_sum_room"]) > 0
    assert (result["equal_integer_cap"], result["reserve_equal_integer_cap"]) == (1250, 1014)
    assert result["threshold_met"] and not result["reserve_met"] and not result["source_eligible"]
    assert not review.bound_budget(review.ROOT, 1251, 1250)["threshold_met"]
    close = Fraction(result["sum_cap"]) - 1251
    assert review.bound_budget(review.ROOT, 1251, close)["threshold_met"]
    assert not review.bound_budget(review.ROOT, 1251, close + Fraction(1, 10**50))["threshold_met"]


def test_closure_prices_and_stage_table_pins_are_independently_enforced(tmp_path: Path, monkeypatch):
    for name in review.CLOSURE_FILES:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    portfolio = tmp_path / "src/qcompile/portfolio.py"
    scoring = tmp_path / "src/qcompile/reference/scoring.py"
    scoring.parent.mkdir(parents=True)
    for dependency in (portfolio, scoring):
        dependency.write_text("original")
    intake = tmp_path / "intake.json"
    write_json(intake, {})
    archive_pins = {}
    groups = {}
    for group in ("table", "positive_recovery"):
        items = groups[group] = {}
        for role in review.INPUT_GROUPS[group]:
            file = tmp_path / role
            file.write_bytes(role.encode())
            pin = dict(role=role, original_repository_path=role, expected_sha256=sha256(file))
            archive_pins[role] = pin
            items[role] = {**pin, "outcome": "recovered_exact"}
    monkeypatch.setattr(review, "revision", lambda *_args: "execution")
    monkeypatch.setattr(review, "measured_companions", lambda _root: {})
    monkeypatch.setattr(
        review, "review_inputs", lambda _root: {"missing_primary_inputs": list(archive_pins.values())}
    )
    sources = review.source_closure(tmp_path)
    plan = dict(
        schema=review.EXECUTION_SCHEMA,
        reviewed_commit=review.REVIEW_BASE,
        execution_commit="execution",
        source_files=sources,
        source_closure_sha256=identity(sources),
        intake={"path": intake.name, "sha256": sha256(intake)},
        companion_registration_sha256=review.COMPANION_PLAN_SHA,
        companion_observations={},
        inputs_by_stage=groups,
    )
    receipt = tmp_path / "registration.json"
    write_json(receipt, plan)
    digest = sha256(receipt)
    assert review.verify_execution(tmp_path, receipt, digest, "table") == plan
    for dependency in (portfolio, scoring):
        dependency.write_text("substitute")
        with pytest.raises(ValueError, match="dependency closure"):
            review.verify_execution(tmp_path, receipt, digest, "portable")
        dependency.write_text("original")
    substitute = tmp_path / "original_padded_npz"
    substitute.write_bytes(b"replacement table")
    assert review.verify_execution(tmp_path, receipt, digest, "portable") == plan
    with pytest.raises(ValueError, match="Frozen bytes changed"):
        review.verify_execution(tmp_path, receipt, digest, "table")
    groups["table"]["original_padded_npz"]["expected_sha256"] = sha256(substitute)
    other = tmp_path / "altered.json"
    write_json(other, plan)
    with pytest.raises(ValueError, match="changed the historical"):
        review.verify_execution(tmp_path, other, sha256(other), "table")
