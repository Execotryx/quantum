"""Check variable-affine Q35 recodings of Q36 states with quadratic recovery."""

import argparse
import json
import sys
from collections import Counter
from importlib import import_module
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.io import sha256
from tools.invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA, ZeroOutcomes
from tools.invsqrt_q36_quadratic_cut import binary_relations, evaluate
from tools.invsqrt_q36_stage_profile import ASSEMBLY

ASSEMBLY_PATH = Path("runs/aggregate36-public-v245/invsqrt/19ac00a3612d.kmx")
SEED = 35882
MAX_ENUM = 12
SPECIAL_CUTS = (342, 6476, 6477, 6505, 6659, 6949, 7031, 10600, 11643, 23199, 23331, 23789, 23813, 23814)


def block(line: int) -> str:
    if line < 6477:
        return "before-correction"
    if line < 10601:
        return "before-rotation"
    if line <= 11643:
        return "rotation-window"
    if line < 23815:
        return "before-correction-return-anchor"
    return "after-correction-return-anchor"


def set_bits(value: int):
    while value:
        bit = value & -value
        yield bit.bit_length() - 1
        value ^= bit


def quadratic_shape(relation: int, width: int, pairs: list[tuple[int, int]]) -> tuple[int, list[tuple[int, int]]]:
    """Price P and derive its constant derivatives on the polar radical."""
    linear = (relation >> 1) & ((1 << width) - 1)
    polar = [0] * width
    terms = [pairs[index] for index in set_bits(relation >> (width + 1))]
    for left, right in terms:
        polar[left] |= 1 << right
        polar[right] |= 1 << left
    rank, radical = binary_relations(polar)
    derivatives = []
    for direction in radical:
        delta = (linear & direction).bit_count()
        delta += sum(((direction >> i) & (direction >> j) & 1) for i, j in terms)
        derivatives.append((direction, delta & 1))
    return rank, derivatives


def quadratic_direction(relation: int, width: int, pairs: list[tuple[int, int]]) -> tuple[int, int] | None:
    """Find v with P(x+v)+P(x)=1 identically over GF(2)."""
    rank, derivatives = quadratic_shape(relation, width, pairs)
    for direction, delta in derivatives:
        if delta:
            return direction, rank // 2
    return None


def option(kernel: list[int], width: int, pairs: list[tuple[int, int]]) -> dict[str, Any]:
    if not kernel:
        return {"verdict": "no-quadratic-relations"}
    for relation in kernel:
        if witness := quadratic_direction(relation, width, pairs):
            direction, products = witness
            return {"verdict": "has-recovery-direction", "direction": hex(direction),
                    "quadratic": hex(relation), "products_in_affine_frame": products}
    if len(kernel) > MAX_ENUM:
        return {"verdict": "unsearched-combinations"}
    relation = previous = 0
    checks = []
    for step in range(1, 1 << len(kernel)):
        choice = step ^ (step >> 1)
        relation ^= kernel[(choice ^ previous).bit_length() - 1]
        previous = choice
        rank, derivatives = quadratic_shape(relation, width, pairs)
        for direction, delta in derivatives:
            if delta:
                return {"verdict": "has-recovery-direction", "direction": hex(direction),
                        "quadratic": hex(relation), "products_in_affine_frame": rank // 2}
        checks.append({"quadratic": hex(relation), "polar_rank": rank,
                       "radical_basis": [hex(direction) for direction, _ in derivatives],
                       "constant_derivatives": [delta for _, delta in derivatives]})
    return {"verdict": "no-recovery-direction-in-any-affine-frame", "all_nonzero_relation_checks": checks}


def fixture() -> None:
    pairs = list(combinations(range(3), 2))
    rank, derv = quadratic_shape(0b1110000, 3, pairs)
    assert rank == 2 and derv == [(0b111, 1)]
    for relation in range(1 << (4 + len(pairs))):
        evaluations = [evaluate(relation, [1, x & 1, (x >> 1) & 1, x >> 2], pairs) for x in range(8)]
        any_shift = any(all(evaluations[x ^ shift] ^ evaluations[x] for x in range(8)) for shift in range(1, 8))
        assert bool(quadratic_direction(relation, 3, pairs)) == any_shift


def planes_at(state: Any, wires: list[str]) -> list[int]:
    return [int.from_bytes(state.ones.tobytes(), "little"),
            *(int.from_bytes(state.get(wire).tobytes(), "little") for wire in wires)]


def run(output: Path, stride: int, sample: int, refine: tuple[int, ...]) -> None:
    if sha256(ASSEMBLY_PATH) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Pinned Q36 assembly or simulator changed")
    fixture()
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, regs = km.parse(ASSEMBLY_PATH.read_text(encoding="ascii"))
    wires = km.quantum_wires(ops)
    if len(wires) != 36:
        raise ValueError("The replay assumes Q36")
    width = len(wires)
    pairs = list(combinations(range(width), 2))
    nonlinear = [i for i, op in enumerate(ops) if op[0] in {"CCX", "CSWAP", "R", "HMR"}]
    chosen = set(nonlinear[::stride]) | {i for i, op in enumerate(ops) if op[4] in {*SPECIAL_CUTS, *refine}}
    points = np.unique(np.r_[np.arange(1, 257), np.random.default_rng(SEED).integers(1, MAX_X + 1, sample)])
    sim = km.Sim(ops, regs["x"], xs=points.astype(np.uint64))
    sim.rng = ZeroOutcomes()
    records: dict[int, dict[str, Any]] = {}
    retained: dict[int, list[int]] = {}

    def examine(index: int, state: Any) -> None:
        if index not in chosen:
            return
        line = ops[index][4]
        planes = planes_at(state, wires)
        affine_rank, _ = binary_relations(planes)
        value = {"affine_rank_including_constant": affine_rank, "block": block(line), "opcode": ops[index][0]}
        if affine_rank < width + 1:
            records[line] = {**value, "verdict": "affine-relation-on-sample"}
            return
        rank, kernel = binary_relations([*planes, *(planes[i + 1] & planes[j + 1] for i, j in pairs)])
        records[line] = {**value, "quadratic_rank": rank, "quadratic_nullity": len(kernel),
                         **option(kernel, width, pairs)}
        if line in refine:
            retained[line] = kernel

    sim.run(after=examine)
    if not np.array_equal(sim.value(regs["x"]), points) or sim.value([w for w in wires if w not in regs["x"]]).any():
        raise ValueError("Original circuit did not restore values on sampled inputs")
    if retained:
        sim = km.Sim(ops, regs["x"], xs=np.arange(1, MAX_X + 1, dtype=np.uint64))
        sim.rng = ZeroOutcomes()

        def verify(index: int, state: Any) -> None:
            line = ops[index][4]
            if line not in retained:
                return
            planes = planes_at(state, wires)
            kernel = retained[line]
            _, identities = binary_relations([evaluate(relation, planes, pairs) for relation in kernel])
            full = [evaluate(identity, kernel, []) for identity in identities]
            records[line]["full_domain"] = {"quadratic_nullity": len(full), **option(full, width, pairs)}

        sim.run(after=verify)
    totals: dict[str, Counter[str]] = {}
    for value in records.values():
        totals.setdefault(value["block"], Counter())[value["verdict"]] += 1
    result = {"driver_sha256": sha256(Path(__file__)), "assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
              "quadratic_tools_sha256": sha256(Path("tools/invsqrt_q36_quadratic_cut.py")), "legal_domain": [1, MAX_X],
              "fixed_measurement_outcome": 0, "seed": SEED, "points": len(points), "nonaffine_candidates": len(nonlinear),
              "stride": stride, "selected_special_lines": list(SPECIAL_CUTS), "full_domain_probe_lines": list(refine),
              "exhaustive_three_bit_quadratic_fixture_cases": 128,
              "scope": "After the indicated native line, delete any affine coordinate and recover it quadratically",
              "by_block": totals, "native_lines": records}
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stride", type=int, default=13)
    parser.add_argument("--sample", type=int, default=2048)
    parser.add_argument("--refine", nargs="*", type=int, default=())
    args = parser.parse_args()
    run(args.output, args.stride, args.sample, tuple(args.refine))
