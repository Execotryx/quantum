"""Verify serialized checkpoint curvature stages over every five-bit input pair."""

import argparse
import sys
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.invsqrt.checkpoint_emit import add_curvature_square, odd_product_in_place
from qcompile.io import sha256, write_json

KICKMIX_SHA256 = "c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
SEED = 35101
EXTENSION = (29, 30, 31, 32, 33, 36)
CARRY = (37, 38)


def lane(km: Any, output: Path, inverse: bool, full: bool) -> dict:
    builder = km.CircuitBuilder()
    width = 41 if full else 39
    checkpoint = builder.create_quantum_register(width, "checkpoint")
    padding = (*EXTENSION, *CARRY, 39, 40) if full else EXTENSION
    low = km.array([checkpoint[wire] for wire in (*range(5, 10), *padding)])
    high = checkpoint[10:15]
    carry = km.array([checkpoint[wire] for wire in CARRY])
    if full and inverse:
        add_curvature_square(builder, high, low, checkpoint[15:29], inverse=True)
    odd_product_in_place(builder, high, low[:11], carry, checkpoint[:5], inverse=inverse)
    if full and not inverse:
        add_curvature_square(builder, high, low, checkpoint[15:29])
    circuit = builder.finish_circuit()
    circuit.to_file(output, format="kmb")
    circuit = km.Circuit.from_file(output, format="kmb")

    h, b = np.indices((32, 32)).reshape(2, -1)
    h, b = np.repeat(h, 16), np.repeat(b, 16)
    product = (2 * h + 1) * b
    if full:
        product += 32 * h * h
    reserved = {*range(5, 15), *padding, *CARRY}
    other = km.array([checkpoint[wire] for wire in range(width) if wire not in reserved])
    spectator = np.random.default_rng(SEED).integers(0, 1 << len(other), size=len(b))
    spectator[0::16] = 0
    spectator[1::16] = (1 << len(other)) - 1
    supplied, expected = (product, b) if inverse else (b, product)
    sim = km.Simulator(batch_size=len(b), seed=SEED + int(inverse), counting_operations=True)
    sim.use_same_registers_as(circuit)

    def bits(values: np.ndarray, width: int) -> np.ndarray:
        return ((values >> np.arange(width)[:, None]) & 1).astype(bool)

    for register, values in ((low, supplied), (high, h), (other, spectator)):
        sim.write_across_shots(register, bits(values, len(register)))
    sim.do(circuit)
    for register, values in ((low, expected), (high, h), (other, spectator)):
        np.testing.assert_array_equal(sim.read_across_shots(register), bits(values, len(register)))
    if ((inverse or not full) and sim.read_across_shots(carry).any()) or sim.read_phase_flipped_across_shots().any():
        raise ValueError("Carry or phase was not restored")
    return {"kind": "unbiased_curvature" if full else "odd_product",
            "inverse": inverse, "qubits": circuit.num_qubits, "fixtures": len(b), "kmb_sha256": sha256(output),
            "static_toffoli_like": int(circuit.operation_statistics().num_toffoli_like),
            "static_fine_rotations": int(circuit.operation_statistics().num_z_pow(min_clifford_hierarchy_level=4)),
            "executed_toffoli_like_mean": sim.operation_statistics().num_toffoli_like / len(b)}


def run(native: Path, output: Path) -> None:
    if sha256(native) != KICKMIX_SHA256:
        raise ValueError("Unexpected native verifier binary")
    sys.path.insert(0, str(native.resolve().parent))
    km = import_module("kickmix")
    if km.__file__ is None or Path(km.__file__).resolve() != native.resolve():
        raise ValueError("Unexpected imported native verifier")
    output.mkdir(parents=True, exist_ok=False)
    sources = Path(__file__).resolve().parents[1] / "src/qcompile/invsqrt"
    write_json(output / "result.json", {"scope": "in-place curvature arithmetic with supplied checkpoint registers",
               "kickmix_sha256": KICKMIX_SHA256, "driver_sha256": sha256(Path(__file__)), "seed": SEED,
               "emitter_sha256": sha256(sources / "checkpoint_emit.py"),
               "adder_sha256": sha256(sources / "rounded_product.py"),
               "lanes": [lane(km, output / f"{kind}-{direction}.kmb", inverse, full)
                         for kind, full in (("odd", False), ("curvature", True))
                         for direction, inverse in (("forward", False), ("inverse", True))]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
