"""Screen a frozen-projector split of v245's groups into halves."""

import argparse
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.linalg import solve_triangular

from qcompile.chemistry.factorization import direct_residual, factor_rows, shifted_target, svec
from qcompile.chemistry.fixed_dictionary import Floats
from qcompile.io import sha256, write_json
from tools.chem_shape_resource_budget import MODEL_SHA256, OFFICIAL, budget
from tools.chem_v245_group_rank import CONTROL, SOURCE_PINS

OLD_GROUPS, OLD_BASES, OLD_CHANNELS = 9, 127, 45
LEFT_ROWS, NEW_BASES, NEW_CHANNELS = 63, 64, 23
LAMBDA = 46.861490637288696
LOADER_CONTROL = 3223


def spectral_split(affinity: Floats) -> tuple[np.ndarray, float]:
    laplacian = np.diag(affinity.sum(axis=1)) - affinity
    spectrum, vectors = np.linalg.eigh(laplacian)
    chosen = np.zeros(len(affinity), dtype=bool)
    chosen[np.argsort(vectors[:, 1], kind="stable")[:LEFT_ROWS]] = True
    for _ in range(127):
        left, right = np.flatnonzero(chosen), np.flatnonzero(~chosen)
        net = affinity @ np.where(chosen, 1, -1)
        delta = net[left, None] - net[right] + 2 * affinity[np.ix_(left, right)]
        if delta.min() >= -1e-18:
            break
        i, j = np.unravel_index(int(delta.argmin()), delta.shape)
        chosen[left[i]] = False
        chosen[right[j]] = True
    algebraic_cut_bound = max(0.0, float(spectrum[1])) * LEFT_ROWS * NEW_BASES / OLD_BASES
    return chosen, algebraic_cut_bound


def partition_bound(projected: Floats, dual: Floats, labels: np.ndarray, outside: float) -> float:
    """Bound loss from pairs made unavailable by the balanced split."""
    coupling = dual.T @ projected @ dual
    prohibited = np.where(labels[:, None] != labels, coupling, 0)
    numerator = float(np.vdot(prohibited, prohibited).real)
    witness = dual @ prohibited @ dual.T
    global_bound = numerator / np.linalg.norm(witness)
    cross_bounds = []
    for label in range(0, 2 * OLD_GROUPS, 2):
        left, _ = np.linalg.qr(dual[:, labels == label], mode="reduced")
        right, _ = np.linalg.qr(dual[:, labels == label + 1], mode="reduced")
        cross = left.T @ projected @ right
        # Both frames have orthonormal columns and annihilate every fitted
        # group on at least one side. The cross map has norm at most one.
        cross_bounds.append(float(np.linalg.norm(cross)))
    return float(np.hypot(outside, max(global_bound, *cross_bounds)))


def block_projection(
    target: Floats, triangle: Floats, dual: Floats, labels: np.ndarray, outside: float
) -> dict[str, float | int]:
    """Bracket unconstrained symmetric block fitting by primal and dual witnesses."""
    frames = [np.linalg.qr(triangle[:, labels == label], mode="reduced")[0]
              for label in range(2 * OLD_GROUPS)]
    allowed = labels[:, None] == labels
    residual = target.copy()
    for _ in range(16):
        for frame in frames:
            residual -= frame @ (frame.T @ residual @ frame) @ frame.T
    cuts = triangle.T @ residual @ triangle
    cuts[allowed] = 0
    witness = dual @ cuts @ dual.T
    witness /= np.linalg.norm(witness)
    leakage = float(np.max(np.abs((triangle.T @ witness @ triangle)[allowed])))
    if leakage > 1e-8:
        raise ValueError("Block projection witness leaks into an allowed coefficient")
    return {
        "sweeps": 16,
        "lower_residual_ha": float(np.hypot(outside, np.vdot(witness, target).real)),
        "upper_symmetric_residual_ha": float(np.hypot(outside, np.linalg.norm(residual))),
        "max_normalized_witness_leakage": leakage,
    }


def screen(factorization: Path, output: Path) -> None:
    source = OFFICIAL / "dfthcsos"
    if (sha256(factorization) != CONTROL
            or sha256(source / "scoreinfra/costs_prepare.py") != MODEL_SHA256
            or any(sha256(source / name) != pin for name, pin in SOURCE_PINS.items())):
        raise ValueError("Unexpected v245 factorization or verifier sources")
    sys.path.insert(0, str(OFFICIAL))
    native = import_module("dfthcsos.scoreinfra.dfthc_math")
    official = import_module("dfthcsos.scoreinfra.reference")
    model = import_module("dfthcsos.scoreinfra.costs_prepare")
    tensors = official.load_reference(official.check_fcidump())
    shifts = official.load_fixed_shifts()
    target = shifted_target(tensors["tei"], native.symmetric_from_lower(shifts["Hsym_lower"], 76))
    with np.load(factorization, allow_pickle=False) as data:
        vectors = native.reconstruct_u_vectors(data["angle_words"][76:] / 64, data["tree_edges"])
        weights = data["W"].astype(np.float64)
    if weights.shape != (OLD_GROUPS, OLD_BASES, OLD_CHANNELS):
        raise ValueError("Unexpected chemistry data layout")
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors.reshape(OLD_GROUPS, OLD_BASES, 76)
    features = svec(vectors[..., None] * vectors[..., None, :])
    control = direct_residual(target, factor_rows(features, weights))
    if abs(control - 0.019999990000000228) > 1e-8:
        raise ValueError("Packed residual failed to reproduce the pinned control")
    count = OLD_GROUPS * OLD_BASES
    basis, triangle = np.linalg.qr(features.reshape(count, -1).T, mode="reduced")
    exact_dual = solve_triangular(triangle, np.eye(count)).T
    if np.max(np.abs(exact_dual.T @ triangle - np.eye(count))) > 1e-8:
        raise ValueError("Unresolved dual projector basis")
    dual = exact_dual / np.linalg.norm(exact_dual, axis=0)
    projected = basis.T @ target @ basis
    projected = (projected + projected.T) * 0.5
    outside = float(np.linalg.norm(target - basis @ projected @ basis.T))
    affinity_labels = np.empty((OLD_GROUPS, OLD_BASES), dtype=np.int64)
    physical_labels = np.empty_like(affinity_labels)
    uniform_labels = np.empty_like(affinity_labels)
    split_floors = []
    for group in range(OLD_GROUPS):
        lo = group * OLD_BASES
        dual_group = dual[:, lo:lo + OLD_BASES]
        affinity = (dual_group.T @ projected @ dual_group) ** 2
        np.fill_diagonal(affinity, 0)
        graph, cut_bound = spectral_split(affinity)
        # A symmetric residual must contain both orientations of every cut edge.
        max_amplification = float(np.linalg.norm(dual_group, ord=2)) ** 2
        split_floors.append(float(np.hypot(outside, np.sqrt(2 * cut_bound) / max_amplification)))
        physical_affinity = (weights[group] @ weights[group].T) ** 2
        np.fill_diagonal(physical_affinity, 0)
        physical, _ = spectral_split(physical_affinity)
        affinity_labels[group] = 2 * group + graph
        physical_labels[group] = 2 * group + physical
        uniform_labels[group] = 2 * group + (np.arange(OLD_BASES) < LEFT_ROWS)
    results = {}
    for name, partition in (("ordered", uniform_labels), ("target_graph", affinity_labels),
                            ("physical_graph", physical_labels)):
        new_features = np.zeros((2 * OLD_GROUPS, NEW_BASES, features.shape[-1]))
        new_weights = np.zeros((2 * OLD_GROUPS, NEW_BASES, NEW_CHANNELS))
        for label in range(2 * OLD_GROUPS):
            mask = partition[label // 2] == label
            row_features = features[label // 2, mask]
            row_weights = weights[label // 2, mask]
            u, s, _ = np.linalg.svd(row_weights, full_matrices=False)
            new_features[label, :mask.sum()] = row_features
            new_weights[label, :mask.sum()] = u[:, :NEW_CHANNELS] * s[:NEW_CHANNELS]
        results[name] = {
            "arbitrary_weights_residual_floor_ha": partition_bound(projected, dual, partition.ravel(), outside),
            "arbitrary_symmetric_block_fit_bracket": block_projection(
                projected, triangle, exact_dual, partition.ravel(), outside
            ),
            "truncated_weight_initializer_residual_ha": direct_residual(target, factor_rows(new_features, new_weights)),
            "selected_63_row_indices_by_original_group": [np.flatnonzero(row % 2).tolist() for row in partition],
        }
    shape = 2 * OLD_GROUPS, NEW_BASES, NEW_CHANNELS
    resources = budget(model.SpinFreeData_V1, shape, 5, 7)
    width, fixed = resources["minimum_task_qubits"], resources["fixed_toffolis"]
    write_json(output, {
        "factorization_sha256": CONTROL,
        "driver_sha256": sha256(Path(__file__)),
        "fcidump_sha256": official.FCIDUMP_SHA256,
        "fixed_shifts_sha256": official.FIXED_SHIFTS_SHA256,
        "verifier_source_sha256": SOURCE_PINS,
        "prepare_model_sha256": MODEL_SHA256,
        "scope": "exact v245 projector dictionary with disjoint 63/64 split of every original group",
        "control_residual_ha": control,
        "full_frozen_span_residual_ha": outside,
        "arbitrary_balanced_partition_residual_floors_ha": split_floors,
        "three_frozen_partitions": results,
        "hypothetical_resources": {**resources,
            "current_lambda_opt_in": LAMBDA,
            "task_cost_at_held_angle_assumption": LAMBDA * width * (fixed + 2 * LOADER_CONTROL),
            "allowed_angle_per_pass_at_230m": int((230000000 / (LAMBDA * width) - fixed) / 2),
        },
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    screen(**vars(parser.parse_args()))
