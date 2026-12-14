"""Replay the three normalized orbit searches and their independent local obstruction."""

import importlib
from itertools import combinations

import pytest

from qcompile.io import canonical_json, read_json, sha256


@pytest.fixture
def api(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("dqi_normalized41")


def record(api, name):
    return read_json(api.EVIDENCE / "normalized" / f"{name}.json")


def test_registration(api, project_root):
    reg = record(api, "registration")
    assert reg["queue"] == api.QUEUE == [[99, 299], [99, 328], [299, 328]]
    assert reg["survey"] == sha256(api.SURVEY) == api.SURVEY_SHA
    assert reg["design"] == sha256(api.SPEC / "normalized41.md")
    assert reg["control"] == sha256(api.EVIDENCE / "alternate-frames.json")
    assert reg["seconds_per_solve"] == api.SECONDS == 300
    for driver, digest in reg["tools"].items():
        assert sha256(project_root / "tools" / driver) == digest
    assert record(api, "comparison") == read_json(api.EVIDENCE / "endpoints/comparison.json")
    replay = record(api, "replay")
    assert replay["backend"] == reg["backend"]
    assert replay["driver"] == sha256(project_root / "tools/dqi_normalized41_replay.py")
    assert replay["inputs"] == {
        f"{x}-{y}.json": sha256(api.EVIDENCE / f"normalized/{x}-{y}.json") for x, y in api.QUEUE
    }


@pytest.mark.parametrize("x,y", [(99, 299), (99, 328), (299, 328)])
def test_synthesis_and_conflict(api, x, y):
    f = api.FieldTest()
    saved = record(api, f"{x}-{y}")
    evidence, args = api.prepare(f, f.orbit + [x, y])
    assert canonical_json(evidence) == canonical_json({k: saved[k] for k in evidence})
    assert saved["solver"]["status"] == "unsat" and "native" not in saved
    assert saved["solver"]["seconds"] <= saved["total_seconds"]
    assert [i for i, t in enumerate(args["fixed"]) if t is not None] == [9, 35]
    assert all(c["valid"] for c in args["cuts"])
    assert saved["target"] == 1 and len(args["domains"][1]) == 15
    assert saved["required"] == [2544, 3657] and saved["separator"] == 235
    assert len(saved["attainable"]) == 35
    for v in saved["required"] + saved["attainable"]:
        assert (v & 235).bit_count() % 2 == (v in saved["required"])
    # Each of the 15 endpoint vectors is orthogonal to both pins on each shared slice.
    for a in args["domains"][1]:
        for i in (9, 35):
            for t in args["active"][1] & args["active"][i]:
                for b in saved["pinned"][str(i)]:
                    assert (f.dual[api.bracket(a, b)] & f.inv[t]).bit_count() % 2 == 0
    assert sorted({api.bracket(a, b) for a, b in combinations(args["domains"][1], 2)}) == saved["attainable"]


def test_enumeration_without_normalization(api):
    check = importlib.import_module("dqi_normalized41_replay")
    records = [record(api, f"{x}-{y}") for x, y in api.QUEUE]
    labels = [case["labels"] for case in records]
    result = check.replay(api.FIELD, labels)
    assert result == record(api, "replay")["result"]
    assert result["matrices_by_g9"] == {"3059": 0, "4056": 36}
    assert all(r["attainable"] == result["attainable"] for r in records)
    labels[-1][-1] = 1
    with pytest.raises(ValueError, match="different tight system"):
        check.replay(api.FIELD, labels)


def test_reject_wrong_normalization(api):
    cut = record(api, "99-299")["cut"]
    with pytest.raises(ValueError, match="inconsistent normalized"):
        api.anchors(api.MATRIX, 4056, 3656)
    with pytest.raises(ValueError, match="unexpected determinant"):
        api.normalized_pair(dict(cut, valid=[[3059, 3657]]))
    with pytest.raises(ValueError, match="does not cover"):
        api.normalized_pair(dict(cut, null_basis=[1, 2, 4, 8]))


def test_partial_recovery(api):
    control = record(api, "control")
    alt = read_json(api.EVIDENCE / "alternate-frames.json")
    assert control["native"] == alt["controls"]
    terms = api.transfer(api.original(alt["terms"]), alt["frame"], api.CANONICAL)
    assert api.check(control["terms"], terms, 42) == [0] * 24
    assert control["status"] == "sat"
    pytest.importorskip("z3")
    f = api.FieldTest()
    labels = [v for _, _, v in terms]
    active, words = api.system(f, labels)
    fixed = list(terms)
    fixed[1] = None
    u, v, _ = terms[1]
    domain = [api.map_pair(x, f.reverse) for x in (u, v, u ^ v)]
    recovered = api.solve(f, labels, active, words, [], fixed, domains={1: domain})
    assert recovered["terms"] == control["terms"]
    assert api.solve(f, labels, active, words, [], fixed, domains={1: domain[:1]})["status"] == "unsat"
