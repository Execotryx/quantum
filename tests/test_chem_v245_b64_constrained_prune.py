import numpy as np

from qcompile.chemistry.factorization import direct_residual, factor_rows
from tools.chem_v245_b64_constrained_prune import compensated_loss, projected_direction


def test_sibling_compensation_preserves_contraction_and_predicts_objective() -> None:
    rng = np.random.default_rng(42)
    basis = rng.normal(size=(4, 5))
    features = np.stack((basis, basis))
    weights = rng.normal(size=(2, 4, 3))
    offsets = rng.normal(size=(2, 3))
    target = np.eye(5)
    initial = factor_rows(features, weights)
    error = initial.T @ initial - target
    change = np.outer(weights[0] @ offsets[0], offsets[1] / (offsets[1] @ offsets[1]))
    losses, _, _ = compensated_loss(error, basis, weights[0], change,
                                     weights[0].T @ basis, weights[1].T @ basis)
    for row in range(len(basis)):
        updated = weights.copy()
        updated[0, row] = 0.0
        updated[1, row] += change[row]
        np.testing.assert_allclose(np.einsum("rbc,rc->b", updated, offsets),
                                   np.einsum("rbc,rc->b", weights, offsets), atol=1e-14)
        actual = direct_residual(target, factor_rows(features, updated))**2
        np.testing.assert_allclose(actual - np.vdot(error, error), losses[row], atol=1e-10)


def test_projected_refit_preserves_both_removed_rows_and_offset_contraction() -> None:
    rng = np.random.default_rng(17)
    gradient = rng.normal(size=(4, 4, 3))
    offsets = rng.normal(size=(4, 3))
    keep = ~np.eye(4, dtype=bool)
    direction = projected_direction(gradient, keep, offsets)
    contraction = np.einsum("rbc,rc->rb", direction, offsets).reshape(2, 2, 4).sum(axis=1)
    np.testing.assert_allclose(contraction, 0.0, atol=1e-14)
    np.testing.assert_array_equal(direction[~keep], 0.0)
    assert np.vdot(direction, gradient) < 0
