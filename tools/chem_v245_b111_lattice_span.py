"""Optimize the decoded B111 projector span by exact single-row exchanges."""

import argparse
import sys
from collections.abc import Callable
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.linalg import solve_triangular

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.factorization import shifted_target, svec
from qcompile.chemistry.fixed_dictionary import Floats, retained_span
from qcompile.chemistry.refit import encode_vectors
from qcompile.io import sha256, write_json
from tools.chem_fixed_dictionary_prune import SOURCE_PINS
from tools.chem_shape_resource_budget import OFFICIAL
from tools.chem_v245_group_rank import CONTROL

CHECKPOINT = "1663715e508960326e314567ecb2e7f6088475a81139ee46a502a1cf1686e00c"
TARGET_GUIDED = "d866f144192aed57a95fb7b29154fc556f792db8f1db30a5a0d460274fd05da2"
ROW_POLLS = 128
BLOCK = 32
EXACT_PER_ROW = 16
GRID_COLUMNS = 4
BROT = 7
WORD_COUNT = 1 << BROT


def features(vectors: Floats) -> Floats:
    unit = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    return svec(unit[..., :, None] * unit[..., None, :])


def rank_one_span_gains(target: Floats, basis: Floats, dual: Floats, candidates: Floats) -> Floats:
    """Return explained energy added to the span with the dual direction removed."""
    innovation = candidates - (candidates @ basis) @ basis.T + np.outer(candidates @ dual, dual)
    length = np.linalg.norm(innovation, axis=1)
    valid = length > 1e-10
    unit = innovation[valid] / length[valid, None]
    action = unit @ target
    retained = np.sum((action @ basis) ** 2, axis=1) - (action @ dual) ** 2
    gains = np.full(len(candidates), -np.inf)
    gains[valid] = 2 * np.maximum(0, retained) + np.sum(unit * action, axis=1) ** 2
    return gains


def angle_grid() -> Floats:
    theta = 2 * np.pi * np.arange(WORD_COUNT) / WORD_COUNT
    return np.column_stack((np.ones(WORD_COUNT), np.cos(theta), np.sin(theta), np.cos(2 * theta), np.sin(2 * theta)))


def angular_span_gains(target: Floats, basis: Floats, dual: Floats, sampled: Floats) -> Floats:
    """Score all words of selected angles from eight equally spaced projector samples per angle."""
    grid = angle_grid()
    coefficients = np.linalg.pinv(grid[:: WORD_COUNT // 8]) @ sampled
    flattened = coefficients.reshape(-1, target.shape[0])
    projected = flattened @ basis
    innovations = flattened - projected @ basis.T + np.outer(flattened @ dual, dual)
    action = innovations @ target
    retained = (action @ basis - np.outer(action @ dual, dual @ basis)).reshape(len(sampled), 5, -1)
    z = innovations.reshape(len(sampled), 5, -1)
    az = action.reshape(len(sampled), 5, -1)
    length = np.einsum("wa,kab,wb->kw", grid, z @ z.swapaxes(1, 2), grid, optimize=True)
    fit = np.einsum("wa,kab,wb->kw", grid, retained @ retained.swapaxes(1, 2), grid, optimize=True)
    phase = np.einsum("wa,kab,wb->kw", grid, z @ az.swapaxes(1, 2), grid, optimize=True)
    valid = length > 1e-14
    result = np.full(length.shape, -np.inf)
    result[valid] = 2 * np.maximum(0, fit[valid]) / length[valid] + (phase[valid] / length[valid]) ** 2
    return result


def refine(target: Floats, words: np.ndarray, decode: Callable[[np.ndarray], Floats], *, complete_grid: bool
           ) -> list[dict[str, int | float]]:
    update_basis = import_module("scipy.linalg").qr_update
    rows = features(decode(words))
    basis, triangular = np.linalg.qr(rows.T, mode="reduced")
    initial = retained_span(target, rows)
    if initial.rank != len(rows):
        raise ValueError("The initial dictionary must have full row rank")
    squared = initial.residual ** 2
    trace: list[dict[str, int | float]] = [{"polled": 0, "accepted": 0, "residual_ha": initial.residual}]
    visited = np.zeros(len(rows), dtype=bool)
    columns = np.arange(words.shape[1])
    accepted = 0
    for start in range(0, ROW_POLLS, BLOCK):
        action = target @ basis
        compressed = basis.T @ action
        # Gradient of explained energy for the current full-span projector columns.
        response = (action - basis @ compressed) @ compressed
        gradient = np.asarray(solve_triangular(triangular, response.T), dtype=np.float64)
        priorities = np.where(visited, -np.inf, np.linalg.norm(gradient, axis=1))
        for row in np.argsort(-priorities, kind="stable")[:BLOCK]:
            visited[row] = True
            neighbors = np.tile(words[row], (2 * len(columns), 1))
            neighbors[columns, columns] += 1
            neighbors[columns + len(columns), columns] -= 1
            neighbors %= WORD_COUNT
            proposed = features(decode(neighbors))
            predicted = proposed @ gradient[row]
            index = np.zeros(len(rows))
            index[row] = 1
            dual = basis @ solve_triangular(triangular.T, index, lower=True)
            dual /= np.linalg.norm(dual)
            if complete_grid:
                ranked = predicted.reshape(2, -1).max(axis=0)
                selected_columns = np.argsort(-ranked, kind="stable")[:GRID_COLUMNS]
                trials = np.tile(words[row], (len(selected_columns), 8, 1))
                trials[np.arange(len(selected_columns)), :, selected_columns] = np.arange(0, WORD_COUNT, WORD_COUNT // 8)
                samples = features(decode(trials.reshape(-1, len(columns)))).reshape(len(selected_columns), 8, -1)
                grid_gains = angular_span_gains(target, basis, dual, samples)
                choice, word = divmod(int(grid_gains.argmax()), WORD_COUNT)
                updated = words[row].copy()
                updated[selected_columns[choice]] = word
                alternative = features(decode(updated[None, :]))[0]
                gains = rank_one_span_gains(target, basis, dual, np.stack((rows[row], alternative)))
                if abs(float(gains[1] - grid_gains[choice, word])) > 1e-9:
                    raise ValueError("The grid interpolation failed to reproduce the decoded exchange")
                winner = 1
            else:
                selected = np.argsort(-predicted, kind="stable")[:EXACT_PER_ROW]
                gains = rank_one_span_gains(target, basis, dual, np.vstack((rows[row], proposed[selected])))
                winner = int(gains.argmax())
                choice = selected[winner - 1]
                updated, alternative = neighbors[choice], proposed[choice]
            improvement = float(gains[winner] - gains[0])
            if improvement <= 1e-12:
                continue
            basis, triangular = update_basis(basis, triangular, alternative - rows[row], index,
                                             check_finite=False)
            rows[row] = alternative
            words[row] = updated
            squared -= improvement
            accepted += 1
        verified = retained_span(target, rows)
        if verified.rank != len(rows) or abs(verified.residual ** 2 - squared) > 1e-9:
            raise ValueError("The exact span failed to reproduce the predicted exchange loss")
        squared = verified.residual ** 2
        trace.append({"polled": start + BLOCK, "accepted": accepted, "residual_ha": verified.residual})
    return trace


def run(factorization: Path, checkpoint: Path, output: Path, complete_grid: bool = False) -> None:
    verifier = OFFICIAL / "dfthcsos"
    seed_hash = sha256(checkpoint)
    if (sha256(factorization) != CONTROL or seed_hash not in (CHECKPOINT, TARGET_GUIDED)
            or any(sha256(verifier / name) != digest for name, digest in SOURCE_PINS.items())):
        raise ValueError("Unexpected v245 factorization, B111 checkpoint or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    native = import_module("dfthcsos.scoreinfra.dfthc_math")
    reference = import_module("dfthcsos.scoreinfra.reference")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    target = shifted_target(ref["tei"], native.symmetric_from_lower(shifts["Hsym_lower"], 76))
    with np.load(factorization, allow_pickle=False) as data, np.load(checkpoint, allow_pickle=False) as fitted:
        edges = data["tree_edges"]
        if seed_hash == CHECKPOINT:
            words = encode_vectors(fitted["U"].reshape(-1, 76), edges, BROT)
        else:
            words = fitted["two_body_words_B111"].reshape(-1, 75).copy()
            original = data["angle_words"][76:].reshape(9, 127, 75)
            selected = np.take_along_axis(original, fitted["indices_B111"][..., None], axis=1)
            if not np.array_equal(selected.reshape(-1, 75), words):
                raise ValueError("The target-guided seed disagrees with the parent words")
    if words.shape != (9 * 111, 75):
        raise ValueError("Unexpected B111 angle shape")

    def decode(table: np.ndarray) -> Floats:
        return native.reconstruct_u_vectors(table / (1 << (BROT - 1)), edges)

    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"shape": [9, 111, 45], "factorization_sha256": CONTROL, "checkpoint_sha256": seed_hash,
                              "driver_sha256": sha256(Path(__file__)), "precision_bits": BROT,
                              "row_polls": ROW_POLLS, "block_size": BLOCK,
                              "exact_candidates_per_row": GRID_COLUMNS * WORD_COUNT if complete_grid else EXACT_PER_ROW,
                              "complete_angle_grid": complete_grid})
    trace = refine(target, words, decode, complete_grid=complete_grid)
    artifact = output / "words.npz"
    deterministic_npz(artifact, {"angle_words": words, "tree_edges": edges})
    write_json(output / "decision.json", {"registration_sha256": sha256(registration), "words_sha256": sha256(artifact),
                                         "scope": "unrestricted decoded projector span at working precision",
                                         "trace": trace, "exceeds_two_body_limit": trace[-1]["residual_ha"] > 0.020})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("factorization", "checkpoint", "output"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--complete-grid", action="store_true")
    run(**vars(parser.parse_args()))
