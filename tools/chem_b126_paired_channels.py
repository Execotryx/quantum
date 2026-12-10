"""Redistribute B126 sibling channels while preserving their one-body contraction."""

import argparse
from dataclasses import replace
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
from scipy.linalg import null_space

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.factorization import svec
from qcompile.chemistry.fixed_dictionary import Floats
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_shape_resource_budget import MODEL_SHA256, OFFICIAL, budget
from tools.degree35_budget import CURRENT_FREEZE, ROOT, allowance, verify_current_freeze

SOURCE = "65263b558c5b0ad0c3e3596296ef6b2610711880bcd79b6fabadb1c5287acb33"
BROT = 7
ORBITALS = 76
CHANNELS = (23, 22, 21, 20, 19, 18, 17, 16)
HELD_ANGLE_PASS = 3223
Words = npt.NDArray[np.int64]


def joint_basis(weight: Floats, offset: Floats, features: Floats,
                exclusive: tuple[int, int]) -> tuple[Floats, int, Floats]:
    """Protect the offset and both exclusive row directions before selecting physical modes."""
    locked = np.stack((offset, weight[exclusive[0]], weight[exclusive[1]]))
    _, values, axes = np.linalg.svd(locked, full_matrices=True)
    frame = np.asarray(axes.T, dtype=np.float64)
    rank = int(np.count_nonzero(values > 1e-11))
    physical = features.T @ weight
    singular = np.linalg.svd(physical, compute_uv=False)
    complement = frame[:, rank:]
    _, _, directions = np.linalg.svd(physical @ complement, full_matrices=False)
    return np.concatenate((frame[:, :rank], complement @ directions.T), axis=1), rank, np.asarray(singular, dtype=np.float64)


def orient_to_original(basis: Floats, start: int, stop: int) -> Floats:
    """Use the closest orthogonal gauge to the retained original channel axes."""
    channels = basis.shape[1]
    coordinates = basis[start:stop]
    leverage = np.sum(coordinates ** 2, axis=1)
    labels = np.sort(np.argsort(-leverage, kind="stable")[:channels])
    left, _, right = np.linalg.svd(coordinates[labels].T, full_matrices=False)
    return basis @ (left @ right)


def split_pair(weight: Floats, offset: Floats, frame: Floats, rows: list[list[int]],
               exclusive: tuple[int, int], channels: int, closest: bool = True) -> tuple[Floats, Floats]:
    keep = frame[:, :2 * channels]
    reduced = weight @ keep
    anchors = reduced[list(exclusive)]
    anchors /= np.linalg.norm(anchors, axis=1, keepdims=True)
    if abs(float(anchors[0] @ anchors[1])) > 1e-10:
        raise ValueError("The exclusive projectors cannot enter separate children")
    rest = null_space(anchors)
    original_channels = weight.shape[1] // 2
    if closest:
        # Among the directions shared by both siblings, put those with the
        # largest projection on the original left block back in that block.
        left_projection = (keep @ rest)[:original_channels]
        _, coordinates = np.linalg.eigh(left_projection.T @ left_projection)
        rest = rest @ coordinates[:, ::-1]
    left_basis = keep @ np.column_stack((anchors[0], rest[:, :channels - 1]))
    right_basis = keep @ np.column_stack((anchors[1], rest[:, channels - 1:]))
    if closest:
        left_basis = orient_to_original(left_basis, 0, original_channels)
        right_basis = orient_to_original(right_basis, original_channels, 2 * original_channels)
    gauge = np.column_stack((left_basis, right_basis))
    combined = weight @ gauge
    updated_offset = offset @ gauge
    left, right = combined[rows[0], :channels], combined[rows[1], channels:]
    if max(np.max(np.abs(combined[exclusive[0], channels:])),
           np.max(np.abs(combined[exclusive[1], :channels]))) > 1e-10:
        raise ValueError("A child would need a missing projector")
    return np.stack((left, right)), updated_offset.reshape(2, channels)


def union(words: Words, weights: Floats) -> tuple[Words, Floats, list[list[int]], tuple[int, int]]:
    unique = list(dict.fromkeys(tuple(int(x) for x in word) for bank in words for word in bank))
    index = {word: i for i, word in enumerate(unique)}
    rows = [[index[tuple(int(x) for x in word)] for word in bank] for bank in words]
    left_only = set(rows[0]) - set(rows[1])
    right_only = set(rows[1]) - set(rows[0])
    if len(left_only) != 1 or len(right_only) != 1 or len(unique) != 127:
        raise ValueError("Expected the frozen 125-common-row B126 structure")
    channels = weights.shape[-1]
    padded = np.zeros((len(unique), 2 * channels), dtype=np.float64)
    padded[rows[0], :channels] = weights[0]
    padded[rows[1], channels:] = weights[1]
    return np.asarray(unique, dtype=np.int64), padded, rows, (left_only.pop(), right_only.pop())


def run(asset: Path, output: Path, unaligned: bool) -> None:
    if sha256(asset) != SOURCE or sha256(OFFICIAL / "dfthcsos/scoreinfra/costs_prepare.py") != MODEL_SHA256:
        raise ValueError("Unexpected B126 source or official resource model")
    settings, _, _, _, api = backend()
    math = import_module("dfthcsos.scoreinfra.dfthc_math")
    prepare = import_module("dfthcsos.scoreinfra.costs_prepare")
    with np.load(asset, allow_pickle=False) as data:
        arrays = {name: data[name] for name in data.files}
    inputs = api.load_inputs(asset)
    words = arrays["angle_words"]
    edges = arrays["tree_edges"]
    pairs = words[ORBITALS:].reshape(9, 2, 126, ORBITALS - 1)
    weight_pairs = np.asarray(inputs.w, dtype=np.float64).reshape(9, 2, 126, 23)
    offset_pairs = np.asarray(inputs.W, dtype=np.float64).reshape(9, 46)
    control = api.evaluate_words(inputs, words, edges, BROT)
    if not api.passes_accuracy(control) or abs(control["error_2"] - 0.019903430876783798) > 1e-10:
        raise ValueError("The B126 control failed to reproduce")
    frontier = verify_current_freeze(ROOT, CURRENT_FREEZE)
    components = frontier["components"]
    held_budget = allowance(frontier["baseline_costs"], {
        "invsqrt": Fraction(components["q36-retuned"]["exact_cost"]),
        "dqi": Fraction(components["tony-dqi"]["exact_cost"]),
    })
    ceiling = Fraction(held_budget["exact_component_ceiling"])
    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"source_sha256": SOURCE, "driver_sha256": sha256(Path(__file__)),
        "metric_sha256": settings["metric_sha256"], "prepare_model_sha256": MODEL_SHA256,
        "frontier_sha256": frontier["registration_sha256"], "channel_counts": CHANNELS,
        "gauge": "arbitrary null space" if unaligned else "aligned to original channel axes",
        "held_angle_pass": HELD_ANGLE_PASS, "exact_chemistry_ceiling": str(ceiling),
        "scope": "each sibling union, exact offset and exclusive directions protected, remaining physical singular modes"})

    weights_by_width: dict[int, list[Floats]] = {c: [] for c in CHANNELS}
    offsets_by_width: dict[int, list[Floats]] = {c: [] for c in CHANNELS}
    diagnostics = []
    for pair, weight, offset in zip(pairs, weight_pairs, offset_pairs, strict=True):
        unique, projected, rows, exclusive = union(pair, weight)
        vectors = math.reconstruct_u_vectors(unique / 64., edges)
        vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
        features = svec(vectors[..., :, None] * vectors[..., None, :])
        frame, protected, singular = joint_basis(projected, offset, features, exclusive)
        before = projected @ offset
        pair_stats = []
        for channels in CHANNELS:
            split, native_offset = split_pair(projected, offset, frame, rows, exclusive, channels, not unaligned)
            after = np.zeros_like(before)
            for side, positions in enumerate(rows):
                after[positions] += split[side] @ native_offset[side]
            delta = float(np.max(np.abs(before - after)))
            if delta > 1e-10:
                raise ValueError("The paired channel transform changed the one-body contraction")
            weights_by_width[channels].append(split)
            offsets_by_width[channels].append(native_offset)
            pair_stats.append({"channels": channels, "offset_error": delta,
                               "unconstrained_pair_gram_rank_distance": float(np.linalg.norm(singular[2 * channels:] ** 2))})
        diagnostics.append({"protected_rank": protected, "physical_rank": int(np.count_nonzero(singular > 1e-10)),
                            "exclusive_rows": exclusive, "lanes": pair_stats})

    observations: list[dict[str, Any]] = []
    for channels in CHANNELS:
        shape = (18, 126, channels)
        weight = np.asarray(weights_by_width[channels]).reshape(shape)
        native_offset = np.asarray(offsets_by_width[channels]).reshape(18, channels)
        data = {**arrays, "W": weight, "H2_I": native_offset + weight.sum(axis=1)}
        params = {**inputs.params, **{name: data[name] for name in ("W", "H2_I")}}
        w, offsets, shift, beta = api.native_inputs(params)
        adjusted = replace(inputs, params=params, w=w, W=offsets, S=shift, beta_1=beta)
        metrics = api.evaluate_words(adjusted, words, edges, BROT)
        if abs(metrics["error_1"] - control["error_1"]) > 1e-10 or abs(metrics["E_gap"] - control["E_gap"]) > 1e-10:
            raise ValueError("The decoded verifier disagrees with the preserved contraction")
        projected = budget(prepare.SpinFreeData_V1, shape, 5, BROT)
        q, fixed = projected["minimum_task_qubits"], projected["fixed_toffolis"]
        norm = Fraction(metrics["lambda_eff"])
        max_angle_pass = (ceiling / (norm * q) - fixed) / 2
        path: Path | None = None
        accepted = bool(api.passes_accuracy(metrics))
        if accepted:
            path = output / f"b126-c{channels}.npz"
            deterministic_npz(path, data)
        observations.append({"shape": shape, "metrics": metrics, "passes_decoded_accuracy": accepted,
                             "minimum_task_qubits": q, "fixed_toffoli": fixed,
                             "maximum_angle_per_pass": max_angle_pass.numerator // max_angle_pass.denominator,
                             "conditional_price_at_3223": float(norm * q * (fixed + 2 * HELD_ANGLE_PASS)),
                             "checkpoint_sha256": sha256(path) if path is not None else None})
    write_json(output / "screen.json", {"registration_sha256": sha256(registration), "baseline": control,
                                         "sibling_diagnostics": diagnostics, "lanes": observations})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--unaligned", action="store_true")
    run(**vars(parser.parse_args()))
