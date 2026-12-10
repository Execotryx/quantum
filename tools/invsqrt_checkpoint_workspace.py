"""Find exact CNOT and single-product scratch loans at the divider checkpoint."""

import argparse
from collections.abc import Callable
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
from pathlib import Path

import numpy as np
from invsqrt_checkpoint_phase import CUT
from invsqrt_phase_margin import CONTROL, MAX_X, SIMULATOR, verify_rotation_prefix

from qcompile.io import sha256, write_json


def affine_reducer(columns: list[int], shots: int) -> tuple[int, list[dict], Callable[[int], tuple[int, int]]]:
    constant = len(columns)
    active = tuple(wire for wire, column in enumerate(columns) if column)
    ones = (1 << shots) - 1
    basis: dict[int, tuple[int, int]] = {shots - 1: (ones, 1 << constant)}

    def reduce(value: int) -> tuple[int, int]:
        expression = 0
        while value:
            pivot = basis.get(value.bit_length() - 1)
            if pivot is None:
                break
            pivot_value, pivot_expression = pivot
            value ^= pivot_value
            expression ^= pivot_expression
        return value, expression

    affine = []
    for wire in active:
        value, expression = reduce(columns[wire])
        if value:
            basis[value.bit_length() - 1] = (value, expression | (1 << wire))
        else:
            support = [index for index in active if expression & (1 << index)]
            affine.append({"target": wire, "xor_wires": support, "invert": bool(expression >> constant)})
    return len(basis) - 1, affine, reduce


def clearable(columns: list[int], shots: int, sample: list[int] | None = None, sample_shots: int = 0) -> dict:
    """Find raw or two-wire parity controls, then prove each loan on all inputs."""
    active = tuple(wire for wire, column in enumerate(columns) if column)
    rank, affine, reduce = affine_reducer(columns, shots)
    controls: list[tuple[int, ...]] = [(wire,) for wire in active]
    if sample is not None:
        controls.extend(combinations(active, 2))
        _, _, sample_reduce = affine_reducer(sample, sample_shots)
        sample_controls = [sample[c[0]] if len(c) == 1 else sample[c[0]] ^ sample[c[1]] for c in controls]
    else:
        sample_reduce = None
        sample_controls = []

    def value(control: tuple[int, ...]) -> int:
        return columns[control[0]] if len(control) == 1 else columns[control[0]] ^ columns[control[1]]

    loans = []
    plain = expanded = sample_survivors = 0
    for (i, left), (j, right) in combinations(enumerate(controls), 2):
        raw_pair = len(left) == len(right) == 1
        plain += raw_pair
        expanded += not raw_pair
        if not raw_pair and sample_reduce is not None:
            if sample_reduce(sample_controls[i] & sample_controls[j])[0]:
                continue
            sample_survivors += 1
        residual, expression = reduce(value(left) & value(right))
        if residual:
            continue
        support = [wire for wire in active if expression & (1 << wire)]
        for target in support:
            if target not in left and target not in right:
                loans.append({"target": target, "product_controls": [left, right],
                              "xor_wires": [wire for wire in support if wire != target],
                              "invert": bool(expression >> len(columns))})
    return {"clean_wires": [wire for wire, column in enumerate(columns) if not column],
            "affine_rank": rank, "affine_loans": affine, "single_product_loans": loans,
            "raw_control_pairs": plain, "parity_control_pairs": expanded, "parity_sample_survivors": sample_survivors}


def run(assembly: Path, simulator: Path, output: Path) -> None:
    if sha256(assembly) != CONTROL or sha256(simulator) != SIMULATOR:
        raise ValueError("Unexpected checkpoint assembly or simulator")
    spec = spec_from_file_location("checkpoint_workspace_simulator", simulator)
    if spec is None or spec.loader is None:
        raise ValueError("Unavailable checkpoint simulator")
    km = module_from_spec(spec)
    spec.loader.exec_module(km)
    ops, register = km.parse_kmx(assembly)
    verify_rotation_prefix(ops, {CUT})
    prefix = [op for op in ops if op.line <= CUT]
    zero = km.Sim(39, "zero")
    zero.load_x(register)
    zero.run(prefix)
    randomized = km.Sim(39, "rand", seed=37109)
    randomized.load_x(register)
    randomized.run(prefix)
    indices = np.sort(np.r_[np.arange(64), np.random.default_rng(CUT).choice(MAX_X - 64, 1024, replace=False) + 64])
    columns = []
    sample = []
    for left, right in zip(zero.Q, randomized.Q, strict=True):
        bits = km.unpack(left)[:MAX_X]
        if not np.array_equal(bits, km.unpack(right)[:MAX_X]):
            raise ValueError("Checkpoint values differ with measurement outcomes")
        columns.append(int.from_bytes(np.packbits(bits, bitorder="little").tobytes(), "little"))
        sample.append(int.from_bytes(np.packbits(bits[indices], bitorder="little").tobytes(), "little"))
    write_json(output, {"scope": "exact wire values, two outcomes per legal input; standalone scratch identities",
                        "legal_inputs": MAX_X, "random_measurement_seed": 37109, "cut": CUT,
                        "assembly_sha256": CONTROL, "simulator_sha256": SIMULATOR,
                        "driver_sha256": sha256(Path(__file__)), "parity_prefilter_inputs": len(indices),
                        **clearable(columns, MAX_X, sample, len(indices))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "simulator", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
