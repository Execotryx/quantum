from importlib import import_module

import pytest


@pytest.fixture
def triple(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return import_module("dqi_triple_fusion")


def test_share_and_restore(triple):
    lines = [f"CX q{c} q{t}\n".encode() for c in (1, 2) for t in (3, 4, 5, 6)]
    result, record = triple.fuse(lines)
    assert len(result) == 6
    assert result[0] == result[-1]
    assert record["exact_transcript"]


def test_cancel_only_commuting_products(triple):
    a = b"CCX q1 q2 q3\n"
    b = b"CX q5 q3\n"
    assert triple.fuse([a, b, a])[0] == [b]
    for blocker in (b"CX q3 q5\n", b"CX q5 q1\n", b"HMR q3 b0\n", b"R q2\n"):
        assert triple.fuse([a, blocker, a])[1]["emitted_ccx"] == 2


def test_ordered_measurements(triple):
    p = triple.parse
    a, b = p(b"HMR q1 b4\n"), p(b"HMR q2 b0\n")
    for bad in ([b, a], [p(b"HMR q1 b0\n"), b], [p(b"CX q0 q1\n"), a, b]):
        with pytest.raises(ValueError, match="transcript"):
            triple.check([a, b], bad)


@pytest.mark.parametrize("line", [b"CX q1 q2 if b0\n", b"CX q0 q900\n", b"CX q1 q1\n", b"Z q1\n"])
def test_reject_unknown_or_malformed(triple, line):
    with pytest.raises(ValueError):
        triple.parse(line)


def test_changed_output(triple):
    with pytest.raises(ValueError):
        triple.check([triple.parse(b"CCX q1 q2 q3\n")], [])


def test_retained_control_floor(triple, project_root):
    audit = import_module("dqi_triple_controls")
    basis = {}
    assert audit.extend(basis, [3, 5, 6, 0]) == 2
    assert audit.extend(basis, [7, 1]) == 1
    evidence = project_root / "docs/evidence/dqi-triple-fusion-20261212"
    rows = triple.read_json(evidence / "control-rank-v2.json")["windows"]
    for row, (first, last, calls) in zip(rows, triple.WINDOWS, strict=True):
        assert (row["first"], row["last"], row["products"]) == (first, last, calls)
        assert row["endpoint_gain"] + row["right_gain"] == 12 * calls
        assert row["minimum_after_one_omission"] == row["right_gain"]
        assert row["max_right_per_call"] == 12
        assert row["floor_if_controls_retained"] == calls


def test_exact_decimal_threshold(triple):
    checker = import_module("dqi_triple_compare")
    baseline = dict.fromkeys(checker.COVERAGE, 168)
    costs = dict.fromkeys(checker.COVERAGE, 5)
    assert checker.meets_target(baseline, costs)
    assert not checker.meets_target(baseline, {**costs, "dqi": 5.000000000000001})
