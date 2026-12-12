from importlib import import_module

import numpy as np
import pytest

from qcompile.dqi.field import GF4096


@pytest.fixture(autouse=True)
def load_tools(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root))
    monkeypatch.syspath_prepend(str(project_root / "tools"))


def test_blind_label_assignment():
    identify = import_module("dqi_root_invariants").identify
    support = np.array([[1, 1, 0, 1], [1, 0, 1, 0]], dtype=bool)
    hits = support[::-1].copy()
    hits[0, 0] = False
    positions, cases = identify(hits, support, 1, 3)
    assert positions == [1, 0]
    assert cases == [{"detected": 1, "expected": 2, "missing": [0], "extra": []}]
    hits[0, 3] = True
    with pytest.raises(ValueError, match="Held-out"):
        identify(hits, support, 1, 3)
    with pytest.raises(ValueError, match="repeated"):
        identify(support[[1, 1]], support, 1, 3)
    with pytest.raises(ValueError, match="Ambiguous"):
        identify(hits, support[[0, 0]], 1, 3)


def test_coordinate_mapping_rejects_corruption():
    solve = import_module("dqi_scan_polynomial").binary_map
    a = 1 << np.arange(12)
    assert np.array_equal(solve(a, a), np.arange(4096))
    with pytest.raises(ValueError, match="Rank deficient"):
        solve(a[:-1], a[:-1])
    with pytest.raises(ValueError, match="Inconsistent"):
        solve(np.append(a, 3), np.append(a, 4))
    with pytest.raises(ValueError, match="Singular"):
        solve(a, a & ~1)


def test_reconstruction_and_padding():
    poly = import_module("dqi_scan_polynomial")
    field = GF4096()
    # The inverse square map and the formal derivative distinguish
    # root-free repeated padding from a simple quadratic.
    assert field.mul(3431, 3431) == 2837
    assert all(field.evaluate([3431, 1, 1], v) for v in range(4096))
    assert poly.degree_gcd([0, 2837, 0, 1, 0, 1], [2837, 0, 1, 0, 1], field) == 4
    assert poly.degree_gcd([0, 1911, 319, 318, 0, 1], [1911, 0, 318, 0, 1], field) == 0
    nodes = np.array([1, 2])
    expected = np.array([[3, 7, 1], [1, 0, 1]])
    values = np.array([[field.evaluate(p, int(n)) for p in expected.tolist()] for n in nodes])
    log = np.array(field.log, dtype=np.int16)
    mul = np.array(field.exp, dtype=np.uint16)[(log[:, None] + log) % 4095]
    mul[0] = mul[:, 0] = 0
    assert np.array_equal(poly.interpolate(nodes, values, field, mul), expected)


def test_probe_fails_closed():
    probe = import_module("dqi_root_invariants").tap
    with pytest.raises(ValueError, match="predicate count"):
        probe(b"CCZ q1 q2 q3\n")
    with pytest.raises(ValueError, match="12-bit"):
        probe(b"PUSH_CONDITION if b49158\nX q1\nCCZ q1 q2 q3\n")
