"""Bound simultaneous row removal from the exact v245 projector dictionary."""

import argparse
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.linalg import solve_triangular

from qcompile.chemistry.factorization import direct_residual, factor_rows, shifted_target, svec
from qcompile.chemistry.fixed_dictionary import Floats
from qcompile.io import sha256, write_json
from tools.chem_fixed_dictionary_prune import PAIR_LIMIT, SOURCE_PINS
from tools.chem_shape_resource_budget import MODEL_SHA256, OFFICIAL, budget
from tools.chem_v245_group_rank import CONTROL

OMISSIONS = (8, 16, 32)
WEIGHT_QUANTILES = (0.01, 0.10)
SCALING_STEPS = 20
CONTROL_RESIDUAL = 0.019999990000000228
LAMBDA_EFF = 46.861490637288696
ANGLE_PER_PASS = 3223
TARGET_COST = 230_000_000


def sparse_support_cap(absolute_gram: Floats, group_width: int, omit: int) -> float:
    """Bound every principal support with at most `omit` rows per group."""
    n = len(absolute_gram)
    if (absolute_gram.shape != (n, n) or not 1 <= omit <= group_width or n == 0
            or n % group_width or not np.isfinite(absolute_gram).all() or np.any(absolute_gram < 0)):
        raise ValueError("Invalid absolute Gram matrix or omission budget")
    scale = np.ones(n)
    for step in range(SCALING_STEPS + 1):
        weighted = (absolute_gram * scale).reshape(n, -1, group_width)
        # A row sum on any allowed support is at most the sum of these group maxima.
        weighted.partition(-omit, axis=2)
        image = weighted[..., -omit:].sum(axis=(1, 2))
        peak = float(image.max())
        if peak == 0.0 or step == SCALING_STEPS:
            return float(np.max(image / scale))
        scale = np.maximum(image / peak, 1e-12)
    raise AssertionError("The scaling loop did not finish")


def omission_bounds(target: Floats, features: Floats) -> dict[str, object]:
    groups, rows, width = features.shape
    basis, triangular = np.linalg.qr(features.reshape(-1, width).T, mode="reduced")
    dual = solve_triangular(triangular, np.eye(groups * rows)).T
    leakage = float(np.max(np.abs(dual.T @ triangular - np.eye(groups * rows))))
    if not np.isfinite(leakage) or leakage > 1e-8:
        raise ValueError("The projector dictionary has an unresolved numerical rank")
    dual /= np.linalg.norm(dual, axis=0)
    reduced = basis.T @ target @ basis
    reduced = (reduced + reduced.T) * 0.5
    outside = float(np.linalg.norm(target - (basis @ reduced) @ basis.T))
    action = reduced @ dual
    overlap = dual.T @ dual
    image = action.T @ action
    coupling = dual.T @ action
    coupling = (coupling + coupling.T) * 0.5
    diagonal = np.diag(coupling)
    # Each witness is the part of the target touching one omitted dual direction.
    loss = 2 * np.diag(image) - diagonal ** 2
    if not np.isfinite(loss).all() or np.any(loss <= 0):
        raise ValueError("Unable to normalize the omission witnesses")
    gram = (2 * (overlap * image + coupling ** 2)
            - 2 * overlap * coupling * (diagonal[:, None] + diagonal)
            + overlap ** 2 * diagonal[:, None] * diagonal)

    results = []
    for quantile in WEIGHT_QUANTILES:
        floor = float(np.quantile(loss, quantile))
        scale_squared = 1.0 / np.maximum(loss, floor)
        scaled = gram * np.sqrt(np.outer(scale_squared / loss, scale_squared / loss))
        spectrum = np.linalg.eigvalsh(scaled)
        signed_cap = float(spectrum[-1])
        if signed_cap <= 0.0 or spectrum[0] < -1e-9 * signed_cap:
            raise ValueError("The numerical witness Gram matrix is not positive semidefinite")
        absolute = np.abs(scaled)
        weighted_loss = (loss * scale_squared).reshape(groups, rows)
        for omit in OMISSIONS:
            required = float(np.partition(weighted_loss, omit - 1, axis=1)[:, :omit].sum())
            sparse_cap = sparse_support_cap(absolute, rows, omit)
            # Round the common cap upward to avoid promoting minute numerical differences.
            cap = min(sparse_cap, signed_cap) * (1.0 + 1e-9)
            lower = float(np.sqrt(outside ** 2 + required / cap))
            results.append({"bases": rows - omit, "omissions_per_group": omit, "weight_quantile": quantile,
                            "weight_floor": floor, "required_witness_weight": required,
                            "signed_gram_cap": signed_cap, "sparse_row_sum_cap": sparse_cap,
                            "residual_lower_bound_ha": lower, "excludes_frozen_subset": lower > PAIR_LIMIT})
    return {"dictionary_rows": groups * rows, "dual_identity_max_error": leakage,
            "unrestricted_span_residual_ha": outside, "results": results}


def run(factorization: Path, output: Path) -> None:
    verifier = OFFICIAL / "dfthcsos"
    if (sha256(factorization) != CONTROL or sha256(verifier / "scoreinfra/costs_prepare.py") != MODEL_SHA256
            or any(sha256(verifier / name) != digest for name, digest in SOURCE_PINS.items())):
        raise ValueError("Expected the v245 factorization and pinned verifier sources")
    sys.path.insert(0, str(OFFICIAL))
    native = import_module("dfthcsos.scoreinfra.dfthc_math")
    reference = import_module("dfthcsos.scoreinfra.reference")
    resources = import_module("dfthcsos.scoreinfra.costs_prepare")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    target = shifted_target(ref["tei"], native.symmetric_from_lower(shifts["Hsym_lower"], 76))
    with np.load(factorization, allow_pickle=False) as data:
        weights = data["W"].astype(np.float64)
        vectors = native.reconstruct_u_vectors(data["angle_words"][76:] / 64.0, data["tree_edges"])
    if weights.shape != (9, 127, 45):
        raise ValueError("Unexpected v245 factorization shape")
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors.reshape(9, 127, 76)
    features = svec(vectors[..., None] * vectors[..., None, :])
    control = direct_residual(target, factor_rows(features, weights))
    if abs(control - CONTROL_RESIDUAL) > 1e-8:
        raise ValueError("Packed residual failed to reproduce the pinned v245 control")

    projections = []
    for bases in (127, 111, 95):
        row = budget(resources.SpinFreeData_V1, (9, bases, 45), 5, 7)
        width, fixed = row["minimum_task_qubits"], row["fixed_toffolis"]
        projections.append({"bases": bases, "legal_addresses": row["legal_addresses"], "width": width,
                            "fixed_charge": fixed, "per_pass_at_target": (TARGET_COST / (LAMBDA_EFF * width) - fixed) / 2,
                            "projected_cost_at_control_angle_charge": LAMBDA_EFF * width * (fixed + 2 * ANGLE_PER_PASS)})
    write_json(output, {"scope": "working-precision lower bound for frozen subsets with unrestricted coefficients",
                        "factorization_sha256": CONTROL, "driver_sha256": sha256(Path(__file__)),
                        "verifier_source_sha256": SOURCE_PINS, "prepare_model_sha256": MODEL_SHA256,
                        "fcidump_sha256": reference.FCIDUMP_SHA256, "fixed_shifts_sha256": reference.FIXED_SHIFTS_SHA256,
                        "control_two_body_residual_ha": control, "conservative_accuracy_cutoff_ha": PAIR_LIMIT,
                        "control_lambda_eff": LAMBDA_EFF, "control_angle_charge_per_pass": ANGLE_PER_PASS,
                        "resource_projections_at_control_lambda": projections, **omission_bounds(target, features)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
