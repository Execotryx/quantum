"""Prune paired v245 dictionaries while preserving the one-body contraction."""

import argparse
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.factorization import direct_residual, factor_rows, shifted_target, svec
from qcompile.chemistry.fixed_dictionary import Floats
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_shape_resource_budget import MODEL_SHA256, OFFICIAL, budget
from tools.chem_zero_angle_words import BROT

SEED = "d3a90202987a0d33f92c1ae658b62d6fc7a5577db8cb5e8b67cf08b820360329"
LEVELS = 3
ITERATIONS = 12
PORTFOLIO_CHEMISTRY_CEILING = 216_044_000
CONTINUOUS_GATE = 0.019
Mask = NDArray[np.bool_]


def compensated_loss(error: Floats, basis: Floats, remove: Floats, replace: Floats,
                     channels: Floats, sibling_channels: Floats) -> tuple[Floats, Floats, Floats]:
    """Price a deleted channel row plus its additive sibling compensation."""
    mix = replace @ sibling_channels - remove @ channels
    charge = np.sum(remove**2, axis=1) + np.sum(replace**2, axis=1)
    ef = basis @ error
    ff = np.sum(basis**2, axis=1)
    fm = np.sum(basis * mix, axis=1)
    mm = np.sum(mix**2, axis=1)
    loss = (4 * np.sum(ef * mix, axis=1) + 2 * charge * np.sum(ef * basis, axis=1)
            + 2 * ff * mm + 2 * fm**2 + 4 * charge * ff * fm + (charge * ff)**2)
    return loss, mix, charge


def omit_once(features: Floats, weights: Floats, offsets: Floats, keep: Mask,
              target: Floats) -> tuple[float, list[int]]:
    channels = factor_rows(features, weights).reshape(len(weights), weights.shape[2], -1)
    flat = channels.reshape(-1, features.shape[-1])
    error = flat.T @ flat - target
    squares = float(np.vdot(error, error))
    omitted = []
    for child in range(len(weights)):
        sibling = child ^ 1
        basis = features[child]
        offset = offsets[sibling]
        norm2 = float(offset @ offset)
        if norm2 <= 0.0:
            raise ValueError("The surviving child cannot carry the offset contraction")
        replace = np.outer(weights[child] @ offsets[child], offset / norm2)
        loss, mix, charge = compensated_loss(error, basis, weights[child], replace,
                                               channels[child], channels[sibling])
        available = keep[child] & keep[sibling]
        if not available.any():
            raise ValueError("No row has a surviving duplicate")
        row = int(np.argmin(np.where(available, loss, np.inf)))
        vector = basis[row]
        cross = np.outer(vector, mix[row])
        error += cross + cross.T + charge[row] * np.outer(vector, vector)
        squares += float(loss[row])
        channels[child] -= np.outer(weights[child, row], vector)
        channels[sibling] += np.outer(replace[row], vector)
        keep[child, row] = False
        weights[child, row] = 0.0
        weights[sibling, row] += replace[row]
        omitted.append(row)
    actual = direct_residual(target, factor_rows(features, weights))
    if abs(actual**2 - squares) > 1e-10:
        raise ValueError("The directly evaluated residual disagrees with compensated deletion losses")
    return actual, omitted


def projected_direction(gradient: Floats, keep: Mask, offsets: Floats) -> Floats:
    direction = (-gradient * keep[..., None]).reshape(-1, 2, *gradient.shape[1:])
    normals = (offsets[:, None, :] * keep[..., None]).reshape(direction.shape)
    length = np.sum(normals**2, axis=(1, 3), keepdims=True)
    if np.any(length <= 0.0):
        raise ValueError("A parent row has no active offset direction")
    direction -= normals * (np.sum(direction * normals, axis=(1, 3), keepdims=True) / length)
    return direction.reshape(gradient.shape)


def line_search(rows: Floats, displacement: Floats, error: Floats) -> tuple[float, float]:
    mixed = rows.T @ displacement
    linear = mixed + mixed.T
    quadratic = displacement.T @ displacement
    coefficients = np.array([np.vdot(error, error), 2 * np.vdot(error, linear),
        np.vdot(linear, linear) + 2 * np.vdot(error, quadratic), 2 * np.vdot(linear, quadratic),
        np.vdot(quadratic, quadratic)], dtype=np.float64)
    roots = np.polynomial.polynomial.polyroots(np.arange(1, 5) * coefficients[1:])
    steps = [0.0, *(float(root.real) for root in roots
                   if root.real > 0 and abs(root.imag) <= 1e-10 * max(1.0, abs(root.real)))]
    losses = np.polynomial.polynomial.polyval(steps, coefficients)
    best = int(np.argmin(losses))
    return steps[best], float(losses[best])


def fit(features: Floats, weights: Floats, offsets: Floats, keep: Mask,
        target: Floats) -> list[float]:
    rows = factor_rows(features, weights)
    error = rows.T @ rows - target
    trace = [float(np.linalg.norm(error))]
    for _ in range(ITERATIONS):
        if trace[-1] <= CONTINUOUS_GATE:
            break
        gradients = 4 * (features @ (rows @ error).reshape(len(weights), weights.shape[2], -1).swapaxes(1, 2))
        direction = projected_direction(gradients, keep, offsets)
        step, predicted = line_search(rows, factor_rows(features, direction), error)
        if step == 0.0:
            break
        trial = weights + step * direction
        trial_rows = factor_rows(features, trial)
        trial_error = trial_rows.T @ trial_rows - target
        observed = float(np.linalg.norm(trial_error))
        if abs(observed**2 - predicted) > 1e-10:
            raise ValueError("The exact line search disagrees with reconstruction")
        if observed >= trace[-1] - 1e-12:
            break
        weights[:] = trial
        error, rows = trial_error, trial_rows
        trace.append(observed)
    return trace


def params_at_level(arrays: dict[str, Any], weights: Floats, offsets: Floats, keep: Mask) -> dict[str, Any]:
    groups, _, channels = weights.shape
    orbitals = arrays["U"].shape[-1]
    bases = int(keep[0].sum())
    words = arrays["angle_words"]
    table = words[orbitals:].reshape(*keep.shape, orbitals - 1)
    selected = weights[keep].reshape(groups, bases, channels)
    # The NPZ stores the shifted identity coefficient, while the
    # one-body contraction uses the verifier's native W offset.
    return {**arrays, "W": selected, "H2_I": offsets + np.sum(selected, axis=1),
            "U": arrays["U"][keep].reshape(groups, bases, orbitals),
            "angle_words": np.concatenate((words[:orbitals], table[keep]), axis=0)}


def run(asset: Path, output: Path) -> None:
    if sha256(asset) != SEED or sha256(OFFICIAL / "dfthcsos/scoreinfra/costs_prepare.py") != MODEL_SHA256:
        raise ValueError("Unexpected split seed or resource model")
    settings, _, _, _, verify = backend()
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    model = import_module("dfthcsos.scoreinfra.costs_prepare")
    parent = verify.load_inputs(asset)
    with np.load(asset, allow_pickle=False) as data:
        arrays = {key: data[key] for key in data.files}
    words, edges = arrays["angle_words"], arrays["tree_edges"]
    weights = np.asarray(parent.w, dtype=np.float64).copy()
    offsets = np.asarray(parent.W, dtype=np.float64)
    if weights.shape != (18, 127, 23) or offsets.shape != (18, 23):
        raise ValueError("Unexpected physical coefficients")
    target = shifted_target(parent.ref["tei"], parent.S)
    vectors = math.reconstruct_u_vectors(words[76:] / 64., edges).reshape(18, 127, 76)
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    features = svec(vectors[..., None] * vectors[..., None, :])
    if not np.array_equal(features[::2], features[1::2]):
        raise ValueError("The split parents do not carry duplicated decoded projectors")
    keep = np.ones(weights.shape[:2], dtype=bool)
    contraction = np.einsum("rbc,rc->rb", weights, offsets).reshape(9, 2, 127).sum(axis=1)
    baseline = verify.evaluate_words(parent, words, edges, BROT)
    if not verify.passes_accuracy(baseline) or abs(float(baseline["error_2"]) - 0.019999990) > 1e-9:
        raise ValueError("The split seed did not reproduce its decoded baseline")
    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"seed_sha256": SEED, "driver_sha256": sha256(Path(__file__)),
        "prepare_model_sha256": MODEL_SHA256, "metric_sha256": settings["metric_sha256"],
        "max_levels": LEVELS, "accepted_refit_steps_per_level": ITERATIONS,
        "portfolio_chemistry_cost_ceiling": PORTFOLIO_CHEMISTRY_CEILING,
        "selection": "minimum exact one-row Gram displacement with identity contraction preserved"})
    attempts = []
    for level in range(1, LEVELS + 1):
        initial, rows = omit_once(features, weights, offsets, keep, target)
        trace = fit(features, weights, offsets, keep, target)
        conserved = np.einsum("rbc,rc->rb", weights, offsets).reshape(9, 2, 127).sum(axis=1)
        deviation = float(np.max(np.abs(conserved - contraction)))
        if deviation > 1e-12:
            raise ValueError("One-body offset contraction changed during pruning or refit")
        candidate = params_at_level(arrays, weights, offsets, keep)
        decoded = verify.load_inputs(candidate)
        if not np.allclose(decoded.W, offsets, rtol=0.0, atol=1e-12):
            raise ValueError("Serializing the split changed the native offsets")
        metrics = verify.evaluate_words(decoded, candidate["angle_words"], edges, BROT)
        if abs(float(metrics["error_2"]) - trace[-1]) > 1e-8:
            raise ValueError("Decoded and packed tensor residuals disagree")
        shape = (18, 127 - level, 23)
        resource = budget(model.SpinFreeData_V1, shape, 5, BROT)
        acceptable = bool(verify.passes_accuracy(metrics))
        lambda_eff = float(metrics["lambda_eff"])
        angular_ceiling = (PORTFOLIO_CHEMISTRY_CEILING / (resource["minimum_task_qubits"] * lambda_eff)
                           - resource["fixed_toffolis"]) / 2 if np.isfinite(lambda_eff) else None
        path = output / f"b{shape[1]}.npz"
        if acceptable:
            deterministic_npz(path, candidate)
        attempts.append({"shape": shape, "omitted_parent_rows": rows, "initial_residual_ha": initial,
            "exact_refit_residuals_ha": trace, "maximum_offset_contraction_error": deviation,
            "metrics": metrics, "passes_decoded_accuracy": acceptable, "resource_projection": resource,
            "break_even_angle_per_pass_at_held_companions": angular_ceiling,
            "accepted_checkpoint_sha256": sha256(path) if acceptable else None})
        if not acceptable:
            break
    write_json(output / "screen.json", {"registration_sha256": sha256(registration),
        "baseline": baseline, "levels": attempts, "scope": "decoded projector pruning with frozen words and offsets"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("asset", "output"):
        parser.add_argument(key, type=Path)
    run(**vars(parser.parse_args()))
