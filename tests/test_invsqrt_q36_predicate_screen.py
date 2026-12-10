import numpy as np

from tools.invsqrt_q36_modular_witness import witness
from tools.invsqrt_q36_predicate_screen import UINT64_MASK, collision_pairs, phase_with_deletions


def test_collision_pairs_identify_only_the_differing_predicate() -> None:
    patterns = np.array([4, 6, 1, 0], dtype=np.uint64)
    assert collision_pairs(patterns, 3) == [(1, (3, 2)), (1, (0, 1)), (1, (3, 0))]


def test_deleted_phases_are_rounded_after_the_exact_subtraction() -> None:
    angles = [(7 << 64) + (1 << 63) - 1, (5 << 64) + 2, (1 << 128) - 1]
    features = np.array([[True, True, False], [True, False, True], [False, False, True]])
    totals = [sum(angle for angle, active in zip(angles, row, strict=True) if active) for row in features]
    high = np.array([(value >> 64) & UINT64_MASK for value in totals], dtype=np.uint64)
    low = np.array([value & UINT64_MASK for value in totals], dtype=np.uint64)
    expected = [
        ((value - (angles[1] if row[1] else 0) - (angles[2] if row[2] else 0) + (1 << 63)) >> 64)
        & UINT64_MASK
        for value, row in zip(totals, features, strict=True)
    ]
    np.testing.assert_array_equal(phase_with_deletions(high, low, features, angles, [1, 2]), expected)


def test_modular_witness_cancels_the_signed_retained_predicates() -> None:
    result = witness([{"x": 65, "coefficients": [1]}, {"x": 66, "coefficients": [-1]}])
    assert result["weights"] == [1, -1]
    low, high = result["weighted_interval_phase65"]
    assert 0 < low < high < result["lattice_period_phase65"]
