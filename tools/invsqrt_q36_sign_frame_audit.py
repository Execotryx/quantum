"""Locate sign-complement frames in the native Q36 assembly and price their interiors."""

import argparse
import sys
from collections import Counter
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import Any

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_predicate_screen import SIMULATOR, SIMULATOR_SHA, fine_sites
from tools.invsqrt_q36_stage_profile import ASSEMBLY, SOURCE_PINS, SYED

Frame = tuple[int, int, str, tuple[str, ...]]
MIN_WIDTH = 4
MAX_INTERIOR = 320


def complement(first: Any, second: Any) -> tuple[str, str] | None:
    one, two = (second, first) if first[0] == "CX" else (first, second)
    if one[0] == "X" and two[0] == "CX" and one[1][0] == two[1][1] and one[2] is None and two[2] is None:
        return two[1][0], two[1][1]
    return None


def sign_frames(ops: list[Any]) -> list[Frame]:
    frames: list[Frame] = []
    depth = 0
    index = 0
    while index + 1 < len(ops):
        op = ops[index][0]
        if op == "PUSH_CONDITION":
            depth += 1
        elif op == "POP_CONDITION":
            depth -= 1
        first = complement(ops[index], ops[index + 1]) if not depth else None
        if first is None:
            index += 1
            continue
        start = index
        sign, target = first
        targets = {target}
        index += 2
        while index + 1 < len(ops):
            pair = complement(ops[index], ops[index + 1])
            if pair is None or pair[0] != sign or pair[1] in targets:
                break
            targets.add(pair[1])
            index += 2
        if len(targets) >= MIN_WIDTH:
            frames.append((start, index, sign, tuple(sorted(targets))))
    return frames


def matched_frames(frames: list[Frame]) -> list[tuple[Frame, Frame]]:
    matches = []
    index = 0
    while index + 1 < len(frames):
        first, second = frames[index:index + 2]
        if first[2:] == second[2:] and 0 <= second[0] - first[1] <= MAX_INTERIOR:
            matches.append((first, second))
            index += 2
        else:
            index += 1
    return matches


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q36 assembly or text parser")
    if any(sha256(SYED / path) != digest for path, digest in SOURCE_PINS.items()):
        raise ValueError("Unexpected exact guard counter sources")
    sys.path[:0] = [str(SIMULATOR.parent), str(SYED / "engine"), str(SYED / "tests"), str(Path(__file__).parent)]
    km = import_module("kmsim")
    guard_counter = import_module("fourier_resource_expectation")
    majority = import_module("invsqrt_incumbent_rows")
    text = assembly.read_text(encoding="ascii")
    ops, _ = km.parse(text)
    charge = guard_counter.exact_expectation(text, include_gates=True)
    fine = fine_sites(ops)
    lines = [gate["instruction"] for gate in charge["charged_gates"] if gate["category"] == "generic_rotations"]
    if lines != fine:
        raise ValueError("The guard counter and native parser index the rotations differently")
    gates = {gate["instruction"]: Fraction(gate["probability"]) for gate in charge["charged_gates"]
             if gate["category"] == "toffoli_like"}
    native_lines = text.splitlines()
    majority_counts: Counter[str] = Counter()
    depth = 0
    for index, (kind, _, guard, _, line) in enumerate(ops):
        if kind == "PUSH_CONDITION":
            depth += 1
        elif kind == "POP_CONDITION":
            depth -= 1
        elif not depth and guard is None and kind == "CX" and majority.majority(native_lines, line - 1):
            stage = "prefix" if index < fine[0] else "return" if index > fine[-1] else "phase"
            majority_counts[stage] += 1
    frames = sign_frames(ops)
    rows = []
    counts: Counter[str] = Counter()
    totals: dict[str, Fraction] = {}
    proxy_excess = Fraction(0)
    for first, second in matched_frames(frames):
        mean = sum((gates.get(i, Fraction(0)) for i in range(first[1], second[0])), start=Fraction(0))
        stage = "prefix" if second[1] <= fine[0] else "return" if first[0] > fine[-1] else "phase"
        width = len(first[3])
        excess = max(Fraction(0), mean - (width - 1))
        proxy_excess += excess
        counts[stage] += 1
        totals[stage] = totals.get(stage, Fraction(0)) + mean
        rows.append({"lines": [ops[first[0]][4], ops[second[1] - 1][4]], "stage": stage,
                     "sign": first[2], "targets": list(first[3]), "mean_toffoli_like": str(mean),
                     "excess_over_width_minus_one_proxy": str(excess)})
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
                        "parser_sha256": SIMULATOR_SHA, "vendor_source_pins": SOURCE_PINS,
                        "majority_matcher_sha256": sha256(Path(__file__).with_name("invsqrt_incumbent_rows.py")),
                        "majority_cells_by_stage": dict(majority_counts),
                        "min_width": MIN_WIDTH, "max_interior_instructions": MAX_INTERIOR,
                        "scope": "syntactically identical complement frames around disjoint local windows",
                        "frames": len(frames), "matched_windows": len(rows), "counts_by_stage": dict(counts),
                        "mean_charged_gates_by_stage": {key: str(value) for key, value in totals.items()},
                        "mean_charged_gates_inside_frames": str(sum(totals.values())),
                        "mean_charged_gates_outside_frames": str(sum(gates.values()) - sum(totals.values())),
                        "positive_excess_over_plain_adder_proxy": str(proxy_excess), "windows": rows})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
