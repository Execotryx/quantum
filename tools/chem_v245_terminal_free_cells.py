"""Screen free-cell product deletion in the exact v245 terminal ANGLE loader."""

import argparse
import sys
from hashlib import sha256 as sha256_bytes
from importlib import import_module
from io import BytesIO
from pathlib import Path

import numpy as np
from chem_product_deletion import screen_terminal

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend

FACTORIZATION_SHA256 = "284ab474740818c1f0e0aa11437de66d06cf9b3b2f2f709732056661de13520d"
CIRCUIT_SHA256 = "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4"
ASSEMBLY_SHA256 = "71e01542a4fd61a39a6de03456ae7215b5296f9e7485a0b37d5751dd5753a599"
SOURCE_INPUTS = (
    "tools/chem_v245_terminal_free_cells.py",
    "tools/chem_product_deletion.py",
    "tools/chem_endpoint_products.py",
    "tools/chem_zero_angle_words.py",
    "src/qcompile/chemistry/angle_order.py",
    "src/qcompile/chemistry/representation.py",
)


def run(asset: Path, factorization: Path, inventory: Path, output: Path) -> None:
    if (sha256(asset), sha256(factorization)) != (CIRCUIT_SHA256, FACTORIZATION_SHA256):
        raise ValueError("Unexpected v245 terminal loader or factorization")
    settings = read_json(inventory)
    validate_backend(settings)
    sys.path.insert(0, settings["kickmix_root"])
    km = import_module("kickmix")
    circuit = km.Circuit.from_file(asset, format="kmb")
    if circuit.num_qubits > 128:
        raise ValueError("The v245 terminal loader exceeds its width cap")
    stream = BytesIO()
    circuit.to_file(stream, format="kmx")
    assembly = stream.getvalue()
    if sha256_bytes(assembly).hexdigest() != ASSEMBLY_SHA256:
        raise ValueError("The decoded native assembly differs from the pinned v245 slot")
    with np.load(factorization, allow_pickle=False) as data:
        words, edges = data["angle_words"], data["tree_edges"]
    if words.shape != (1219, 75) or np.any((words < 0) | (words >= 128)):
        raise ValueError("Unexpected v245 seven-bit word table")
    result = screen_terminal(assembly.decode("ascii"), words, edges)
    root = Path(__file__).resolve().parents[1]
    write_json(output, {
        **result,
        "classification": "relaxed_fixed_dictionary_terminal_gate_upper_bound",
        "original_endpoint_rows": 2 * len(words),
        "original_endpoint_value_and_clean_scratch": True,
        "candidate_phase_verified": False,
        "emitted_saving": 0,
        "declared_width": circuit.num_qubits,
        "factorization_sha256": FACTORIZATION_SHA256,
        "kmb_sha256": CIRCUIT_SHA256,
        "assembly_sha256": ASSEMBLY_SHA256,
        "metric_sha256": settings["metric_sha256"],
        "source_sha256": {path: sha256(root / path) for path in SOURCE_INPUTS},
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("asset", "factorization", "inventory", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
