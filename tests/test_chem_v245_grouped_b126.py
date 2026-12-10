import numpy as np

from tools.chem_v245_grouped_b126 import omit_projector


def test_omission_scores_actual_grouped_gram_displacement() -> None:
    rng = np.random.default_rng(42)
    features = rng.normal(size=(5, 9))
    weights = rng.normal(size=(5, 3))
    channels = weights.T @ features
    target_factors = rng.normal(size=(7, 9))
    target = target_factors.T @ target_factors
    error = channels.T @ channels - target
    omitted, projected_weights, change = omit_projector(error, features, weights)
    direct = []
    for index in range(len(features)):
        reduced = np.delete(features, index, axis=0)
        fitted = np.linalg.lstsq(reduced.T, channels.T, rcond=None)[0]
        physical = fitted.T @ reduced
        direct.append(float(np.linalg.norm(physical.T @ physical - target) ** 2 - np.linalg.norm(error) ** 2))
        if index == omitted:
            np.testing.assert_allclose(fitted, projected_weights, atol=1e-12)
    assert omitted == int(np.argmin(direct))
    np.testing.assert_allclose(change, direct[omitted], atol=1e-10)
