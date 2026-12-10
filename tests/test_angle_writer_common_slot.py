"""Regression for reopening a compact common-map correction."""

import pytest

from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from tools.chem_angle_writer_common_slot import reopen_correction


def test_reopen_common_correction_keeps_boolean_diagonal_and_factor_schedule():
    polynomial = BooleanQuadratic(5, 1, 0b01100, ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3)))
    compiled = compile_correction(polynomial, 4)
    record = compiled.record(compact=True)
    reopened = reopen_correction(record)
    assert reopened == compiled
    assert [reopened.apply(state) for state in range(32)] == [compiled.apply(state) for state in range(32)]
    with pytest.raises(ValueError, match="does not reproduce"):
        reopen_correction({**record, "expanded_ccx": 0})
