from fractions import Fraction

import numpy as np
import pytest

from tools.invsqrt_q36_carry_loan import KEY, LOAN, Emitter, check_recovery, fit
from tools.invsqrt_q36_carry_proof import compare, endpoints, schedule


def test_checkpoint_cost_includes_high_gate():
    assert schedule(3) == Fraction(41, 4)
    assert schedule(4) == Fraction(19, 2)


def test_conflict_and_degree():
    with pytest.raises(ValueError, match="Conflicting"):
        fit(np.array([0, 0]), np.array([1, 0]))
    keys = np.arange(256)
    result = fit(keys, (keys & 31) == 31)
    assert result["terms"] == [31]
    assert fit(keys, keys * 0)["terms"] == []
    with pytest.raises(ValueError, match="slots"):
        fit(keys, (keys & 63) == 63)


def test_recovery_diagonal_and_nested_signs():
    terms = [0, 1, 3, 5, 6, 7, 11, 31, 33, 47, 59]
    e = Emitter()
    e.recovery([tuple(q for i, q in enumerate(KEY) if m >> i & 1) for m in terms])
    e.emit(f"Z q35 if b{LOAN}")
    check_recovery(e.lines, terms)
    with pytest.raises(ValueError, match="repayment"):
        check_recovery(e.lines[:-1], terms)
    with pytest.raises(ValueError, match="repayment"):
        check_recovery([line for line in e.lines if not line.startswith("CZ ")], terms)


@pytest.mark.parametrize("index", [0, 1, 12])
def test_row_checks_values_and_deferred_phase(index):
    e = Emitter()
    e.row(index)
    assert compare(index, e.lines, e.lines) == [8, 8]
    for kind in ("CCX ", "CZ ", "Z "):
        changed = e.lines.copy()
        changed.remove(next(s for s in changed if s.startswith(kind)))
        with pytest.raises(ValueError, match="Row"):
            compare(index, e.lines, changed)


def test_conditional_reset_does_not_ensure_clean_scratch():
    states = list(endpoints(["HMR q0 b0", "X q22", "HMR q22 b1 if b0"], [], [], dirty_only=True))
    assert [q["q22"] for q, _ in states] == [1, 0]
    with pytest.raises(ValueError, match="Undeclared"):
        list(endpoints(["Z q0 if b9"], ["q0"], []))
