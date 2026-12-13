"""Independent replay of bounded field-product controls and search decisions."""

import copy
import importlib
from types import SimpleNamespace

import pytest

from qcompile.io import read_json, sha256


@pytest.fixture
def api(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return SimpleNamespace(
        run=importlib.import_module("dqi_bounded_synthesis"),
        product=importlib.import_module("dqi_patch_product"),
        solver=importlib.import_module("dqi_patch_solver"),
    )


def common(api):
    return [r["terms"] for r in api.run.inputs()["constraints"] if r["calls"] == 2187]


def test_integrity(api, monkeypatch):
    run = api.run
    data = run.inputs()
    jobs = run.queue(data["challenge"])
    assert len(jobs) == 112 and len({(j["mask"], j["sites"], j["cost"]) for j in jobs}) == 112
    assert [(j["alphabet22"], j["cost"]) for j in jobs] == [(36, 22)] * 18 + [(36, 23)] * 18 + [
        (4095, 22)
    ] * 38 + [(4095, 23)] * 38
    group = data["challenge"]["models"]["2187"]["eight_group_check"]
    group["unresolved_36_labels"][0] = group["unresolved_4095_labels"][0]
    with pytest.raises(ValueError, match="Duplicate"):
        run.queue(data["challenge"])
    monkeypatch.setattr(run, "PIN", "bad")
    with pytest.raises(ValueError, match="Registry"):
        run.inputs()


def test_pairing_and_limited_solver(api, monkeypatch):
    patch = api.solver.Patch(common(api), 4066)
    assert patch.screen(api.solver.FALSE_LIST) == dict(status="inverse", label=1, tight=899, dimension=4)
    assert patch.screen([1] * 22)["status"] == "rank"
    for cost in (22, 23):
        labels = api.solver.dictionary_for(patch, True, cost, 36071)
        assert len(labels) == (36 if cost == 22 else 80)
        assert set(api.solver.FALSE_LIST) <= set(labels)
    monkeypatch.setattr(api.solver, "milp", lambda *args, **kw: SimpleNamespace(status=1, x=None))
    result = api.solver.search(patch, 22, True, 36071)
    assert [a["status"] for a in result["attempts"]] == ["limited"] * 4


def test_withheld_triplet(api):
    pytest.importorskip("z3")
    modes = common(api)
    control = api.product.original(modes)
    patch = api.solver.Patch(modes, 1)
    result = patch.solve(patch.labels)
    assert result["status"] == "model"
    api.product.check(result["terms"] + control[3:], control, 42)


def test_cross_basis_and_mutations(api):
    run = api.run
    cases = run.templates(run.inputs())
    for sites in (1308, 2187):
        source, frame = cases[sites]
        target, other = cases[3495 - sites]
        original = api.product.original(source)
        model = api.product.transfer(original, frame, other)
        reference = api.product.original(target)
        assert api.product.check(model, reference, 42) == [0] * 24
        with pytest.raises(ValueError, match="Quadratic"):
            api.product.check(model + [(1, 2, 1)], reference, 43)
        with pytest.raises(ValueError, match="count"):
            api.product.check(model, reference, 40)
        with pytest.raises(ValueError, match="Invalid"):
            api.product.check([(1, 1, 4)], [], 1)


def test_mixed_parities_and_dirty_output(api):
    # a*(a+b) = a + a*b. This tests the second pivot after the first was changed.
    a, b = 0b1101, 0b1100
    gate = [(a, a ^ b, 0xA11)]
    control = [(a, b, 0xA11)]
    linear = api.product.check(gate, control, 1)
    assert any(linear)
    code = api.product.lower(gate, linear)
    for k in range(16):
        for output in [0, 1, 0x123, 0xFFF]:
            word = initial = k | (output << 24)
            for step in range(2):
                for line in code.splitlines():
                    op, *fields = line.split()
                    *controls, target = [int(q[1:]) for q in fields]
                    assert len(set(controls + [target])) == len(controls) + 1
                    assert len(controls) == {"CX": 1, "CCX": 2}[op]
                    if all(word >> c & 1 for c in controls):
                        word ^= 1 << target
                flip = (k & a).bit_count() & (k & b).bit_count() & 1
                assert word == initial ^ (0xA11 << 24 if flip and step == 0 else 0)


def test_price_sensitivity(api):
    results = api.run.comparison(api.run.inputs()["budget"])
    prices = {(r["width"], r["removed"], r["q36_net"], r["errors"]): r["worse"] for r in results}
    assert len(prices) == 30
    assert prices[900, 6138, 0, 1] < 33.8 < prices[900, 6140, 0, 1]
    assert prices[902, 6990, 0, 1] < 33.8 < prices[901, 6990, 0, 1]
    assert prices[900, 6990, 0, 1] == pytest.approx(33.831013147, abs=1e-8)
    assert prices[900, 6990, 0, 2] < 33.8 < prices[900, 6990, 2, 2] < prices[900, 6990, 3, 2]


def test_missing_and_forged_receipts(api):
    job = dict(alphabet22=36, cost=22)
    record: dict = dict(job=job, attempts=[dict(status="limited") for _ in range(4)])
    assert api.run.summarize([job], [record])["36/22"]["limited"] == 4
    with pytest.raises(ValueError, match="Incomplete"):
        api.run.summarize([job], [])
    bad = copy.deepcopy(record)
    bad["attempts"][0] = dict(status="verified_product", native={"2187": {}})
    with pytest.raises(ValueError, match="native"):
        api.run.summarize([job], [bad])
    record["attempts"].pop()
    with pytest.raises(ValueError, match="Missing"):
        api.run.summarize([job], [record])


def test_campaign_replay(api, project_root):
    """Replay the pinned proposals without needing a native backend or a solver."""
    path = project_root / "docs/evidence/score338-20261213/bounded.json"
    assert sha256(path) == "0032b233ab9817626af941b4bfba141a664f587f1fc0d2d3a1e05e998bc79cf8"
    study = read_json(path)
    reg = study["registration"]
    assert reg["registry"] == api.run.PIN
    assert reg["design"] == sha256(api.run.SPEC / "design.md")
    for name, digest in reg["tools"].items():
        assert sha256(project_root / "tools" / name) == digest
    data = api.run.inputs()
    jobs = api.run.queue(data["challenge"])
    assert jobs == reg["jobs"]
    assert api.run.summarize(jobs, study["cases"]) == study["summary"]
    templates = api.run.templates(data)
    for sites, (modes, _) in templates.items():
        control = study["controls"][str(sites)]
        base = api.product.original(modes)
        api.product.check(control["held_out"] + base[3:], base, 42)
        for group in ("original", "restored"):
            for target in ("1308", "2187"):
                row = control[group][target]
                assert row["ccx"] == 42 and row["qubits"] == 36 and row["basis"] + row["extra"] == 256
                assert row["phase_clean"] and row["restored"]
    for result in study["cases"]:
        job = result["job"]
        patch = api.solver.Patch(templates[job["sites"]][0], job["mask"])
        pool = api.solver.dictionary_for(patch, job["alphabet22"] == 36, job["cost"], job["seed"])
        assert result["dictionary"] == api.run.identity(pool)
        seen = set()
        for item in result["attempts"]:
            if item["status"] == "solver_no_list":
                assert item["solver"] == 2
                continue
            labels = item["labels"]
            assert len(labels) == job["cost"] and set(labels) <= set(pool)
            if item["status"] == "duplicate":
                assert tuple(labels) in seen
            else:
                seen.add(tuple(labels))
                rejection = patch.screen(labels)
                assert rejection["status"] == "inverse"
                assert rejection.items() <= item.items()
    for expected, row in zip(api.run.comparison(data["budget"]), study["projections"], strict=True):
        assert expected["worse"] == pytest.approx(row["worse"], abs=1e-10)
