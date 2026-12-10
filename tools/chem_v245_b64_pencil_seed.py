"""Screen nonorthogonal projector seeds from a frozen B64 relaxation."""

import argparse
from pathlib import Path
from typing import Any, cast

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import eig

from qcompile.chemistry.factorization import direct_residual, shifted_target, svec, symmetric_matrix
from qcompile.chemistry.fixed_dictionary import Floats
from qcompile.io import read_json, sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_v245_group_rank import CONTROL

MAX_PENCILS = 8
SEED = 35882
CONDITION_CAP = 10_000
CONTINUATION = "3a63f69b0467b32df0d8c8635e47600a7745c0cdd5a0f4097d29bc76c2e1489f"


def pencil_fit(rows: Floats, support: Floats, rng: np.random.Generator) -> tuple[Floats | None, dict[str, Any]]:
    operators = symmetric_matrix(rows, len(support))
    local = support.T @ operators @ support
    best: Floats | None = None
    residual = float("inf")
    trials = []
    for pair in rng.standard_normal((MAX_PENCILS, 2, len(rows))):
        x, y = np.einsum("ic,cab->iab", pair, local)
        eig_values, eig_vectors = cast(
            tuple[NDArray[Any], NDArray[Any]],
            eig(x, y, left=False, right=True, check_finite=False, homogeneous_eigvals=False),
        )
        values = np.asarray(eig_values, dtype=np.complex128)
        if not np.all(np.isfinite(values)) or np.any(np.abs(values.imag) > 1e-10 * np.maximum(1., np.abs(values))):
            trials.append({"status": "nonreal_or_singular_pencil"})
            continue
        vector_array = np.asarray(eig_vectors, dtype=np.complex128)
        if np.max(np.abs(vector_array.imag)) > 1e-10:
            trials.append({"status": "nonreal_eigenvectors"})
            continue
        axis = vector_array.real
        condition = float(np.linalg.cond(axis))
        if not np.isfinite(condition) or condition > CONDITION_CAP:
            trials.append({"status": "ill_conditioned"})
            continue
        # If X^T M X is diagonal, the projector columns are from X^-T.
        directions = support @ np.linalg.inv(axis).T
        directions /= np.linalg.norm(directions, axis=0)
        features = svec(directions.T[:, :, None] * directions.T[:, None, :])
        weights = np.linalg.lstsq(features.T, rows.T, rcond=1e-12)[0]
        fitted = weights.T @ features
        error = float(np.linalg.norm(rows - fitted))
        trials.append({"status": "priced_factor_seed", "condition": condition, "factor_residual": error})
        if error < residual:
            best, residual = fitted, error
    return best, {"trials": trials, "best_factor_residual": residual if best is not None else None}


def run(asset: Path, checkpoint: Path, continuation: Path, output: Path) -> None:
    if sha256(asset) != CONTROL or sha256(continuation) != CONTINUATION:
        raise ValueError("Unexpected v245 control or continuation receipt")
    report = read_json(continuation)
    if not report["continuous_gate_passed"] or sha256(checkpoint) != report["continuous_checkpoint_sha256"]:
        raise ValueError("Expected the pinned continuous checkpoint")
    with np.load(checkpoint, allow_pickle=False) as data:
        supports, counts, rows = (data[key] for key in
                                  ("orbital_support_bases", "block_channel_counts", "continuous_factor_rows"))
    groups = np.split(rows, np.cumsum(counts)[:-1])
    rng = np.random.default_rng(SEED)
    fits = []
    blocks = []
    for group, support in zip(groups, supports, strict=True):
        fit, record = pencil_fit(group, support, rng)
        blocks.append(record)
        if fit is not None:
            fits.append(fit)
    full_residual = None
    if len(fits) == len(groups):
        _, _, _, _, verifier = backend()
        original = verifier.load_inputs(asset)
        target = shifted_target(original.ref["tei"], original.S)
        measured_control = direct_residual(target, rows)
        if abs(measured_control - report["exact_trace"][-1]["two_body_residual_ha"]) > 1e-9:
            raise ValueError("Relaxed checkpoint did not reproduce its direct residual")
        full_residual = direct_residual(target, np.vstack(fits))
    write_json(output, {"factorization_sha256": CONTROL, "checkpoint_sha256": sha256(checkpoint),
        "continuation_receipt_sha256": CONTINUATION, "driver_sha256": sha256(Path(__file__)),
        "seed": SEED, "max_pencils_per_block": MAX_PENCILS, "basis_condition_cap": CONDITION_CAP,
        "blocks_with_real_seed": len(fits), "total_blocks": len(groups),
        "full_two_body_residual_ha": full_residual, "blocks": blocks,
        "scope": "bounded congruence initializer with continuous shared projectors"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("asset", "checkpoint", "continuation", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
