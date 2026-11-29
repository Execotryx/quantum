"""Screen one group-balanced, quantized projector merge on the v227 control."""

import argparse
from importlib import import_module
from pathlib import Path
import sys

import numpy as np
from numpy.polynomial import Polynomial

from qcompile.chemistry.factorization import shifted_target, svec
from qcompile.chemistry.refit import encode_vectors
from qcompile.io import sha256, write_json
from tools.chem_fixed_dictionary_prune import SOURCE_PINS, Floats
from tools.chem_shape_resource_budget import OFFICIAL


CONTROL = "cb4ff0b9874b5939800771691cd546242d4df2ac81f90697ded147ac30461dcf"
PAIRS_PER_GROUP = 8


def merge_orbital(u: Floats, v: Floats, a: Floats, b: Floats) -> Floats:
    """Maximize the squared fitted channel weights over the two-orbital span."""
    cosine = float(u @ v)
    tangent = v - cosine * u
    sine = float(np.linalg.norm(tangent))
    if sine < 1e-12:
        return u.copy()
    tangent /= sine
    coefficients = np.stack((a + cosine ** 2 * b, 2 * cosine * sine * b, sine ** 2 * b))
    gram = coefficients @ coefficients.T
    p = Polynomial([gram[0, 0], 2 * gram[0, 1], gram[1, 1] + 2 * gram[0, 2],
                    2 * gram[1, 2], gram[2, 2]])
    stationarity = p.deriv() * Polynomial([1, 0, 1]) - p * Polynomial([0, 4])
    roots = stationarity.trim(tol=0).roots()
    angles = [0.0, np.pi / 2]
    angles.extend(float(np.arctan(root.real)) for root in roots if abs(root.imag) < 1e-10)
    vectors = np.cos(angles)[:, None] * u + np.sin(angles)[:, None] * tangent
    weights = (vectors @ u)[:, None] ** 2 * a + (vectors @ v)[:, None] ** 2 * b
    return vectors[int(np.sum(weights ** 2, axis=1).argmax())]


def change_terms(group: Floats, features: Floats, weight_change: Floats) -> tuple[Floats, Floats]:
    cross = weight_change.T @ group
    width = len(features)
    eye = np.eye(width)
    kernel = np.block([[np.zeros((width, width)), eye], [eye, weight_change.T @ weight_change]])
    return np.concatenate((cross, features)), kernel


def delta_squared(residual: Floats, basis: Floats, kernel: Floats) -> float:
    gram = basis @ basis.T
    product = kernel @ gram
    return float(2 * np.sum(kernel * ((basis @ residual) @ basis.T)) + np.trace(product @ product))


def pair_order(vectors: Floats, weights: Floats) -> list[tuple[int, int]]:
    """Shortlist by the channel reconstruction loss of retaining either original projector."""
    left, right = np.triu_indices(len(vectors), 1)
    overlap = np.sum(vectors[left] * vectors[right], axis=1) ** 2
    norms = np.sum(weights ** 2, axis=1)
    heuristic = np.minimum(norms[left], norms[right]) * (1 - overlap ** 2)
    order = np.argsort(heuristic, kind="stable")[:PAIRS_PER_GROUP]
    return [(int(left[k]), int(right[k])) for k in order]


def run(factorization: Path, output: Path) -> None:
    official = OFFICIAL / "dfthcsos"
    if sha256(factorization) != CONTROL or any(sha256(official / path) != pin for path, pin in SOURCE_PINS.items()):
        raise ValueError("Unexpected control or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    reference = import_module("dfthcsos.scoreinfra.reference")
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    shift = math.symmetric_from_lower(shifts["Hsym_lower"], 76).astype(np.float64)
    beta = float(shifts["H1_I"]) - 0.5 * float(np.trace(shift))
    target = shifted_target(ref["tei"], shift)
    with np.load(factorization, allow_pickle=False) as data:
        words = data["angle_words"]
        edges = data["tree_edges"]
        weights = np.asarray(data["W"], dtype=np.float64)
        offsets = np.asarray(data["H2_I"], dtype=np.float64) - weights.sum(axis=1)
    control = math.evaluate_dfthc_angle_words(words, weights, offsets, shift, beta, ref,
                                             brot=7, tree_edges=edges, energy_upper=reference.UPPER_ENERGY)
    vectors = math.reconstruct_u_vectors(words[76:] / 64.0, edges).reshape(*weights.shape[:2], 76)
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    features = svec(vectors[..., :, None] * vectors[..., None, :])
    groups = weights.swapaxes(1, 2) @ features
    flat = groups.reshape(-1, target.shape[0])
    residual = flat.T @ flat - target
    initial = float(np.linalg.norm(residual))
    if abs(initial - 0.01999999975118899) > 1e-9 or abs(initial - float(control["error_2"])) > 1e-9:
        raise ValueError("The decoded two-body control did not reproduce")

    final_words = []
    final_weights = []
    selections = []
    body_words = words[76:].reshape(*weights.shape[:2], 75)
    for bank, (orbital, w, group, source_words) in enumerate(zip(vectors, weights, groups, body_words, strict=True)):
        pairs = pair_order(orbital, w)
        proposals = np.stack([merge_orbital(orbital[i], orbital[j], w[i], w[j]) for i, j in pairs])
        proposal_words = encode_vectors(proposals, edges, 7)
        decoded = math.reconstruct_u_vectors(proposal_words / 64.0, edges)
        decoded /= np.linalg.norm(decoded, axis=1, keepdims=True)
        merged = svec(decoded[..., :, None] * decoded[..., None, :])
        trials = []
        for k, (i, j) in enumerate(pairs):
            c = w[i] * float(decoded[k] @ orbital[i]) ** 2 + w[j] * float(decoded[k] @ orbital[j]) ** 2
            basis, kernel = change_terms(group, np.stack((features[bank, i], features[bank, j], merged[k])),
                                         np.stack((-w[i], -w[j], c), axis=1))
            trials.append((delta_squared(residual, basis, kernel), k, c, basis, kernel))
        _, choice, c, basis, kernel = min(trials, key=lambda trial: trial[0])
        i, j = pairs[choice]
        residual += basis.T @ kernel @ basis
        new_words, new_weights = source_words.copy(), w.copy()
        new_words[i], new_weights[i] = proposal_words[choice], c
        final_words.append(np.delete(new_words, j, axis=0))
        final_weights.append(np.delete(new_weights, j, axis=0))
        selections.append({"group": bank, "rows": [i, j], "proposal_words": proposal_words[choice].tolist(),
                           "cumulative_residual": float(np.linalg.norm(residual))})

    w_final = np.stack(final_weights)
    words_final = np.concatenate((words[:76], np.concatenate(final_words)))
    candidate = math.evaluate_dfthc_angle_words(words_final, w_final, offsets, shift, beta, ref,
                                               brot=7, tree_edges=edges, energy_upper=reference.UPPER_ENERGY)
    if abs(float(candidate["error_2"]) - float(np.linalg.norm(residual))) > 1e-9:
        raise ValueError("Packed incremental residual disagrees with full decoded evaluation")
    write_json(output, {
        "scope": "one merge per group; seven-bit decoded proposals; old offsets and one-body words retained",
        "factorization_sha256": CONTROL, "driver_sha256": sha256(Path(__file__)), "source_pins": SOURCE_PINS,
        "pairs_per_group": PAIRS_PER_GROUP, "control": control, "candidate": candidate,
        "final_shape": w_final.shape, "selections": selections,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
