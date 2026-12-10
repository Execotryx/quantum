import unittest
from itertools import combinations

import numpy as np

from tools.chem_fixed_dictionary_prune import (
    find_clique,
    joint_omission_bound,
    omission_bounds,
    pair_colors,
    pair_edges,
    prune,
    target_guided_omissions,
)


class ChemistryPruneTests(unittest.TestCase):
    def test_correlated_projection_matches_direct_refit(self) -> None:
        dictionary = np.asarray([[1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 1.0]])
        coefficients = np.asarray([[1.0, 2.0], [3.0, 4.0], [0.5, 1.0]])
        target = dictionary.T @ coefficients
        for keep in (1, 2, 3):
            result = prune(dictionary @ dictionary.T, coefficients, keep)
            retained = dictionary[result.selected].T
            direct = np.linalg.lstsq(retained, target, rcond=None)[0]
            np.testing.assert_allclose(direct, result.weights, atol=1e-12)
            self.assertAlmostEqual(
                float(np.linalg.norm(retained @ direct - target) ** 2), result.total_squared_loss
            )

    def test_singleton_bound_matches_direct_selected_span(self) -> None:
        features = np.asarray([[1.0, 1.0, 0.0], [0.0, 1.0, 1.0]])
        target = np.asarray([[1.0, 2.0, 0.5], [2.0, 3.0, 0.0], [0.5, 0.0, -0.5]])
        result = omission_bounds(features, target, group_width=2)
        self.assertEqual(result["status"], "working_precision")
        groups = result["groups"]
        assert isinstance(groups, list)
        bounds = np.asarray(groups[0]["singleton_residuals"])
        for omitted in range(2):
            retained = features[1 - omitted]
            projector = np.outer(retained, retained) / np.dot(retained, retained)
            self.assertAlmostEqual(
                float(bounds[omitted]), float(np.linalg.norm(target - projector @ target @ projector))
            )

    def test_pair_coloring_distinguishes_compatible_and_incompatible(self) -> None:
        dual = np.asarray([[1.0, 0.6], [0.0, 0.8]])
        for diagonal, expected_colors in ((0.010, 2), (0.016, 1)):
            action = diagonal * dual
            self.assertEqual(len(pair_colors(pair_edges(dual, action, 0.0))), expected_colors)

    def test_clique_search_distinguishes_exhaustion_and_node_cap(self) -> None:
        edges = np.asarray([[0, 1, 1, 1], [1, 0, 1, 0], [1, 1, 0, 0], [1, 0, 0, 0]], dtype=bool)
        witness = find_clique(edges, 3)["witness"]
        assert isinstance(witness, tuple)
        self.assertEqual(set(witness), {0, 1, 2})
        self.assertEqual(find_clique(edges, 4)["status"], "excluded")
        self.assertEqual(find_clique(edges, 3, node_limit=1)["status"], "capped")

    def test_clique_search_matches_small_exhaustive_graphs(self) -> None:
        rng = np.random.default_rng(713)
        for density in (0.2, 0.5, 0.8):
            upper = np.triu(rng.random((8, 8)) < density, k=1)
            edges = upper | upper.T
            for size in range(1, 9):
                brute = any(
                    all(edges[i, j] for i, j in combinations(vertices, 2))
                    for vertices in combinations(range(8), size)
                )
                self.assertEqual(find_clique(edges, size)["status"], "found" if brute else "excluded")

    def test_target_guided_omission_respects_group_sizes(self) -> None:
        target = np.diag([0.001, 0.002, 0.003, 0.004])
        result = target_guided_omissions(target, np.eye(4), 0.0, group_width=2, omit=1)
        self.assertEqual(result["status"], "relaxed_witness")
        self.assertEqual(result["removed"], [0, 2])
        self.assertEqual(result["residual"], float(np.linalg.norm([0.001, 0.003])))

    def test_joint_bound_matches_clear_group_minimum(self) -> None:
        action = np.diag([0.005, 0.006, 0.007, 0.008])
        report = joint_omission_bound(np.eye(4), action, 0.001, group_width=2, omit=1)
        lower = report["all_rows"]["residual_lower"]
        upper = report["all_rows"]["frame_bound"]
        assert isinstance(lower, float) and isinstance(upper, float)
        self.assertAlmostEqual(lower, float(np.linalg.norm([0.001, 0.005, 0.007])))
        self.assertAlmostEqual(upper, 1.0)
        weighted = report["all_rows_weighted"]["residual_lower"]
        assert isinstance(weighted, float)
        self.assertGreater(weighted, 0.0)
        self.assertLessEqual(weighted, lower)


if __name__ == "__main__":
    unittest.main()
