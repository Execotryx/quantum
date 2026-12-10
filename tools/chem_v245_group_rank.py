"""Screen the v245 frozen projector dictionary at the channel-count cost boundary."""

import argparse
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.linalg import solve_triangular

from qcompile.chemistry.factorization import (
    direct_residual,
    factor_rows,
    rank_lower_bound,
    shifted_target,
    svec,
)
from qcompile.chemistry.fixed_dictionary import Floats, truncate_channels
from qcompile.io import sha256, write_json
from tools.chem_projector_merge import OFFICIAL, SOURCE_PINS
from tools.chem_shape_resource_budget import MODEL_SHA256, budget

CONTROL = "284ab474740818c1f0e0aa11437de66d06cf9b3b2f2f709732056661de13520d"
CHANNELS = 35


def group_rank_bounds(target: Floats, features: Floats, channels: int) -> dict[str, object]:
    """Bound the residual in the common projector span and in its complement."""
    groups, rows, width = features.shape
    flattened = features.reshape(-1, width)
    span, triangular = np.linalg.qr(flattened.T, mode="reduced")
    dual = solve_triangular(triangular, np.eye(len(flattened))).T
    overlap = float(np.max(np.abs(dual.T @ triangular - np.eye(len(flattened)))))
    if not np.isfinite(overlap) or overlap > 1e-8:
        raise ValueError("Frozen projector dictionary has an unresolved numerical rank")
    projected = span.T @ target @ span
    projected = (projected + projected.T) * 0.5
    outside = float(np.linalg.norm(target - (span @ projected) @ span.T))
    spectrum = np.asarray(np.linalg.eigvalsh(projected), dtype=np.float64)
    shared = rank_lower_bound(spectrum, groups * channels)

    frames = []
    result = []
    for group in range(groups):
        begin, end = group * rows, (group + 1) * rows
        frame = np.linalg.qr(dual[:, begin:end], mode="reduced")[0]
        frames.append(frame)
        restricted = frame.T @ projected @ frame
        spectrum = np.asarray(np.linalg.eigvalsh((restricted + restricted.T) * 0.5), dtype=np.float64)
        couplings = frame.T @ triangular
        couplings[:, begin:end] = 0
        result.append({"rank_residual_bound": rank_lower_bound(spectrum, channels),
                       "maximum_other_group_overlap": float(np.max(np.abs(couplings)))})

    # Block row sums bound the squared norm of the joint compression map.
    norm_bounds = np.ones(groups)
    for i, frame in enumerate(frames):
        for j in range(i):
            squared = float(np.linalg.norm(frame.T @ frames[j], ord=2)) ** 2
            norm_bounds[i] += squared
            norm_bounds[j] += squared
    norm_bound = float(np.max(norm_bounds))
    combined = sum(row["rank_residual_bound"] ** 2 for row in result) / norm_bound
    strongest = max(shared ** 2, max(row["rank_residual_bound"] ** 2 for row in result), combined)
    return {"dual_identity_error": overlap, "projector_span_residual": outside,
            "shared_rank_residual_in_span": shared, "orthogonal_group_bounds": result,
            "joint_squared_norm_bound": norm_bound, "joint_rank_residual_in_span": float(np.sqrt(combined)),
            "residual_floor_at_working_precision": float(np.sqrt(outside ** 2 + strongest))}


def run(factorization: Path, output: Path) -> None:
    official = OFFICIAL / "dfthcsos"
    if (sha256(factorization) != CONTROL
            or sha256(official / "scoreinfra/costs_prepare.py") != MODEL_SHA256
            or any(sha256(official / path) != digest for path, digest in SOURCE_PINS.items())):
        raise ValueError("Expected v245 factorization and pinned verifier sources")
    sys.path.insert(0, str(OFFICIAL))
    reference = import_module("dfthcsos.scoreinfra.reference")
    native = import_module("dfthcsos.scoreinfra.dfthc_math")
    model = import_module("dfthcsos.scoreinfra.costs_prepare")
    ref = reference.load_reference(reference.check_fcidump())
    with np.load(factorization, allow_pickle=False) as data:
        weights = data["W"].astype(np.float64)
        offsets = data["H2_I"].astype(np.float64) - weights.sum(axis=1)
        vectors = native.reconstruct_u_vectors(data["angle_words"][76:] / 64.0, data["tree_edges"])
    if weights.shape != (9, 127, 45):
        raise ValueError("Unexpected v245 factorization shape")
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors.reshape(9, 127, 76)
    features = svec(vectors[..., None] * vectors[..., None, :])
    shifts = reference.load_fixed_shifts()
    target = shifted_target(ref["tei"], native.symmetric_from_lower(shifts["Hsym_lower"], 76))
    control = direct_residual(target, factor_rows(features, weights))
    if abs(control - 0.019999990000000228) > 1e-8:
        raise ValueError("Packed residual failed to reproduce the native v245 control")
    resource = [budget(model.SpinFreeData_V1, (9, 127, c), 5, 7, 6446) for c in (35, 36, 45)]
    if resource[2]["fixed_toffolis"] != 6422 or resource[2]["minimum_task_qubits"] != 405:
        raise ValueError("PREPARE model failed to reproduce the v245 control")
    truncated, _ = truncate_channels(features, weights, offsets, CHANNELS)
    bounds = group_rank_bounds(target, features, CHANNELS)
    write_json(output, {"factorization_sha256": CONTROL, "source_sha256": sha256(Path(__file__)),
                        "control_two_body_residual": control, "channel_budget": CHANNELS, "resources": resource,
                        "rank_bounds": bounds,
                        "truncated_initializer_residual": direct_residual(target, factor_rows(features, truncated))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
