"""Verify a 35-wire bridge across one nonlinear Q36 return interval."""

import argparse
import sys
from fractions import Fraction
from importlib import import_module
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_phase_transport import classical_trace, load_counter
from tools.invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA, ZeroOutcomes
from tools.invsqrt_q36_return_witness import SharedOutcome
from tools.invsqrt_q36_stage_profile import ASSEMBLY

START, STOP = 12016, 12031
DIR_EXIT = (19, 21, 35)
WORDS = [f"q{i}" for i in range(35)]
BASIS = (
    "CX q18 q19", "CX q20 q19", "CX q21 q19",
    "CX q18 q27", "CX q20 q27", "CX q22 q27", "CX q30 q27",
    "CX q18 q30", "CX q20 q30", "CX q21 q30",
    "CX q22 q18", "X q18",
)


def emit(native: list[str]) -> list[str]:
    if (native[0], native[-1]) != ("CCX q21 q22 q19", "CCX q22 q18 q21"):
        raise ValueError("Unexpected bridge control operations")
    if native[-4:-1] != [f"CZ q21 q{wire} if b533" for wire in (35, 27, 30)]:
        raise ValueError("Unexpected bridge phase group")
    if any(not gate.startswith("CX ") or "q35" in gate for gate in native[1:-4]):
        raise ValueError("The bridge must transport by affine gates on retained wires")
    phase = ("CZ q18 q30", "CCZ q18 q27 q19", "CCZ q18 q27 q0",
             "CCX q21 q22 q0", "CCZ q18 q27 q0", "CCX q21 q22 q0")
    diagonal = [*BASIS, *phase, *reversed(BASIS)]
    return [native[0], *(f"{gate} if b533" for gate in diagonal), *native[1:-4], *native[-3:]]


def verify_truth(counter: Any, native: list[str], encoded: list[str]) -> int:
    physical = counter.Program("\n".join(native))
    narrow = counter.Program("\n".join(encoded))
    local = [f"q{i}" for i in (0, 18, 19, 20, 21, 22, 27, 30)]
    for bits in product(range(2), repeat=len(local) + 1):
        state = dict(zip([*local, "b533"], bits, strict=True))
        a, b, c, d, e, f, g = (state[wire] for wire in local[1:])
        loan = a ^ c ^ d ^ g ^ ((a ^ c ^ e ^ f ^ g) & (a ^ b ^ c ^ d))
        original = {**state, "q35": loan, "q18": a ^ loan, "q19": b ^ loan}
        wide_value, wide_phase = physical.execute(original)
        narrow_value, narrow_phase = narrow.execute(state)
        for wire in local:
            expected = wide_value[wire] ^ (loan if int(wire[1:]) in DIR_EXIT else 0)
            if narrow_value[wire] != expected:
                raise ValueError("The bridge changed a retained output or its dirty loan")
        if wide_phase != narrow_phase:
            raise ValueError("The bridge changed the guarded phase")
    return 1 << (len(local) + 1)


def decoder_errors(km: Any, source: str, points: Any, seed: int | None) -> dict[str, int]:
    ops, regs = km.parse(source)
    index = next(i for i, op in enumerate(ops) if op[4] == START)
    sim = km.Sim(ops, regs["x"], xs=points)
    sim.rng = ZeroOutcomes() if seed is None else SharedOutcome(seed)
    sim.run(stop=index)
    results = {}
    for label in ("entry", "after_first_ccx"):
        loan = sim.get("q35")
        a = sim.get("q18") ^ loan
        b = sim.get("q19") ^ loan
        c, d, e, f, g = (sim.get(f"q{i}") for i in (20, 21, 22, 27, 30))
        tail = a ^ b ^ c ^ d
        if label == "after_first_ccx":
            tail ^= d & e
        predicted = a ^ c ^ d ^ g ^ ((a ^ c ^ e ^ f ^ g) & tail)
        results[label] = sum(int(word).bit_count() for word in predicted ^ loan)
        if label == "entry":
            sim.run(start=index, stop=index + 1)
    return results


def run(assembly: Path, output: Path, emitted: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected bridge source or simulator")
    counter = load_counter()
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    source = assembly.read_text(encoding="ascii")
    native = source.splitlines()[START - 1:STOP]
    bridge = emit(native)
    cases = verify_truth(counter, native, bridge)
    points = np.arange(1, MAX_X + 1, dtype=np.uint64)
    errors = decoder_errors(km, source, points, None)
    if any(errors.values()):
        raise ValueError("Decoder disagrees on the full fixed-outcome domain")
    generator = np.random.default_rng(35882)
    sample = np.unique(np.r_[np.arange(1, 257), generator.integers(1, MAX_X + 1, 8192)]).astype(np.uint64)
    seeded = {str(seed): decoder_errors(km, source, sample, seed) for seed in range(8)}
    ops, _ = km.parse(source)
    phase_index = next(i for i, op in enumerate(ops) if op[4] == 12028)
    trace = classical_trace(counter, counter.Program(source).operations)
    probability = counter.probability(trace[phase_index].active)[0]
    if probability != Fraction(1, 2):
        raise ValueError("Unexpected bridge phase guard")
    header = [*(f"APPEND_TO_REGISTER {wire} r0" for wire in WORDS), 'REGISTER r0 "encoded"']
    emitted.write_text("\n".join([*header, *bridge]) + "\n", encoding="ascii", newline="\n")
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
        "bridge_sha256": sha256(emitted), "simulator_sha256": SIMULATOR_SHA, "declared_width": len(WORDS),
        "native_lines_inclusive": [START, STOP], "truth_cases": cases, "legal_inputs": len(points),
        "fixed_zero_outcome_mismatches": errors, "seeded_legal_inputs": len(sample), "seeded_mismatches": seeded,
        "phase_guard_probability": str(probability), "added_gates_when_active": 5,
        "added_mean_toffoli_like": str(5 * probability),
        "scope": "35-wire slice with supplied encoded operands and retained classical b533"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("assembly", "output", "emitted"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
