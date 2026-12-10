"""Extend the 35-wire bridge by collecting phase corrections before measurement."""

import argparse
import sys
from collections import defaultdict
from fractions import Fraction
from importlib import import_module
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_cubic_bridge import START, WORDS, decoder_errors
from tools.invsqrt_q36_phase_transport import classical_trace, load_counter, union
from tools.invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA
from tools.invsqrt_q36_stage_profile import ASSEMBLY

MEASUREMENT = 12093
PIVOT = "q35"
DIR_START = {"q18", "q19", PIVOT}
NEW_GUARD = "b2142"
INITIAL_FORM = {word: {1 << i} for i, word in enumerate(WORDS)}
CONSTANT = {0}


def multiply(first: set[int], second: set[int]) -> set[int]:
    result: set[int] = set()
    for left, right in product(first, second):
        result.symmetric_difference_update({left | right})
    return result


def project(native: list[str]) -> tuple[list[str], set[str], dict[str, set[int]]]:
    direction = DIR_START.copy()
    values = {**{wire: value.copy() for wire, value in INITIAL_FORM.items()}, PIVOT: set()}
    phases: defaultdict[str, set[int]] = defaultdict(set)
    encoded = []
    for line in native:
        kind, *args = line.split()
        wires = [word for word in args if word.startswith("q")]
        guard = args[-1] if "if" in args else None
        if kind in {"CZ", "Z", "NEG"}:
            if guard is None:
                raise ValueError("Unexpected unconditional phase in the pinned bridge")
            if kind == "CZ":
                a, b = wires
                phases[guard] ^= ((values[b] if a in direction else set()) ^
                                  (values[a] if b in direction else set()) ^
                                  (CONSTANT if a in direction and b in direction else set()))
            elif kind == "Z" and wires[0] in direction:
                phases[guard] ^= CONSTANT
        elif kind == "CX" and guard is None and wires[1] != PIVOT:
            a, b = wires
            values[b] ^= values[a]
            if a in direction:
                direction.symmetric_difference_update({b})
        elif kind == "X" and guard is None and wires[0] != PIVOT:
            values[wires[0]] ^= CONSTANT
        elif kind == "CCX" and guard is None and PIVOT not in wires and not (set(wires[:2]) & direction):
            a, b, target = wires
            values[target] ^= multiply(values[a], values[b])
        elif kind == "HMR" and guard is None and wires[0] not in direction:
            values[wires[0]] = set()
        else:
            raise ValueError(f"Native instruction cannot be forwarded by this projection: {line}")
        if PIVOT not in wires:
            encoded.append(line)
    return encoded, direction, {g: terms for g, terms in phases.items() if terms}


def emit(native: list[str]) -> tuple[list[str], set[str], dict[str, set[int]]]:
    encoded, direction, phases = project(native)
    if native[-1] != "HMR q30 b534" or direction != {"q20", "q21", "q22", PIVOT}:
        raise ValueError("The bridge changed its measurement interface")
    expected = {
        "b533": {1 << i for i in (18, 20, 21, 27)},
        "b531": {1 << i for i in (18, 20, 21, 22)},
        "b465": CONSTANT,
        "b468": CONSTANT,
    }
    if phases != expected:
        raise ValueError("Unexpected branch-affine phase difference")
    # q18 holds the common sum T. q30, q21, and q19 then hold P, A, B
    # for the entry identity q35 = P + A B. q27 and q22 hold L533 and L531.
    basis = ["CX q20 q18", "CX q21 q18", "CX q18 q19", "CX q18 q30", "CX q18 q27",
             "CX q18 q22", "CX q22 q21", "CX q27 q21", "CX q30 q21"]
    both = ["PUSH_CONDITION if b531", "CX q22 q27 if b533", "POP_CONDITION"]
    phase = [*basis, "CZ q30 q27 if b533", "CZ q30 q22 if b531", "Z q30 if b465",
             "Z q30 if b468", "CZ q21 q19 if b465", "CZ q21 q19 if b468",
             f"BIT_STORE0 {NEW_GUARD}", f"BIT_STORE1 {NEW_GUARD} if b531",
             f"BIT_STORE1 {NEW_GUARD} if b533", "SWAP q22 q27 if b531", *both,
             f"CCZ q21 q19 q27 if {NEW_GUARD}", *both, "SWAP q22 q27 if b531",
             f"BIT_STORE0 {NEW_GUARD}", *reversed(basis)]
    return [*phase, *encoded], direction, phases


def verify_truth(counter: Any, native: list[str], encoded: list[str], direction: set[str]) -> int:
    physical = counter.Program("\n".join(native))
    narrow = counter.Program("\n".join(encoded))
    local = [f"q{i}" for i in (17, 18, 19, 20, 21, 22, 27, 30, 34)]
    guards = ["b531", "b533", "b465", "b468", "b469"]
    for bits in product(range(2), repeat=len(local) + len(guards)):
        state = dict(zip([*local, *guards], bits, strict=True))
        a, b, c, d, e, f, g = (state[wire] for wire in local[1:-1])
        loan = a ^ c ^ d ^ g ^ ((a ^ c ^ e ^ f ^ g) & (a ^ b ^ c ^ d))
        original = {**state, PIVOT: loan, "q18": a ^ loan, "q19": b ^ loan}
        for outcome in (0, 1):
            wide_value, wide_phase = physical.execute(original, transcript=outcome)
            narrow_value, narrow_phase = narrow.execute(state, transcript=outcome)
            expected = {wire: wide_value[wire] ^ (loan if wire in direction else 0) for wire in local}
            if (any(narrow_value[wire] != want for wire, want in expected.items())
                    or wide_phase != narrow_phase or narrow_value["b534"] != outcome
                    or any(narrow_value[bit] != state[bit] for bit in guards) or narrow_value[NEW_GUARD]):
                raise ValueError("The emitted bridge changed the measurement, phase, or quotient output")
    return 1 << (len(local) + len(guards) + 1)


def run(assembly: Path, output: Path, emitted: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected bridge source or simulator")
    counter = load_counter()
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    source = assembly.read_text(encoding="ascii")
    if any(NEW_GUARD in line.split() for line in source.splitlines()):
        raise ValueError("The bridge's classical scratch overlaps the source")
    native = source.splitlines()[START - 1:MEASUREMENT]
    bridge, direction, phase = emit(native)
    cases = verify_truth(counter, native, bridge, direction)
    points = np.arange(1, MAX_X + 1, dtype=np.uint64)
    errors = decoder_errors(km, source, points, None)
    if any(errors.values()):
        raise ValueError("Bridge decoder disagrees on the full fixed-outcome input domain")
    operations = counter.Program(source).operations
    traces = classical_trace(counter, operations)
    ops, _ = km.parse(source)
    if len(ops) != len(traces):
        raise ValueError("Native parser and exact guard tape disagree")
    repaired = {"b531", "b533"}
    guards = {op[2]: traces[i].active for i, op in enumerate(ops)
              if START <= op[4] <= MEASUREMENT and op[2] in repaired}
    if guards.keys() != repaired:
        raise ValueError("The phase correction guards are missing")
    active = counter.probability(union(counter, list(guards.values())))[0]
    if active != Fraction(3, 4):
        raise ValueError("Unexpected exact cost of the guard union")

    header = [*(f"APPEND_TO_REGISTER {wire} r0" for wire in WORDS), 'REGISTER r0 "encoded"']
    emitted.write_text("\n".join([*header, *bridge]) + "\n", encoding="ascii", newline="\n")
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
        "bridge_sha256": sha256(emitted), "simulator_sha256": SIMULATOR_SHA, "declared_width": len(WORDS),
        "interval_inclusive": [START, MEASUREMENT], "exhaustive_local_cases": cases, "legal_inputs": len(points),
        "fixed_zero_outcome_entry_mismatches": errors, "measurement_destination": "b534",
        "exit_direction": sorted(direction), "phase_corrections": {guard: sorted(terms) for guard, terms in phase.items()},
        "mean_added_toffoli_like": str(active), "mean_native_toffoli_like_in_interval": "2",
        "mean_emitted_toffoli_like_in_interval": str(2 + active),
        "scope": "35-wire slice with supplied encoded operands and original HMR outcome"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("assembly", "output", "emitted"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
