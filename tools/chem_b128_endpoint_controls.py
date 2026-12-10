"""Find one-product truth functions available at both B128 ANGLE endpoints."""

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np

from qcompile.chemistry.angle_order import _rank
from qcompile.chemistry.representation import batch_words
from qcompile.io import sha256, write_json
from tools.chem_b128_pad_address import BROT, ORBITALS, PADDED_ROWS, RAW_ROWS, addresses
from tools.chem_endpoint_products import word_masks
from tools.invsqrt_q36_quadratic_cut import binary_relations

PADDED = "c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca"
BATCH = 15
CUTS = (tuple(range(4)), tuple(range(5)), (2, 3, 4, 5, 6), tuple(range(7, 11)))


def affine_basis(values: list[int]) -> list[tuple[int, int]]:
    pivots: dict[int, int] = {}
    for form in values:
        while form:
            pivot = form.bit_length() - 1
            previous = pivots.get(pivot)
            if previous is None:
                pivots[pivot] = form
                break
            form ^= previous
    return [(1 << bit, pivots[bit]) for bit in sorted(pivots, reverse=True)]


def quotient(form: int, basis: list[tuple[int, int]]) -> int:
    for pivot, vector in basis:
        if form & pivot:
            form ^= vector
    return form


def combination(mask: int, values: list[int]) -> int:
    result = 0
    while mask:
        bit = mask & -mask
        result ^= values[bit.bit_length() - 1]
        mask ^= bit
    return result


def product_directions(first: int, live: list[int], target: list[tuple[int, int]],
                       free: list[tuple[int, int]], projected: list[int] | None = None) -> set[int]:
    products = [first & second for second in live]
    if projected is None:
        projected = [quotient(product, target) for product in products]
    _, relations = binary_relations(projected)
    return {image for mask in relations if (image := quotient(combination(mask, products), free))}


def pair_directions(literals: set[int], target: list[tuple[int, int]], free: list[tuple[int, int]]) -> dict:
    representatives: dict[int, int] = {0: 0}
    rank_terms: set[int] = set()
    products = {left & right for left, right in combinations(literals, 2)}
    for product in products:
        label = quotient(product, target)
        first = representatives.setdefault(label, product)
        if direction := quotient(first ^ product, free):
            rank_terms.add(direction)
    return {"product_truth_functions": len(products), "classes_modulo_target": len(representatives),
            "one_or_two_product_rank": _rank(list(rank_terms))}


def families(address: list[int], before: list[int], after: list[int], forms: list[list[int]], count: int) -> dict:
    value_mask = (1 << count) - 1
    full = value_mask | (value_mask << count)
    joint = [left | (right << count) for left, right in zip(before, after, strict=True)]
    address = [value | (value << count) for value in address]
    address_basis = affine_basis([full, *address])
    differences = [left ^ right for left, right in zip(before, after, strict=True)]
    delta = [diff | (diff << count) for diff in differences]
    _, stable = binary_relations(differences)
    free_values = [full, *address, *(combination(mask, joint) for mask in stable)]
    free = affine_basis(free_values)
    target = affine_basis([*free_values, *delta])
    live = [full, *address, *joint]
    live = [vector for _, vector in affine_basis(live)]

    inputs = [*address, *joint]
    groups = {
        "folded_address_literals": {value: (value, 0) for value in address},
        "word_literals": {value: (value, 0) for value in joint},
        "same_word_pair_parities": {a ^ b: (a, b) for start in range(0, len(joint), BROT)
                                     for a, b in combinations(joint[start:start + BROT], 2)},
        "remaining_pair_parities": {a ^ b: (a, b) for a, b in combinations(inputs, 2)},
    }
    # Multiplication by a fixed second control and reduction modulo the
    # target span are linear in the first control.
    projections = {value: [quotient(value & other, target) for other in live]
                   for value in {0, full, *inputs}}
    seen = {0, full}
    span: set[int] = set()
    metrics = {}
    for group, terms in groups.items():
        covered: set[int] = set()
        previous_count = len(seen)
        for form, (left, right) in terms.items():
            for offset in (0, full):
                first = form ^ offset
                if first in seen:
                    continue
                seen.add(first)
                reduced = [a ^ b ^ c for a, b, c in zip(projections[left], projections[right], projections[offset], strict=True)]
                covered.update(product_directions(first, live, target, free, reduced))
        span.update(covered)
        metrics[group] = {"first_control_truth_functions": len(seen) - previous_count, "group_rank": _rank(list(covered)),
                          "cumulative_rank": _rank(list(span))}
    sides = []
    for indicators in forms:
        values = [value | (value << count) for value in indicators]
        with_address = _rank([*values, *address, full])
        with_words = _rank([*values, *free_values])
        sides.append(len(free) - len(address_basis) + with_address - with_words)
    return {"delta_rank_above_free_affine": len(target) - len(free),
            "new_free_directions_from_stable_words": len(free) - len(address_basis),
            "live_affine_rank": len(live), "classes": metrics,
            "two_literal_products": pair_directions({*inputs, *(full ^ form for form in inputs)}, target, free),
            "new_pure_side_directions": [{"low_bits": cut, "low": sides[2 * index], "high": sides[2 * index + 1]}
                                         for index, cut in enumerate(CUTS)]}


def run(asset: Path, output: Path) -> None:
    if sha256(asset) != PADDED:
        raise ValueError("Unexpected padded B128 factorization")
    with np.load(asset, allow_pickle=False) as data:
        words = data["angle_words"]
    if len(words) != RAW_ROWS:
        raise ValueError("Unexpected padded B128 selection domain")
    raw = np.arange(RAW_ROWS, dtype=np.int64)
    parent, local = addresses()
    borrow = (local < ORBITALS) & ((raw // PADDED_ROWS & 1) == 0)
    routed = (local | (raw & PADDED_ROWS) | (parent << 8) | (borrow.astype(np.int64) << 12)).reshape(-1, 1)
    address = word_masks(routed, 13)
    folded = local | (parent << 7)
    forms = []
    for cut in CUTS:
        low_mask = sum(1 << bit for bit in cut)
        for labels in (folded & low_mask, folded & (2047 ^ low_mask)):
            indicators = np.asarray(labels[:, None] == np.unique(labels)[None, :], dtype=np.int64)
            forms.append(word_masks(indicators, 1))
    partitions, _ = batch_words(words, BATCH, BROT)
    slots = []
    before = np.zeros_like(partitions[0])
    for after in partitions:
        slots.append(families(address, word_masks(before, BROT), word_masks(after, BROT), forms, RAW_ROWS))
        before = after
    write_json(output, {"driver_sha256": sha256(Path(__file__)), "factorization_sha256": PADDED,
                        "rows_per_endpoint": RAW_ROWS, "angles_per_packet": BATCH, "slots": slots,
                        "scope": "fixed endpoint truth functions, arbitrary affine second controls, free affine cleanup and fan-out; no composed schedule"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
