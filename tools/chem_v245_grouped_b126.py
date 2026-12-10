"""Preserve grouped factors when removing the first v245 projector from each group."""

import argparse
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.factorization import direct_residual, factor_rows, shifted_target, svec
from qcompile.chemistry.fixed_dictionary import FixedDictionaryGram, Floats, retained_span
from qcompile.io import sha256, write_json
from tools.chem_fixed_dictionary_prune import SOURCE_PINS
from tools.chem_shape_resource_budget import OFFICIAL
from tools.chem_v245_group_rank import CONTROL

EVALUATIONS = 256


def omit_projector(error: Floats, features: Floats, weights: Floats) -> tuple[int, Floats, float]:
    """Select one deletion by the exact Gram displacement after channel projection."""
    inverse = np.linalg.solve(features @ features.T, np.eye(len(features)))
    diagonal = np.diag(inverse)
    if np.any(diagonal <= 0):
        raise ValueError("Projector Gram must be positive definite")
    dual_norms = np.sqrt(diagonal)
    dual = (inverse @ features) / dual_norms[:, None]
    factors = weights.T @ features
    amplitudes = weights / dual_norms[:, None]
    correlated = amplitudes @ factors
    strength = np.sum(amplitudes ** 2, axis=1)
    action = dual @ error
    loss = (-4 * np.sum(action * correlated, axis=1) + 2 * strength * np.sum(action * dual, axis=1)
            + 2 * np.sum(correlated ** 2, axis=1) - strength ** 2)
    omitted = int(loss.argmin())
    keep = np.arange(len(weights)) != omitted
    projected_weights = weights[keep] - np.outer(inverse[keep, omitted] / diagonal[omitted], weights[omitted])
    return omitted, projected_weights, float(loss[omitted])


def refit(target: Floats, features: Floats, weights: Floats) -> tuple[Floats, int, list[float]]:
    transform = np.linalg.cholesky(features @ features.swapaxes(1, 2))
    basis = np.asarray(np.linalg.solve(transform, features), dtype=np.float64)
    forward = transform.swapaxes(1, 2)
    objective = FixedDictionaryGram(target, basis)
    chosen = forward @ weights
    best = float("inf")
    evaluations = 0
    trace = []

    class EvaluationLimit(Exception):
        pass

    def evaluate(flat: Floats) -> tuple[float, Floats]:
        nonlocal chosen, best, evaluations
        if evaluations == EVALUATIONS:
            raise EvaluationLimit
        evaluations += 1
        current = flat.reshape(weights.shape)
        value, gradient = objective.objective(current)
        if not np.isfinite(value) or value < -1e-10:
            raise ValueError("Invalid grouped objective")
        if value < best:
            best, chosen = value, current.copy()
        if evaluations == 1 or evaluations % 16 == 0:
            trace.append(float(np.sqrt(max(0, best))))
        return value, gradient.ravel()

    try:
        minimize(evaluate, chosen.ravel(), jac=True, method="L-BFGS-B",
                 options={"maxfun": EVALUATIONS, "maxiter": EVALUATIONS, "ftol": 1e-13, "gtol": 1e-9})
    except EvaluationLimit:
        pass
    return np.asarray(np.linalg.solve(forward, chosen), dtype=np.float64), evaluations, trace


def run(factorization: Path, output: Path) -> None:
    verifier = OFFICIAL / "dfthcsos"
    if sha256(factorization) != CONTROL or any(sha256(verifier / name) != pin for name, pin in SOURCE_PINS.items()):
        raise ValueError("Unexpected v245 factorization or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    native = import_module("dfthcsos.scoreinfra.dfthc_math")
    reference = import_module("dfthcsos.scoreinfra.reference")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    target = shifted_target(ref["tei"], native.symmetric_from_lower(shifts["Hsym_lower"], 76))
    with np.load(factorization, allow_pickle=False) as data:
        words = data["angle_words"][76:].reshape(9, 127, 75)
        weights = data["W"].astype(np.float64)
        edges = data["tree_edges"]
    vectors = native.reconstruct_u_vectors(words.reshape(-1, 75) / 64., edges).reshape(9, 127, 76)
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    features = svec(vectors[..., :, None] * vectors[..., None, :])
    retained = np.ones(words.shape[:2], dtype=bool)
    projected = []
    losses = []
    rows = factor_rows(features, weights)
    error = rows.T @ rows - target
    control = float(np.linalg.norm(error))
    if abs(control - 0.019999990000000228) > 1e-8:
        raise ValueError("The packed residual differs from the v245 control")

    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"shape": [9, 126, 45], "factorization_sha256": CONTROL,
                              "driver_sha256": sha256(Path(__file__)), "evaluations": EVALUATIONS,
                              "initializer": "balanced group projection scored by the full two-body Gram residual"})
    for group, (basis, channels) in enumerate(zip(features, weights, strict=True)):
        omitted, fitted, loss = omit_projector(error, basis, channels)
        retained[group, omitted] = False
        projected.append(fitted)
        losses.append(loss)
        old, new = channels.T @ basis, fitted.T @ basis[retained[group]]
        error += new.T @ new - old.T @ old
    remaining = features[retained].reshape(9, 126, target.shape[0])
    projected_weights = np.stack(projected)
    initial = direct_residual(target, factor_rows(remaining, projected_weights))
    if abs(initial ** 2 - (control ** 2 + sum(losses))) > 1e-10:
        raise ValueError("The full residual failed to reproduce the predicted deletion loss")
    span = retained_span(target, remaining.reshape(-1, target.shape[0]))
    fitted, evaluations, trace = refit(target, remaining, projected_weights)
    final = direct_residual(target, factor_rows(remaining, fitted))
    artifact = output / "checkpoint.npz"
    deterministic_npz(artifact, {"angle_words": words[retained].reshape(9, 126, 75), "tree_edges": edges, "W": fitted})
    write_json(output / "decision.json", {"registration_sha256": sha256(registration),
                                         "checkpoint_sha256": sha256(artifact), "omitted_rows": np.argmin(retained, axis=1).tolist(),
                                         "decoded_span_residual_ha": span.residual, "initial_two_body_residual_ha": initial,
                                         "final_two_body_residual_ha": final, "evaluations": evaluations,
                                         "objective_trace_ha": trace, "passes_two_body_limit": final <= 0.020})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
