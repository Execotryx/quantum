"""Screen free-cell assignment for a cache parity in live ANGLE word wires."""

import argparse
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from qcompile.chemistry.angle_order import _rank
from qcompile.io import sha256, write_json
from tools.chem_zero_angle_words import BATCH, BROT, zero_rotation_mask

ROOT = Path(__file__).resolve().parents[1]
CONTROL = "284ab474740818c1f0e0aa11437de66d06cf9b3b2f2f709732056661de13520d"


def exact_support_count(constraints: list[int], word_masks: list[int], pure_low_mask: int) -> int:
    """Count null vectors using a nonzero coefficient in every selected word."""
    variables = pure_low_mask | sum(word_masks)
    if _rank([row & variables for row in constraints]) == variables.bit_count():
        return 0
    result = 0
    for omitted in range(1 << len(word_masks)):
        live = pure_low_mask | sum(mask for i, mask in enumerate(word_masks) if not omitted & (1 << i))
        dimension = live.bit_count() - _rank([row & live for row in constraints])
        sign = -1 if omitted.bit_count() & 1 else 1
        result += sign * (1 << dimension)
    return result


def kernel(rows: list[int], variables: int) -> list[int]:
    """Return a GF(2) kernel basis with every unused coefficient fixed to zero."""
    pivots: dict[int, int] = {}
    for row in rows:
        row &= variables
        while row:
            bit = row.bit_length() - 1
            if bit not in pivots:
                pivots[bit] = row
                break
            row ^= pivots[bit]
    triangular = sorted(pivots.items())
    basis = []
    for bit in range(variables.bit_length()):
        if bit in pivots or not (variables >> bit) & 1:
            continue
        vector = 1 << bit
        for pivot, row in triangular:
            if (row & vector).bit_count() & 1:
                vector |= 1 << pivot
        basis.append(vector)
    return basis


def packet_bound(words: NDArray[np.int64], free: NDArray[np.bool_], low_bits: int) -> dict:
    """Allow an arbitrary low-only correction before testing high-only parity."""
    word_width = BATCH * BROT
    low_size = 1 << low_bits
    levels = low_size - 1
    pure_low_mask = ((1 << levels) - 1) << word_width
    rows = []
    for address, word in enumerate(words):
        low_value = address & (low_size - 1)
        onehot = (1 << (word_width + low_value - 1)) if low_value else 0
        rows.append(sum(int(value) << (j * BROT) for j, value in enumerate(word)) | onehot)
    active_masks = [
        sum(1 << j for j, flag in enumerate(flags) if not flag)
        for flags in free
    ]
    high_size = 1 + ((len(words) - 1) >> low_bits)
    high_affine = [(1 << high_size) - 1]
    high_affine.extend(
        sum(1 << h for h in range(high_size) if (h >> bit) & 1)
        for bit in range((high_size - 1).bit_length())
    )
    projections: list[int] = []
    report = []
    for support in range(1, 1 << BATCH):
        references: dict[int, int] = {}
        constraints = []
        for address, row in enumerate(rows):
            if active_masks[address] & support == support:
                constraints.append(references.setdefault(address >> low_bits, row) ^ row)
        live_words = [((1 << BROT) - 1) << (j * BROT) for j in range(BATCH) if support & (1 << j)]
        count = exact_support_count(constraints, live_words, pure_low_mask)
        if count:
            report.append({"word_support": support, "possible_parities_with_corrections": count})
            variables = pure_low_mask | sum(live_words)
            # The entire linear kernel only enlarges the projection of exact-
            # support solutions. A bucket with no constrained row is arbitrary.
            projections.extend(1 << h for h in range(high_size) if h not in references)
            projections.extend(
                sum(1 << h for h, row in references.items() if (row & vector).bit_count() & 1)
                for vector in kernel(constraints, variables)
            )
    return {
        "free_words": int(free.sum()),
        "eligible_supports": report,
        "nonlinear_high_projection_rank_upper_bound": _rank(high_affine + projections) - _rank(high_affine),
    }


def validate_method() -> None:
    addresses = np.arange(128, dtype=np.int64)
    generator = np.random.default_rng(20261210)
    words = generator.integers(0, 128, (128, BATCH), dtype=np.int64)
    free = np.zeros_like(words, dtype=np.bool_)
    # One word bit equals a nonlinear high-address product plus a nonlinear
    # low-only correction. The relaxation must keep its one-word support.
    parity = ((addresses >> 4) & (addresses >> 5) & 1) ^ (addresses % 16 == 3)
    words[:, 0] = (words[:, 0] & ~1) | parity
    planted = packet_bound(words, free, 4)
    if not any(row["word_support"] == 1 for row in planted["eligible_supports"]):
        raise ValueError("The method rejected the planted carry parity")
    if planted["nonlinear_high_projection_rank_upper_bound"] < 1:
        raise ValueError("The projection lost the planted nonlinear high product")
    if exact_support_count([0b011, 0b110], [0b001, 0b010], 0b100) != 1:
        raise ValueError("The exact-support count failed its planted null vector")


def main(factorization: Path, output: Path) -> None:
    if sha256(factorization) != CONTROL:
        raise ValueError("Unexpected v245 factorization")
    validate_method()
    with np.load(factorization, allow_pickle=False) as data:
        words, edges = data["angle_words"], data["tree_edges"]
    if words.shape != (1219, 75) or np.any((words < 0) | (words >= 128)):
        raise ValueError("Unexpected v245 angle table")
    free = zero_rotation_mask(words, edges)
    write_json(output, {
        "factorization_sha256": CONTROL,
        "driver_sha256": sha256(Path(__file__)),
        "support_propagation_sha256": sha256(ROOT / "tools/chem_zero_angle_words.py"),
        "addresses": len(words),
        "batch_words": BATCH,
        "bits_per_word": BROT,
        "scope": "single affine parity of live word bits, arbitrary exact-free cell fills and pure-low XOR correction",
        "split_results": {
            str(low_bits): [
                packet_bound(words[:, i:i + BATCH], free[:, i:i + BATCH], low_bits)
                for i in range(0, words.shape[1], BATCH)
            ]
            for low_bits in (3, 4)
        },
        "planted_controls": "pass",
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorization", type=Path)
    parser.add_argument("output", type=Path)
    main(**vars(parser.parse_args()))
