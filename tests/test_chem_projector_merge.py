import unittest

import numpy as np

from qcompile.chemistry.fixed_dictionary import retained_span
from tools.chem_projector_merge import change_terms, delta_squared, merge_orbital


def test_retained_span_ignores_duplicate_and_near_zero_directions() -> None:
    features = np.array([[1.0, 0.0, 0.0], [2.0, 1e-17, 0.0], [0.0, 0.0, 1.0]])
    target = np.diag([1.0, 0.02, 3.0])
    result = retained_span(target, features)
    assert result.rank == 2
    np.testing.assert_allclose(result.residual, 0.02, atol=1e-14, rtol=0)
    assert result.smallest_singular_value < 1e-16


class ProjectorMergeTests(unittest.TestCase):
    def test_merge_stationary_search_beats_angle_grid(self) -> None:
        u = np.array([1.0, 0.0, 0.0])
        v = np.array([0.6, 0.8, 0.0])
        a, b = np.array([1.0, -0.5]), np.array([-0.3, 1.25])
        point = merge_orbital(u, v, a, b)
        angles = np.linspace(0, np.pi, 1024)
        grid = np.stack((np.cos(angles), np.sin(angles), np.zeros_like(angles)), axis=1)
        retained = np.linalg.norm((point @ u) ** 2 * a + (point @ v) ** 2 * b) ** 2
        sampled = np.sum(((grid @ u)[:, None] ** 2 * a + (grid @ v)[:, None] ** 2 * b) ** 2, axis=1)
        self.assertGreaterEqual(retained, float(sampled.max()) - 1e-13)
        np.testing.assert_array_equal(merge_orbital(u, -u, a, b), u)

    def test_packed_low_rank_change_matches_direct_tensor(self) -> None:
        rng = np.random.default_rng(18)
        group, features, weights = rng.normal(size=(4, 5)), rng.normal(size=(3, 5)), rng.normal(size=(4, 3))
        reference = rng.normal(size=(5, 5))
        residual = group.T @ group - (reference + reference.T)
        basis, kernel = change_terms(group, features, weights)
        new = group + weights @ features
        direct = new.T @ new - group.T @ group
        np.testing.assert_allclose(basis.T @ kernel @ basis, direct, rtol=1e-13, atol=1e-13)
        self.assertAlmostEqual(
            delta_squared(residual, basis, kernel),
            float(np.linalg.norm(residual + direct) ** 2 - np.linalg.norm(residual) ** 2),
            places=10,
        )


if __name__ == "__main__":
    unittest.main()
