"""The user-approved fallback is independent of the paired 33.6 decision."""

from importlib import import_module
from pathlib import Path

import pytest

from qcompile.io import read_json


@pytest.fixture
def followup(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return import_module("paired_submission")


def test_fallback_keeps_parent_rejection(followup):
    parent = followup.screen(followup.PARENT)
    assert parent == read_json(followup.PARENT / "selection.json")
    assert parent["selected"] is None
    assert followup.route(parent["combinations"]) == ("public", False)
    assert followup.route(parent["combinations"][::-1]) == ("public", False)
    assert parent["selected"] is None
    with pytest.raises(ValueError, match="No valid"):
        followup.route([])


def test_prefer_proved_gain(followup):
    control = followup.controls(followup.PARENT)
    rows = followup.screen(followup.PARENT)["combinations"]
    better = rows[0] | dict(
        name="test",
        scenarios={r: [followup.project(control, r, i, saving=4) for i in range(4)] for r in followup.ROLES},
    )
    assert followup.route(rows + [better]) == ("test", True)


def test_no_short_search_in_submission_protocol(followup):
    with pytest.raises(ValueError, match="solver policy"):
        followup.basis(followup.PARENT)


@pytest.mark.parametrize("budget", [0, -1, 1801, True, 1.5])
def test_solver_budget_bounds(followup, budget):
    with pytest.raises(ValueError, match="1 to 1800"):
        import_module("v259_recovery").run(Path("."), Path("."), budget)
