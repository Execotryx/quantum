"""Regression checks for conditional determinant search and the 48-class receipts."""

import importlib
import subprocess
from itertools import combinations, product

import pytest

from qcompile.io import canonical_json, read_json, sha256


@pytest.fixture
def api(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("dqi_triples41"), importlib.import_module("dqi_triples41_replay")


def test_condition_preserves_joint_projection(api):
    tr, _ = api
    rows = [[5, 1, 1, 2, 3], [1, 2, 3, 4, 5], [12, 0, 1, 0, 1]]

    def points(words):
        result = set()
        for params in product((0, 1), repeat=len(words[0]) - 1):
            values = [row[0] for row in words]
            for i, b in enumerate(params, 1):
                if b:
                    values = [v ^ row[i] for v, row in zip(values, words, strict=True)]
            result.add(tuple(values))
        return result

    all_points = points(rows)
    for g in tr.projection(rows[0]):
        partial = tr.condition(rows, 0, g)
        assert points(partial) == {p for p in all_points if p[0] == g}
        for h in tr.projection(partial[1]):
            assert points(tr.condition(partial, 1, h)) == {p for p in all_points if p[:2] == (g, h)}
    with pytest.raises(ValueError, match="impossible"):
        tr.condition(rows, 0, 256)


def test_basis_and_partner_enumeration(api):
    tr, _ = api
    for cols in ([], [1], [1, 2, 4], [1, 2, 4096, 8192, 16388]):
        values = sorted(tr.span(cols))
        assert sorted(tr.vectors(cols)) == values
        for required in ([0], [1, 2, 3], [3080]):
            expected = {
                (a, b) for a, b in combinations(values, 2) if b < (a ^ b) and tr.bracket(a, b) in required
            }
            choices = list(tr.extensions(cols, required, ordered=True))
            assert sorted(expected) == sorted(choices)
            assert bool(expected) == (next(tr.extensions(cols, required, ordered=False), None) is not None)


def test_matrix_orbits_cover_every_choice(api):
    tr, replay = api
    space = [0, 1, 2, 3, 4, 5, 6, 7]
    for det in (1, 2, 17):
        expected = {
            (a, b, c, d)
            for a, b, c, d in product(space, repeat=4)
            if tr.FIELD.mul(a, d) ^ tr.FIELD.mul(b, c) == det
        }
        observed = set()
        for m in tr.matrices(space, det):
            orbit = replay.orbit_size(tr.anchors(m, 1, det))
            assert not observed & orbit
            observed.update(orbit)
        assert observed == expected


def test_registered_survey_and_controls(api, project_root):
    tr, replay = api
    root = replay.SOURCE
    main = read_json(root / "registration.json")
    extra = read_json(root / "tie-registration.json")
    assert main["cases"] == tr.roster() and len(main["cases"]) == 48
    assert main["survey"] == sha256(tr.SURVEY) and main["previous"] == sha256(tr.PREVIOUS)
    assert main["seconds_per_search"] == extra["seconds_per_search"] == 300
    assert main["design"] == sha256(tr.SPEC / "triples48.md")
    assert extra["design"] == sha256(tr.SPEC / "triples48-ties.md")
    for name, digest in main["tools"].items():
        assert sha256(project_root / "tools" / name) == digest
    for name, digest in extra["inputs"].items():
        assert sha256(root / name) == digest
    screen = read_json(root / "screen.json")
    assert [r["case"] for r in screen["records"]] == main["cases"]
    assert tr.select(screen["records"]) == screen["queue"]
    assert replay.tied(screen) == extra["queue"]
    assert sum(r["passed"] for r in screen["records"]) == 22
    assert all(len(r["tested"]) == r["pairs"] for r in screen["records"] if r["passed"])
    assert read_json(root / "comparison.json") == read_json(tr.EVIDENCE / "normalized/comparison.json")
    controls = read_json(root / "controls.json")
    assert controls["positive"]["native"] == read_json(tr.EVIDENCE / "alternate-frames.json")["controls"]
    f = tr.FieldTest()
    assert [tr.screen(f, [466, *xy]) for xy in tr.QUEUE] == controls["negative"]
    assert not any(r["passed"] for r in controls["negative"])


def test_replay_and_searches(api):
    tr, replay = api
    root = replay.SOURCE
    survey = read_json(root / "screen.json")
    audit = read_json(root / "audit.json")
    assert audit["screen"] == sha256(root / "screen.json")
    assert audit["driver"] == sha256(tr.DRIVER.with_name("dqi_triples41_replay.py"))
    rejected = [r for r in survey["records"] if not r["passed"]]
    selection = survey["queue"] + replay.tied(survey)
    assert len(rejected) == 26 and len(selection) == 5
    assert [c["case"] for c in audit["checks"]] == selection + [r["case"] for r in rejected]
    f = tr.FieldTest()
    for c in audit["checks"][:5]:
        rank, x, y = c["case"]
        assert rank == 449
        saved = read_json(root / f"{x}-{y}.json")
        saved.pop("seconds")
        assert saved["solver"] == {"status": "unsat"} and "native" not in saved
        assert canonical_json(tr.search(c["case"])) == canonical_json(saved)
        assert replay.audit(f, c["case"], c["pair"], []) == c
    for c, r in zip(audit["checks"][5:], rejected, strict=True):
        failed = r["tested"][-1]
        assert "pins" not in failed and c["pair"] == failed["pair"]
        assert c["visits"]["2"] == sum(failed["failed"].values())
    # Revisit the earlier 300-second timeout using both algorithms.
    timeout = next(r for r in rejected if r["case"] == [450, 2, 373])
    assert tr.screen(f, timeout["case"]) == timeout
    assert replay.audit(f, timeout["case"], [9, 22], [8]) in audit["checks"]


def test_timeout_is_inconclusive(api, monkeypatch):
    tr, _ = api

    def timeout(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])

    monkeypatch.setattr(tr.subprocess, "run", timeout)
    result = tr.bounded([449, 247, 1559])
    assert result["solver"] == {"status": "unknown", "reason": "timeout"}
