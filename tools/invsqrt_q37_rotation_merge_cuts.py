"""Find cuts where a merged Q37 phase predicate might already be affine."""

import argparse
import sys
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.invsqrt.direct_screen import beta_one_targets
from qcompile.io import sha256, write_json
from tools.invsqrt_q36_predicate_screen import (
    MAX_X,
    SIMULATOR,
    SIMULATOR_SHA,
    ZeroOutcomes,
    fine_sites,
    phase_with_deletions,
    replay,
)
from tools.invsqrt_q36_quadratic_cut import binary_relations
from tools.invsqrt_q37_rotation_merge import WIDTH, angle_bounds, fit_predicate, required_margin
from tools.invsqrt_q37_rotation_screen import ASSEMBLY

MERGE_LINES = (13699, 17682)
POINTS_PER_VALUE = 1024
NON_AFFINE_VALUES = {"CCX", "CSWAP", "HMR", "RESET"}


def collect_cuts(km: Any, ops: list[Any], input_wires: list[str], wires: list[str], points: NDArray[np.uint64],
                 wanted: int) -> tuple[list[int], int]:
    sim = km.Sim(ops, input_wires, xs=points)
    sim.rng = ZeroOutcomes()
    passing: list[int] = []
    changed = True
    tested = 0
    constant = (1 << len(points)) - 1

    def examine(index: int, state: Any) -> None:
        nonlocal changed, tested
        if not changed:
            return
        tested += 1
        # Affine value gates preserve the available linear span. A reset
        # or non-affine value gate can change it, even at constant width.
        columns = [constant, *(int.from_bytes(state.get(wire).tobytes(), "little") & constant for wire in wires)]
        _, relations = binary_relations([*columns, wanted])
        if relations and relations[-1] >> len(columns):
            passing.append(index)
        changed = False

    def after(index: int, _state: Any) -> None:
        nonlocal changed
        changed = ops[index][0] in NON_AFFINE_VALUES

    sim.run(before=examine, after=after)
    if changed:
        examine(len(ops), sim)
    return passing, tested


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q37 assembly or simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, registers = km.parse(assembly.read_text(encoding="ascii"))
    wires = [f"q{i}" for i in range(WIDTH)]
    sites = fine_sites(ops)
    drops = [i for i, site in enumerate(sites) if ops[site][4] in MERGE_LINES]
    if len(drops) != len(MERGE_LINES) or len(sites) != 33 or set(km.quantum_wires(ops)) != set(wires):
        raise ValueError("Unexpected Q37 phase pair or wire layout")
    if any(guard is not None and not guard.startswith("b") for _, _, guard, _, _ in ops):
        raise ValueError("The fixed-outcome span proof requires input-independent classical guards")
    registration = output.with_suffix(".registration.json")
    write_json(registration, {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
                              "driver_sha256": sha256(Path(__file__)), "legal_inputs": MAX_X,
                              "pair": MERGE_LINES, "probe_per_value": POINTS_PER_VALUE,
                              "scope": "zero outcomes, all spans at native value cuts, arbitrary admissible phase angle"})
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    target, tolerance = beta_one_targets(xs.view(np.int64))
    allowed = tolerance.view(np.int64)
    packed, high, low = replay(km, ops, registers["x"], xs, sites)
    features = np.column_stack([packed & np.uint64(1 << bit) != 0 for bit in range(len(sites))])
    angles = [int(Fraction(ops[site][3]) * (1 << 127)) for site in sites]
    error = (phase_with_deletions(high, low, features, angles, drops) - target).view(np.int64)
    margin = required_margin(len(sites) - 1)
    lo, hi = angle_bounds(error, allowed, margin)
    if lo > hi:
        raise ValueError("The registered pair no longer admits an arbitrary control")
    radius = allowed - margin
    can_emit_zero = np.abs(error) <= radius
    can_emit_one = (-error - radius <= hi) & (-error + radius >= lo)

    def points(rows: NDArray[np.bool_]) -> NDArray[np.uint64]:
        options = xs[rows]
        return options[np.linspace(0, len(options) - 1, min(POINTS_PER_VALUE, len(options)), dtype=np.intp)]

    zeros, ones = points(~can_emit_one), points(~can_emit_zero)
    selected = np.concatenate((zeros, ones))
    wanted = ((1 << len(ones)) - 1) << len(zeros)
    passing, tested = collect_cuts(km, ops, registers["x"], wires, selected, wanted)
    survivors = []
    rejected = []
    if passing:
        candidates = set(passing)
        sim = km.Sim(ops, registers["x"], xs=xs)
        sim.rng = ZeroOutcomes()

        def verify(index: int, state: Any) -> None:
            if index not in candidates:
                return
            native_line = ops[index][4] if index < len(ops) else None
            words = (state.value(wires) << np.uint64(1)) | np.uint64(1)
            form = fit_predicate(words, can_emit_zero, can_emit_one)
            if form is None:
                rejected.append(native_line)
                return
            for angle in sorted({lo, (lo + hi) // 2, hi}):
                exact = fit_predicate(words, can_emit_zero, np.abs(error + angle) <= radius)
                if exact is not None:
                    survivors.append({"native_line": native_line, "angle_phase64": angle,
                                      "affine_mask_including_constant": exact})

        sim.run(before=verify)
        verify(len(ops), sim)
    write_json(output, {"registration_sha256": sha256(registration), "sample_span_tests": tested,
                        "checked_forced_zeros": len(zeros), "checked_forced_ones": len(ones),
                        "forced_zeros": int((~can_emit_one).sum()), "forced_ones": int((~can_emit_zero).sum()),
                        "affine_cuts_passing_sample": [ops[i][4] if i < len(ops) else None for i in passing],
                        "affine_cuts_rejected_full_domain": rejected, "full_domain_witnesses": survivors})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
