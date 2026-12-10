"""Screen quotient directions through the unchanged Q36 return measurements."""

import argparse
import sys
from importlib import import_module
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_affine_quadratic_width import quadratic_shape
from tools.invsqrt_q36_cubic_bridge import START
from tools.invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA, ZeroOutcomes
from tools.invsqrt_q36_quadratic_cut import binary_relations, evaluate
from tools.invsqrt_q36_stage_profile import ASSEMBLY

WIDTH = 36
PIVOT = 35
FINAL_DIRECTION = np.uint64(0x800700000)
END = 12125
QWIRES = [f"q{i}" for i in range(WIDTH)]
PAIRS = list(combinations(range(WIDTH), 2))
Inputs = NDArray[np.uint64]


def planes_at_entry(km: Any, ops: Any, regs: Any, points: Inputs, start: int) -> list[int]:
    sim = km.Sim(ops, regs["x"], xs=points)
    sim.rng = ZeroOutcomes()
    sim.run(stop=start)
    return [int.from_bytes(sim.ones.tobytes(), "little"),
            *(int.from_bytes(sim.get(wire).tobytes(), "little") for wire in QWIRES)]


def entry_relations(km: Any, ops: Any, regs: Any, points: Inputs, start: int) -> tuple[int, list[int]]:
    generator = np.random.default_rng(35882)
    sample = np.unique(np.r_[np.arange(1, 257), generator.integers(1, MAX_X + 1, 8192)]).astype(np.uint64)
    planes = planes_at_entry(km, ops, regs, sample, start)
    rank, relations = binary_relations([*planes, *(planes[i + 1] & planes[j + 1] for i, j in PAIRS)])
    if len(relations) > 12:
        raise ValueError("The exact quadratic relation enumeration would exceed its cap")
    all_planes = planes_at_entry(km, ops, regs, points, start)
    _, identities = binary_relations([evaluate(relation, all_planes, PAIRS) for relation in relations])
    return rank, [evaluate(identity, relations, []) for identity in identities]


def direction_witnesses(relations: list[int], constraints: list[int]) -> list[dict[str, int | str]]:
    witnesses = []
    for combination in range(1, 1 << len(relations)):
        relation = evaluate(combination, relations, [])
        rank, radical = quadratic_shape(relation, WIDTH, PAIRS)
        directions, derivatives = zip(*radical, strict=True) if radical else ((), ())
        columns = [sum(((direction & row).bit_count() & 1) << index
                       for index, row in enumerate(constraints)) for direction in directions]
        _, allowed = binary_relations(columns)
        for choice in allowed:
            if evaluate(choice, list(derivatives), []):
                witnesses.append({"relation": hex(relation), "direction": hex(evaluate(choice, list(directions), [])),
                                  "quadratic_products": rank // 2})
                break
    return witnesses


def trace_constraints(ops: Any, relations: list[int]) -> list[dict[str, Any]]:
    directions = [1 << i for i in range(WIDTH)]
    constraints = []
    records = []
    for kind, wires, guard, _, line in ops:
        if kind == "CX" and guard is None:
            a, b = [int(wire[1:]) for wire in wires]
            directions[b] ^= directions[a]
        elif kind in {"CCX", "HMR"} and guard is None:
            observed = wires[:2] if kind == "CCX" else wires[:1]
            constraints.extend(directions[int(wire[1:])] for wire in observed)
            if kind == "HMR":
                directions[int(observed[0][1:])] = 0
            records.append({"line": line, "constraint_rank": binary_relations(constraints)[0],
                            "entry_directions": direction_witnesses(relations, constraints)})
        elif kind not in {"CZ", "CCZ", "Z", "NEG", "X"} or (kind == "X" and guard is not None):
            raise ValueError(f"Unregistered return operation {kind} at line {line}")
    return records


def collisions(values: Inputs, inputs: Inputs, forget_q20: bool = False) -> dict[str, Any]:
    loan = (values >> np.uint64(PIVOT)) & np.uint64(1)
    keys = values ^ (loan * FINAL_DIRECTION)
    if forget_q20:
        keys &= np.uint64(((1 << PIVOT) - 1) ^ (1 << 20))
    order = np.argsort(keys, kind="stable")
    keys, loan = keys[order], loan[order]
    matches = np.flatnonzero((keys[1:] == keys[:-1]) & (loan[1:] != loan[:-1]))
    result: dict[str, Any] = {"ambiguous_keys": len(np.unique(keys[matches]))}
    if len(matches):
        i = matches[0]
        result["witness"] = {"encoded_key": hex(int(keys[i])), "input_a": int(inputs[order[i]]),
                             "input_b": int(inputs[order[i + 1]]),
                             "q35_a": int(loan[i]), "q35_b": int(loan[i + 1])}
    return result


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q36 assembly or simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, regs = km.parse(assembly.read_text(encoding="ascii"))
    begin = next(i for i, op in enumerate(ops) if op[4] == START)
    end = next(i for i, op in enumerate(ops) if op[4] == END)
    points = np.arange(1, MAX_X + 1, dtype=np.uint64)
    rank, relations = entry_relations(km, ops, regs, points, begin)
    constraints = trace_constraints(ops[begin:end + 1], relations)
    sim = km.Sim(ops, regs["x"], xs=points)
    sim.rng = ZeroOutcomes()
    collision_checks = {}

    def observe(index: int, state: Any) -> None:
        line = ops[index][4]
        if line in {12093, 12117}:
            values = state.value(QWIRES)
            collision_checks[f"after_{line}"] = collisions(values, points)
            if line == 12117:
                # Only phase instructions remain before the next measurement.
                collision_checks["also_forget_u20_before_12125"] = collisions(values, points, forget_q20=True)

    if any(op[0] not in {"Z", "CZ", "NEG"} for op in ops
           if 12117 < op[4] < END):
        raise ValueError("The fixed input assumption for the hypothetical HMR changed")
    sim.run(stop=end, after=observe)
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
        "simulator_sha256": SIMULATOR_SHA, "quadratic_width_driver_sha256":
        sha256(Path(__file__).with_name("invsqrt_q36_affine_quadratic_width.py")),
        "legal_inputs": len(points), "fixed_measurement_outcomes": 0, "entry_line": START,
        "entry_sample_quadratic_rank": rank, "entry_full_domain_quadratic_nullity": len(relations),
        "affine_direction_constraints": constraints, "fixed_direction_for_collisions": hex(int(FINAL_DIRECTION)),
        "collision_checks": collision_checks,
        "scope": "one fixed entry frame with quadratic recovery and unchanged active value and measurement operands"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
