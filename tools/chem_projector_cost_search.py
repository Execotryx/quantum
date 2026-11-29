"""Check the merged seven-bit dictionary and attempt a bounded coefficient refit if admitted."""

import argparse
from hashlib import sha256 as hash_bytes
from importlib import import_module
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize

from qcompile.chemistry.factorization import shifted_target, svec
from qcompile.chemistry.fixed_dictionary import FixedDictionaryGram
from qcompile.chemistry.refit import encode_vectors
from qcompile.io import read_json, sha256, write_json
from tools.chem_projector_merge import CONTROL, OFFICIAL, SOURCE_PINS, Floats


MERGE_RECEIPT = "4a73be8ce1b2168d2cbefd0b2844c197a97ae37c085d05c1d08f7c4c4c603617"
LIMIT = 0.020
REFIT_EVALUATIONS = 32


def run(factorization: Path, merge: Path, output: Path) -> None:
    official = OFFICIAL / "dfthcsos"
    if sha256(factorization) != CONTROL or sha256(merge) != MERGE_RECEIPT or any(
        sha256(official / path) != pin for path, pin in SOURCE_PINS.items()
    ):
        raise ValueError("Unexpected frozen factorization, merge receipt or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    reference = import_module("dfthcsos.scoreinfra.reference")
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    shift = math.symmetric_from_lower(shifts["Hsym_lower"], 76).astype(np.float64)
    beta = float(shifts["H1_I"]) - 0.5 * float(np.trace(shift))
    target = shifted_target(ref["tei"], shift)
    with np.load(factorization, allow_pickle=False) as data:
        original_words = data["angle_words"]
        edges = data["tree_edges"]
        weights = np.asarray(data["W"], dtype=np.float64)
        offsets = np.asarray(data["H2_I"], dtype=np.float64) - weights.sum(axis=1)
    registered = read_json(merge)
    word_rows, fitted = [], []
    for choice, original, w in zip(registered["selections"], original_words[76:].reshape(9, 127, 75), weights, strict=True):
        i, j = choice["rows"]
        proposal = np.asarray(choice["proposal_words"], dtype=np.int64)
        vectors = math.reconstruct_u_vectors(np.stack((original[i], original[j], proposal)) / 64.0, edges)
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        merged_weight = (vectors[:2] @ vectors[2]) ** 2 @ w[[i, j]]
        changed = original.copy()
        changed[i] = proposal
        amended = w.copy()
        amended[i] = merged_weight
        word_rows.append(np.delete(changed, j, axis=0))
        fitted.append(np.delete(amended, j, axis=0))
    words = np.concatenate(word_rows)
    decoded = math.reconstruct_u_vectors(words / 64.0, edges)
    decoded /= np.linalg.norm(decoded, axis=1, keepdims=True)
    features = svec(decoded[:, :, None] * decoded[:, None, :])
    reduced, triangular = np.linalg.qr(features.T, mode="reduced")
    singular = np.linalg.svd(triangular, compute_uv=False)
    if singular[-1] <= singular[0] * max(features.shape) * np.finfo(np.float64).eps:
        raise ValueError("The merged dictionary does not have numerical full row rank")
    projection = reduced.T @ target @ reduced
    span_residual = float(np.linalg.norm(target - reduced @ projection @ reduced.T))
    initial = np.stack(fitted)
    packed = FixedDictionaryGram(target, features.reshape(9, 126, -1))
    original_residual = float(np.sqrt(max(0.0, packed.objective(initial)[0])))
    if abs(original_residual - registered["candidate"]["error_2"]) > 1e-6:
        raise ValueError("Could not replay the merged table and coefficients")

    result = {"status": "relaxed_span_exceeds_limit", "metrics": None, "evaluations": 0}
    if span_residual <= LIMIT:
        def objective(flat: Floats) -> tuple[float, Floats]:
            value, grad = packed.objective(flat.reshape(initial.shape))
            return value, grad.ravel()

        optimized = minimize(objective, initial.ravel(), jac=True, method="L-BFGS-B",
                             options={"maxiter": REFIT_EVALUATIONS, "maxfun": REFIT_EVALUATIONS, "maxls": 10})
        final = optimized.x.reshape(initial.shape)
        physical = math.reconstruct_x(decoded.reshape(9, 126, 76), final)
        h1 = ref["oei"] - 0.5 * np.einsum("prrq->pq", ref["tei"])
        _, eigenvectors = np.linalg.eigh(math.build_h1_prime(h1, shift, beta, ref["electrons"], offsets, physical))
        all_words = np.concatenate((encode_vectors(eigenvectors.T, edges, 7), words))
        observed = math.evaluate_dfthc_angle_words(all_words, final, offsets, shift, beta, ref, brot=7,
                                                   tree_edges=edges, energy_upper=reference.UPPER_ENERGY)
        result = {"status": "decoded_metrics_measured", "metrics": observed, "evaluations": int(optimized.nfev),
                  "optimizer_status": str(optimized.message), "word_table_sha256": hash_bytes(
                      all_words.astype("<i8", copy=False).tobytes()).hexdigest()}
    write_json(output, {"scope": "one registered 126-row changed dictionary; native loader price pending",
                        "driver_sha256": sha256(Path(__file__)), "factorization_sha256": CONTROL,
                        "merge_receipt_sha256": MERGE_RECEIPT, "optimizer_evaluation_budget": REFIT_EVALUATIONS,
                        "packed_replayed_error_2": original_residual, "relaxed_span_residual": span_residual,
                        "smallest_singular_value": float(singular[-1]), **result})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("factorization", "merge", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
