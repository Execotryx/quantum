"""Screen table materialization and separate binary phasing for the frozen Q39 model."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from math import ceil
from pathlib import Path

import numpy as np
from invsqrt_checkpoint_collision import COEFFICIENTS, intercept_windows, phase_windows
from invsqrt_checkpoint_phase import CUT
from invsqrt_phase_margin import CONTROL, MAX_X, SIMULATOR
from scipy.optimize import Bounds, LinearConstraint, milp

from qcompile.invsqrt.checkpoint_model import REMAINDER_WIRES, ROOT_WIRES, SCALE_WIRES, WORD_WIRES, read_word
from qcompile.invsqrt.direct_screen import beta_one_targets, scan_phase
from qcompile.io import read_json, sha256, write_json
from qcompile.reference.scoring import rotation_price

WIDTHS = (28, 20, 13)
FINE_MASK = (1 << 61) - 1
SEED = 37109


def register_rank(values: list[tuple[np.ndarray, int]]) -> list[int]:
    """Track independent Boolean columns over GF(2) as register groups enter."""
    basis: dict[int, int] = {}
    ranks = []
    for words, width in values:
        for bit in range(width):
            packed = int.from_bytes(np.packbits((words >> bit) & 1, bitorder="little").tobytes(), "little")
            while packed:
                pivot = packed.bit_length() - 1
                if pivot not in basis:
                    basis[pivot] = packed
                    break
                packed ^= basis[pivot]
        ranks.append(len(basis))
    return ranks


def anf_inventory(table: np.ndarray) -> dict:
    """Count address monomials used by the output bits and verify the transform."""
    masks = np.zeros(len(table), dtype=np.uint64)
    for index in range(len(WIDTHS)):
        masks |= table[:, index].astype(np.uint64) << sum(WIDTHS[:index])

    def mobius(words: np.ndarray) -> np.ndarray:
        result = words.copy()
        for bit in range(8):
            pairs = result.reshape(-1, 2, 1 << bit)
            pairs[:, 1] ^= pairs[:, 0]
        return result

    coeff = mobius(masks)
    if not np.array_equal(mobius(coeff), masks):
        raise ValueError("Coefficient ANF failed its exact round trip")
    nonlinear = [i for i, mask in enumerate(coeff) if i.bit_count() >= 2 and mask]
    return {"distinct_rows": len(set(masks.tolist())), "nonlinear_monomials": len(nonlinear),
            "nonlinear_by_degree": {d: sum(s.bit_count() == d for s in nonlinear) for d in range(2, 9)},
            "affine_lookup_rank": register_rank([(np.ones(256, dtype=np.int64), 1),
                                                  (np.arange(256, dtype=np.int64), 8),
                                                  (masks.astype(np.int64), sum(WIDTHS))])}


def paired_coefficients(table: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict]:
    """Encode two exact residual columns against the common slope."""
    roots = np.arange(len(table), dtype=np.int64)
    a, b, c = table.T
    scale = 256 + 2 * (roots & 1)
    intercept = a - scale * b
    curvature = c - ((3 * b + 256) >> 9)
    columns = (b, intercept, curvature)
    limits = [(int(column.min()), int(column.max())) for column in columns]
    widths = [20, (limits[1][1] - limits[1][0]).bit_length(), (limits[2][1] - limits[2][0]).bit_length()]
    ranks = register_rank([(np.ones(len(table), dtype=np.int64), 1), (roots, 8),
                           (b, widths[0]), (intercept - limits[1][0], widths[1]),
                           (curvature - limits[2][0], widths[2])])
    return intercept, curvature, {"column_ranges": limits, "stored_bits": widths,
                                   "total_stored_bits": sum(widths), "affine_lookup_rank": ranks}


def phase_groups(parts: tuple[np.ndarray, ...], margin: int) -> dict:
    residues = [len(np.unique(part & FINE_MASK)) for part in parts]
    sites = sum((count - 1).bit_length() for count in residues)
    charge = rotation_price(margin / 2**64, sites, 0, 0)["C"]
    return {"residue_counts": residues, "minimum_fixed_sites": sites, "rotation_equivalents": charge,
            "remaining_equivalents_after_rotations": 56000 / 39 - 627.25 - 324 - charge}


def select_copy_packets(width: int, clean: int, dirty: int) -> dict:
    """Price independent ordinary output packets using SelectCopy Eq. 9."""
    best: list[tuple[int, list[dict]] | None] = [(0, [])] + [None] * width
    for stop in range(1, width + 1):
        for bits in range(1, min(stop, clean) + 1):
            previous = best[stop - bits]
            if previous is None:
                continue
            for split in range(1, 8):
                banks = 1 << split
                scratch = max(split, 8 - split)
                if bits + scratch > clean:
                    continue
                for group in range(1, bits + 1):
                    borrowed = group * (banks - 1)
                    if borrowed > dirty:
                        continue
                    cost = (ceil(bits / group) + 1) * ((256 // banks) + banks - 3)
                    cost += (banks - 1) * (group * (bits // group + 1) + bits % group)
                    total = previous[0] + cost
                    incumbent = best[stop]
                    if incumbent is None or total < incumbent[0]:
                        best[stop] = (total, [*previous[1], {"bits": bits, "banks": banks, "group": group,
                                                            "dirty": borrowed, "forward_gates": cost}])
    winner = best[-1]
    return {"clean": clean, "dirty": dirty, "forward_gates": winner[0] if winner else None,
            "packets": winner[1] if winner else []}


def run(assembly: Path, simulator: Path, coefficients: Path, fit: Path, native: Path, output: Path,
        fixed_refit: Path | None = None) -> None:
    if (sha256(assembly), sha256(simulator), sha256(coefficients)) != (CONTROL, SIMULATOR, COEFFICIENTS):
        raise ValueError("Unexpected checkpoint sources")
    record = read_json(fit)
    frozen = read_json(fixed_refit) if fixed_refit is not None else None
    if frozen is not None and frozen["fit_sha256"] != sha256(fit):
        raise ValueError("The fixed offsets belong to a different phase fit")
    if (record["assembly_sha256"], record["simulator_sha256"], record["coefficient_sha256"]) != (
            CONTROL, SIMULATOR, COEFFICIENTS):
        raise ValueError("Fit receipt does not bind the checkpoint sources")
    chosen, = [lane for lane in record["curvature_refitted_lanes"] if lane["drop_normalized_phase64_bits"] == 28]
    if chosen["failed_inputs"] or chosen["unattained_root_codes"] or chosen["input_count"] != MAX_X:
        raise ValueError("Expected the admitted full-domain fit")
    rows = (np.asarray(read_json(coefficients), dtype=np.int64) + 2048) >> 12
    table = rows + np.asarray(chosen["offsets_q28"], dtype=np.int64)
    if np.any((table < 0) | (table >= np.left_shift(1, WIDTHS))):
        raise ValueError("The refit exceeds its registered coefficient widths")
    arithmetic = [row for row in read_json(native)["lanes"]
                  if row["low_bits"] == 6 and row["kind"] == "unbiased_curvature"]
    if len(arithmetic) != 2 or {row["qubits"] for row in arithmetic} != {39} or sum(
            row["executed_toffoli_like_mean"] for row in arithmetic) != 324:
        raise ValueError("Unexpected native curvature cost")

    spec = spec_from_file_location("checkpoint_budget_simulator", simulator)
    if spec is None or spec.loader is None:
        raise ValueError("Unavailable checkpoint simulator")
    km = module_from_spec(spec)
    spec.loader.exec_module(km)
    ops, register = km.parse_kmx(assembly)
    machine = km.Sim(39, "zero")
    machine.load_x(register)
    machine.run([op for op in ops if op.line <= CUT])
    states = np.zeros(MAX_X, dtype=np.uint64)
    for wire, plane in enumerate(machine.Q):
        states |= km.unpack(plane)[:MAX_X].astype(np.uint64) << np.uint64(wire)
    root = read_word(states, ROOT_WIRES) ^ 1
    exponent = read_word(states, SCALE_WIRES)
    if len(np.unique(root)) != len(table) or np.any(exponent > 10):
        raise ValueError("Unexpected root coverage or exponent")
    word = (read_word(states, WORD_WIRES) ^ 1) - 1
    remainder = read_word(states, REMAINDER_WIRES) >> 3
    high, low = remainder >> 6, remainder & 63
    curvature = 64 * high * high + (2 * high + 1) * low
    a, b, c = table[root].T
    first = a << 26
    second = b * word << 7
    third = c * (curvature - 8) << 12
    phase = first + second + third
    intercept_delta, curvature_delta, paired = paired_coefficients(table)
    # Factor the common slope from the phase before allocating any of the
    # original coefficient words. Account for the exact rounding residue.
    residual = (curvature_delta[root] << 9) + 256 - ((3 * b + 256) & 511)
    folded = ((256 + 2 * (root & 1)) << 23) + (word << 4) + 3 * (curvature - 8)
    folded_phase = (b * folded + (intercept_delta[root] << 23) + residual * (curvature - 8)) << 3
    if not np.array_equal(folded_phase, phase):
        raise ValueError("The exact common-slope encoding changed the phase")
    del folded_phase, folded, residual
    exponent = exponent.astype(np.uint64)
    rounded = (((phase + (1 << 27)) >> 28) << 28).astype(np.uint64) << exponent
    xs = np.arange(1, MAX_X + 1, dtype=np.int64)
    target, tolerance = beta_one_targets(xs)

    def targets(chunk: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return target[chunk - 1], tolerance[chunk - 1]

    observed = scan_phase(lambda chunk: rounded[chunk - 1], MAX_X, targets)
    if any(observed[key] != chosen[key] for key in ("failed_inputs", "minimum_margin_phase64", "worst_tolerance_fraction")):
        raise ValueError("The pinned fit did not replay")
    exact = phase.astype(np.uint64) << exponent
    unrounded = scan_phase(lambda chunk: exact[chunk - 1], MAX_X, targets)
    rounding_residue = 256 - ((3 * b + 256) & 511)
    simplified = phase - ((rounding_residue * (curvature - 8)) << 3)
    windows = phase_windows(simplified.astype(np.uint64), exponent.astype(np.int64), target, tolerance, 28)
    lower_shift, upper_shift = intercept_windows(*windows, root)
    rejected = np.flatnonzero(lower_shift > upper_shift).tolist()
    shifts = np.where(lower_shift <= upper_shift, np.clip(0, lower_shift, upper_shift), 0)
    curvature_shifts = np.zeros(256, dtype=np.int64)
    slope_shifts = np.zeros(256, dtype=np.int64)
    unresolved = []
    unit = 1 << 26
    curvature_step = (curvature - 8) << 12
    for code in rejected:
        mask = root == code
        step = curvature_step[mask]
        lower, upper = windows[0][mask], windows[1][mask]
        available = range(int(curvature_delta.min()), int(curvature_delta.max()) + 1)
        for value in sorted(available, key=lambda value: abs(value - curvature_delta[code])):
            change = value - curvature_delta[code]
            low = int(((lower - change * step + unit - 1) // unit).max())
            high = int(((upper - change * step) // unit).min())
            if low <= high:
                curvature_shifts[code] = change
                shifts[code] = min(max(0, low), high)
                break
        else:
            unresolved.append(code)
    # Changing the common slope also moves the stored intercept residual.
    # Price that storage constraint explicitly while fitting the last roots.
    slope_step = (word << 7) + ((3 * (curvature - 8)) << 3)
    intercept_origin = int(intercept_delta.min())
    floor = np.array([intercept_origin, 0, int(curvature_delta.min())])
    ceiling = np.array([intercept_origin + (1 << 15) - 1, (1 << 20) - 1, int(curvature_delta.max())])
    unresolved_with_slope = []
    if frozen is not None and set(frozen["offsets_q28"]) != {str(code) for code in unresolved}:
        raise ValueError("The frozen offsets do not cover the expected root codes")
    for code in unresolved:
        mask = root == code
        design = np.column_stack((np.full(mask.sum(), unit), slope_step[mask], curvature_step[mask]))
        initial = np.array([intercept_delta[code], table[code, 1], curvature_delta[code]])
        storage = np.array([[1, -(256 + 2 * (code & 1)), 0], [0, 1, 0], [0, 0, 1]])
        lower, upper = windows[0][mask], windows[1][mask]
        if frozen is not None:
            row = frozen["offsets_q28"][str(code)]
            if len(row) != 3 or any(type(field) is not int or abs(field) >= 1 << 28 for field in row):
                raise ValueError("Expected three frozen integer shifts per root")
            candidate = np.asarray(row, dtype=np.int64)
            status = None
        else:
            result = milp(np.zeros(3), integrality=np.ones(3), bounds=Bounds(-np.inf, np.inf),
                          # SciPy broadcasts these vector bounds.
                          constraints=(LinearConstraint(storage, floor - initial, ceiling - initial),  # pyright: ignore[reportArgumentType]
                                       LinearConstraint(design / unit, lower / unit, upper / unit)),
                          options={"time_limit": 5.0})
            candidate = None if result.x is None else np.rint(result.x).astype(np.int64)
            status = result.status
        if candidate is not None:
            stored = initial + storage @ candidate
            delta = design @ candidate
            if np.all((stored >= floor) & (stored <= ceiling)) and np.all((delta >= lower) & (delta <= upper)):
                shifts[code], slope_shifts[code], curvature_shifts[code] = candidate
                continue
        if frozen is not None:
            raise ValueError(f"Frozen offsets violate the exact constraints for root {code}")
        unresolved_with_slope.append({"root": code, "solver_status": status})
    simplified += shifts[root] << 26
    simplified += slope_shifts[root] * slope_step + curvature_shifts[root] * curvature_step
    simplified = (((simplified + (1 << 27)) >> 28) << 28).astype(np.uint64) << exponent
    revised_intercept = intercept_delta + shifts - (256 + 2 * (np.arange(256) & 1)) * slope_shifts
    reduced_product = {"intercept_only_unattained_root_codes": rejected,
                       "intercept_and_curvature_unattained_root_codes": unresolved,
                       "unattained_root_codes": unresolved_with_slope,
                       "intercept_shifts_q28": shifts.tolist(), "slope_shifts_q28": slope_shifts.tolist(),
                       "curvature_shifts_q28": curvature_shifts.tolist(),
                       "refitted_intercept_range": [int(revised_intercept.min()), int(revised_intercept.max())],
                       **scan_phase(lambda chunk: simplified[chunk - 1], MAX_X, targets)}
    del rounding_residue, windows

    sample = np.r_[np.arange(2048), np.random.default_rng(SEED).choice(MAX_X, 32768, replace=False)]
    base = [(np.ones(len(sample), dtype=np.int64), 1), (states[sample].astype(np.int64), 39),
            (curvature[sample], 14)]
    lookup = [(table[root[sample], i], width) for i, width in enumerate(WIDTHS)]
    products = [(second[sample] >> 7, 40), (third[sample] >> 12, 28)]
    rounded_word = [((rounded[sample] >> np.uint64(28)).astype(np.int64), 33)]
    ranks = register_rank(base + lookup + products + rounded_word)
    minimum_margin = unrounded["minimum_margin_phase64"]
    streamed = {}
    if minimum_margin > 0:
        streamed = {
            "separate": phase_groups(tuple(part.astype(np.uint64) << exponent for part in (first, second, third)),
                                     minimum_margin),
            "combine_intercept_slope": phase_groups(tuple(part.astype(np.uint64) << exponent
                                                         for part in (first + second, third)), minimum_margin),
        }
    budget = 56000 / 39 - 627.25 - 324 - rotation_price(chosen["minimum_margin_phase64"] / 2**64, 33, 0, 0)["C"]
    write_json(output, {"assembly_sha256": CONTROL, "simulator_sha256": SIMULATOR,
                        "coefficient_sha256": COEFFICIENTS, "fit_sha256": sha256(fit), "native_sha256": sha256(native),
                        "fixed_refit_sha256": sha256(fixed_refit) if fixed_refit is not None else None,
                        "driver_sha256": sha256(Path(__file__)), "legal_inputs": MAX_X,
                        "direct_registered_budget": budget, "live_inputs": 31, "clean_at_checkpoint": 8,
                        "clean_with_curvature": 0, "table_word_bits": sum(WIDTHS),
                        "common_slope_encoding": {**paired, "exact_phase_inputs_checked": MAX_X,
                                                  "six_bit_curvature_product": reduced_product},
                        "select_copy_independent_packets": select_copy_packets(sum(WIDTHS), 8, 23),
                        "unary_full_walk_forward_gates": (1 << 8) - 2,
                        "anf_inventory": anf_inventory(table), "rank_sample_rows": len(sample), "rank_seed": SEED,
                        "rank_by_register": ranks, "rank_base": ranks[2],
                        "lookup_dimension_increase": ranks[5] - ranks[2],
                        "separate_product_dimension_increase": ranks[7] - ranks[5],
                        "exact_unrounded_phase": unrounded, "unrounded_phase_architectures": streamed})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "simulator", "coefficients", "fit", "native", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--fixed-refit", type=Path)
    run(**vars(parser.parse_args()))
