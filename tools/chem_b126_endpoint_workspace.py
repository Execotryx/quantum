"""Count ANGLE word wires that can be cleared by one affine encoding at both endpoints."""

import argparse
from pathlib import Path

import numpy as np

from qcompile.chemistry.representation import batch_words
from qcompile.io import sha256, write_json
from tools.chem_b126_paired_channels import BROT, SOURCE, Words
from tools.chem_endpoint_products import word_masks
from tools.invsqrt_q36_quadratic_cut import binary_relations

BATCHES = (5, 7, 10, 13, 15)
CAP = 128


def workspace(before: Words, after: Words) -> dict:
    """Use a joint basis with fixed selection wires and an affine constant."""
    rows, batch = before.shape
    address_bits = (rows - 1).bit_length()
    labels = np.tile(np.arange(rows, dtype=np.int64), 2).reshape(-1, 1)
    full = (1 << len(labels)) - 1
    selection = [full, *word_masks(labels, address_bits)]
    word_columns = word_masks(np.vstack((before, after)), BROT)
    rank, kernel = binary_relations([*selection, *word_columns])
    if any(relation.bit_length() <= len(selection) for relation in kernel):
        raise ValueError("The complete legal interval does not expose every selection direction")
    independent_word_rank = rank - len(selection)
    unused = CAP - address_bits - batch * BROT
    return {"word_bits": batch * BROT, "independent_word_rank": independent_word_rank,
            "address_bits": address_bits, "allocated_scratch_at_cap": unused,
            "affine_zero_word_coordinates": len(kernel), "peak_affine_clean_pool": unused + len(kernel),
            "example_relations": [hex(relation) for relation in kernel[:4]]}


def run(asset: Path, output: Path) -> None:
    if sha256(asset) != SOURCE:
        raise ValueError("Unexpected source B126 table")
    with np.load(asset, allow_pickle=False) as data:
        words = np.asarray(data["angle_words"], dtype=np.int64)
    cases = []
    for batch in BATCHES:
        partitions, _ = batch_words(words, batch, BROT)
        before = np.zeros_like(partitions[0])
        slots = []
        for after in partitions:
            slots.append(workspace(before, after))
            before = after
        cases.append({"batch": batch, "slots": slots,
                      "minimum_clean_pool_over_slots": min(s["peak_affine_clean_pool"] for s in slots)})
    write_json(output, {"source_sha256": SOURCE, "driver_sha256": sha256(Path(__file__)),
                        "rows": len(words), "cases": cases,
                        "scope": "both complete endpoint families at fixed selection; exact affine relations only"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
