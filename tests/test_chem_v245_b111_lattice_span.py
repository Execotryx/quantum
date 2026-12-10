import numpy as np
from scipy.linalg import solve_triangular

from qcompile.chemistry.fixed_dictionary import retained_span
from tools.chem_v245_b111_lattice_span import angular_span_gains, features, rank_one_span_gains


def test_exchange_gain_matches_direct_residual() -> None:
    rng = np.random.default_rng(42)
    features = rng.normal(size=(4, 8))
    factors = rng.normal(size=(6, 8))
    target = factors.T @ factors
    candidates = np.vstack((features[2], rng.normal(size=(7, 8))))
    basis, triangular = np.linalg.qr(features.T, mode="reduced")
    index = np.eye(len(features))[2]
    dual = basis @ solve_triangular(triangular.T, index, lower=True)
    dual /= np.linalg.norm(dual)
    gains = rank_one_span_gains(target, basis, dual, candidates)
    original = retained_span(target, features).residual ** 2
    for candidate, gain in zip(candidates, gains, strict=True):
        changed = features.copy()
        changed[2] = candidate
        observed = retained_span(target, changed).residual ** 2
        np.testing.assert_allclose(observed, original + gains[0] - gain, atol=1e-10)


def test_complete_angle_grid_matches_direct_decoded_gains() -> None:
    rng = np.random.default_rng(42)
    projector_rows = features(rng.normal(size=(4, 5)))
    factors = rng.normal(size=(6, projector_rows.shape[1]))
    target = factors.T @ factors
    basis, triangular = np.linalg.qr(projector_rows.T, mode="reduced")
    dual = basis @ solve_triangular(triangular.T, np.eye(4)[2], lower=True)
    dual /= np.linalg.norm(dual)
    theta = 2 * np.pi * np.arange(128) / 128
    orientation = np.linalg.qr(rng.normal(size=(5, 5)))[0]
    vectors = 0.6 * orientation[:, 0] + 0.8 * (np.outer(np.cos(theta), orientation[:, 1])
                                                + np.outer(np.sin(theta), orientation[:, 2]))
    decoded = features(vectors)
    direct = rank_one_span_gains(target, basis, dual, decoded)
    compressed = angular_span_gains(target, basis, dual, decoded[None, ::16])[0]
    np.testing.assert_allclose(compressed, direct, atol=1e-10)
