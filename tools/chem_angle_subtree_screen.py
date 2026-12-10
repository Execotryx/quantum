"""Measure whole ANGLE packets that can ignore address bits or collapse a subtree."""

import argparse
from pathlib import Path

import numpy as np

from qcompile.chemistry.representation import batch_words
from qcompile.io import sha256, write_json
from tools.chem_b126_fold_address import fold_table
from tools.chem_b126_paired_channels import BROT, SOURCE, Words
from tools.chem_v245_packet_order import FACTOR

PACKETS = (5, 7, 10, 13, 15)


def decision_nodes(values: Words, points: Words, order: tuple[int, ...], step: int = 0) -> int:
    """Count productive splits for a prefix tree whose unused addresses are free."""
    if len(points) <= 1 or np.all(values == values[0]):
        return 0
    ones = points >> order[step] & 1 != 0
    if not ones.any() or ones.all():
        return decision_nodes(values, points, order, step + 1)
    return 1 + decision_nodes(values[~ones], points[~ones], order, step + 1) + decision_nodes(
        values[ones], points[ones], order, step + 1)


def profile(words: Words) -> list[dict]:
    reachable = np.flatnonzero(words[:, 0] >= 0)
    width = (len(words) - 1).bit_length()
    membership = np.zeros(1 << width, dtype=bool)
    membership[reachable] = True
    orders = (tuple(range(width)), tuple(reversed(range(width))))
    results = []
    for batch in PACKETS:
        _, deltas = batch_words(np.maximum(words, 0), batch, BROT)
        slots = []
        for delta in deltas:
            pairs = []
            values = delta[reachable]
            for bit in range(width):
                partner = reachable ^ (1 << bit)
                left = membership[partner] & (reachable < partner)
                witness = int(np.count_nonzero(np.any(delta[reachable[left]] != delta[partner[left]], axis=1)))
                pairs.append({"bit": bit, "reachable_pairs": int(left.sum()), "delta_disagreements": witness})
            slots.append({"constant": bool(np.all(values == values[0])), "neighbor_pairs": pairs,
                          "productive_splits_low_first": decision_nodes(values, reachable, orders[0]),
                          "productive_splits_high_first": decision_nodes(values, reachable, orders[1])})
        results.append({"batch": batch, "slots": slots,
                        "productive_splits_low_first": sum(row["productive_splits_low_first"] for row in slots),
                        "productive_splits_high_first": sum(row["productive_splits_high_first"] for row in slots)})
    return results


def run(reference: Path, paired: Path, output: Path) -> None:
    if sha256(reference) != FACTOR or sha256(paired) != SOURCE:
        raise ValueError("Unexpected v245 or B126 factorization")
    with np.load(reference, allow_pickle=False) as archive:
        baseline = np.asarray(archive["angle_words"], dtype=np.int64)
    with np.load(paired, allow_pickle=False) as archive:
        original = np.asarray(archive["angle_words"], dtype=np.int64)
        folded = fold_table(original, archive["W"])
    write_json(output, {"driver_sha256": sha256(Path(__file__)), "v245_sha256": FACTOR, "b126_sha256": SOURCE,
                        "v245": profile(baseline), "b126_original": profile(original), "b126_folded": profile(folded),
                        "scope": "exact reachable address pairs and conditional subtree split counts, no compiled cost"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "paired", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
