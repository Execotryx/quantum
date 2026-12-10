"""Screen a single fine-rotation deletion in the rebuilt Q37 circuit."""

import argparse
import sys
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.invsqrt.direct_screen import beta_one_targets
from qcompile.io import sha256, write_json
from qcompile.reference.scoring import rotation_price
from tools.invsqrt_phase_margin import OFFSET_BOUND, fit_margin
from tools.invsqrt_q36_predicate_screen import (
    FIRST,
    MAX_X,
    PERIOD,
    SIMULATOR,
    SIMULATOR_SHA,
    collision_pairs,
    fine_sites,
    phase_with_deletions,
    replay,
)

ASSEMBLY = "bb0d661114abbb4d43f8182c494338a7f06e6be098bab71ac283e5ac3224e3af"


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q37 assembly or simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    simulator = import_module("kmsim")
    ops, registers = simulator.parse(assembly.read_text(encoding="ascii"))
    sites = fine_sites(ops)
    if len(simulator.quantum_wires(ops)) != 37 or len(sites) != 33:
        raise ValueError("Expected the published 37-wire layout and 33 fine rotations")
    inputs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    target, tolerance = beta_one_targets(inputs.view(np.int64))
    start = FIRST - 1
    lo = target[start:] - tolerance[start:]
    hi = target[start:] + tolerance[start:]
    if int(lo.min()) <= 0 or int(hi.max()) >= PERIOD or np.any(lo[:-1] <= hi[1:]):
        raise ValueError("Target intervals do not give one disjoint eighth-turn band")
    packed, high, low = replay(simulator, ops, registers["x"], inputs, sites)
    detuning = (high + (low >> np.uint64(63)) - target).view(np.int64)
    margin = int((tolerance.view(np.int64) - np.abs(detuning)).min())
    if margin <= 0:
        raise ValueError("The source control failed the full-domain fixed-outcome replay")

    rows = []
    eligible = []
    for bit, (count, witness) in enumerate(collision_pairs(packed[start:], len(sites))):
        site = sites[bit]
        result: dict[str, Any] = {"line": ops[site][4], "pair_count": count}
        if witness is not None:
            left, right = witness
            result.update(inputs=[left + FIRST, right + FIRST],
                          intervals=[[int(lo[i]), int(hi[i])] for i in witness])
        else:
            eligible.append(bit)
        rows.append(result)

    features = np.column_stack([packed & np.uint64(1 << bit) != 0 for bit in range(len(sites))])
    angles = [int(Fraction(ops[site][3]) * (1 << 127)) for site in sites]
    fits = []
    for bit in eligible:
        residue = (phase_with_deletions(high, low, features, angles, [bit]) - target).view(np.int64)
        edited = [index for index in range(len(sites)) if index != bit]
        fitted = fit_margin(residue, tolerance.view(np.int64), features, edited)
        fit_margin_units = fitted["sampled_branch_minimum_margin_phase64"]
        projected_cost = None
        if fit_margin_units > 0:
            rotation = rotation_price(fit_margin_units / 2**64, len(edited), 0, 0)
            projected_cost = 37 * (22535 / 16 + rotation["C"])
        fits.append({"removed_line": ops[sites[bit]][4], "edited_lines": [ops[sites[i]][4] for i in edited],
                     "projected_cost": projected_cost, **fitted})

    # A joint deletion can be viewed as a single deletion with the other
    # deleted angles set to zero. View it from the only large-angle deletion
    # if it contains one. All other removed angles must fit the offset box.
    large_deletions = [ops[sites[i]][4] for i in eligible if abs(angles[i]) > OFFSET_BOUND * 2**64]
    bounded_joint_excluded = len(large_deletions) <= 1 and all(
        fit["certificate"]["upper_margin_phase64"] < 0 for fit in fits
    )

    write_json(output, {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
                        "driver_sha256": sha256(Path(__file__)), "legal_inputs": MAX_X,
                        "first_input_in_phase_band": FIRST, "branch_margin_phase64": margin,
                        "scope": "all HMR outcomes zero, fixed predicate schedule and exact eighth-turn terms",
                        "sites": rows, "sites_with_collision_witness": len(rows) - len(eligible),
                        "offset_bound_phase64": OFFSET_BOUND, "refits": fits,
                        "eligible_deletions_outside_offset_box": large_deletions,
                        "bounded_multiple_deletions_excluded": bounded_joint_excluded})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
