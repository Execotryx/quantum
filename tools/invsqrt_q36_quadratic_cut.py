"""Measure nonlinear wire recovery at a selected cut of the pinned Q36 circuit."""

import argparse
import sys
from importlib import import_module
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_predicate_screen import (
    ASSEMBLY,
    MAX_X,
    SIMULATOR,
    SIMULATOR_SHA,
    ZeroOutcomes,
    fine_sites,
)

SEED = 35882
SAMPLE = 8192
MAX_NULLITY = 18


def binary_relations(columns: list[int]) -> tuple[int, list[int]]:
    pivots: dict[int, tuple[int, int]] = {}
    kernel = []
    for column, value in enumerate(columns):
        terms = 1 << column
        while value:
            pivot = value.bit_length() - 1
            previous = pivots.get(pivot)
            if previous is None:
                pivots[pivot] = value, terms
                break
            value ^= previous[0]
            terms ^= previous[1]
        if not value:
            kernel.append(terms)
    return len(pivots), kernel


def evaluate(terms: int, planes: list[int], pairs: list[tuple[int, int]]) -> int:
    value = 0
    while terms:
        bit = terms & -terms
        column = bit.bit_length() - 1
        if column < len(planes):
            value ^= planes[column]
        else:
            left, right = pairs[column - len(planes)]
            value ^= planes[left + 1] & planes[right + 1]
        terms ^= bit
    return value


def relation_options(kernel: list[int], width: int, pairs: list[tuple[int, int]]
                     ) -> tuple[dict[int, tuple[int, int]], dict[tuple[int, int], dict[int, int]]]:
    if len(kernel) > MAX_NULLITY:
        raise ValueError("The registered exact enumeration cap would be exceeded")
    mask = (1 << width) - 1
    polar_kernel = []
    for relation in kernel:
        polar = 0
        for index, (left, right) in enumerate(pairs, width + 1):
            if relation >> index & 1:
                polar |= (1 << (left * width + right)) | (1 << (right * width + left))
        polar_kernel.append(polar)

    best: dict[int, tuple[int, int]] = {}
    joint: dict[tuple[int, int], dict[int, int]] = {}
    previous_word = relation = polar = 0
    for index in range(1, 1 << len(kernel)):
        word = index ^ (index >> 1)
        changed = (word ^ previous_word).bit_length() - 1
        relation ^= kernel[changed]
        polar ^= polar_kernel[changed]
        previous_word = word
        columns = [(polar >> (width * wire)) & mask for wire in range(width)]
        linear = (relation >> 1) & mask
        quadratic_free = [wire for wire, column in enumerate(columns) if not column]
        solved = [wire for wire in quadratic_free if (linear >> wire) & 1]
        if not solved:
            continue
        rank, _ = binary_relations(columns)
        if rank % 2:
            raise ValueError("An alternating matrix has odd rank")
        products = rank // 2
        for wire in solved:
            score = products, relation
            if wire not in best or score < best[wire]:
                best[wire] = score
        for left, right in combinations(quadratic_free, 2):
            linear_pair = ((linear >> left) & 1) | (((linear >> right) & 1) << 1)
            if linear_pair:
                joint.setdefault((left, right), {}).setdefault(linear_pair, relation)
    return best, joint


def cut_planes(km: Any, ops: list[Any], input_wires: list[str], wires: list[str], cut: int,
               points: NDArray[np.uint64]) -> list[int]:
    sim = km.Sim(ops, input_wires, xs=points)
    sim.rng = ZeroOutcomes()
    sim.run(stop=cut + 1)
    values = [int.from_bytes(sim.get(wire).tobytes(), "little") for wire in wires]
    return [int.from_bytes(sim.ones.tobytes(), "little"), *values]


def run(assembly: Path, output: Path, native_line: int | None = None) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q36 assembly or bit-sliced simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, registers = km.parse(assembly.read_text(encoding="ascii"))
    wires = km.quantum_wires(ops)
    width = len(wires)
    pairs = list(combinations(range(width), 2))
    cut = (fine_sites(ops)[-1] if native_line is None
           else next((i for i, op in enumerate(ops) if op[4] == native_line), None))
    if cut is None:
        raise ValueError(f"No native instruction at line {native_line}")
    random = np.random.default_rng(SEED).integers(1, MAX_X + 1, SAMPLE)
    directed = [(1 << bit) + delta for bit in range(22) for delta in (-1, 0, 1)]
    points = np.unique(np.concatenate((random, np.asarray(directed, dtype=np.int64))))
    points = points[(points >= 1) & (points <= MAX_X)].astype(np.uint64)
    registration = output.with_suffix(".registration.json")
    write_json(registration, {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
                              "driver_sha256": sha256(Path(__file__)), "scope": "all HMR outcomes zero",
                              "native_line": ops[cut][4], "legal_inputs": MAX_X, "seed": SEED,
                              "sample_inputs": len(points), "max_nullity": MAX_NULLITY})

    planes = cut_planes(km, ops, registers["x"], wires, cut, points)
    affine_rank, _ = binary_relations(planes)
    if affine_rank != width + 1:
        raise ValueError("The selected cut does not reproduce the full affine rank")
    rank, kernel = binary_relations([*planes, *[planes[left + 1] & planes[right + 1] for left, right in pairs]])
    best, joint = relation_options(kernel, width, pairs)
    full = cut_planes(km, ops, registers["x"], wires, cut, np.arange(1, MAX_X + 1, dtype=np.uint64))
    residuals = [evaluate(relation, full, pairs) for relation in kernel]
    _, identities = binary_relations(residuals)
    exact_kernel = [evaluate(identity, kernel, []) for identity in identities]
    exact_best, exact_joint = relation_options(exact_kernel, width, pairs)
    write_json(output, {"registration_sha256": sha256(registration), "affine_rank_including_constant": affine_rank,
                        "quadratic_column_rank": rank, "quadratic_nullity": len(kernel),
                        "nonzero_relations_checked": (1 << len(kernel)) - 1, "wires": wires,
                        "recovery_relations": [
                            {"wire": wires[wire], "sample_minimum_products": count, "relation": hex(relation),
                             "full_domain_failures": evaluate(relation, full, pairs).bit_count()}
                            for wire, (count, relation) in best.items()],
                        "joint_two_wire_pairs": [[wires[left], wires[right]] for (left, right), rows in joint.items()
                                                 if len(rows) >= 2],
                        "full_domain_quadratic_nullity": len(exact_kernel),
                        "full_domain_recovery_relations": [
                            {"wire": wires[wire], "minimum_products": count, "relation": hex(relation)}
                            for wire, (count, relation) in exact_best.items()],
                        "full_domain_joint_two_wire_pairs": [[wires[left], wires[right]]
                                                             for (left, right), rows in exact_joint.items() if len(rows) >= 2]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--native-line", type=int, help="Use this cut instead of the last fine rotation")
    run(**vars(parser.parse_args()))
