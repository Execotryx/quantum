"""Search exact rank-minimal conditional linear updates in the Q37 router."""

import argparse
import sys
from importlib import import_module
from itertools import permutations
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.io import read_json, sha256, write_json
from tools.invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA, ZeroOutcomes
from tools.invsqrt_q36_quadratic_cut import binary_relations
from tools.invsqrt_q37_normalization_screen import combine

CHARTS_SHA256 = "0bfa9577fd5f6c4eb5ea9ba116001618c9703f7f6d8a44ecb07afef5b59ea516"
SOURCE_SHA256 = "bb0d661114abbb4d43f8182c494338a7f06e6be098bab71ac283e5ac3224e3af"
START = 727
BLOCKS = ((1, 3, 5), (7, 9, 11, 13), (15, 17, 20, 34, 35))
Matrix = tuple[int, ...]  # Image of each input basis column, packed by output bit.
Step = tuple[int, int, int]  # Output direction, linear control, selector mask.


def parity(value: int) -> int:
    return value.bit_count() & 1


def span(columns: tuple[int, ...]) -> set[int]:
    result = {0}
    for column in columns:
        if column not in result:
            result.update({value ^ column for value in result})
    return result


def solve_controls(equations: list[tuple[int, int]]) -> int | None:
    basis: dict[int, tuple[int, int]] = {}
    for form, wanted in equations:
        while form:
            pivot = form.bit_length() - 1
            previous = basis.get(pivot)
            if previous is None:
                basis[pivot] = form, wanted
                break
            form ^= previous[0]
            wanted ^= previous[1]
        if not form and wanted:
            return None
    result = 0
    for pivot, (row, wanted) in sorted(basis.items()):
        result |= (wanted ^ parity(row & result)) << pivot
    return result


def residuals(current: tuple[Matrix, ...], target: tuple[Matrix, ...]) -> tuple[Matrix, ...]:
    return tuple(tuple(left ^ right for left, right in zip(a, b, strict=True))
                 for a, b in zip(current, target, strict=True))


def directions(difference: tuple[Matrix, ...]) -> set[int]:
    return span(tuple(column for matrix in difference for column in matrix))


def step_matrix(matrix: Matrix, output: int, control: int) -> Matrix:
    return tuple(column ^ (output if parity(column & control) else 0) for column in matrix)


def search(target: tuple[Matrix, ...]) -> dict[str, Any]:
    """Use exactly rank(D) steps, with linearly independent output directions."""
    width = len(target[0])
    shared = directions(residuals((target[0],) * len(target), target))
    rank_floor = len(shared).bit_length() - 1
    seen: set[tuple[Matrix, ...]] = set()

    def visit(current: tuple[Matrix, ...]) -> list[Step] | None:
        if current == target:
            return []
        if current in seen:
            return None
        seen.add(current)
        difference = residuals(current, target)
        active_span = sorted(directions(difference) - {0})
        tested = set()
        for projection in range(1, 1 << width):
            signature = tuple(parity(projection & output) for output in active_span)
            if not any(signature) or signature in tested:
                continue
            tested.add(signature)
            coefficients = [tuple(parity(projection & column) for column in matrix) for matrix in difference]
            active_charts = [i for i, row in enumerate(coefficients) if any(row)]
            equations = [(column, value) for chart in active_charts
                         for column, value in zip(current[chart], coefficients[chart], strict=True)]
            for output, contributes in zip(active_span, signature, strict=True):
                if not contributes:
                    continue
                control = solve_controls([*equations, (output, 0)])
                if control is None:
                    continue
                active = sum(1 << i for i in active_charts)
                after = tuple(step_matrix(matrix, output, control) if active >> i & 1 else matrix
                              for i, matrix in enumerate(current))
                path = visit(after)
                if path is not None:
                    return [(output, control, active), *path]
        return None

    candidates = 0
    for order in permutations(range(width)):
        baseline = tuple(1 << wire for wire in order)
        current = (baseline,) * len(target)
        if directions(residuals(current, target)) != shared:
            continue
        candidates += 1
        steps = visit(current)
        if steps is not None:
            if len(steps) != rank_floor:
                raise ValueError("The search changed its rank-minimal step contract")
            return {"rank_floor": rank_floor, "baselines_checked": candidates, "visited_states": len(seen),
                    "baseline_columns": baseline, "steps": steps}
    return {"rank_floor": rank_floor, "baselines_checked": candidates, "visited_states": len(seen),
            "baseline_columns": None, "steps": None}


def product_closure(inputs: list[int], target: list[int], cases: list[int], scope: str) -> dict[str, Any]:
    """Relax in-place routing to free XORs and a chart predicate times a live data form."""
    _, dependent = binary_relations(inputs)
    discarded = {relation.bit_length() - 1 for relation in dependent}
    inputs = [plane for i, plane in enumerate(inputs) if i not in discarded]
    goal = inputs + target
    goal_rank, _ = binary_relations(goal)
    predicates = [0]
    for chart in cases:
        predicates.extend(mask | chart for mask in predicates.copy())
    planes = inputs.copy()
    products: list[tuple[int, int]] = []
    while True:
        start = len(planes)
        for mask_index in range(2, len(predicates), 2):
            # The complement differs by a free copy of the operand, so keep
            # only masks that omit chart zero.
            mask = predicates[mask_index]
            _, relations = binary_relations([*goal, *(plane & mask for plane in planes)])
            for relation in relations:
                operand = relation >> len(goal)
                product = combine(operand, planes) & mask
                rank, _ = binary_relations([*planes, product])
                if rank > len(planes):
                    planes.append(product)
                    products.append((mask_index, operand))
        if len(planes) == start or len(planes) == goal_rank:
            break
    return {"input_rank": len(inputs), "input_target_rank": goal_rank, "rank_floor": goal_rank - len(inputs),
            "saturated_rank": len(planes), "rank_floor_possible": len(planes) == goal_rank, "closure_products": products,
            "scope": scope}


def joint_floor(rows: list[list[int]]) -> dict[str, Any]:
    width = len(rows[0])
    cases = [((1 << width) - 1) << (chart * width) for chart in range(len(rows))]
    inputs = [sum(1 << (chart * width + wire) for chart in range(len(rows))) for wire in range(width)]
    target = [sum(mapping[wire] << (chart * width) for chart, mapping in enumerate(rows))
              for wire in range(width)]
    return product_closure(inputs, target, cases,
                           "all chart-linear payloads, free XOR, any chart mask times one available data form, all blocks jointly")


def count_neutral_guards(prefix: list[str]) -> int:
    """Every prefix guard has identity net action on quantum values."""
    identity = [1 << wire for wire in range(37)]
    rows = identity.copy()
    guarded = False
    blocks = 0
    for line in prefix:
        op, *wires = line.split()
        if op == "PUSH_CONDITION":
            if guarded:
                raise ValueError("Unexpected nested prefix guard")
            guarded = True
        elif op == "POP_CONDITION":
            if not guarded or rows != identity:
                raise ValueError("A guarded prefix block changes quantum values")
            guarded = False
            blocks += 1
        elif "if" in wires or guarded:
            if op in {"Z", "CZ", "CCZ", "NEG", "Z_POW", "BIT_INVERT"}:
                continue
            if "if" in wires or op not in {"CX", "X"}:
                raise ValueError(f"Unsupported guarded prefix operation: {line}")
            target = int(wires[-1][1:])
            rows[target] ^= rows[int(wires[0][1:])] if op == "CX" else 1 << len(rows)
    if guarded:
        raise ValueError("Unclosed prefix guard")
    return blocks


def reachable_floor(path: Path, charts: dict) -> dict[str, Any]:
    if sha256(path) != SOURCE_SHA256 or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q37 prefix or simulator")
    source = path.read_text(encoding="ascii")
    guards = count_neutral_guards(source.splitlines()[:START - 1])
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, regs = km.parse(source)
    sim = km.Sim(ops, regs["x"], xs=np.arange(1, MAX_X + 1, dtype=np.uint64))
    sim.rng = ZeroOutcomes()
    sim.run(stop=next(index for index, op in enumerate(ops) if op[4] == START))
    data_wires = charts["data_wires"]
    selector_wires = charts["entry_selector_wires"]
    selectors = sim.value([f"q{i}" for i in selector_wires])
    payload_wires = [wire for wire in range(37) if wire not in selector_wires]
    payload = sim.value([f"q{i}" for i in payload_wires])
    if np.unique(selectors).tolist() != charts["raw_selector_words"]:
        raise ValueError("The complete legal selector domain changed")
    bases: list[list[int]] = []
    for selector in charts["raw_selector_words"]:
        basis: dict[int, int] = {}
        words = np.unique(payload[selectors == selector])
        for word in words:
            column = int(word) | 1 << len(payload_wires)
            while column:
                pivot = column.bit_length()
                if pivot not in basis:
                    basis[pivot] = column
                    break
                column ^= basis[pivot]
        bases.append(list(basis.values()))

    cases = []
    entries = []
    exits = []
    indices = [payload_wires.index(wire) for wire in data_wires]
    for columns, rows in zip(bases, charts["unique_permutations"], strict=True):
        cases.append(((1 << len(columns)) - 1) << len(entries))
        for entry in columns:
            values = sum((entry >> wire & 1) << i for i, wire in enumerate(indices))
            entries.append(entry)
            exits.append(sum(parity(row & values) << i for i, row in enumerate(rows)))
    inputs = [sum((word >> wire & 1) << i for i, word in enumerate(entries))
              for wire in range(len(payload_wires) + 1)]
    inputs.extend(case & inputs[len(payload_wires)] for case in cases)
    target = [sum((word >> wire & 1) << i for i, word in enumerate(exits))
              for wire in range(len(data_wires))]
    return {"legal_inputs": MAX_X, "neutral_prefix_guards": guards, "chart_affine_basis_sizes": [len(x) for x in bases],
            "payload_wires": payload_wires, "source_sha256": SOURCE_SHA256,
            **product_closure(inputs, target, cases, "actual prefix affine chart domains, all unchanged spectator inputs, free XOR")}


def run(charts_path: Path, output: Path, prefix: Path | None) -> None:
    if sha256(charts_path) != CHARTS_SHA256:
        raise ValueError("Unexpected Q37 chart receipt")
    charts = read_json(charts_path)
    physical = charts["data_wires"]
    if charts["raw_selector_words"] != [(1 << i) - 1 for i in range(11)] or (
            charts["raw_selector_outputs"] != charts["raw_selector_words"]):
        raise ValueError("The selector words must be invariant and affinely independent")
    matrices = charts["unique_permutations"]
    records = []
    for wires in BLOCKS:
        indices = [physical.index(wire) for wire in wires]
        carry = sum(1 << i for i in indices)
        target = []
        for rows in matrices:
            if any(rows[i] & ~carry or rows[i].bit_count() != 1 for i in indices):
                raise ValueError("A block matrix is not a local permutation")
            target.append(tuple(sum((rows[row] >> column & 1) << index for index, row in enumerate(indices))
                                for column in indices))
        records.append({"wires": wires, **search(tuple(target))})
    results = {"charts_sha256": CHARTS_SHA256, "driver_sha256": sha256(Path(__file__)),
               "scope": "separate data blocks, common permutation baseline, independent rank-minimal output directions",
               "blocks": records, "joint_floor": joint_floor(matrices)}
    if prefix is not None:
        results["reachable_floor"] = reachable_floor(prefix, charts)
    write_json(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("charts_path", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prefix", type=Path)
    run(**vars(parser.parse_args()))
