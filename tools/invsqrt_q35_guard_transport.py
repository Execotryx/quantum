"""Screen the guarded Q35 return phases in the two retained-bit encodings."""

import argparse
import sys
from functools import reduce
from importlib import import_module
from itertools import combinations
from operator import and_, xor
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_predicate_screen import ASSEMBLY, MAX_X, SIMULATOR, SIMULATOR_SHA, ZeroOutcomes
from tools.invsqrt_q36_quadratic_cut import binary_relations

CUT = 12117
SEED = 35882
SAMPLE = 8192
MAX_REFINEMENTS = 4
COUNTEREXAMPLES = 32
Words = NDArray[np.uint64]
SURVIVORS = tuple(f"q{i}" for i in range(35) if i not in (19, 20, 30))


def encoded_planes(physical: dict[str, int]) -> dict[str, int]:
    t = physical["q35"]
    planes = {**physical, **{f"q{i}": physical[f"q{i}"] ^ t for i in (20, 21, 22)}}
    a = planes["q17"] ^ planes["q27"] ^ planes["q21"]
    p, u, v = planes["q19"], planes["q20"], planes["q22"]
    q17, q18, q20, q21, q27 = (physical[f"q{i}"] for i in (17, 18, 20, 21, 27))
    sign_535 = p ^ q18 ^ q21 ^ q27 ^ (q17 & q21) ^ (q21 & q27) ^ (q20 & q21)
    return {**planes, "t": t, "h1": p ^ (u & (v ^ planes["q27"])),
            "h2": u ^ (p & (planes["q18"] ^ planes["q21"] ^ planes["q27"])),
            "diagonal_delta": t & (a ^ u), "diagonal_slope": t & a,
            "phase_535_without_constant": sign_535, "phase_536_without_constant": q20,
            "phase_pair_xor": sign_535 ^ q20}


def pack_planes(words: Words) -> dict[str, int]:
    return {f"q{i}": int.from_bytes(np.packbits((words >> np.uint64(i)) & np.uint64(1),
                                               bitorder="little").tobytes(), "little") for i in range(36)}


def fit_phase(labels: tuple[str, ...], degree: int, sample: dict[str, int], sample_ones: int,
              full: dict[str, int], full_ones: int, target: str) -> dict[str, Any]:
    terms = [term for n in range(degree + 1) for term in combinations(labels, n)]
    columns = [reduce(and_, (sample[label] for label in term), sample_ones) for term in terms]
    rank, kernel = binary_relations([*columns, sample[target]])
    relation = next((value for value in kernel if value >> len(columns)), None)
    record: dict[str, Any] = {"coordinates": labels, "degree": degree, "target": target,
                              "columns": len(columns), "augmented_sample_rank": rank,
                              "sample_expression_exists": relation is not None}
    if relation is not None:
        solution = [term for i, term in enumerate(terms) if relation >> i & 1]
        replay = reduce(xor, (reduce(and_, (full[label] for label in term), full_ones)
                              for term in solution), full[target])
        record.update(expression=solution, full_domain_mismatches=replay.bit_count())
        counterexamples = []
        while replay and len(counterexamples) < COUNTEREXAMPLES:
            bit = replay & -replay
            counterexamples.append(bit.bit_length())
            replay ^= bit
        record["counterexample_inputs"] = counterexamples
    return record


def refine_phase(labels: tuple[str, ...], degree: int, words: Words, chosen: NDArray[np.int64],
                 sample: dict[str, int], full: dict[str, int], full_ones: int, target: str) -> dict[str, Any]:
    history = []
    record = fit_phase(labels, degree, sample, (1 << len(chosen)) - 1, full, full_ones, target)
    while record.get("full_domain_mismatches") and len(history) < MAX_REFINEMENTS:
        history.append({"sample_inputs": len(chosen), "full_domain_mismatches": record["full_domain_mismatches"],
                        "added_inputs": record["counterexample_inputs"]})
        chosen = np.unique(np.concatenate((chosen, record["counterexample_inputs"])))
        sample = encoded_planes(pack_planes(words[chosen - 1]))
        record = fit_phase(labels, degree, sample, (1 << len(chosen)) - 1, full, full_ones, target)
    return {**record, "sample_inputs": len(chosen), "refinements": history}


def max_classes(keys: Words, code: Words, code_bits: int) -> dict[str, int]:
    distinct_pairs = np.unique((keys << np.uint64(code_bits)) | code)
    _, counts = np.unique(distinct_pairs >> np.uint64(code_bits), return_counts=True)
    return {"max_classes_per_key": int(counts.max()), "keys_requiring_more_than_one_bit":
            int(np.count_nonzero(counts > 2)), "keys_with_conflicting_classes": int(np.count_nonzero(counts > 1))}


def unpack_plane(bits: int, storage_bytes: int, size: int) -> NDArray[np.uint8]:
    return np.unpackbits(np.frombuffer(bits.to_bytes(storage_bytes, "little"), dtype=np.uint8),
                         count=size, bitorder="little")


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected Q36 assembly or bit-sliced simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    km = import_module("kmsim")
    ops, registers = km.parse(assembly.read_text(encoding="ascii"))
    cut = next(i for i, op in enumerate(ops) if op[4] == CUT)
    if ops[cut][:3] != ("HMR", ("q19", "b535"), None):
        raise ValueError("The first measurement landmark changed")
    points = np.arange(1, MAX_X + 1, dtype=np.uint64)
    sim = km.Sim(ops, registers["x"], xs=points)
    sim.rng = ZeroOutcomes()
    sim.run(stop=cut)
    if sim.get("q30").any():
        raise ValueError("The proposed retained bit must start clean")
    wires = [f"q{i}" for i in range(36)]
    full = encoded_planes({wire: int.from_bytes(sim.get(wire).tobytes(), "little") for wire in wires})
    full_ones = int.from_bytes(sim.ones.tobytes(), "little")
    words = sim.value(wires)
    rng = np.random.default_rng(SEED)
    directed = [(1 << bit) + delta for bit in range(22) for delta in (-1, 0, 1)]
    chosen = np.unique(np.concatenate((rng.integers(1, MAX_X + 1, SAMPLE), directed)))
    chosen = chosen[(chosen >= 1) & (chosen <= MAX_X)]
    sample = encoded_planes(pack_planes(words[chosen - 1]))

    fits = {}
    for shadow in ("h1", "h2"):
        # A degree-d XOR into the second measured bit and an equal-degree
        # guarded phase after both resets sum to a degree-d function on (z, q19, h).
        late = (*SURVIVORS, shadow)
        cases = {"intervening_guard": ((*SURVIVORS, "q20", shadow), "diagonal_delta"),
                 "intervening_guard_deferred_slope": ((*SURVIVORS, "q20", shadow), "diagonal_slope"),
                 "second_guard_with_pre_reset_xor": ((*SURVIVORS, "q19", shadow), "t"),
                 **{target: (late, target) for target in
                    ("phase_535_without_constant", "phase_536_without_constant", "phase_pair_xor")}}
        fits[shadow] = {name: [refine_phase(labels, degree, words, chosen, sample, full, full_ones, target)
                               for degree in (2, 3)] for name, (labels, target) in cases.items()}

    t = words >> np.uint64(35)
    z = (words ^ (t * np.uint64(0x800700000))) & np.uint64(sum(1 << int(w[1:]) for w in SURVIVORS))
    phase_535, phase_536 = (unpack_plane(full[target], sim.W * 8, len(points)).astype(np.uint64)
                            for target in ("phase_535_without_constant", "phase_536_without_constant"))
    code = (phase_535 << np.uint64(1)) | phase_536
    classes = {"both_original_phases": max_classes(z, code, 2),
               "both_original_phases_and_q35": max_classes(z, (code << np.uint64(1)) | t, 3)}
    for shadow in ("h1", "h2"):
        bits = unpack_plane(full[shadow], sim.W * 8, len(points))
        classes[f"both_original_phases_and_q35_with_{shadow}"] = max_classes(
            (z << np.uint64(1)) | bits, (code << np.uint64(1)) | t, 3)
    write_json(output, {"assembly_sha256": ASSEMBLY, "simulator_sha256": SIMULATOR_SHA,
                        "driver_sha256": sha256(Path(__file__)), "entry_line": CUT, "legal_inputs": MAX_X,
                        "seed": SEED, "sample_inputs": len(chosen), "fits": fits, "deferred_classes": classes,
                        "maximum_refinements_per_fit": MAX_REFINEMENTS, "counterexamples_per_refinement": COUNTEREXAMPLES,
                        "scope": "fixed earlier HMR outcomes, original b535/b536 phase functions at entry"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
