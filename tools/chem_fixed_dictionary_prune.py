"""Measure decoded residual after projection onto smaller subsets of a pinned dictionary."""

import argparse
from importlib import import_module
from pathlib import Path
import sys
from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from qcompile.io import sha256, write_json
from tools.chem_shape_resource_budget import CONTROL_SHA256, OFFICIAL


Floats = NDArray[np.float64]
Integers = NDArray[np.int64]
SOURCE_PINS = {
    "scoreinfra/dfthc_math.py": "ae82898d47a7a86b96378fb906e0f8a9f46003065cf19c7c09952a123b5b5af8",
    "scoreinfra/reference.py": "a2d5a63191d655729e29f0fde1e85fe4630bf896a91a63bb894d8d7daf71ed39",
}
BASES_TO_KEEP = (119, 95, 63)
PAIR_LIMIT = 0.020000001  # Keep near-boundary exclusions out of this numerical screen.
CLIQUE_NODE_LIMIT = 100_000


class Projection(NamedTuple):
    selected: Integers
    weights: Floats
    total_squared_loss: float


def prune(gram: Floats, weights: Floats, keep: int) -> Projection:
    selected = np.arange(len(weights), dtype=np.int64)
    inverse = np.linalg.solve(gram, np.eye(len(gram)))
    loss = 0.0
    while len(selected) > keep:
        diagonal = np.diag(inverse)
        if not np.all(diagonal > 0):
            raise ValueError("The retained projector Gram is not numerically positive definite")
        incremental = np.sum(weights * weights, axis=1) / diagonal
        removed = int(incremental.argmin())
        loss += float(incremental[removed])
        remaining = np.arange(len(selected)) != removed
        connection = inverse[remaining, removed] / diagonal[removed]
        weights = weights[remaining] - connection[:, None] * weights[removed]
        inverse = inverse[np.ix_(remaining, remaining)] - np.outer(connection, inverse[removed, remaining])
        selected = selected[remaining]
    return Projection(selected, weights, loss)


def pair_edges(dual: Floats, action: Floats, residual: float) -> NDArray[np.bool_]:
    overlap = dual.T @ dual
    overlap_squared = 1 - overlap ** 2
    nearly_parallel = overlap_squared < 1e-10
    overlap_squared[nearly_parallel] = 1
    actions = action.T @ action
    projected = dual.T @ action
    diag_a, diag_p = np.diag(actions), np.diag(projected)
    second_action = (diag_a + overlap ** 2 * diag_a[:, None] - 2 * overlap * actions) / overlap_squared
    second_projected = (diag_p + overlap ** 2 * diag_p[:, None] - 2 * overlap * projected) / overlap_squared
    cross_squared = (projected - overlap * diag_p[:, None]) ** 2 / overlap_squared
    pair_error = (residual ** 2 + 2 * (diag_a[:, None] + second_action)
                  - (diag_p[:, None] ** 2 + second_projected ** 2 + 2 * cross_squared))
    # Keep an edge if either ordering makes the rounded result compatible.
    edges = (np.minimum(pair_error, pair_error.T) <= PAIR_LIMIT ** 2) | nearly_parallel
    np.fill_diagonal(edges, False)
    return edges


def pair_colors(edges: NDArray[np.bool_]) -> list[list[int]]:
    order = np.argsort(-edges.sum(axis=1), kind="stable")
    colors: list[list[int]] = []
    for index in order:
        row = int(index)
        for color in colors:
            if not edges[row, color].any():
                color.append(row)
                break
        else:
            colors.append([row])
    return colors


def find_clique(edges: NDArray[np.bool_], size: int, node_limit: int = CLIQUE_NODE_LIMIT) -> dict[str, object]:
    """Find a clique or exhaust a deterministic, coloring-pruned search."""
    adjacency = [sum(1 << int(i) for i in np.flatnonzero(row)) for row in edges]
    visited = 0
    capped = False

    def search(candidates: int, selected: tuple[int, ...]) -> tuple[int, ...] | None:
        nonlocal visited, capped
        if len(selected) == size:
            return selected
        if visited == node_limit:
            capped = True
            return None
        visited += 1
        ordered = []
        remaining = candidates
        color = 0
        while remaining:
            color += 1
            available = remaining
            while available:
                bit = available & -available
                vertex = bit.bit_length() - 1
                ordered.append((bit, vertex, color))
                remaining ^= bit
                available &= ~(bit | adjacency[vertex])
        for bit, vertex, upper in reversed(ordered):
            if len(selected) + upper < size:
                break
            result = search(candidates & adjacency[vertex], (*selected, vertex))
            if result is not None or capped:
                return result
            candidates ^= bit
        return None

    witness = search((1 << len(edges)) - 1, ())
    return {"status": "found" if witness is not None else "capped" if capped else "excluded",
            "nodes": visited, "target": size, "witness": witness}


def target_guided_omissions(reduced: Floats, dual: Floats, full_residual: float,
                            group_width: int, omit: int) -> dict[str, object]:
    """Seek one complete relaxed witness by greedily deleting the least harmful row."""
    groups = np.arange(dual.shape[1]) // group_width
    counts = np.zeros(int(groups[-1]) + 1, dtype=np.int64)
    removed: list[int] = []
    active = np.ones(dual.shape[1], dtype=bool)
    residual_squared = full_residual ** 2
    while len(removed) < int(len(counts)) * omit:
        indices = np.flatnonzero(active & (counts[groups] < omit))
        directions = dual[:, indices]
        image = reduced @ directions
        diagonal = np.sum(directions * image, axis=0)
        increments = 2 * np.sum(image ** 2, axis=0) - diagonal ** 2
        choice = int(increments.argmin())
        residual_squared += float(increments[choice])
        row = int(indices[choice])
        removed.append(row)
        if residual_squared > PAIR_LIMIT ** 2:
            return {"status": "greedy_residual_exceeded", "first_failed_residual": float(np.sqrt(residual_squared)),
                    "removed": removed}
        direction, value = directions[:, choice], image[:, choice]
        reduced = (reduced - np.outer(direction, value) - np.outer(value, direction)
                   + diagonal[choice] * np.outer(direction, direction))
        dual = dual - np.outer(direction, direction @ dual)
        active[row] = False
        dual[:, active] /= np.linalg.norm(dual[:, active], axis=0)
        counts[groups[row]] += 1
    return {"status": "relaxed_witness", "residual": float(np.sqrt(residual_squared)), "removed": removed}


def omission_bounds(features: Floats, target: Floats, group_width: int) -> dict[str, object]:
    """Bound simultaneous row omissions using relaxed singleton and pair residuals."""
    basis, triangular = np.linalg.qr(features.T, mode="reduced")
    singular = np.linalg.svd(triangular, compute_uv=False)
    rank_tolerance = float(singular[0] * max(features.shape) * np.finfo(np.float64).eps)
    rank = int(np.count_nonzero(singular > rank_tolerance))
    if rank != len(features):
        return {"status": "rank_deficient", "rank": rank, "rows": len(features), "rank_tolerance": rank_tolerance}
    dual = np.linalg.solve(triangular.T, np.eye(len(features)))
    dual /= np.linalg.norm(dual, axis=0)
    reduced = basis.T @ target @ basis
    full_residual = float(np.linalg.norm(target - (basis @ reduced) @ basis.T))
    action = reduced @ dual
    bounds = np.sqrt(np.maximum(0, full_residual ** 2 + 2 * np.sum(action ** 2, axis=0)
                                - np.sum(dual * action, axis=0) ** 2))
    off_diagonal = triangular.T @ dual
    np.fill_diagonal(off_diagonal, 0)
    groups = []
    excluded = False
    omit = group_width - 95
    for start in range(0, len(features), group_width):
        local = bounds[start:start + group_width]
        eligible = np.flatnonzero(local <= PAIR_LIMIT)
        indices = start + eligible
        edges = pair_edges(dual[:, indices], action[:, indices], full_residual)
        colors = pair_colors(edges)
        clique = find_clique(edges, omit) if omit > 0 else None
        if clique is not None and isinstance(clique["witness"], tuple):
            clique["witness"] = [int(eligible[index]) for index in clique["witness"]]
        excluded |= clique is not None and clique["status"] == "excluded"
        groups.append({
            "singleton_residuals": local.tolist(), "singleton_eligible": len(eligible),
            "pair_compatibility_coloring": [[int(eligible[index]) for index in color] for color in colors],
            "pair_compatible_omissions_upper": len(colors),
            "pair_clique_search": clique,
        })
    target_search = target_guided_omissions(reduced, dual, full_residual, group_width, omit) if omit > 0 and not excluded else None
    if target_search is not None and target_search["status"] == "relaxed_witness":
        keep = np.delete(features, np.asarray(target_search["removed"], dtype=np.int64), axis=0)
        retained, _ = np.linalg.qr(keep.T, mode="reduced")
        target_search["recomputed_residual"] = float(np.linalg.norm(target - retained @ (retained.T @ target @ retained) @ retained.T))
    return {
        "status": "working_precision", "rank": rank, "smallest_singular_value": float(singular[-1]),
        "condition": float(singular[0] / singular[-1]), "unrestricted_full_span_residual": full_residual,
        "maximum_dual_leakage": float(np.max(np.linalg.norm(off_diagonal, axis=0))),
        "pair_screen_residual_cutoff": PAIR_LIMIT, "groups": groups, "target_guided_search": target_search,
    }


def run(factorization: Path, output: Path) -> None:
    verifier = OFFICIAL / "dfthcsos"
    if sha256(factorization) != CONTROL_SHA256 or any(
        sha256(verifier / name) != digest for name, digest in SOURCE_PINS.items()
    ):
        raise ValueError("Unexpected factorization or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    reference = import_module("dfthcsos.scoreinfra.reference")
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    if Path(reference.__file__ or "").resolve() != verifier / "scoreinfra/reference.py" or Path(
        math.__file__ or ""
    ).resolve() != verifier / "scoreinfra/dfthc_math.py":
        raise ValueError("The imported chemistry evaluator is not the pinned source")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    shift = math.symmetric_from_lower(shifts["Hsym_lower"], 76).astype(np.float64)
    beta = float(shifts["H1_I"]) - 0.5 * float(np.trace(shift))
    with np.load(factorization, allow_pickle=False) as data:
        w = np.asarray(data["W"], dtype=np.float64)
        native_offsets = np.asarray(data["H2_I"], dtype=np.float64) - w.sum(axis=1)
        vectors = math.reconstruct_u_vectors(data["angle_words"] / 64.0, data["tree_edges"])
    body = vectors[76:].reshape(*w.shape[:2], 76)
    unit = body / np.linalg.norm(body, axis=-1, keepdims=True)
    grams = np.square(unit @ unit.swapaxes(-1, -2))

    def evaluate(decoded: Floats, weights: Floats) -> dict[str, float | bool]:
        return math.evaluate_dfthc_vectors(decoded, weights, native_offsets, shift, beta, ref,
                                           energy_upper=reference.UPPER_ENERGY)

    control = evaluate(vectors, w)
    if abs(float(control["error_2"]) - 0.01999999999000222) > 1e-9:
        raise ValueError("The decoded two-body control did not reproduce")
    outcomes = []
    for keep in BASES_TO_KEEP:
        projections = [prune(gram, weights, keep) for gram, weights in zip(grams, w, strict=True)]
        retained = np.concatenate([group[p.selected] for group, p in zip(body, projections, strict=True)])
        metrics = evaluate(np.concatenate((vectors[:76], retained)), np.stack([p.weights for p in projections]))
        outcomes.append({
            "bases_per_group": keep, "metrics_with_retained_one_body": metrics,
            "group_projection_squared_losses": [p.total_squared_loss for p in projections],
            "selected": [p.selected.tolist() for p in projections],
        })
    rows, columns = np.triu_indices(76)
    scale = np.where(rows == columns, 1.0, np.sqrt(2.0))
    physical = unit.reshape(-1, 76)
    features = physical[:, rows] * physical[:, columns] * scale
    target = ref["tei"][rows[:, None], columns[:, None], rows, columns] * scale[:, None] * scale
    identity = (rows == columns).astype(np.float64)
    packed_shift = shift[rows, columns] * scale
    target += (np.outer(packed_shift, identity) + np.outer(identity, packed_shift)) * 0.5
    omission = omission_bounds(features, target, w.shape[1])
    write_json(output, {
        "scope": "fixed decoded dictionary and native offsets; greedy per-group projection, no emitted loader",
        "driver_sha256": sha256(Path(__file__)), "factorization_sha256": CONTROL_SHA256,
        "source_pins": SOURCE_PINS, "fcidump_sha256": reference.FCIDUMP_SHA256,
        "fixed_shifts_sha256": reference.FIXED_SHIFTS_SHA256, "control": control, "outcomes": outcomes,
        "relaxed_omissions": omission,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
