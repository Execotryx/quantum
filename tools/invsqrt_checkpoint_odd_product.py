"""Verify serialized checkpoint curvature stages over every remainder."""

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
CLEAN = (29, 30, 31, 32, 33, 36, 37, 38, 39, 40)


def lane(km: Any, output: Path, inverse: bool, full: bool, low_bits: int) -> dict:
    builder = km.CircuitBuilder()
    high_bits = 10 - low_bits
    width = max(39, 31 + 2 * high_bits) if full else 39
    checkpoint = builder.create_quantum_register(width, "checkpoint")
    extension = 11 - low_bits
    padding = CLEAN[:2 * high_bits if full else extension]
    carry_wires = CLEAN[extension:extension + 2]
    low = km.array([checkpoint[wire] for wire in (*range(5, 5 + low_bits), *padding)])
    high = checkpoint[5 + low_bits:15]
    carry = km.array([checkpoint[wire] for wire in carry_wires])
    odd_dirty = checkpoint[:5] if low_bits == 5 else checkpoint[15:22]
    if full and inverse:
        add_curvature_square(builder, high, low, checkpoint[15:29], inverse=True)
    odd_product_in_place(builder, high, low[:11], carry, odd_dirty, inverse=inverse)
    if full and not inverse:
        add_curvature_square(builder, high, low, checkpoint[15:29])
    circuit = builder.finish_circuit()
    circuit.to_file(output, format="kmb")
    circuit = km.Circuit.from_file(output, format="kmb")

    h, b = np.indices((1 << high_bits, 1 << low_bits)).reshape(2, -1)
    h, b = np.repeat(h, 16), np.repeat(b, 16)
    product = (2 * h + 1) * b
    if full:
        product += (1 << low_bits) * h * h
    reserved = {*range(5, 15), *padding, *carry_wires}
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
            "low_bits": low_bits,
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
               "lanes": [lane(km, output / f"{kind}-{low_bits}-{direction}.kmb", inverse, full, low_bits)
                         for low_bits in (5, 6) for kind, full in (("odd", False), ("curvature", True))
                         for direction, inverse in (("forward", False), ("inverse", True))]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
