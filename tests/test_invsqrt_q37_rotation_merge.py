import numpy as np

from tools.invsqrt_q37_rotation_merge import WIDTH, angle_bounds, fit_predicate


def test_arbitrary_predicate_angle_intersects_all_mandatory_rows():
    tolerance = np.array([3, 3, 3], dtype=np.int64)
    assert angle_bounds(np.array([0, -7, -9], dtype=np.int64), tolerance, 1) == (7, 9)
    lo, hi = angle_bounds(np.array([0, -7, 9], dtype=np.int64), tolerance, 1)
    assert lo > hi


def test_fitting_distinguishes_affine_control_and_one_product():
    words = np.array([1, 3, 5, 7], dtype=np.uint64)
    wanted = np.array([False, False, False, True])
    assert fit_predicate(words, ~wanted, wanted) is None
    predicate = fit_predicate(words, ~wanted, wanted, factor=2)
    assert predicate is not None
    assert predicate == 4 << (WIDTH + 1)
