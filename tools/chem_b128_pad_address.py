"""Pad the two B126 siblings to share every row and simplify their native address fold."""

import argparse
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.artifacts import deterministic_npz
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_b126_fold_address import CHILDREN, ROWS_PER_CHILD, lookup_floors, verify
from tools.chem_b126_paired_channels import BROT, ORBITALS, SOURCE, Words, union
from tools.chem_shape_resource_budget import MODEL_SHA256, OFFICIAL, budget
from tools.degree35_budget import CURRENT_FREEZE, ROOT, allowance, verify_current_freeze

PADDED_ROWS = 128
RAW_ROWS = ORBITALS + CHILDREN * PADDED_ROWS


def compact_parent(parent: Words) -> Words:
    """Keep the nine body groups in range and move the one-body parent from 15 to 9."""
    return parent ^ ((parent & 1) * 6)


def addresses(compact_header: bool = False) -> tuple[Words, Words]:
    raw = np.arange(RAW_ROWS, dtype=np.int64)
    child, local = np.divmod(raw, PADDED_ROWS)
    parent = ((child - (local < ORBITALS)) // 2) % 16
    return (compact_parent(parent) if compact_header else parent), local


def pad(arrays: dict[str, Any]) -> tuple[dict[str, Any], Words]:
    """Use the same projector order in both children, with zero weights on absent rows."""
    words = arrays["angle_words"]
    weights = arrays["W"]
    vectors = arrays["U"]
    folded = np.full((16 * PADDED_ROWS, ORBITALS - 1), -1, dtype=np.int64)
    folded[-PADDED_ROWS:-PADDED_ROWS + ORBITALS] = words[:ORBITALS]
    new_weights = np.zeros((CHILDREN, PADDED_ROWS, weights.shape[-1]), dtype=weights.dtype)
    new_vectors = np.empty((CHILDREN, PADDED_ROWS, ORBITALS), dtype=vectors.dtype)
    shifted = (np.arange(PADDED_ROWS) + ORBITALS) % PADDED_ROWS
    for pair in range(CHILDREN // 2):
        children = slice(2 * pair, 2 * pair + 2)
        first = ORBITALS + 2 * pair * ROWS_PER_CHILD
        pair_words = words[first:first + 2 * ROWS_PER_CHILD].reshape(2, ROWS_PER_CHILD, -1)
        unique, _, rows, _ = union(pair_words, weights[children])
        common_vectors = np.empty((127, ORBITALS), dtype=vectors.dtype)
        for side, source_rows in enumerate(rows):
            child = 2 * pair + side
            common_vectors[source_rows] = vectors[child]
            by_row = np.zeros((PADDED_ROWS, weights.shape[-1]), dtype=weights.dtype)
            by_row[source_rows] = weights[child]
            new_weights[child] = by_row[shifted]
        new_vectors[children] = np.concatenate((common_vectors, common_vectors[:1]))[shifted]
        folded[pair * PADDED_ROWS:(pair + 1) * PADDED_ROWS] = np.concatenate((unique, unique[:1]))
    parent, local = addresses()
    padded_words = folded[parent * PADDED_ROWS + local]
    return {**arrays, "W": new_weights, "U": new_vectors, "angle_words": padded_words}, folded


def emit_route(builder: Any, selection: Any, borrow: Any, *, inverse: bool,
               compact_header: bool = False, clean_boundary: bool = False,
               work: Any = None) -> None:
    """Route once, optionally leasing a clean predicate at both boundaries.

    Explicit work has four comparator wires followed by two carry wires.
    Compact bits 0–6 and raw-child bit 7 are preserved at the boundary.
    """
    if len(selection) != 12 or (work is not None and len(work) != 6):
        raise ValueError("The B128 route needs 12 selection and six temporary wires")
    if work is not None:
        physical = [*selection, borrow, *work]
        if any(wire in physical[:i] for i, wire in enumerate(physical)):
            raise ValueError("The B128 route cannot alias live physical wires")
    local, high = selection[:7], selection[7:]

    def begin_comparator() -> tuple[Any, Any, Any, Any]:
        # The parent moves down only on an even raw block below the header size.
        high_nibble, low_nibble, fits_upper, outside = work[:4] if work is not None else builder.alloc_qubits(4)
        builder.x(local[4:6])
        builder.init_and(local[4], local[5], high_nibble)
        builder.init_and(local[2], local[3], low_nibble)
        builder.x(low_nibble)
        builder.init_and(high_nibble, low_nibble, fits_upper)
        builder.x(fits_upper)
        builder.init_and(local[6], fits_upper, outside)
        builder.x([high[0], outside])
        builder.ccx(high[0], outside, borrow)
        return high_nibble, low_nibble, fits_upper, outside

    def finish_comparator(factors: tuple[Any, Any, Any, Any]) -> None:
        high_nibble, low_nibble, fits_upper, outside = factors
        builder.x([high[0], outside])
        builder.del_and(local[6], fits_upper, outside)
        builder.x(fits_upper)
        builder.del_and(high_nibble, low_nibble, fits_upper)
        builder.x(low_nibble)
        builder.del_and(local[2], local[3], low_nibble)
        builder.del_and(local[4], local[5], high_nibble)
        builder.x(local[4:6])

    def subtract_bit() -> None:
        bit0, bit1, bit2, bit3 = high[1:]
        carry1, carry2 = work[4:] if work is not None else builder.alloc_qubits(2)
        builder.x([bit0, bit1])
        builder.init_and(borrow, bit0, carry1)
        builder.init_and(carry1, bit1, carry2)
        builder.x(bit2)
        builder.ccx(carry2, bit2, bit3)
        builder.x(bit2)
        builder.cx(carry2, bit2)
        builder.del_and(carry1, bit1, carry2)
        builder.cx(carry1, bit1)
        builder.del_and(borrow, bit0, carry1)
        builder.cx(borrow, bit0)
        builder.x([bit0, bit1])

    if inverse and not clean_boundary:
        if compact_header:
            builder.cx(high[1], high[2:4])
        # Complementing the four-bit word turns subtraction into addition.
        builder.x(high[1:])
        subtract_bit()
        builder.x(high[1:])
        finish_comparator(begin_comparator())
        return

    factors = begin_comparator()
    if not clean_boundary:
        finish_comparator(factors)
    if inverse:
        if compact_header:
            builder.cx(high[1], high[2:4])
        builder.x(high[1:])
        subtract_bit()
        builder.x(high[1:])
    else:
        subtract_bit()
        if compact_header:
            builder.cx(high[1], high[2:4])
    if clean_boundary:
        outside = factors[-1]
        # Neither parent update writes the complemented factors of this product.
        # del_and measures the stored bit and repays CZ on these same factors.
        builder.del_and(high[0], outside, borrow)
        finish_comparator(factors)


def build(km: Any, *, inverse: bool, compact_header: bool = False,
          clean_boundary: bool = False) -> tuple[Any, dict[str, Any]]:
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(12, "selection")
    scratch = builder.create_quantum_register(1, "routing_scratch")
    emit_route(builder, selection, scratch[0], inverse=inverse, compact_header=compact_header,
               clean_boundary=clean_boundary)
    return builder.finish_circuit(), {"selection": selection, "remainder": selection[:7], "scratch": scratch}


def run(asset: Path, output: Path, compact_header: bool = False) -> None:
    model_path = OFFICIAL / "dfthcsos/scoreinfra/costs_prepare.py"
    if sha256(asset) != SOURCE or sha256(model_path) != MODEL_SHA256:
        raise ValueError("Unexpected source B126 table or PREPARE model")
    settings, km, _, _, api = backend()
    model = import_module("dfthcsos.scoreinfra.costs_prepare")
    with np.load(asset, allow_pickle=False) as data:
        source = {name: data[name] for name in data.files}
    arrays, folded = pad(source)
    if compact_header:
        folded = folded.reshape(16, PADDED_ROWS, -1)[compact_parent(np.arange(16, dtype=np.int64))].reshape(folded.shape)
        parent, local = addresses(compact_header=True)
        if not np.array_equal(folded[parent * PADDED_ROWS + local], arrays["angle_words"]):
            raise ValueError("Compacting the header changed the physical word table")
    frozen = verify_current_freeze(ROOT, CURRENT_FREEZE)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "registration.json", {"source_sha256": SOURCE, "driver_sha256": sha256(Path(__file__)),
        "fold_support_sha256": sha256(Path(verify.__code__.co_filename)), "metric_sha256": settings["metric_sha256"],
        "model_sha256": MODEL_SHA256, "budget_registration_sha256": frozen["registration_sha256"],
        "shape": (18, 128, 23), "comparison_shape": (18, 126, 23), "packets": [5, 7, 10, 13, 15],
        "compact_header": compact_header})
    padded = output / "b128-padded.npz"
    deterministic_npz(padded, arrays)
    control = api.evaluate_words(api.load_inputs(asset), source["angle_words"], arrays["tree_edges"], BROT)
    metrics = api.evaluate_words(api.load_inputs(padded), arrays["angle_words"], arrays["tree_edges"], BROT)
    if not api.passes_accuracy(metrics) or any(abs(control[k] - metrics[k]) > 1e-10
            for k in ("error_1", "error_2", "E_gap", "lambda_eff")):
        raise ValueError("Padding the two children changed their decoded physics or normalization")
    forward, wires = build(km, inverse=False, compact_header=compact_header)
    backward, _ = build(km, inverse=True, compact_header=compact_header)
    native = verify(km, forward, backward, wires, addresses(compact_header))
    components = frozen["components"]
    held = allowance(frozen["baseline_costs"], {"invsqrt": Fraction(components["q36-retuned"]["exact_cost"]),
        "dqi": Fraction(components["tony-dqi"]["exact_cost"])})
    ceiling = Fraction(held["exact_component_ceiling"])
    lanes = []
    for row in lookup_floors(folded, native["round_trip_mean_toffoli_like"]):
        batch = row["batch"]
        projected = budget(model.SpinFreeData_V1, (18, 128, 23), batch, BROT)
        q, fixed = projected["minimum_task_qubits"], projected["fixed_toffolis"]
        cap = (ceiling / (Fraction(metrics["lambda_eff"]) * q) - fixed) / 2
        lanes.append({**row, "minimum_task_qubits": q, "fixed_toffolis": fixed,
                      "maximum_angle_per_pass": cap.numerator // cap.denominator})
    write_json(output / "screen.json", {"registration_sha256": sha256(output / "registration.json"),
        "padded_factorization_sha256": sha256(padded), "control": control, "padded_metrics": metrics,
        "zero_weight_rows_added": CHILDREN * (PADDED_ROWS - ROWS_PER_CHILD),
        "reachable_folded_rows": int(np.count_nonzero(folded[:, 0] >= 0)), "exact_chemistry_ceiling": str(ceiling),
        "legal_folded_addresses_form_prefix": bool(np.all(folded[:np.count_nonzero(folded[:, 0] >= 0), 0] >= 0)),
        "routing": native, "lookup_floors": lanes, "scope": "decoded evaluation and native address routing only"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compact-header", action="store_true")
    run(**vars(parser.parse_args()))
