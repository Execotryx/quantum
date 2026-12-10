"""Bound phase-only replacement of guarded Q36 return products."""

import argparse
import sys
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from typing import Any

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_stage_profile import ASSEMBLY, SOURCE_PINS, SYED

HORIZON = 256
RETURN_LINE = 11644


@dataclass(frozen=True)
class Step:
    kind: str
    wires: tuple[str, ...]
    active: Any


def load_counter() -> Any:
    if any(sha256(SYED / path) != digest for path, digest in SOURCE_PINS.items()):
        raise ValueError("Unexpected Q36 branch-accounting sources")
    sys.path[:0] = [str(SYED / "engine"), str(SYED / "tests")]
    return import_module("fourier_resource_expectation")


def classical_trace(counter: Any, operations: list[Any]) -> list[Step]:
    state = {"0": counter.ZERO, "1": counter.ONE, "False": counter.ZERO, "True": counter.ONE}
    stack = [counter.ONE]
    trace = []

    def read(bit: str) -> Any:
        if bit.startswith("q"):
            raise ValueError("Quantum controls cannot be resolved as classical guards")
        return state.get(bit, counter.ZERO)

    for op in operations:
        kind, wires = op.kind, op.arguments
        active = counter.product(stack[-1], counter.ONE if op.condition is None else read(op.condition))
        trace.append(Step(kind, wires, active))
        if kind == "PUSH_CONDITION":
            stack.append(active)
        elif kind == "POP_CONDITION":
            stack.pop()
        elif kind == "HMR":
            state[wires[1]] = counter.choose(active, ("affine", 0, 1 << op.event), read(wires[1]))
        elif kind in {"BIT_STORE0", "BIT_STORE1"}:
            stored = counter.ONE if kind == "BIT_STORE1" else counter.ZERO
            state[wires[0]] = counter.choose(active, stored, read(wires[0]))
        elif kind == "BIT_INVERT" or (kind == "X" and wires[0].startswith("b")):
            state[wires[0]] = counter.xor(read(wires[0]), active)
        elif kind == "CX" and wires[1].startswith("b"):
            state[wires[1]] = counter.xor(read(wires[1]), counter.product(active, read(wires[0])))
        elif kind == "SWAP" and any(wire.startswith("b") for wire in wires):
            raise ValueError("Unsupported classical swap in Q36 trace")
    if len(stack) != 1:
        raise ValueError("Unclosed classical guard scope")
    return trace


def union(counter: Any, terms: list[Any]) -> Any:
    return counter.xor(counter.ONE, counter.product(*(counter.xor(counter.ONE, term) for term in terms)))


def transport(counter: Any, probability: Any, source: Step, following: list[Step]) -> dict[str, Fraction]:
    """Follow an abstract product toggle until each guarded branch is clean or fenced."""
    delta: dict[str, Any] = {source.wires[-1]: counter.ONE}
    remaining = source.active
    pending = probability(remaining)
    fenced: defaultdict[str, Fraction] = defaultdict(Fraction)

    def update(wire: str, change: Any) -> None:
        after = counter.xor(delta.get(wire, counter.ZERO), change)
        if after == counter.ZERO:
            delta.pop(wire, None)
        else:
            delta[wire] = after

    for step in following:
        if not pending or not delta:
            break
        kind, wires, active = step.kind, step.wires, step.active
        if kind == "CX" and wires[0] in delta:
            update(wires[1], counter.product(active, delta[wires[0]]))
        elif kind == "SWAP" and any(wire in delta for wire in wires):
            change = counter.product(active, counter.xor(*(delta.get(w, counter.ZERO) for w in wires)))
            for wire in wires:
                update(wire, change)
        elif kind in {"HMR", "R"} and wires[0] in delta:
            update(wires[0], counter.product(active, delta[wires[0]]))
        elif kind in {"CCX", "CSWAP", "Z_POW"}:
            controls = wires[:2] if kind == "CCX" else wires
            touched = [delta[wire] for wire in controls if wire in delta]
            if not touched:
                continue
            observed = counter.product(active, union(counter, touched))
            try:
                weight = probability(counter.product(remaining, observed))
            except ValueError:
                return {"isolated": Fraction(0), "unresolved": pending, **fenced}
            if weight:
                fenced[kind] += weight
                pending -= weight
                remaining = counter.product(remaining, counter.xor(counter.ONE, observed))
    try:
        unresolved = probability(counter.product(remaining, union(counter, list(delta.values())))) if pending else Fraction(0)
    except ValueError:
        unresolved = pending
    return {"isolated": pending - unresolved, "unresolved": unresolved, **fenced}


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY:
        raise ValueError("Unexpected Q36 assembly")
    counter = load_counter()
    source = assembly.read_text(encoding="ascii")
    operations = counter.Program(source).operations
    skipped = {"APPEND_TO_REGISTER", "REGISTER", "INFO_TAG", "DEBUG_PRINT"}
    lines = [i for i, line in enumerate(source.splitlines(), 1)
             if line.strip() and line.split()[0] not in skipped]
    if len(lines) != len(operations):
        raise ValueError("Source line mapping differs from the native parser")
    trace = classical_trace(counter, operations)
    exact = counter.exact_expectation(source, include_gates=True)

    @lru_cache(maxsize=8192)
    def probability(guard: Any) -> Fraction:
        return counter.probability(guard)[0]

    totals: defaultdict[str, Fraction] = defaultdict(Fraction)
    rows = []
    for gate in exact["charged_gates"]:
        index = gate["instruction"]
        step, weight = trace[index], Fraction(gate["probability"])
        if lines[index] < RETURN_LINE or not 0 < weight < 1 or step.kind not in {"CCX", "CCZ", "CSWAP"}:
            continue
        if probability(step.active) != weight:
            raise ValueError("Guard tape and exact execution costs disagree")
        totals[f"guarded_{step.kind}"] += weight
        if step.kind == "CCX":
            split = transport(counter, probability, step, trace[index + 1:index + 1 + HORIZON])
            if sum(split.values()) != weight or any(value < 0 for value in split.values()):
                raise ValueError("Nonconserving branch allocation")
            for key, value in split.items():
                totals[key] += value
            rows.append({"line": lines[index], "active": str(weight), "target": step.wires[-1],
                         "weights": {key: str(value) for key, value in split.items()}})
    ceiling = totals["isolated"] + totals["unresolved"] + totals["guarded_CCZ"] + totals["guarded_CSWAP"]
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
        "vendor_source_pins": SOURCE_PINS, "return_first_line": RETURN_LINE, "instruction_horizon": HORIZON,
        "scope": "partially active return products with retained nonlinear operand values and rotations",
        "free_repairs": ["diagonal phase", "measurement repayment", "unresolved branches", "explicit CCZ", "CSWAP"],
        "mean_weights": {key: str(value) for key, value in totals.items()},
        "optimistic_mean_saving_ceiling": str(ceiling), "guarded_ccx_sites": rows})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
