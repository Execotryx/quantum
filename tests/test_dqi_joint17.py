"""Portable receipt checks for the complete 17-class continuation."""

import importlib
import os
import subprocess

import pytest

from qcompile.io import read_json, sha256


@pytest.fixture
def api(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("dqi_joint17")


def test_selection_and_mutations(api):
    screen = read_json(api.SOURCE / "screen.json")
    audit = read_json(api.SOURCE / "audit.json")
    queue = api.remaining(screen, audit)
    assert len(queue) == 17 and queue[:2] == [[448, 396, 220], [448, 396, 336]]
    assert queue[-1] == [388, 299, 3165]
    assert {tuple(c) for c in queue}.isdisjoint(tuple(r["case"]) for r in audit["checks"])
    audit["checks"].pop()
    with pytest.raises(ValueError, match="coverage"):
        api.remaining(screen, audit)
    audit["checks"].append(dict(case=queue[0]))
    with pytest.raises(ValueError, match="disagree"):
        api.remaining(screen, audit)


def test_registration_and_controls(api, project_root):
    root = api.EVIDENCE / "joint17"
    reg = read_json(root / "registration.json")
    assert reg["audit"] == api.AUDIT == sha256(api.SOURCE / "audit.json")
    assert reg["screen"] == api.SCREEN == sha256(api.SOURCE / "screen.json")
    assert reg["queue"] == api.remaining(
        read_json(api.SOURCE / "screen.json"), read_json(api.SOURCE / "audit.json")
    )
    assert reg["seconds_per_search"] == 300 and reg["worker_count"] == 1
    assert reg["design"] == sha256(api.SPEC / "joint17.md")
    for driver, digest in reg["tools"].items():
        assert sha256(project_root / "tools" / driver) == digest
    prior = read_json(api.SOURCE / "registration.json")
    for k in ("backend", "control", "versions", "registry", "seed"):
        assert reg[k] == prior[k]
    control = read_json(root / "control.json")
    assert control["status"] == "sat" and len(control["terms"]) == 42
    assert control["native"] == read_json(api.SOURCE / "controls.json")["positive"]["native"]
    assert read_json(root / "comparison.json") == read_json(api.SOURCE / "comparison.json")


def test_replay_bindings(api, project_root):
    root = api.EVIDENCE / "joint17"
    replay = read_json(root / "replay.json")
    policy = read_json(root / "replay-registration.json")
    assert replay["policy"] == sha256(root / "replay-registration.json")
    assert policy["driver"] == sha256(project_root / "tools/dqi_joint17_replay.py")
    assert policy["design"] == sha256(api.SPEC / "joint17-replay.md")
    assert policy["registration"] == sha256(root / "registration.json")
    assert policy["control"] == sha256(root / "control.json")
    for name, digest in policy["sources"].items():
        assert sha256(project_root / "tools/dqi_orbit_replay" / name) == digest
    queue = read_json(root / "registration.json")["queue"]
    assert [r["case"] for r in replay["results"]] == queue
    for r in replay["results"]:
        _, x, y = r["case"]
        path = root / f"{x}-{y}.json"
        record = read_json(path)
        assert sha256(path) == r["source"] and record["case"] == r["case"]
        if "pair" in record:
            assert r["first"] == record["pair"][0]
        assert r["visits"] and all(n > 0 for n in r["visits"])
        assert r["status"] == "excluded" and "native" not in record
        if (x, y) == (299, 3165):
            assert record["solver"] == {"status": "unknown", "reason": "timeout"}
            assert sum(r["visits"]) == 1844558
        else:
            assert record["solver"]["status"] == "unsat"
            assert "polar" not in record["blocked"]


def test_class_accounting(api):
    survey = read_json(api.EVIDENCE / "endpoints/pair-screen.json")
    initial = {tuple(row) for row in survey["survivors"]}
    previous = {tuple(r["case"]) for r in read_json(api.SOURCE / "audit.json")["checks"]}
    final = {tuple(r["case"]) for r in read_json(api.EVIDENCE / "joint17/replay.json")["results"]}
    normalized = {(466, 99, 299), (466, 99, 328), (466, 299, 328)}
    assert len(initial) == 51 and len(previous) == 31 and len(final) == 17
    assert normalized | previous | final == initial


def test_independent_replay_from_other_anchor(api):
    binary = os.environ.get("DQI_ORBIT_REPLAY")
    if not binary:
        pytest.skip("set DQI_ORBIT_REPLAY to the release executable")
    original = read_json(api.EVIDENCE / "joint17/replay.json")["results"][-1]
    assert original["case"] == [388, 299, 3165] and original["first"] == 9
    result = subprocess.run(
        [binary, "22", "299", "3165"], check=True, capture_output=True, text=True, timeout=310
    )
    assert result.stdout.split()[0] == "excluded"
