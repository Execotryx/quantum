"""Screen a replacement rotation with a new predicate on the Q37 legal domain."""

import argparse
import sys
from fractions import Fraction
from importlib import import_module
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.invsqrt.direct_screen import beta_one_targets
from qcompile.io import sha256, write_json
from qcompile.reference.scoring import rotation_price
from tools.invsqrt_q36_predicate_screen import (
    MAX_X,
    SIMULATOR,
    SIMULATOR_SHA,
    ZeroOutcomes,
    fine_sites,
    phase_with_deletions,
    replay,
)
from tools.invsqrt_q37_rotation_screen import ASSEMBLY
from tools.invsqrt_q37_transvection_screen import solve_controls

WIDTH = 37
ARITHMETIC = Fraction(22535, 16)
BUDGET = Fraction("60798.66")
IntWords = NDArray[np.int64]


def modeled_cost(margin: int, rotations: int, control_charge: int = 0) -> float:
    rotation_charge = rotation_price(margin / 2**64, rotations, 0, 0)["C"]
    return WIDTH * (float(ARITHMETIC) + control_charge + rotation_charge)


def required_margin(rotations: int, control_charge: int = 0) -> int:
    lo, hi = 1, 1 << 60
    while lo < hi:
        mid = (lo + hi) // 2
        if modeled_cost(mid, rotations, control_charge) > BUDGET:
            lo = mid + 1
        else:
            hi = mid
    return lo


def angle_bounds(error: IntWords, tolerance: IntWords, margin: int) -> tuple[int, int]:
    """Return the interval for a single angle controlled by any Boolean predicate."""
    radius = tolerance - margin
    if int(radius.min()) < 0:
        return 1, 0
    mandatory = np.abs(error) > radius
    if not mandatory.any():
        return 0, 0
    lo = int((-error[mandatory] - radius[mandatory]).max())
    hi = int((-error[mandatory] + radius[mandatory]).min())
    return lo, hi


def fit_predicate(words: NDArray[np.uint64], zero: NDArray[np.bool_], one: NDArray[np.bool_],
                  factor: int = 0) -> int | None:
    """Solve affine readout, optionally with one fixed factor times a free affine form."""
    forced = np.flatnonzero(zero ^ one)
    if not len(forced):
        return 0
    words = words[forced]
    wanted = one[forced]
    mask = (1 << (WIDTH + 1)) - 1
    selected = np.bitwise_count(words & np.uint64(factor)) & np.uint8(1) != 0

    def equation(i: int) -> tuple[int, int]:
        word = int(words[i])
        return word | ((word << (WIDTH + 1)) if selected[i] else 0), int(wanted[i])

    indices = np.linspace(0, len(words) - 1, num=min(256, len(words)), dtype=np.intp)
    equations = [equation(int(i)) for i in indices]
    while True:
        control = solve_controls(equations)
        if control is None:
            return None
        linear = np.bitwise_count(words & np.uint64(control & mask)) & np.uint8(1) != 0
        conditional = np.bitwise_count(words & np.uint64(control >> (WIDTH + 1))) & np.uint8(1) != 0
        wrong = (linear ^ (selected & conditional)) != wanted
        first = int(wrong.argmax())
        if not wrong[first]:
            return control
        equations.append(equation(first))


def source_formulae(error: IntWords, allowed: IntWords, signatures: NDArray[np.intp]) -> list[dict[str, int]]:
    classes = [(error[signatures == i], allowed[signatures == i]) for i in range(4)]
    stats = [(int((tol - np.abs(err)).min()), int((-err - tol).max()), int((-err + tol).min()))
             if len(err) else (1 << 60, -(1 << 60), 1 << 60) for err, tol in classes]
    results = []
    for truth in range(16):
        inactive = [bounds[0] for i, bounds in enumerate(stats) if not truth >> i & 1]
        active = [bounds[1:] for i, bounds in enumerate(stats) if truth >> i & 1]
        low = max((x[0] for x in active), default=0)
        high = min((x[1] for x in active), default=0)
        angle = (low + high) // 2
        active_margin = (high - low) // 2 if active else 1 << 60
        results.append({"truth_table": truth, "angle_phase64": angle,
                        "margin_phase64": min(active_margin, min(inactive, default=1 << 60))})
    return results


def control_options(words: NDArray[np.uint64], error: IntWords, allowed: IntWords, rotations: int) -> list[dict[str, Any]]:
    result = []
    for charge in range(3):
        margin = required_margin(rotations, charge)
        lo, hi = angle_bounds(error, allowed, margin)
        if lo > hi:
            result.append({"control_charge": charge, "margin": margin, "angle_interval": [lo, hi]})
            continue
        radius = allowed - margin
        zero = np.abs(error) <= radius
        # A row outside the whole angle interval must emit zero for every
        # candidate angle. This screens fixed factors before choosing a phase.
        possibly_one = (-error - radius <= hi) & (-error + radius >= lo)
        factors = [0] if not charge else [1 << (wire + 1) for wire in range(WIDTH)]
        eligible = [factor for factor in factors if fit_predicate(words, zero, possibly_one, factor) is not None]
        probes = sorted({lo, (lo + hi) // 2, hi})
        witnesses = []
        for angle in probes:
            one = np.abs(error + angle) <= radius
            for factor in eligible:
                form = fit_predicate(words, zero, one, factor)
                if form is not None:
                    witnesses.append({"angle_phase64": angle, "fixed_factor": factor, "predicate": form})
        result.append({"control_charge": charge, "margin": margin, "angle_interval": [lo, hi],
                       "factors_checked": len(factors), "factors_not_excluded": eligible,
                       "angles_checked": probes, "witnesses": witnesses})
    return result


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q37 assembly or simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, registers = km.parse(assembly.read_text(encoding="ascii"))
    wires = [f"q{i}" for i in range(WIDTH)]
    sites = fine_sites(ops)
    if set(km.quantum_wires(ops)) != set(wires) or len(sites) != 33:
        raise ValueError("Unexpected Q37 wire or phase inventory")
    registration = output.with_suffix(".registration.json")
    write_json(registration, {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
                              "driver_sha256": sha256(Path(__file__)), "legal_inputs": MAX_X,
                              "pair_count": len(sites) * (len(sites) - 1) // 2,
                              "budget": str(BUDGET), "retained_charge": str(ARITHMETIC),
                              "probe": "zero outcomes, each original insertion cut, fixed factor one live wire"})
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    target, tolerance = beta_one_targets(xs.view(np.int64))
    packed, high, low = replay(km, ops, registers["x"], xs, sites)
    features = np.column_stack([packed & np.uint64(1 << bit) != 0 for bit in range(len(sites))])
    angles = [int(Fraction(ops[site][3]) * (1 << 127)) for site in sites]
    if sum(sorted(map(abs, angles))[-2:]) >= 1 << 125:
        raise ValueError("Two omitted phases cannot be bounded in a single signed band")
    required = required_margin(len(sites) - 1)
    sample = np.r_[np.arange(512), np.arange(512, MAX_X, 97)]
    sample_tolerance = tolerance[sample].view(np.int64)
    sample_features, sample_target = features[sample], target[sample]
    sample_high, sample_low = high[sample], low[sample]
    results: list[dict[str, Any]] = []
    for pair in combinations(range(len(sites)), 2):
        drops = list(pair)
        error = (phase_with_deletions(sample_high, sample_low, sample_features, angles, drops)
                 - sample_target).view(np.int64)
        lo, hi = angle_bounds(error, sample_tolerance, required)
        entry: dict[str, Any] = {"lines": [ops[sites[i]][4] for i in pair], "sample_lower": lo, "sample_upper": hi}
        if lo <= hi:
            error = (phase_with_deletions(high, low, features, angles, drops) - target).view(np.int64)
            allowed = tolerance.view(np.int64)
            lo, hi = angle_bounds(error, allowed, required)
            entry.update(full_lower=lo, full_upper=hi)
            if lo <= hi:
                signatures = features[:, pair[0]].astype(np.intp) + 2 * features[:, pair[1]].astype(np.intp)
                entry["original_predicate_formulae"] = source_formulae(error, allowed, signatures)
                rewrites: list[dict[str, Any]] = []
                for site in pair:
                    sim = km.Sim(ops, registers["x"], xs=xs)
                    sim.rng = ZeroOutcomes()
                    sim.run(stop=sites[site])
                    words = (sim.value(wires) << np.uint64(1)) | np.uint64(1)
                    options = control_options(words, error, allowed, len(sites) - 1)
                    rewrites.append({"line": ops[sites[site]][4], "charges": options})
                entry["native_cut_options"] = rewrites
        results.append(entry)
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
                        "registration_sha256": sha256(registration),
                        "modeled_allowance": str(BUDGET), "required_margin_phase64": required,
                        "cost_at_required_margin": modeled_cost(required, len(sites) - 1),
                        "legal_inputs": MAX_X, "sample_inputs": len(sample), "pairs": results,
                        "scope": "all HMR outcomes zero, replace two rotations with one arbitrary Boolean predicate and exact phase64 angle, other phases fixed"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
