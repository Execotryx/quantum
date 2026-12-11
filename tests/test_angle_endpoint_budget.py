"""Verify exact scoped endpoint-family cost admission."""

from fractions import Fraction

import pytest

from tools.chem_angle_endpoint_budget import exact_cost_gate

ALLOWANCE = Fraction(
    582742458555921292389229649440140519200791684070552548,
    233029415298307618550116011457479067038719762966125,
)


def test_rounded_display_does_not_admit_excessive_conditional_mean() -> None:
    rounded = Fraction("2500.725")
    total = (rounded + ALLOWANCE) / 2
    gate = exact_cost_gate((0, total, 0, 0, 0), (0,) * 5, ALLOWANCE, phase_proved=True)
    assert total < rounded
    assert gate["counted_subset_rejected"]
    assert not gate["cost_within_allowance"]


def test_partial_family_cannot_qualify() -> None:
    gate = exact_cost_gate((100,), (100,), ALLOWANCE, phase_proved=True)
    assert not gate["complete_family"]
    assert not gate["budget_admitted"]
    assert gate["counted_visit_sum"] == "200"


def test_numeric_gate_and_phase_proof_are_independent() -> None:
    there, back = (200,) * 5, (201,) * 5
    gate = exact_cost_gate(there, back, ALLOWANCE, phase_proved=False)
    assert gate["complete_family"] and gate["cost_within_allowance"]
    assert not gate["budget_admitted"]
    assert exact_cost_gate(there, back, ALLOWANCE, phase_proved=True)["budget_admitted"]


def test_unmatched_and_inexact_cost_vectors_are_rejected() -> None:
    with pytest.raises(ValueError, match="matched ordered family"):
        exact_cost_gate((100,), (100, 100), ALLOWANCE, phase_proved=True)
    with pytest.raises(ValueError, match="exact integer or rational"):
        exact_cost_gate((100.1,), (100,), ALLOWANCE, phase_proved=True)
