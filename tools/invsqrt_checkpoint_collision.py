"""Test whether truncated divider checkpoint words can determine the legal phase."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path

import numpy as np
from invsqrt_checkpoint_phase import CUT, OCTAVE_START
from invsqrt_phase_margin import CONTROL, MAX_X, SIMULATOR, verify_rotation_prefix

from qcompile.invsqrt.checkpoint_model import (
    REMAINDER_WIRES,
    ROOT_WIRES,
    SCALE_WIRES,
    WORD_WIRES,
    WeightedWordCheckpoint,
)
from qcompile.invsqrt.checkpoint_search import InterpolatedCurvature
from qcompile.invsqrt.direct_screen import UnsignedWords, beta_one_targets, scan_phase
from qcompile.io import read_json, sha256, write_json

COEFFICIENTS = "b030ae5b716ffea3131e4df1db35322aa8e45c13f66d020765d06f93521eac40"


def collision(states: UnsignedWords, target: UnsignedWords, tolerance: UnsignedWords,
              wires: tuple[int, ...]) -> dict:
    """Use the extreme inputs of every equal-key class as witnesses."""
    mask = np.uint64(sum(1 << wire for wire in set(wires)))
    keys = states & mask
    order = np.argsort(keys, kind="stable")
    sorted_keys = keys[order]
    splits = np.flatnonzero(sorted_keys[1:] != sorted_keys[:-1]) + 1
    lo = order[np.r_[0, splits]]
    hi = order[np.r_[splits - 1, len(order) - 1]]
    delta = target[lo] - target[hi]
    allowed = tolerance[lo] + tolerance[hi]
    at = int(np.argmax(delta / allowed))
    first, last = int(lo[at]), int(hi[at])
    difference, budget = int(delta[at]), int(allowed[at])
    return {"wires": sorted(set(wires)), "distinct_keys": len(lo),
            "classes_with_disjoint_endpoint_intervals": int(np.count_nonzero(delta > allowed)),
            "minimum_worst_tolerance_fraction": difference / budget,
            "witness_inputs": [OCTAVE_START + first, OCTAVE_START + last],
            "witness_target_phase64": [int(target[first]), int(target[last])],
            "witness_tolerance_phase64": [int(tolerance[first]), int(tolerance[last])],
            "excludes_95_percent": difference * 20 > budget * 19}


def rotation_site_bound(target: UnsignedWords, tolerance: UnsignedWords, first_input: int) -> dict:
    """Count distinguishable phases modulo an eighth turn on disjoint intervals."""
    lower, upper = target - tolerance, target + tolerance
    if np.any(lower > target) or np.any(upper >= 1 << 61):
        raise ValueError("Phase intervals must stay in the first eighth turn")
    if np.any(lower[:-1] <= upper[1:]):
        raise ValueError("Adjacent input phase intervals must be disjoint")
    gaps = lower[:-1] - upper[1:]
    index = int(gaps.argmin())
    return {"disjoint_intervals": len(target), "minimum_fixed_fine_sites": (len(target) - 1).bit_length(),
            "smallest_interval_gap_phase64": int(gaps[index]), "later_input_at_smallest_gap": first_input + index + 1}


def run(assembly: Path, simulator: Path, coefficients: Path, output: Path) -> None:
    if sha256(assembly) != CONTROL or sha256(simulator) != SIMULATOR or sha256(coefficients) != COEFFICIENTS:
        raise ValueError("Unexpected checkpoint assembly, simulator or coefficients")
    spec = spec_from_file_location("checkpoint_collision_simulator", simulator)
    if spec is None or spec.loader is None:
        raise ValueError("Unavailable checkpoint simulator")
    km = module_from_spec(spec)
    spec.loader.exec_module(km)
    ops, register = km.parse_kmx(assembly)
    verify_rotation_prefix(ops, {CUT})
    prefix = [op for op in ops if op.line <= CUT]
    if any(op.name == "Z_POW" and op.units % (1 << 62) for op in prefix):
        raise ValueError("Checkpoint prefix exceeds the quarter-turn phase lattice")
    machine = km.Sim(39, "zero")
    machine.load_x(register)
    machine.run(prefix)
    xs = np.arange(OCTAVE_START, MAX_X + 1, dtype=np.int64)
    if any(km.unpack(machine.Q[wire])[xs - 1].any() for wire in SCALE_WIRES):
        raise ValueError("The witness range must have a constant zero scale exponent")
    full_states = np.zeros(MAX_X, dtype=np.uint64)
    for wire in set(ROOT_WIRES + REMAINDER_WIRES + WORD_WIRES):
        full_states |= km.unpack(machine.Q[wire])[:MAX_X].astype(np.uint64) << np.uint64(wire)
    for wire in SCALE_WIRES:
        full_states |= km.unpack(machine.Q[wire])[:MAX_X].astype(np.uint64) << np.uint64(wire)
    states = full_states[OCTAVE_START - 1:]
    first_phase_input = 65
    targets, tolerances = beta_one_targets(np.arange(1, MAX_X + 1, dtype=np.int64))
    target, tolerance = targets[OCTAVE_START - 1:], tolerances[OCTAVE_START - 1:]
    bound = rotation_site_bound(targets[first_phase_input - 1:], tolerances[first_phase_input - 1:], first_phase_input)
    if not (np.all(target[:-1] >= target[1:]) and int(target[0] - target[-1]) < 1 << 61):
        raise ValueError("Expected decreasing targets in one half of a quarter-turn branch")
    rows = []
    for address_bits, width in product((5, 6, 7, 8), range(6, 11)):
        wires = ROOT_WIRES[-address_bits:] + REMAINDER_WIRES[-width:] + WORD_WIRES[-width:]
        rows.append({"address_bits": address_bits, "operand_width": width,
                     **collision(states, target, tolerance, wires)})
    control = WeightedWordCheckpoint(tuple(tuple(row) for row in read_json(coefficients)), 10)

    def scan(phase: UnsignedWords) -> dict:
        return scan_phase(lambda chunk: phase[chunk - 1], MAX_X,
                          lambda chunk: (targets[chunk - 1], tolerances[chunk - 1]))

    baseline = scan(control.phase64(full_states))
    if baseline["failed_inputs"] or baseline["minimum_margin_phase64"] != 137540132:
        raise ValueError("The weighted-word numerical control differs from the archived result")
    curvature_lanes = [
        {"low_bits": bits, "coefficient_fractional_bits": fractional,
         **scan(InterpolatedCurvature(control, bits, fractional).phase64(full_states))}
        for bits, fractional in ((5, 40), (5, 28), (6, 28), (7, 28))
    ]
    unrounded_lanes = [
        {"low_bits": bits, "coefficient_fractional_bits": 28,
         **scan(InterpolatedCurvature(control, bits, 28, round_products=False).phase64(full_states))}
        for bits in (5, 6)
    ]
    final_rounding_lanes = [
        {"drop_normalized_phase64_bits": cut,
         **scan(InterpolatedCurvature(control, 5, 28, round_products=False, drop_phase64_bits=cut).phase64(full_states))}
        for cut in range(24, 31)
    ]
    write_json(output, {"assembly_sha256": CONTROL, "simulator_sha256": SIMULATOR,
                        "coefficient_sha256": COEFFICIENTS,
                        "driver_sha256": sha256(Path(__file__)),
                        "input_range": [OCTAVE_START, MAX_X], "legal_inputs_checked": len(xs),
                        "scope": "arbitrary phase of the key, up to a quarter turn from the retained circuit",
                        "fixed_fine_site_bound": {"input_range": [first_phase_input, MAX_X], **bound},
                        "curvature_numerical_control": baseline, "curvature_numerical_lanes": curvature_lanes,
                        "curvature_unrounded_lanes": unrounded_lanes,
                        "curvature_final_rounding_lanes": final_rounding_lanes,
                        "full_key_control": collision(states, target, tolerance,
                                                      ROOT_WIRES + REMAINDER_WIRES + WORD_WIRES),
                        "lanes": rows})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "simulator", "coefficients", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
