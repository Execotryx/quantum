"""Bound phase-only inverse-square-root changes on the public Q36 arithmetic."""

import argparse
import math
import sys
from collections import Counter
from fractions import Fraction
from importlib import import_module
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend

CONTROL = "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1"
VARIANT = "1e3077c34b0888390dbaeff60eda4748d7e47a14359cff04137bda3495743019"
SHOTS = 1 << 20
BATCH = 4096
INPUT_SEED = 35107
MEASUREMENT_SEED = 35111
BUDGET = 56000
CHARGED = {b"CCX", b"CCZ", b"CSWAP"}
OPERATIONS = CHARGED | {b"X", b"CX", b"SWAP", b"Z", b"CZ", b"Z_POW", b"NEG", b"HMR",
                        b"BIT_INVERT", b"PUSH_CONDITION", b"POP_CONDITION", b"REGISTER", b"APPEND_TO_REGISTER"}


def native_lines(circuit: Any) -> list[bytes]:
    stream = BytesIO()
    circuit.to_file(stream, format="kmx")
    return stream.getvalue().splitlines()


def price_inputs(lines: list[bytes], api: Any) -> tuple[Counter[str], int]:
    rotations: Counter[str] = Counter()
    unconditional = 0
    depth = 0
    for line in lines:
        op, _, operands = line.partition(b" ")
        if not op:
            continue
        if op not in OPERATIONS:
            raise ValueError(f"Unsupported native operation {op!r}")
        guarded = depth > 0 or b" if " in operands
        if op == b"PUSH_CONDITION":
            depth += 1
        elif op == b"POP_CONDITION":
            depth -= 1
        elif op in CHARGED and not guarded:
            unconditional += 1
        elif op == b"Z_POW":
            _, half_turns = operands.partition(b" if ")[0].split()
            kind = api.z_pow_class(Fraction(half_turns.decode("ascii")))
            if kind == "rotation" and guarded:
                raise ValueError("The fine rotation is not on every shot")
            rotations[kind] += 1
        if depth < 0:
            raise ValueError("Native guard stack underflow")
    if depth:
        raise ValueError("Native guard stack left open")
    return rotations, unconditional


def sample(km: Any, api: Any, circuit: Any, spec: Any, target: np.ndarray, tolerance: np.ndarray) -> tuple[int, int]:
    register, scratch = api.validate_registers(circuit, spec)
    sim = km.Simulator(batch_size=BATCH, counting_operations=True, seed=MEASUREMENT_SEED)
    sim.use_same_registers_as(circuit)
    rng = np.random.default_rng(INPUT_SEED)
    margin = 1 << 64
    for _ in range(SHOTS // BATCH):
        points = rng.integers(1, spec.max_x + 1, size=BATCH, dtype=np.uint64)
        sim.clear_for_shot()
        sim.write_across_shots(register, api.to_bits(points, spec.width))
        sim.do(circuit)
        if (not np.array_equal(api.from_bits(sim.read_across_shots(register)), points)
                or sim.read_across_shots(scratch).any()):
            raise ValueError("Sampled input or scratch failed restoration")
        phase = np.fromiter((api.half_turns_to_units(sim.read_shot_phase(i)) for i in range(BATCH)),
                            dtype=np.uint64, count=BATCH)
        used = np.abs((phase - target[points - 1]).view(np.int64)).view(np.uint64)
        allowed = tolerance[points - 1]
        if np.any(used > allowed):
            raise ValueError("Sampled phase exceeds the official tolerance")
        margin = min(margin, int((allowed - used).min()))
    return int(sim.operation_statistics().num_toffoli_like), margin


def run(control: Path, variant: Path, backend: Path, output: Path) -> None:
    if sha256(control) != CONTROL or sha256(variant) != VARIANT:
        raise ValueError("Unexpected v245 inverse-square-root members")
    config = read_json(backend)
    validate_backend(config)
    sys.path[:0] = [config["kickmix_root"], config["verifiers_root"]]
    km = import_module("kickmix")
    api = import_module("invsqrt.verify_submission_invsqrt")
    original = km.Circuit.from_file(control, format="kmb")
    republished = km.Circuit.from_file(variant, format="kmb")
    lines, alternate = native_lines(original), native_lines(republished)
    differences = []
    for index, (left, right) in enumerate(zip(lines, alternate, strict=True), 1):
        if left != right:
            a, b = left.split(maxsplit=3), right.split(maxsplit=3)
            if a[0] != b"Z_POW" or a[:2] != b[:2] or a[3:] != b[3:]:
                raise ValueError("The members differ outside their phase coefficients")
            differences.append(index)
    rotations, minimum_arithmetic = price_inputs(lines, api)
    if price_inputs(alternate, api) != (rotations, minimum_arithmetic):
        raise ValueError("The compared native phase or arithmetic inventory differs")

    spec = api.ProblemSpecInvSqrt.for_n_p(10)
    target, tolerance = api.reference_values(spec, np.arange(1, spec.max_x + 1, dtype=np.uint64))
    distances = target - np.roll(target, -1)
    radii = tolerance + np.roll(tolerance, -1)
    if int(target[0]) != 0 or np.any(target[1:-1] <= target[2:]) or np.any(distances <= radii):
        raise ValueError("The complete legal phase intervals have not been separated on the circle")
    minimum_rotations = ((spec.max_x + 7) // 8 - 1).bit_length()
    arithmetic_total, sample_margin = sample(km, api, original, spec, target, tolerance)
    maximum_arithmetic = int(original.operation_statistics().num_toffoli_like)
    mean = arithmetic_total / SHOTS
    # One-sided Hoeffding bound for the uniform input and measurement ensemble.
    radius = (maximum_arithmetic - minimum_arithmetic) * math.sqrt(32 * math.log(2) / (2 * SHOTS))
    lower = max(minimum_arithmetic, mean - radius)
    max_margin = int(tolerance.min()) / 2**64

    def equivalence(fine: int) -> float:
        return fine * api.rotation_t_count(math.pi * max_margin / fine) / api.T_PER_TOFFOLI

    width = original.num_qubits
    write_json(output, {"control_sha256": CONTROL, "variant_sha256": VARIANT, "width": width,
                        "driver_sha256": sha256(Path(__file__)), "phase_only_difference_lines": differences,
                        "native_z_pow_classes": dict(rotations), "stage_budget": BUDGET,
                        "legal_inputs": spec.max_x, "min_circular_interval_separation_phase64": int((distances - radii).min()),
                        "minimum_unconditional_fine_rotations": minimum_rotations, "max_margin_turns": max_margin,
                        "sample_shots": SHOTS, "seeds": [INPUT_SEED, MEASUREMENT_SEED],
                        "sample_phase_margin_phase64": sample_margin, "sample_arithmetic_total": arithmetic_total,
                        "static_arithmetic_range": [minimum_arithmetic, maximum_arithmetic],
                        "mean_arithmetic_lower_at_tail_2p_minus_32": lower,
                        "budget_arithmetic_ceiling_with_minimum_rotations": BUDGET / width - equivalence(minimum_rotations),
                        "minimum_rotation_cost_floor_at_mean_lower": width * (lower + equivalence(minimum_rotations)),
                        "current_rotation_cost_floor_at_mean_lower": width * (lower + equivalence(rotations["rotation"]))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("control", "variant", "backend", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
