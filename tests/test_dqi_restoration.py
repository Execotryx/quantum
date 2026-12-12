from fractions import Fraction
from importlib import import_module

import pytest


@pytest.fixture(autouse=True)
def load_tools(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))


def test_mandatory_nested():
    count = import_module("dqi_restoration_preflight").mandatory
    assert (
        count(
            [
                b"CCX q0 q1 q2\n",
                b"CCZ q0 q1 q2 if b1\n",
                b"PUSH_CONDITION if b1\n",
                b"PUSH_CONDITION if b0\n",
                b"CSWAP q0 q1 q2\n",
                b"POP_CONDITION\n",
                b"CCZ q0 q1 q2\n",
                b"POP_CONDITION\n",
                b"CSWAP q0 q1 q2\n",
            ]
        )
        == 2
    )
    for bad in [b"PUSH_CONDITION if b0", b"POP_CONDITION"]:
        with pytest.raises(ValueError):
            count([bad])


def test_overlaps_and_target():
    module = import_module("dqi_restoration_cost")
    assert module.net_saving(set(range(3495)), set(range(17)), set(range(17, 3495)), 4) == 3495 + 41 * 17 - 4
    for deleted, shortened in [({1}, {1}), ({3}, set()), (set(), {4})]:
        with pytest.raises(ValueError):
            module.net_saving({1, 2}, deleted, shortened, 0)
    baseline = dict(invsqrt=168, dfthcsos=168, dqi=168)
    assert module.gate_limit(baseline, {"invsqrt": 1, "dfthcsos": 1}, 5, 1) == Fraction(5)
    assert module.gate_limit(baseline, {"invsqrt": 1, "dfthcsos": 1}, 5, 2) == Fraction(5, 2)


def test_history_mutation(tmp_path, monkeypatch):
    module = import_module("dqi_restoration")
    for i in range(15):
        (tmp_path / f"stage-{i:02}.kmx").write_bytes(b"")
    entry = tmp_path / "entry.json"
    module.write_json(entry, {"q": [1] + [0] * 899, "b": []})
    for sign in (True, False):
        output = tmp_path / f"{sign}.json"
        source = b"CX q0 q1\nHMR q1 b0\n" + (b"Z q0 if b0\n" if sign else b"")
        (tmp_path / "stage-03.kmx").write_bytes(source)
        monkeypatch.setattr(module, "ASSEMBLY", module.hashlib.sha256(source).hexdigest())
        module.trace(tmp_path, entry, output, 0)
        record = module.read_json(output)
        assert record["wrong_values"] == []
        assert record["sensitive_outcomes"] == ([] if sign else [[3, 2, 1, 0, 1]])
    with pytest.raises(ValueError, match="Unexpected assembly"):
        (tmp_path / "stage-03.kmx").write_bytes(b"")
        module.trace(tmp_path, entry, output, 0)


def test_reference_evidence(project_root):
    mod = import_module("dqi_restoration_cost")
    root = project_root / "docs/evidence/dqi-restoration-20261212"
    build = mod.read_json(root / "build.json")
    control = mod.read_json(root / "control.json")
    trial = mod.read_json(root / "trial.json")
    assert trial["circuit"] == build["candidate"]
    assert trial["cases"] == control["cases"]
    assert control["rows"][0]["value"] == [32, 0, 32, 0, 32, 32, 32, 0]
    assert trial["zero_errors"] and all(
        not any(r[key]) for r in trial["rows"] for key in ("value", "mask", "raw_phase")
    )
    assert len(trial["rows"]) == 18
    assert sum(row["shots"] for row in trial["rows"]) == 19200
    rows = mod.read_json(root / "prices.json")["rows"]
    assert [
        max(row["net_required_from_q900"] for row in rows if row["width"] == 900 and row["errors"] == k)
        for k in range(4)
    ] == [-740, 708, 1931, 3025]


def test_joint_factor_preserves_square_terms_and_rank():
    mod = import_module("dqi_joint_equations")
    for original in ([(3, 3)], [(1, 2), (1, 4)], [(3, 5), (6, 7), (2, 5), (9, 8)]):
        linear, terms = mod.factor(original)

        def compute(pairs, x):
            return sum((a & x).bit_count() & (b & x).bit_count() & 1 for a, b in pairs) & 1

        for x in range(16):
            assert compute(original, x) == compute(terms, x) ^ ((linear & x).bit_count() & 1)
    assert len(mod.factor([(1, 2), (1, 4)])[1]) == 1


def test_lift_shared_and_and_prune():
    mod = import_module("dqi_joint_equations")
    base = [0b1010, 0b1100, 0b1111] + [0] * 897
    bank = [(1, 2)] * 42 + [(4, 1 << 900)] * 84
    values = base + [0b1000] * len(bank)
    ids, mapping, pool, changed, rank = mod.lift(bank, values, 6)
    assert changed == 2 and rank == 84
    assert mod.prune(ids, mapping, pool, [1 << 942], [0b1000]) == 2
    with pytest.raises(ValueError, match="endpoints"):
        mod.prune(ids, mapping, pool, [1 << 942], [0])


def test_product_mutation_and_dependency():
    frame = import_module("dqi_product_frame")
    search = import_module("dqi_cyclic_product")
    assert search.odd_dependency([1, 2, 3])
    assert not search.odd_dependency([1, 2, 4])
    for count in (1308, 2187):
        group = {r["mode"]: r["terms"] for r in frame.read_json(frame.CONSTRAINTS) if r["calls"] == count}
        terms = list(zip(group[0], group[1], group[2], strict=True))
        frame.coordinates(terms)
        assert frame.lower(terms).count("CCX ") == 42
        left, right, output = terms[0]
        with pytest.raises(ValueError):
            frame.coordinates([(left, right, output ^ 1), *terms[1:]])
        with pytest.raises(ValueError):
            frame.lower([(left, right, 0)])


def test_cloud_price_exclusions(project_root):
    mod = import_module("dqi_restoration_cost")
    for variant, gates in [("", 1263971), ("repayment", 956846)]:
        evidence = project_root / "docs/evidence/dqi-restoration-20261212" / variant
        cloud = mod.read_json(evidence / "cloud.json")
        trial = mod.read_json(evidence / "trial.json")
        build = mod.read_json(evidence / "build.json")
        assert cloud["backend"] == build["backend"] == trial["backend"]
        assert cloud["kmb"] == build["candidate"] == trial["circuit"]
        assert cloud["mandatory"] == gates == build["static"]
        assert all(not any(r["errors"].values()) for r in cloud["native"])
        assert all(r["charged"] == gates * r["shots"] for r in trial["rows"])
        assert all(bound["zero_error_ceiling"] < gates for bound in cloud["bounds"].values())
        assert all(not any(row[key]) for row in trial["rows"] for key in ("value", "raw_phase", "mask"))
