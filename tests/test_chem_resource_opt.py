import numpy as np

from qcompile.chemistry.factorization import joint_residual
from qcompile.chemistry.resource_opt import replacement_loss, tangent_step, transition_bits


def test_tangent_step_descends_the_normalized_residual() -> None:
    rng = np.random.default_rng(35101)
    vectors = rng.normal(size=(2, 4, 3))
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    weights = rng.normal(size=(2, 4, 2))
    target = np.eye(6)
    squared, gradient, _ = joint_residual(target, vectors, weights, 6.0)
    angle = 1e-5
    before, selected = tangent_step(vectors, gradient, 3, -angle, 35102)
    after, _ = tangent_step(vectors, gradient, 3, angle, 35102)
    np.testing.assert_allclose(np.linalg.norm(after, axis=-1), 1.0)
    np.testing.assert_array_equal(np.flatnonzero(np.any(after.reshape(-1, 3) != vectors.reshape(-1, 3), axis=1)),
                                  np.sort(selected))
    left = joint_residual(target, before, weights, 6.0)[0]
    right = joint_residual(target, after, weights, 6.0)[0]
    assert right < squared
    np.testing.assert_allclose((right - left) / (2 * angle),
                               -np.linalg.norm(gradient.reshape(-1, 3)[selected], axis=1).sum(), rtol=1e-7)


def test_one_body_replacement_includes_the_projector_displacement() -> None:
    residual = np.array([[0.2, 0.1], [0.1, -0.5]])
    old = np.array([1.0, 0.0])
    new = np.array([[0.0, 1.0], [0.6, 0.8], [-1.0, 0.0]])
    weight = -0.25
    updates = weight * (new[:, :, None] * new[:, None, :] - np.outer(old, old))
    actual = np.sum((residual + updates) ** 2, axis=(1, 2)) - np.sum(residual**2)
    np.testing.assert_allclose(replacement_loss(residual, weight, old, new), actual, atol=1e-14)


def test_transition_bits_counts_address_changes_in_xor_packets() -> None:
    words = np.zeros((3, 10), dtype=np.int64)
    words[:, 0] = [1, 3, 1]
    words[:, 5] = [1, 1, 1]
    assert transition_bits(words) == 5
