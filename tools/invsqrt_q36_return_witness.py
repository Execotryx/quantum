"""Find legal fixed-transcript witnesses against single-site Clifford rewrites."""

import argparse
import sys
from fractions import Fraction
from importlib import import_module
from itertools import chain, combinations
from pathlib import Path
from random import Random
from typing import Any, Iterable

import numpy as np

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_phase_transport import load_counter
from tools.invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA, fine_sites
from tools.invsqrt_q36_stage_profile import ASSEMBLY, SOURCE_PINS

TRANSCRIPTS = 84
INPUT_SEED = 20261210


class SharedOutcome:
    def __init__(self, seed: int) -> None:
        self.random = Random(seed)

    def integers(self, low: int, high: int, size: int, dtype: Any) -> Any:
        return np.full(size, (high - 1) * self.random.getrandbits(1), dtype=dtype)


def outside_span(columns: Iterable[int], value: int) -> bool:
    basis = {}
    for column in columns:
        while column:
            pivot = column.bit_length()
            if pivot not in basis:
                basis[pivot] = column
                break
            column ^= basis[pivot]
    while value:
        row = basis.get(value.bit_length())
        if row is None:
            return True
        value ^= row
    return False


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q36 assembly or bit-sliced simulator")
    counter = load_counter()
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    source = assembly.read_text(encoding="ascii")
    ops, regs = km.parse(source)
    wires = km.quantum_wires(ops)
    last = fine_sites(ops)[-1]
    weights = {gate["instruction"]: Fraction(gate["probability"])
               for gate in counter.exact_expectation(source, include_gates=True)["charged_gates"]
               if gate["instruction"] > last and gate["category"] == "toffoli_like"
               and Fraction(gate["probability"]) > 0}
    points = np.random.default_rng(INPUT_SEED).integers(1, MAX_X + 1, 4096)
    points = np.unique(np.concatenate((np.arange(1, 513), points))).astype(np.uint64)
    seeds: dict[int, int] = {}

    def pack(value: Any) -> int:
        return int.from_bytes(value.tobytes(), "little")

    scratch = [wire for wire in wires if wire not in regs["x"]]
    for seed in range(TRANSCRIPTS):
        sim = km.Sim(ops, regs["x"], xs=points)
        sim.rng = SharedOutcome(seed)

        def before(index: int, state: Any) -> None:
            if index not in weights or index in seeds:
                return
            kind, operands, guard, _, _ = ops[index]
            active = state.active_mask(guard)
            if active is not None:
                if not active.any():
                    return
                if not np.array_equal(active, state.ones):
                    raise ValueError("Classical outcome differed between inputs")
            planes = [pack(state.get(wire)) for wire in wires]
            left, right, third = (pack(state.get(wire)) for wire in operands)
            affine = [pack(state.ones), *planes]
            if kind == "CCZ":
                terms = chain(affine, (a & b for a, b in combinations(planes, 2)))
                blocked = outside_span(terms, left & right & third)
            elif kind == "CCX":
                blocked = outside_span(affine, left & right)
            elif kind == "CSWAP":
                blocked = outside_span(affine, left & (right ^ third))
            else:
                raise ValueError("Guard counter and native parser indexed different instructions")
            if blocked:
                seeds[index] = seed

        sim.run(before=before)
        if not np.array_equal(sim.value(regs["x"]), points) or sim.value(scratch).any():
            raise ValueError("Q36 did not restore its inputs and scratch on the witness panel")
    rows = [{"line": ops[i][4], "kind": ops[i][0], "mean": str(weights[i]), "witness_seed": seeds.get(i)}
            for i in sorted(weights)]
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
        "simulator_sha256": SIMULATOR_SHA, "vendor_source_pins": SOURCE_PINS,
        "guard_driver_sha256": sha256(Path(__file__).with_name("invsqrt_q36_phase_transport.py")),
        "input_seed": INPUT_SEED, "legal_inputs": len(points), "shared_transcripts": TRANSCRIPTS,
        "scope": "fixed-transcript single-site affine value or quadratic diagonal phase replacement",
        "site_count": len(weights), "sites_with_obstruction": len(seeds),
        "guarded_sites": sum(weight < 1 for weight in weights.values()),
        "guarded_sites_with_obstruction": sum(weights[i] < 1 for i in seeds),
        "exact_blocked_site_mean": str(sum(weights[i] for i in seeds)), "sites": rows})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
