"""Test counterexample insertion and keep partial sign matches out of circuit pricing."""

from importlib import import_module

import pytest


@pytest.fixture
def search(project_root, monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return import_module("q36_refine")


def test_cubic_sign_and_counterexamples(search):
    trace = []
    row = search.refine(255, 128, 2, 10, trace.append)
    assert row["status"] == "sat"
    assert row["compute_count"] == 2
    assert [search.evaluate(row["graph"], k) for k in range(8)] == [0] * 7 + [1]
    active = {0, 1, 2, 4}
    for event in trace:
        wrong = [k for k in range(8) if search.evaluate(event["graph"], k) != (k == 7)]
        assert not active.intersection(wrong)
        assert event["mismatch"] == wrong[0]
        assert event["matches"] == 8 - len(wrong)
        active.add(wrong[0])
    assert row["active_keys"] == sorted(active)


def test_cubic_requires_more_than_one_product(search):
    trace = []
    row = search.refine(255, 128, 1, 10, trace.append)
    assert row["status"] == "unsat" and "graph" not in row
    assert trace and row["best_matches"] < 8
    # Dropping one key turns the target into a quadratic on the remaining keys.
    row = search.refine(255 ^ (1 << 3), 128, 1, 10, trace.append)
    assert row["status"] == "sat" and 3 not in row["active_keys"]


def test_reject_realizations_separately(search):
    def expensive(graph):
        return [("compute", 0)] * 10

    events = []
    row = search.refine(255, 136, 1, 10, events.append, limit=2, scheduler=expensive)
    assert row["status"] == "capped" and row["reason"] == "model limit"
    first, second = row["rejected"]
    assert first["graph"] != second["graph"]
    assert [e for e in events if "reason" in e] == [first, second]


def test_timeout_is_inconclusive(search):
    row = search.refine(255, 128, 2, 0, pytest.fail)
    assert row["status"] == "capped" and row["reason"] == "timeout"
    assert "graph" not in row and row["partial_models"] == 0
