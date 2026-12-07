"""Screen continuous and seven-bit lattice proposals on the frozen v227 control."""

import argparse
import os
import resource
import sys
import time
from collections.abc import Callable
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.factorization import (
    direct_residual,
    factor_rows,
    joint_residual,
    shifted_target,
    svec,
)
from qcompile.chemistry.offset_restoration import retarget_gap
from qcompile.chemistry.precision import passes_margins, refit_weights
from qcompile.chemistry.refit import encode_vectors
from qcompile.chemistry.resource_opt import (
    Words,
    gram_replacement_loss,
    one_body_residual,
    replacement_loss,
    tangent_step,
    transition_bits,
    word_neighbors,
)
from qcompile.io import sha256, write_json
from tools.chem_projector_merge import CONTROL, OFFICIAL, SOURCE_PINS, Floats

SHAPE = (9, 127, 46)
ORBITALS = 76
LANES = ((35101, 0, 0.0), (35102, 8, 0.002), (35103, 32, 0.01), (35104, 128, 0.05))
METRICS = ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")


def regenerate_one_body(target: Floats, initializer: Words, edges: Words, decode) -> tuple[Words, dict]:
    eig, ideal = np.linalg.eigh(target)
    encoded = encode_vectors(ideal.T, edges, 7)
    starts = [encoded, initializer.copy()]
    errors = [float(np.linalg.norm(one_body_residual(target, eig, ideal, decode(words))[0])) for words in starts]
    words = starts[int(np.argmin(errors))]
    changed = 0
    decoded = decode(words)
    residual, matched = one_body_residual(target, eig, ideal, decoded)
    if np.linalg.norm(residual) > 0.0195 or np.array_equal(words, initializer):
        for row in np.argsort(-np.abs(matched), kind="stable"):
            trials = word_neighbors(words[row])
            vectors = decode(trials)
            weight = float(matched[row])
            losses = replacement_loss(residual, weight, decoded[row], vectors)
            best = int(np.argmin(losses))
            if losses[best] >= -1e-14:
                continue
            old, new = decoded[row], vectors[best]
            residual += weight * (np.outer(new, new) - np.outer(old, old))
            decoded[row] = new
            words[row] = trials[best]
            changed += 1
        # A local update may change the verifier's one-to-one pairing.
        refined = float(np.linalg.norm(one_body_residual(target, eig, ideal, decoded)[0]))
        if refined > min(errors):
            return (encoded if errors[0] <= errors[1] else initializer.copy(),
                    {"initializer_errors": errors, "accepted_edits": 0, "rejected_sweep_error": refined})
    return words, {"initializer_errors": errors, "accepted_edits": changed}


def lattice_search(target: Floats, weights: Floats, vectors: Floats, words: Words,
                   gradient: Floats, decode: Callable[[Words], Floats]) -> tuple[Words, dict]:
    """Poll eight ranked rows and refresh the full residual after each accepted edit."""
    _, selected = tangent_step(vectors, gradient, 8, 0.0, 35105)
    widths = weights.shape
    table = words.copy()
    features = svec(vectors[..., :, None] * vectors[..., None, :])
    candidates = []
    derivative = gradient.reshape(-1, vectors.shape[-1])
    for row in selected.tolist():
        group, basis = divmod(row, widths[1])
        trials = word_neighbors(words[row])
        decoded = decode(trials)
        old = vectors[group, basis]
        overlap = decoded @ old
        aligned = decoded * np.where(overlap[:, None] < 0, -1.0, 1.0)
        displacement = aligned - old
        # A first-order decrease per squared move favors small legal changes.
        motion = np.einsum("ij,ij->i", displacement, displacement)
        ranking = (displacement @ derivative[row]) / np.maximum(motion, 1e-14)
        indices = np.argsort(ranking, kind="stable")[:16]
        trials = trials[indices]
        decoded = decoded[indices]
        packed = svec(decoded[..., :, None] * decoded[..., None, :])
        candidates.append((row, group, basis, indices, trials, packed))

    history = []
    polls = []
    for _ in range(4):
        factors = factor_rows(features, weights)
        residual = factors.T @ factors
        residual -= target
        squared = float(np.vdot(residual, residual))
        ranked = []
        for row, group, basis, indices, trials, packed in candidates:
            channels = factors.reshape(widths[0], widths[2], -1)[group]
            losses = gram_replacement_loss(residual, channels, weights[group, basis],
                                            packed - features[group, basis])
            best = int(np.argmin(losses))
            ranked.append((float(losses[best]), row, group, basis, int(indices[best]), trials[best], packed[best]))
        if not ranked:
            break
        loss, row, group, basis, index, updated_words, updated_feature = min(ranked, key=lambda item: item[:2])
        explored = sum(len(item[3]) for item in candidates)
        polls.append({"neighbors": explored, "best_squared_delta": loss})
        # Check the contraction on the best neighbor even if there is no improving edit.
        original_feature = features[group, basis].copy()
        features[group, basis] = updated_feature
        observed = direct_residual(target, factor_rows(features, weights))
        if not np.isclose(observed**2 - squared, loss, rtol=1e-7, atol=1e-12):
            raise ValueError("Packed lattice update disagrees with direct reconstruction")
        if loss >= -1e-12:
            features[group, basis] = original_feature
            break
        history.append({"row": row, "angle_column": index % words.shape[1],
                        "word_change": -1 if index < words.shape[1] else 1,
                        "squared_delta": loss, "direct_error_2": observed})
        table[row] = updated_words
        candidates = [candidate for candidate in candidates if candidate[0] != row]
    return table, {"ranked_rows": selected.tolist(), "first_order_candidates": len(selected) * 2 * words.shape[1],
                   "polls": polls, "accepted": history}


def run(factorization: Path, output: Path, lattice: bool = False, independent_offsets: bool = False) -> None:
    if independent_offsets and not lattice:
        raise ValueError("Independent offsets require the registered lattice screen")
    start = time.monotonic()
    official = OFFICIAL / "dfthcsos"
    if sha256(factorization) != CONTROL or any(sha256(official / path) != pin for path, pin in SOURCE_PINS.items()):
        raise ValueError("Unexpected frozen factorization or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    reference = import_module("dfthcsos.scoreinfra.reference")
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    ref = reference.load_reference(reference.check_fcidump())
    shift_data = reference.load_fixed_shifts()
    shift = math.symmetric_from_lower(shift_data["Hsym_lower"], ORBITALS).astype(np.float64)
    beta = float(shift_data["H1_I"]) - 0.5 * float(np.trace(shift))
    target = shifted_target(ref["tei"], shift)
    h1 = ref["oei"] - 0.5 * np.einsum("prrq->pq", ref["tei"])
    h1_base = h1 - 0.5 * ref["electrons"] * shift + beta * np.eye(ORBITALS)
    gap_base = reference.UPPER_ENERGY - ref["ecore"] + ref["electrons"] * beta
    with np.load(factorization, allow_pickle=False) as data:
        params = dict(data)
    words, edges = (params[key].astype(np.int64) for key in ("angle_words", "tree_edges"))
    weights = params["W"].astype(np.float64)
    offsets = params["H2_I"].astype(np.float64) - weights.sum(axis=1)
    if weights.shape != SHAPE or words.shape != (1219, 75) or edges.shape != (75, 2):
        raise ValueError("Unexpected registered shape")

    def decode(table: Words) -> Floats:
        vectors = math.reconstruct_u_vectors(table / 64.0, edges)
        return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)

    def evaluate(table: Words, fitted: Floats, constant: Floats) -> dict:
        metrics = math.evaluate_dfthc_angle_words(table, fitted, constant, shift, beta, ref,
                                                  brot=7, tree_edges=edges, energy_upper=reference.UPPER_ENERGY)
        if not all(np.isfinite(metrics[key]) for key in METRICS):
            raise ValueError("Nonfinite decoded metric")
        return metrics

    base = evaluate(words, weights, offsets)
    if base["error_1"] > 0.02 or base["error_2"] > 0.02:
        raise ValueError("Frozen decoded control failed")
    original = decode(words[ORBITALS:]).reshape(*SHAPE[:2], ORBITALS)
    norm = float(np.vdot(target, target))
    squared, gradient, _ = joint_residual(target, original, weights, norm)
    if abs(np.sqrt(squared) - base["error_2"]) > 1e-6:
        raise ValueError("Packed residual failed to reproduce the pinned control")
    _, indices = tangent_step(original, gradient, 1, 0.0, LANES[0][0])
    probe, _ = tangent_step(original, gradient, 1, 1e-5, LANES[0][0])
    reverse, _ = tangent_step(original, gradient, 1, -1e-5, LANES[0][0])
    predicted = -float(np.linalg.norm(gradient.reshape(-1, ORBITALS)[indices]))
    finite_difference = (joint_residual(target, probe, weights, norm)[0]
                         - joint_residual(target, reverse, weights, norm)[0]) / 2e-5
    if not np.isclose(predicted, finite_difference, rtol=0.005, atol=1e-7):
        raise ValueError("Real-control tangent failed the directional derivative check")

    lattice_receipt = {}
    proposals = []
    if lattice:
        backtrack = []
        for exponent in range(8):
            step = 0.002 / (1 << exponent)
            moved, _ = tangent_step(original, gradient, 8, step, 35105)
            value, _, _ = joint_residual(target, moved, weights, norm)
            backtrack.append({"radians": step, "error_2": float(np.sqrt(value))})
            if value < squared:
                break
        body, lattice_receipt = lattice_search(target, weights, original, words[ORBITALS:], gradient, decode)
        lattice_receipt["continuous_backtracking"] = backtrack
        for refit in (False, True):
            proposals.append((35105 + int(refit), None, lattice_receipt["ranked_rows"], None, body, refit))
    else:
        for seed, count, angle in LANES:
            moved, selected = tangent_step(original, gradient, count, angle, seed)
            body = words[ORBITALS:].copy()
            if selected.size:
                body[selected] = encode_vectors(moved.reshape(-1, ORBITALS)[selected], edges, 7)
            continuous, _, _ = joint_residual(target, moved, weights, norm)
            proposals.append((seed, angle, selected.tolist(), float(np.sqrt(continuous)), body, True))

    attempts: list[dict] = []
    feasible = []
    for seed, angle, selected_rows, continuous_error, body, refit in proposals:
        began = time.monotonic()
        decoded = decode(body).reshape(original.shape)
        quantized, _, _ = joint_residual(target, decoded, weights, norm)
        fit = refit_weights(target, decoded, weights, max_evaluations=32, deadline=time.monotonic() + 180) if refit else {}
        fitted = fit.pop("weights", weights)
        physical = math.reconstruct_x(decoded, fitted)
        offset_matrix = np.einsum("rc,rcpq->pq", offsets, physical, optimize=True)
        offset_norm = float(np.vdot(offsets, offsets))

        def gap_delta(scale: float) -> float:
            eig = np.linalg.eigvalsh(h1_base - scale * offset_matrix)
            return float(gap_base + np.abs(eig).sum() - eig.sum() + 0.5 * scale**2 * offset_norm - 3.916)

        scale = 1.0
        starting_gap_delta = gap_delta(1.0)
        if lattice or starting_gap_delta < 0:
            bounds = (0.998, 1.002, 0.98, 1.02) if lattice else (1.002, 0.998)
            for bound in bounds:
                if starting_gap_delta * gap_delta(bound) <= 0:
                    root, _ = brentq(gap_delta, min(1.0, bound), max(1.0, bound), full_output=True)
                    scale = float(root)
                    break
        offset_receipt = None
        selected_offsets = scale * offsets
        if independent_offsets and gap_delta(scale) > 1e-8:
            selected_offsets, offset_receipt = retarget_gap(selected_offsets, physical, h1_base, gap_base, 3.916)
        identity = selected_offsets + fitted.sum(axis=1)
        constant = identity - fitted.sum(axis=1)
        one_body_target = math.build_h1_prime(h1, shift, beta, ref["electrons"], constant, physical)
        one_body, refinement = regenerate_one_body(one_body_target, words[:ORBITALS], edges, decode)
        table = np.concatenate((one_body, body))
        metrics = evaluate(table, fitted, constant)
        e1, e2, lam, gap, effective = (metrics[key] for key in METRICS)
        regenerated = not np.array_equal(one_body, words[:ORBITALS])
        eligible = bool(regenerated and e1 <= 0.020 and e2 <= 0.020 and lam > 49
                        and 3.914898 < gap < 2 * lam and metrics["gap_in_domain"])
        proxy = transition_bits(table)
        record = {"seed": seed, "selected_rows": selected_rows, "step_radians": angle,
                  "changed_body_rows": int(np.count_nonzero(np.any(body != words[ORBITALS:], axis=1))),
                  "continuous_error_2": continuous_error, "quantized_error_2": float(np.sqrt(quantized)),
                  "fit": fit, "offset_scale": scale, "one_body_refinement": refinement, "metrics": metrics,
                  "independent_offsets": offset_receipt,
                  "eligible": eligible, "one_body_regenerated": regenerated,
                  "preferred_margin": eligible and passes_margins(metrics),
                  "transition_bits": proxy, "elapsed_seconds": time.monotonic() - began}
        attempts.append(record)
        if eligible:
            arrays = {**params, "U": decoded, "W": fitted, "H2_I": identity, "angle_words": table}
            feasible.append((proxy, effective, record, arrays))

    best_effective = float("inf")
    for proxy, effective, record, arrays in sorted(feasible, key=lambda lane: (lane[0], lane[1])):
        if effective < best_effective:
            snapshot = output.with_name(f"{output.stem}-{record['seed']}.npz")
            deterministic_npz(snapshot, arrays)
            record["snapshot_sha256"] = sha256(snapshot)
            best_effective = effective
    write_json(output, {"scope": "C2 lattice poll" if lattice else "registered first C2 update",
                        "lattice_search": lattice_receipt, "transition_bits_scope": "ranking proxy",
                        "independent_offsets_enabled": independent_offsets,
                        "offset_solver_sha256": sha256(
                            Path(__file__).parents[1] / "src/qcompile/chemistry/offset_restoration.py"),
                        "factorization_sha256": CONTROL, "source_pins": SOURCE_PINS,
                        "driver_sha256": sha256(Path(__file__)),
                        "kernel_sha256": sha256(Path(__file__).parents[1] / "src/qcompile/chemistry/resource_opt.py"),
                        "shape": SHAPE, "brot": 7, "batch": 5, "control": base,
                        "control_transition_bits": transition_bits(words),
                        "tangent_derivative": {"analytic": predicted, "observed": finite_difference},
                        "attempts": attempts, "elapsed_seconds": time.monotonic() - start,
                        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lattice", action="store_true")
    parser.add_argument("--independent-offsets", action="store_true")
    run(**vars(parser.parse_args()))
