"""Check endpoint certificates independently of the optional synthesis backend."""

import importlib
from functools import reduce
from itertools import combinations, permutations, product
from operator import xor

import pytest

from qcompile.io import read_json, sha256


@pytest.fixture
def api(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("dqi_orbit41")


def receipt(api, name):
    return read_json(api.EVIDENCE / "endpoints" / f"{name}.json")


def original_driver_hash(project_root, name):
    if name == "dqi_orbit41.py":
        # Both historical runs used 59e548d. The normalized registration pins today's encoder.
        return "417a56c3bb2de06aa98d17587ea83f2c46530bd67b31b8e78fb5969724d5acc1"
    return sha256(project_root / "tools" / name)


def test_affine_basis(api):
    assert api.affine([0, 7, 7, 12], 3) == [6, 7]
    with pytest.raises(ValueError, match="inconsistent"):
        api.affine([4, 5], 3)
    f = api.FieldTest()
    with pytest.raises(ValueError, match="rank deficit"):
        api.system(f, [1] * 41)
    alt = read_json(api.EVIDENCE / "alternate-frames.json")
    with pytest.raises(ValueError, match="inconsistent"):
        api.system(f, alt["trials"]["GF8"]["canonical"])


@pytest.mark.parametrize("extra,rank,n", [([2048, 1430], 469, 30), ([2, 373], 450, 28)])
def test_all_affine_columns(api, extra, rank, n):
    f = api.FieldTest()
    labels = f.orbit + extra
    record = receipt(api, f"orbit-{extra[-1]}")
    active, words = api.system(f, labels)
    assert labels == record["labels"] and len(record["tight"]) == n
    assert sorted(set().union(*active)) == record["tight"]
    assert record["rank"] == rank and record["free_bits"] == 492 - rank
    assert words == record["affine_words"]
    assert api.pair_cuts(f, active, words) == record["cuts"]
    # The intercept satisfies all RHS bits. Every other column is a homogeneous solution.
    packed = []
    for col, values in enumerate(zip(*words, strict=True)):
        assert len(values) == 41
        for g, xs in zip(values, active, strict=True):
            assert all((f.dual[g] & f.inv[x]).bit_count() % 2 == int(col == 0) for x in xs)
        for k in range(12):
            total = reduce(xor, (g for g, v in zip(values, labels, strict=True) if v >> k & 1))
            assert total == (0 if col else f.reverse[1 << k])
        packed.append(sum(v << (12 * i) for i, v in enumerate(values)))
    assert len(api.basis(packed[1:])) == 492 - rank


def test_small_conflict_without_elimination_or_solver(api):
    f = api.FieldTest()
    labels = f.orbit + [2048, 1430]
    tight = {x for x in range(1, 4096) if sum((v & x).bit_count() % 2 for v in labels) == 12}
    left, right = [{x for x in tight if (labels[i] & x).bit_count() % 2} for i in (8, 34)]

    def domain(selectors, target):
        return [
            g for g in range(4096) if all((f.dual[g] & f.inv[x]).bit_count() % 2 == target for x in selectors)
        ]

    a, b, space = domain(left, 1), domain(right, 1), domain(left & right, 0)
    assert (len(a), b, len(space)) == (8, [2748], 16)

    # A single separating functional kills all possible cross products.
    def witness(x, y):
        return (3917 & api.FIELD.mul(x, y)).bit_count() % 2

    assert all(witness(x, y) == 0 for x, y in product(space, repeat=2))
    assert all(witness(x, y) == 1 for x, y in product(a, b))
    primary = receipt(api, "orbit-1430")
    (conflict,) = [c for c in primary["cuts"] if not c["valid"]]
    assert conflict["indices"] == [8, 34] and conflict["shared"] == sorted(left & right)
    assert conflict["projected"] == [[x, y] for x, y in product(a, b)]
    assert primary["solver"]["status"] == "unsat" and "native" not in primary
    fallback = receipt(api, "orbit-373")
    (cut,) = fallback["cuts"]
    assert cut["indices"] == [9, 22] and len(cut["valid"]) == 2
    assert fallback["solver"]["status"] == "unknown" and fallback["solver"]["reason"] == "timeout"
    assert "native" not in fallback


def test_endpoint_registration_and_comparison(api, project_root):
    reg = receipt(api, "registration")
    assert reg["seconds_per_solve"] == api.SECONDS == 300
    assert reg["design"] == sha256(api.SPEC / "orbit41.md")
    assert reg["inputs"] == api.PINS
    for name, digest in api.PINS.items():
        assert sha256(api.EVIDENCE / f"{name}.json") == digest
    for name, digest in reg["tools"].items():
        assert original_driver_hash(project_root, name) == digest
    assert reg["queue"] == [receipt(api, name)["labels"] for name in ("orbit-1430", "orbit-373")]
    rows = [r for r in api.comparison(api.inputs()["budget"]) if r["removed"] in (0, 3495)]
    saved = receipt(api, "comparison")
    assert len(rows) == len(saved) == 9
    for a, b in zip(rows, saved, strict=True):
        assert a["worse"] == pytest.approx(b["worse"], abs=1e-10)
    assert [round(r["worse"], 5) for r in rows if r["errors"] == 1] == [33.57981, 33.70447, 33.80598]


def test_native_control_replay(api):
    record = receipt(api, "control")
    alt = read_json(api.EVIDENCE / "alternate-frames.json")
    assert record["native"] == alt["controls"]
    assert record["solver"]["status"] == "sat"
    terms = record["solver"]["terms"]
    assert terms == [list(t) for t in api.transfer(api.original(alt["terms"]), alt["frame"], api.CANONICAL)]
    for sites, (modes, frame) in api.templates(api.inputs()).items():
        lifted = api.transfer(terms, api.CANONICAL, frame)
        assert api.check(lifted, api.original(modes), 42) == [0] * 24
        for name in ("original", "native"):
            case = record[name][str(sites)]
            assert (case["ccx"], case["qubits"], case["basis"], case["extra"]) == (42, 36, 144, 112)
            assert case["restored"] and case["phase_clean"]


def test_encoder_accepts_control_and_rejects_corruption(api):
    pytest.importorskip("z3")
    f = api.FieldTest()
    control = receipt(api, "control")
    labels = control["labels"]
    active, words = api.system(f, labels)
    terms = control["solver"]["terms"]
    assert api.solve(f, labels, active, words, [], terms)["status"] == "sat"
    terms[0][0] ^= 1
    assert api.solve(f, labels, active, words, [], terms)["status"] == "unsat"


def test_pair_screen_and_symmetries(api, project_root):
    survey = importlib.import_module("dqi_orbit_pair_screen")
    report = receipt(api, "pair-screen")
    assert report["previous"] == sha256(api.EVIDENCE / "four-block-replay.json")
    for driver, digest in report["drivers"].items():
        assert original_driver_hash(project_root, driver) == digest
    assert len(report["conflicts"]) + sum(report["remaining_by_rank"].values()) == report["joint"] == 1420
    assert [2048, 1430, 8, 34, "span"] in report["conflicts"]
    assert [450, *survey.representative(2, 373)] in report["survivors"]
    rejected = {survey.representative(x, y) for x, y, *_ in report["conflicts"]}
    survivors = {(x, y) for _, x, y in report["survivors"]}
    assert not rejected & survivors and len(rejected | survivors) == report["classes"]
    assert survey.representative(2, 373) == survey.representative(
        api.FIELD.mul(373, api.FIELD.exp[105]), api.FIELD.mul(2, api.FIELD.exp[105])
    )
    assert survey.representative(2, 373) == survey.representative(4, api.FIELD.mul(373, 373))
    (cut,) = receipt(api, "orbit-373")["cuts"]
    assert survey.exact_counts(cut) == [36, 72]
    assert survey.exact_counts(receipt(api, "orbit-1430")["cuts"][-1]) == [72, 0]


def test_rank_466_pair_normalization(api):
    # The two endpoint planes can independently exchange their basis vectors
    # or replace one vector with their XOR. This preserves the polar tensor.
    def mix(a, b):
        return list(permutations((a, b, a ^ b), 2))

    changes = set()
    for (a, c), (b, d) in zip(mix(1508, 914), mix(1067, 1508), strict=True):
        for top, bottom in zip(mix(a, b), mix(c, d), strict=True):
            changes.add((*top, *bottom))
    assert len(changes) == 36
    f = api.FieldTest()
    report = receipt(api, "pair-screen")
    assert report["survivors"][-3:] == [[466, x, y] for x, y in combinations([99, 299, 328], 2)]
    for x, y in combinations([99, 299, 328], 2):
        active, words = api.system(f, f.orbit + [x, y])
        assert len(words[0]) - 1 == 26
        (cut,) = api.pair_cuts(f, active, words)
        assert cut["indices"] == [9, 35] and cut["valid"] == [[4056, 3657]]
        space = api.span(cut["null_basis"]) | {0}
        mul = api.FIELD.mul
        assert changes == {
            (a, b, c, d)
            for a, b, c, d in product(space, repeat=4)
            if mul(a, d) ^ mul(b, c) == mul(4056, 3657)
        }
