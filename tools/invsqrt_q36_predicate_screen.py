"""Screen deletion of the original Q36 fine-rotation predicates."""

import argparse
import sys
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.invsqrt.direct_screen import beta_one_targets, complete_cost
from qcompile.io import read_json, sha256, write_json
from tools.invsqrt_phase_margin import MAX_X, OFFSET_BOUND, fit_margin
from tools.invsqrt_q36_stage_profile import ASSEMBLY

SIMULATOR = Path(__file__).resolve().parents[1] / "third_party/invsqrt-syed-v12/src/src/tools/kmsim.py"
SIMULATOR_SHA = "4ab84ece02dd83ae4fa19054e5506f81924b47f5abee55f58d5de51528d8bb1c"
STAGE_SHA = "a3d050fde0d46d9084d81b9db22f830f14cac7b3982a3eb0177a5c9bf50ba87b"
FIRST = 65
PERIOD = 1 << 61
UINT64_MASK = (1 << 64) - 1


class ZeroOutcomes:
    def integers(self, low: int, high: int, size: int, dtype: Any) -> NDArray[np.uint64]:
        return np.zeros(size, dtype=dtype)


def fine_sites(ops: list[Any]) -> list[int]:
    return [i for i, op in enumerate(ops) if op[0] == "Z_POW" and (4 * Fraction(op[3])).denominator != 1]


def replay(km: Any, ops: list[Any], wires: list[str], xs: NDArray[np.uint64], sites: list[int]
           ) -> tuple[NDArray[np.uint64], NDArray[np.uint64], NDArray[np.uint64]]:
    sim = km.Sim(ops, wires, xs=xs, seed=0)
    sim.rng = ZeroOutcomes()
    pattern = np.zeros(len(xs), dtype=np.uint64)
    half_turn = np.zeros(sim.W, dtype=np.uint64)
    high = np.zeros(len(xs), dtype=np.uint64)
    low = np.zeros_like(high)
    site_bits = {site: bit for bit, site in enumerate(sites)}

    def phase_before(index: int, state: Any) -> None:
        kind, operands, guard, angle, _ = ops[index]
        if kind not in {"Z", "CZ", "CCZ", "NEG", "Z_POW"}:
            return
        active = state.active_mask(guard)
        if kind == "Z_POW":
            if index in site_bits and active is not None:
                raise ValueError("A fine rotation has a measurement guard")
            packed = state.get(operands[0])
            if active is not None:
                packed = packed & active
            bits = np.unpackbits(packed.view(np.uint8), bitorder="little")[:len(xs)].astype(np.uint64)
            units = Fraction(angle) * (1 << 127)
            if units.denominator != 1:
                raise ValueError("The assembly angle is finer than the phase accumulator")
            if index in site_bits:
                pattern[:] |= bits << np.uint64(site_bits[index])
            add_low = bits * np.uint64(units.numerator & UINT64_MASK)
            updated = low + add_low
            high[:] += bits * np.uint64((units.numerator >> 64) & UINT64_MASK) + (updated < low)
            low[:] = updated
        else:
            sign = state.ones.copy()
            for wire in operands:
                sign &= state.get(wire)
            if active is not None:
                sign &= active
            half_turn[:] ^= sign

    sim.run(before=phase_before)
    scratch = [wire for wire in km.quantum_wires(ops) if wire not in wires]
    if not np.array_equal(sim.value(wires), xs) or sim.value(scratch).any():
        raise ValueError("The zero-outcome replay did not restore input and scratch")
    sign = np.unpackbits(half_turn.view(np.uint8), bitorder="little")[:len(xs)].astype(np.uint64)
    return pattern, high + (sign << np.uint64(63)), low


def phase_with_deletions(high: NDArray[np.uint64], low: NDArray[np.uint64], features: NDArray[np.bool_],
                         angles: list[int], drops: list[int]) -> NDArray[np.uint64]:
    upper, lower = high.copy(), low.copy()
    for bit in drops:
        value = features[:, bit]
        subtract = value * np.uint64(angles[bit] & UINT64_MASK)
        upper -= value * np.uint64((angles[bit] >> 64) & UINT64_MASK) + (lower < subtract)
        lower -= subtract
    return upper + (lower >> np.uint64(63))


def collision_pairs(pattern: NDArray[np.uint64], width: int) -> list[tuple[int, tuple[int, int] | None]]:
    order = np.argsort(pattern)
    ranked = pattern[order]
    if np.any(ranked[1:] == ranked[:-1]):
        raise ValueError("The complete predicate patterns are not distinct")
    results: list[tuple[int, tuple[int, int] | None]] = []
    for bit in range(width):
        mask = np.uint64(1 << bit)
        low = np.flatnonzero((ranked & mask) == 0)
        matching = ranked[low] | mask
        high = np.minimum(np.searchsorted(ranked, matching), len(ranked) - 1)
        pairs = np.flatnonzero(ranked[high] == matching)
        first = int(pairs[0]) if len(pairs) else None
        witness = (int(order[low[first]]), int(order[high[first]])) if first is not None else None
        results.append((len(pairs), witness))
    return results


def run(assembly: Path, exact_stage: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q36 assembly or bit-sliced simulator")
    if sha256(exact_stage) != STAGE_SHA:
        raise ValueError("Unexpected exact guard-count receipt")
    stage = read_json(exact_stage)
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, registers = km.parse(assembly.read_text(encoding="ascii"))
    sites = fine_sites(ops)
    if len(sites) != 33 or len(km.quantum_wires(ops)) != 36:
        raise ValueError("Unexpected Q36 layout or rotation count")
    registration = output.with_suffix(".registration.json")
    write_json(registration, {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
                              "driver_sha256": sha256(Path(__file__)), "stage_sha256": STAGE_SHA,
                              "refit_sha256": sha256(Path(__file__).with_name("invsqrt_phase_margin.py")),
                              "measurement_branch": "all HMR outcomes zero", "band_start": FIRST,
                              "offset_bound_phase64": OFFSET_BOUND, "legal_inputs": MAX_X})
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    target, tolerance = beta_one_targets(xs.view(np.int64))
    lo, hi = target[FIRST - 1:] - tolerance[FIRST - 1:], target[FIRST - 1:] + tolerance[FIRST - 1:]
    if int(lo.min()) <= 0 or int(hi.max()) >= PERIOD or np.any(lo[:-1] <= hi[1:]):
        raise ValueError("The verifier target intervals fail single-band separation")
    packed, high, low = replay(km, ops, registers["x"], xs, sites)
    error = (high + (low >> np.uint64(63)) - target).view(np.int64)
    allowed = tolerance.view(np.int64)
    margin = int((allowed - np.abs(error)).min())
    if margin <= 0:
        raise ValueError("The all-zero control replay failed its phase margin")
    collisions = []
    remaining = []
    for bit, (count, witness) in enumerate(collision_pairs(packed[FIRST - 1:], len(sites))):
        row: dict[str, Any] = {"line": ops[sites[bit]][4], "pair_count": count}
        if witness is None:
            remaining.append(bit)
        else:
            left, right = witness
            row.update({"inputs": [left + FIRST, right + FIRST],
                        "patterns": [int(packed[left + FIRST - 1]), int(packed[right + FIRST - 1])],
                        "intervals": [[int(lo[left]), int(hi[left])], [int(lo[right]), int(hi[right])]]})
        collisions.append(row)
    features = np.column_stack([packed & np.uint64(1 << bit) != 0 for bit in range(len(sites))])
    angles = [int(Fraction(ops[site][3]) * (1 << 127)) for site in sites]
    drop_sets = [[], *[[bit] for bit in remaining]]
    if len(remaining) > 1:
        drop_sets.append(remaining)
    refits = []
    mean = stage["exact_expectation"]["mean_numeric"]
    arithmetic = mean["toffoli_like"], mean["T"]
    for drops in drop_sets:
        residual = (phase_with_deletions(high, low, features, angles, drops) - target).view(np.int64)
        editable = [bit for bit in range(len(sites)) if bit not in drops]
        refit = fit_margin(residual, allowed, features, editable)
        fitted_margin = refit["sampled_branch_minimum_margin_phase64"]
        cost = complete_cost(36, (*arithmetic, len(editable)), fitted_margin)["score"] if fitted_margin > 0 else None
        refits.append({"removed_lines": [ops[sites[bit]][4] for bit in drops],
                       "zero_branch_modeled_cost": cost, **refit})
    floor = complete_cost(36, (*arithmetic, len(sites) - len(remaining)), int(tolerance.min()))
    write_json(output, {"registration_sha256": sha256(registration), "branch_control_margin_phase64": margin,
                        "rotation_collisions": collisions, "bounded_refits": refits,
                        "fixed_predicate_optimistic_cost_floor": floor["score"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "exact_stage", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
