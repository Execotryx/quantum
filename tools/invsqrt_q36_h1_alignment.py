"""Read-only Q36 correction boundary alignment with the m7 family-C model."""

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.io import sha256
from tools.invsqrt_q36_predicate_screen import SIMULATOR, SIMULATOR_SHA, ZeroOutcomes, fine_sites
from tools.invsqrt_q36_stage_profile import ASSEMBLY, SOURCE_PINS, SYED

BASE = Path("runs/aggregate34/intake/thembones-v2/invsqrt")
ASSEMBLY_PATH = Path("runs/aggregate36-public-v245/invsqrt/19ac00a3612d.kmx")
MODEL_PATHS = ("tools/r57_inv_arch2_model.py", "tools/r54_inv_tail_dc.py", "tools/r37_inv_40_model.py",
               "src_dq18c/invsqrt_fc_g8.py", "src_dq18c/invsqrt_fc_gen.py")
MAX_X = 3_133_452
SAMPLE_N = 8192
SEED = 42


def input_data(full: bool) -> np.ndarray:
    if full:
        return np.arange(1, MAX_X + 1, dtype=np.uint64)
    points = np.random.default_rng(SEED).integers(1, MAX_X + 1, SAMPLE_N)
    return np.unique(np.concatenate((np.arange(1, 257), points))).astype(np.uint64)


def charge_windows(ops: list[Any], charge: dict[str, Any]) -> dict[str, Any]:
    first, last = (ops[index][4] for index in (fine_sites(ops)[0], fine_sites(ops)[-1]))
    stops = [first, last + 1, 23_333, 23_814, 23_815, 1 << 30]
    bounds = [(6477, first), *zip(stops[:-1], stops[1:])]
    output = []
    for start, stop in bounds:
        sums: dict[str, Fraction] = {}
        for gate in charge["charged_gates"]:
            kind, _, _, _, ln = ops[gate["instruction"]]
            if start <= ln < stop:
                key = f'{gate["category"]}:{kind}'
                sums[key] = sums.get(key, Fraction(0)) + Fraction(gate["probability"])
        output.append({"native_lines_half_open": [start, stop if stop != 1 << 30 else None],
                       "mean_by_opcode": {kind: str(value) for kind, value in sorted(sums.items())}})
    return {"fine_rotation_native_lines": [ops[index][4] for index in fine_sites(ops)], "windows": output}


def run(full: bool, output: Path, seed: int | None) -> None:
    from importlib import import_module

    if sha256(ASSEMBLY_PATH) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Pinned Q36 assembly or simulator changed")
    if any(sha256(SYED / path) != digest for path, digest in SOURCE_PINS.items()):
        raise ValueError("Pinned expectation sources changed")
    sys.argv[1:] = [str(BASE / "src_dq18c")]
    sys.path[:0] = [str(SIMULATOR.parent), str(BASE / "src_dq18c"), str(BASE / "tools"), str(SYED / "engine"),
                   str(SYED / "tests")]
    km = import_module("kmsim")
    model = import_module("r57_inv_arch2_model")
    counter = import_module("fourier_resource_expectation")
    points = input_data(full)
    model._X["x"] = points.astype(np.int64)
    _, exponent, divisor, delta, correction = model.chain_y({"m": 7})
    ref = {f"k[{bit}]": (exponent >> bit) & 1 for bit in range(3)}
    ref.update({f"d[{bit}]": (divisor >> bit) & 1 for bit in range(1, 8)})
    ref.update({"delta > 0": delta > 0, "y[19]": (correction >> 19) & 1, "y[18]": (correction >> 18) & 1})
    plane = {name: int.from_bytes(np.packbits(values, bitorder="little").tobytes(), "little")
             for name, values in ref.items()}
    direct = {"k[0]": "q32", "k[1]": "q33", "k[2]": "q28", **{f"d[{i}]": f"q{14+i}" for i in range(1, 8)},
              "delta > 0": "q26", "y[19]": "q26", "y[18]": "q14"}
    text = ASSEMBLY_PATH.read_text(encoding="ascii")
    ops, regs = km.parse(text)
    wires = km.quantum_wires(ops)
    mask = (1 << len(points)) - 1
    result = {}
    paired_states: dict[int, dict[str, int]] = {}
    cuts = {6477, 6478, 6506, 6660, 6950, 7032, 11644, 23200, 23332, 23790, 23814, 23815}

    def snapshot(index: int, state: Any) -> None:
        line = ops[index][4]
        if line not in cuts:
            return
        physical = {wire: int.from_bytes(state.get(wire).tobytes(), "little") & mask for wire in wires}
        if line in {6477, 6478, 23814, 23815}:
            paired_states[line] = physical
        result[line] = {}
        for role, expected in plane.items():
            differences = [(wire, (value ^ expected).bit_count()) for wire, value in physical.items()]
            direct_errors = (physical[direct[role]] ^ expected).bit_count()
            result[line][role] = {"tested_physical_wire": direct[role], "mismatches": direct_errors,
                                  "exact_aliases": [wire if mismatches == 0 else f"~{wire}"
                                                    for wire, mismatches in differences
                                                    if mismatches in (0, len(points))]}

    sim = km.Sim(ops, regs["x"], xs=points, seed=seed or 0)
    if seed is None:
        sim.rng = ZeroOutcomes()
    sim.run(before=snapshot)
    assert set(result) == cuts
    scratch = [wire for wire in wires if wire not in regs["x"]]
    assert np.array_equal(sim.value(regs["x"]), points) and not sim.value(scratch).any()
    pairs = ((6477, 23815), (6478, 23814))
    same_bank_errors = {
        f"{begin}-{end}": {wire: (paired_states[begin][wire] ^ paired_states[end][wire]).bit_count()
                             for wire in wires}
        for begin, end in pairs
    }
    record = {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA, "driver_sha256": sha256(Path(__file__)),
              "model_sources": {path: sha256(BASE / path) for path in MODEL_PATHS},
              "guard_counter_sources": SOURCE_PINS, "legal_domain": [1, MAX_X], "point_count": len(points),
              "sample_seed": SEED if not full else None, "measurement_seed": seed,
              "scope": "value identities at instruction entry before the named physical one-based KMX line",
              "model_qualification": "m7 default integer reference, no claim of bitwise identity of the complete words",
              "final_input_and_scratch_check": True, "planes_by_native_line": result,
              "paired_line_wire_mismatches": same_bank_errors,
              **charge_windows(ops, counter.exact_expectation(text, include_gates=True))}
    output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--measurement-seed", type=int, default=None)
    args = parser.parse_args()
    run(args.full, args.output, args.measurement_seed)
