"""Bound runtime-mask matches attainable with a syndrome-linear phase."""

import argparse
from collections import Counter
from collections.abc import Iterable
from math import comb
from pathlib import Path

from qcompile.dqi.bilinear import product_tensor
from qcompile.io import sha256, write_json

POINTS = 4095
MASK_VALUES = 4096
COEFFICIENTS = 70
COMPARATOR_CHARGE = 23


def tail_bits(points: int, alphabet: int, dimension: int, matches: int) -> int:
    """Return b such that the union bound is at most 2**-b using integers."""
    matches_choices = comb(points, matches)
    if matches < dimension or not matches_choices:
        raise ValueError("Require dimension <= matches <= points")
    denominator = alphabet**(matches - dimension)
    bits = denominator.bit_length() - matches_choices.bit_length()
    if bits < 0:
        return 0
    return max(0, bits - int(matches_choices << bits > denominator))


def first_threshold(points: int, alphabet: int, dimension: int, bits: int) -> int:
    """Find the smallest match count with the requested union bound."""
    lo, hi = dimension, points
    if bits <= 0 or tail_bits(points, alphabet, dimension, hi) < bits:
        raise ValueError("No requested positive tail exponent")
    while lo < hi:
        middle = (lo + hi) // 2
        if tail_bits(points, alphabet, dimension, middle) >= bits:
            hi = middle
        else:
            lo = middle + 1
    return lo


def binary_rank(rows: Iterable[int]) -> int:
    pivots: dict[int, int] = {}
    for row in rows:
        while row:
            leading = row.bit_length()
            if leading not in pivots:
                pivots[leading] = row
                break
            row ^= pivots[leading]
    return len(pivots)


def run(output: Path) -> None:
    tensor = product_tensor()
    ranks: Counter[int] = Counter()
    for mask in range(MASK_VALUES):
        rank = binary_rank(sum(((word & mask).bit_count() & 1) << index
                               for index, word in enumerate(row)) for row in tensor)
        ranks[rank] += 1
    if ranks != {0: 1, 12: 4095}:
        raise ValueError("The pinned GF(4096) pairing is degenerate")

    def bound(bits: int) -> dict[str, int]:
        threshold = first_threshold(POINTS, MASK_VALUES, COEFFICIENTS, bits)
        return {"tail_probability_at_most_power_of_two": -bits, "at_least_matches": threshold,
                "match_ceiling_below_threshold": threshold - 1,
                "comparator_gate_ceiling_below_threshold": COMPARATOR_CHARGE * (threshold - 1)}

    required = (12479 + COMPARATOR_CHARGE - 1) // COMPARATOR_CHARGE
    write_json(output, {"points": POINTS, "independent_uniform_mask_values_per_point": MASK_VALUES,
                        "syndrome_linear_dimension_over_gf4096": COEFFICIENTS,
                        "bilinear_rank_histogram": dict(ranks), "published_point_body_charge": COMPARATOR_CHARGE,
                        "tail_bounds": [bound(bits) for bits in (32, 64, 128)],
                        "matches_required_for_12479_gates_in_comparator": required,
                        "tail_exponent_at_required_matches": tail_bits(POINTS, MASK_VALUES, COEFFICIENTS, required),
                        "source_sha256": sha256(Path(__file__))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
