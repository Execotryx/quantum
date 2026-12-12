"""Portable checks for the v259 gate. No salts or private inputs are needed."""

import importlib
import math
import shutil
from pathlib import Path

import numpy as np
import pytest

from qcompile.io import read_json, sha256, write_json

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/v259-336-20261213"


@pytest.fixture
def suite(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("v259_portfolio")


def test_receipts(suite):
    assert suite.screen(EVIDENCE) == read_json(EVIDENCE / "selection.json")
    assert sha256(EVIDENCE / "registered-source.txt") == read_json(EVIDENCE / "registration.json")["source"]
    with pytest.raises(ValueError, match="No eligible"):
        suite.freeze(EVIDENCE, None)


def test_key_trace_and_pins(suite, tmp_path):
    trace = importlib.import_module("v259_trace")
    intake = importlib.import_module("v259_control")
    assert trace.relation(np.array([1, 3, 1]), np.array([1, 0, 1])) == (10, 2)
    with pytest.raises(ValueError, match="Conflicting"):
        trace.relation(np.array([1, 1]), np.array([1, 0]))
    with pytest.raises(ValueError, match="Duplicate"):
        intake.unique([("slot", 1), ("slot", 1)])
    with pytest.raises(ValueError):
        intake.check(tmp_path, {"../outside": "invalid"})
    with pytest.raises(ValueError):
        intake.check(EVIDENCE, {"angle.json": sha256(EVIDENCE / "trace.json")})


@pytest.mark.parametrize("name", ["trace", "angle", "public", "retained", "recovery", "control"])
def test_changed_screen(suite, tmp_path, name):
    for file in EVIDENCE.glob("*.json"):
        shutil.copy(file, tmp_path)
    path = tmp_path / f"{name}.json"
    data = read_json(path)
    if name == "trace":
        data["q29_entry_ones"] = 63
    elif name == "angle":
        data["slots"].pop()
    elif name == "public":
        data["historical"][0]["support"] = "changed"
    elif name == "retained":
        data["panels"][0]["raw_phase"] = 1
    elif name == "recovery":
        data["results"].pop()
    else:
        data["members"]["dfthcsos/submission.npz"] = "changed"
    write_json(path, data, replace=True)
    with pytest.raises(ValueError):
        suite.screen(tmp_path)


def test_exact_boundary(suite):
    base = dict.fromkeys(suite.NAMES, 168)
    costs = dict.fromkeys(suite.NAMES, 5)
    assert suite.price(base, costs)["passes"]
    assert not suite.price(base, costs | {"dqi": math.nextafter(5.0, 6.0)})["passes"]
    assert suite.price(base, costs | {"dqi": math.nextafter(5.0, 4.0)})["passes"]
    for invalid in [0, -1, float("nan"), float("inf"), True]:
        with pytest.raises(ValueError):
            suite.price(base, costs | {"invsqrt": invalid})
    with pytest.raises(ValueError):
        suite.price(base, {})


def test_thresholds(suite):
    c = suite.controls(EVIDENCE)
    for r, score in zip(suite.ROLES, [33.57994040, 33.58001114], strict=True):
        rows = suite.budgets(c)[r]
        assert [p["angle_per_pass"] for p in rows] == [12, 8, 4, 0, 0]
        assert abs(rows[0]["score"] - score) < 1e-8
        assert suite.project(c, r, 1, saving=3.75)["passes"]
        assert not suite.project(c, r, 1, saving=2.75)["passes"]
        assert suite.project(c, r, 1, saving=2, angle=5)["passes"]
        assert not suite.project(c, r, 2, saving=4)["passes"]


def test_worst_role_and_tie(suite):
    c = suite.controls(EVIDENCE)

    def option(name, net, changes) -> dict:
        return dict(
            name=name,
            members={"c": name},
            changes=changes,
            scenarios={r: [suite.project(c, r, e, saving=net) for e in range(4)] for r in suite.ROLES},
        )

    bad = option("only-zero", 0, 0)
    assert suite.choose([bad]) is None
    good = option("a", 4, 1)
    other = option("b", 4, 2)
    only = option("c", 5, 0)
    only["scenarios"]["development"] = bad["scenarios"]["development"]
    assert suite.choose([bad, only, other, good]) == "a"
    assert suite.choose([good, other, only]) == "a"


def test_salts(suite):
    with pytest.raises(ValueError):
        suite.reserve(read_json(suite.LEGACY / "registration.json")["salts"])
    with pytest.raises(ValueError):
        suite.reserve(dict.fromkeys(suite.ROLES, "aa" * 32))
    suite.reserve(dict(zip(suite.ROLES, ["aa" * 32, "bb" * 32], strict=True)))


def test_sign_lowering(suite):
    s = importlib.import_module("v259_lower")
    old = importlib.import_module("invsqrt_q36_carry_loan")
    # Nontrivial affine factors and reused temporary products.
    for graph in [
        [[6, 10], [4, 512], [8, 1024], [2048 + 512 + 3]],
        [[2, 4], [8, 16], [32, 64], [128, 256], [512, 1024], [2048, 4096], [8192 + 16384]],
    ]:
        out = old.Emitter()
        s.lower(out, graph)
        out.emit(f"Z q35 if b{old.LOAN}")
        old.check_recovery(out.lines, s.anf(graph))
        with pytest.raises(ValueError):
            old.check_recovery(out.lines[:-1], s.anf(graph))
        with pytest.raises(ValueError):
            old.check_recovery([line for line in out.lines if not line.startswith("CZ ")], s.anf(graph))
    with pytest.raises(ValueError):
        s.schedule([[2, 512], [512]])


def test_bounded_search(suite):
    s = importlib.import_module("v259_recovery")
    _, x = s.planes(8)
    assert s.lower_bound((1 << 256) - 1, x[0] & x[1] & x[2] & x[3] & x[4])["hits"] > 0
    assert s.carry_search()["mean"] == "41/4"
    assert s.carry_search(3)["status"] == "capped"


def test_bound_checkpoint(suite, tmp_path):
    s = importlib.import_module("v259_recovery")

    def first(n):
        return {"products": n, "status": "capped"}

    def unexpected(_):
        pytest.fail("checkpoint should not be rerun")

    expected = s.resume_or_solve(tmp_path, 5, "registered", first)
    assert s.resume_or_solve(tmp_path, 5, "registered", unexpected) == expected
    with pytest.raises(ValueError, match="checkpoint"):
        s.resume_or_solve(tmp_path, 5, "other", unexpected)
    path = tmp_path / "sat5.json"
    row = read_json(path)
    row["result"]["status"] = "unsat"
    write_json(path, row, replace=True)
    with pytest.raises(ValueError, match="checkpoint"):
        s.resume_or_solve(tmp_path, 5, "registered", unexpected)


def test_optional_solver_rejects_only_one_realization(suite):
    pytest.importorskip("z3")
    s = importlib.import_module("v259_recovery")
    lower = importlib.import_module("v259_lower")
    ones, x = s.planes(8)
    seen = []

    def schedule(graph):
        seen.append(graph)
        if len(seen) == 1:
            raise ValueError("blocked realization")
        return lower.schedule(graph)

    result = s.solve(ones, x[0] & x[1], 1, 5, model_limit=2, schedule=schedule)
    assert result["status"] == "sat" and len(result["rejected"]) == 1
    assert seen[0] != seen[1]


def test_angle_observers(suite):
    a = importlib.import_module("v259_angle")
    words = np.arange(a.N * 75).reshape(a.N, 75) % 128
    assert np.array_equal(np.bitwise_xor.accumulate(a.transitions(words), axis=1).reshape(words.shape), words)
    assert not a.affine([1, 2, 4], 1, 1, 15)
    assert a.affine([1, 2, 4], 1, 6, 7)
    assert a.basis_window([("CCX", []), ("HMR", [])], [], [(0, 1, 2), (2, 3, 4)], 0, 1) == "observer"
    with pytest.raises(ValueError):
        a.scan("X q47", np.zeros_like(words), 0)


def test_paired_remainders(suite):
    s = importlib.import_module("v259_invariants")
    field = s.GF4096()
    old = [0, 2837, 0, 1, 0, 1]
    new = s.padding(30, field)
    for a, b in [([1], old), (old, [1])]:
        with pytest.raises(ValueError, match="remainder"):
            s.switch_pair(a, b, old, new, field)
    assert s.switch_pair(old, old, old, new, field) == (new, new)
    for n in (0, 17, 30, 33, 35):
        s.counterfactual({j: field.exp[j] for j in range(n)}, field)


@pytest.mark.parametrize(
    "mutation", ["salt", "contract", "role", "request", "coverage", "member", "counter", "cost", "complete"]
)
def test_review_real_receipts(suite, tmp_path, mutation):
    # Exercise the role validator on authentic earlier packets without a new run.
    r = "development"
    f = read_json(suite.LEGACY / "registration.json")
    for name in ("control", "registration"):
        shutil.copy(EVIDENCE / f"{name}.json", tmp_path)
    write_json(tmp_path / "freeze.json", f)
    folder = tmp_path / r / "verification"
    folder.mkdir(parents=True)
    for part in ("verification", "request"):
        shutil.copy(suite.LEGACY / f"{r}-{part}.json", folder / f"{part}.json")
    report, paths = suite.review(tmp_path, f, r)
    assert len(paths) == 18 and report["errors"] == 1 and not report["passes"]
    path = folder / "verification.json"
    raw = read_json(path)
    results = raw["official_results"]
    if mutation == "salt":
        f["salts"][r] = "wrong"
    elif mutation == "contract":
        raw["contract_hash"] = "changed"
    elif mutation == "role":
        raw["role"] = "confirmation"
    elif mutation == "request":
        raw["request_hash"] = "bad"
    elif mutation == "coverage":
        results["coverage_counts"]["invsqrt"]["completed"] -= 1
    elif mutation == "member":
        raw["artifact_hashes"]["dqi.kmb"] = "bad"
    elif mutation == "counter":
        results["raw_verifier_results"]["dqi"]["phase_errors"] += 1
    elif mutation == "cost":
        results["costs"]["dqi"] -= 1
    else:
        raw["complete"] = False
    write_json(path, raw, replace=True)
    from qcompile.errors import ValidationError

    with pytest.raises((ValueError, ValidationError)):
        suite.review(tmp_path, f, r)
