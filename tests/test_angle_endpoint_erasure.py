"""Verify the known-word measurement phase test and its reader scope."""

import pytest

from qcompile.chemistry.endpoint_erasure import verify_phase_coefficients


def test_split_coefficients_cancel_each_measurement_branch() -> None:
    # Two addresses: B = 01, A = 10. Lower joint rows have o=0.
    before, after = 0b01, 0b10
    base, conditional = 0b0101, 0b1100
    verify_phase_coefficients([before], [after], [base], [conditional], 2)
    registered_words = before | (after << 2)

    # Independent spectator labels retain equal coherence sign in both outcome branches.
    for outcome in (0, 1):
        branches = [
            (-1) ** (outcome * ((registered_words >> row & 1) ^ ((base ^ conditional) >> row & 1)))
            for row in range(4)
        ]
        assert branches == [1, 1, 1, 1]


def test_missing_later_before_word_phase_is_rejected() -> None:
    with pytest.raises(ValueError, match="before-word phase coefficient"):
        verify_phase_coefficients([1], [2], [0], [12], 2)


def test_dropped_reader_and_off_support_word_are_rejected() -> None:
    with pytest.raises(ValueError, match="every erased bit"):
        verify_phase_coefficients([1, 0], [2, 1], [5], [12], 2)
    with pytest.raises(ValueError, match="outside the registered address"):
        verify_phase_coefficients([4], [2], [0], [0], 2)
