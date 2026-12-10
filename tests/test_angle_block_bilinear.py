"""Exact block-bilinear behavior, sensitivity and complete-charge controls."""

import pytest

from qcompile.chemistry.block_bilinear import (
    HIGH_ROWS,
    LOW_ROWS,
    basis_proposals,
    coefficient_planes,
    emit_block_bilinear,
    factor_columns,
)
from qcompile.chemistry.endpoint_composition import GateTape, bitplanes, gate_counts, replay
from qcompile.chemistry.endpoint_frames import column_relations


def _lookup(terms: tuple[tuple[int, int, int], ...]) -> dict[int, int]:
    table = {}
    for address in range(LOW_ROWS * HIGH_ROWS):
        high, low = divmod(address, LOW_ROWS)
        word = 0
        for low_mask, high_mask, direction in terms:
            if low & low_mask == low_mask and high & high_mask == high_mask:
                word ^= direction
        table[address] = word
    return table


def _check_emission(
    delta: dict[int, int],
    outputs: int,
    capacity: int,
    *,
    row_xor: tuple[int, int, int] | None = None,
    order: str = "mask",
) -> dict:
    selection = tuple(range(11))
    words = tuple(range(11, 11 + outputs))
    high = tuple(range(words[-1] + 1, words[-1] + 6))
    low = tuple(range(high[-1] + 1, high[-1] + 1 + capacity))
    width = low[-1] + 1
    tape = GateTape()
    record = emit_block_bilinear(tape, selection, words, high, low, delta, order=order, row_xor=row_xor)
    assert record["counts"] == gate_counts(tape.events)
    assert record["used_high_wires"] == tuple(
        wire for wire in high if any(wire in e.wires for e in tape.events)
    )
    assert record["maximum_high_live"] == len(record["used_high_wires"]) <= 4
    assert {event.operation for event in tape.events} <= {"X", "CX", "CCX"}
    nonzero = tuple(
        address | ((((address * 77) ^ (address >> 4) ^ 1) & ((1 << outputs) - 1)) << 11)
        for address in range(LOW_ROWS * HIGH_ROWS)
    )
    zero = tuple(range(LOW_ROWS * HIGH_ROWS))
    expected = tuple(state ^ (delta.get(state & 2047, 0) << 11) for state in (*zero, *nonzero))
    initial = bitplanes((*zero, *nonzero), width)
    ones = (1 << len(expected)) - 1
    result = replay(tape.events, initial, ones)
    assert result == bitplanes(expected, width)
    assert replay(tape.events, result, ones) == initial
    return record


def test_eighth_cache_shares_one_more_reversible_high_prepare_and_cleanup():
    delta = _lookup(tuple((mask, 3, 1 << (mask - 1)) for mask in range(1, 9)))
    seven, eight = (_check_emission(delta, 8, count) for count in (7, 8))
    proposals = basis_proposals(delta, 4, order="mask")
    assert [next(proposals) for _ in range(3)] == [None, (0, 0, 1), (1, 0, 1)]
    assert seven["natural_monomials_per_block"] == (7, 1)
    assert eight["natural_monomials_per_block"] == (8,)
    assert seven["high_first_creations"] == eight["high_first_creations"] == 1
    assert (seven["high_recreations"], eight["high_recreations"]) == (1, 0)
    assert eight["high_reuses"] - seven["high_reuses"] == 1
    assert seven["high_prepare_charge"] - eight["high_prepare_charge"] == 1
    assert seven["high_cleanup_charge"] - eight["high_cleanup_charge"] == 1
    assert seven["counts"]["charged"] - eight["counts"]["charged"] == 2
    assert len(eight["high_lifetimes"]) == 1 and len(eight["high_lifetimes"][0]["products"]) == 8


def test_distinct_high_columns_are_insensitive_to_the_additional_cache():
    high = tuple(mask for mask in range(HIGH_ROWS) if mask.bit_count() == 2)[:8]
    delta = _lookup(tuple((index + 1, mask, 1 << index) for index, mask in enumerate(high)))
    seven, eight = (_check_emission(delta, 8, count) for count in (7, 8))
    assert seven["high_first_creations"] == eight["high_first_creations"] == 8
    assert seven["high_reuses"] == eight["high_reuses"] == 0
    assert seven["counts"]["charged"] == eight["counts"]["charged"]


def test_recode_can_lower_rank_and_raise_actual_charge():
    # A_s=[p,q] and A_t=[q,p]. The transvection takes A_s to [p+q,p+q].
    delta = _lookup(((1, 3, 1), (1, 12, 2), (2, 12, 1), (2, 3, 2)))
    assert tuple(basis_proposals(delta, 2, order="mask")) == (None, (0, 0, 1), (0, 1, 0))
    control = _check_emission(delta, 2, 2)
    recode = _check_emission(delta, 2, 2, row_xor=(0, 0, 1))
    assert (control["rank_sum"], recode["rank_sum"]) == (4, 3)
    assert (control["counts"]["charged"], recode["counts"]["charged"]) == (8, 11)
    assert recode["low_basis_change_cx"] == 2
    assert recode["high_prepare_charge"] == recode["high_cleanup_charge"] == 4


def test_complete_decomposition_keeps_affine_pure_and_max_degree_terms():
    delta = _lookup(((0, 0, 2), (0, 17, 1), (2, 0, 4), (5, 0, 1), (63, 31, 5), (1, 1, 3)))
    planes = coefficient_planes(delta)
    for high in range(HIGH_ROWS):
        for low in range(LOW_ROWS):
            integrated = 0
            for mask, row in enumerate(planes):
                if low & mask == mask:
                    integrated ^= row[high]
            assert integrated == delta[high * LOW_ROWS + low]
    record = _check_emission(delta, 3, 8, order="degree")
    assert record["maximum_high_live"] == 4
    assert all(record["emitted_terms"].values())
    assert record["counts"]["charged"] > record["low_prepare_charge"] + record["high_prepare_charge"]


def test_factorization_and_explicit_zero_extension():
    sparse = {0: 1, 9: 2, 1227: 3}
    for rows in coefficient_planes(sparse):
        factors = factor_columns(rows)
        rank, _ = column_relations(rows)
        assert len(factors) == rank
        for high, expected in enumerate(rows):
            rebuilt = 0
            for column, output in factors:
                if column >> high & 1:
                    rebuilt ^= output
            assert rebuilt == expected
    record = _check_emission(sparse, 2, 8)
    assert record["synthesis_extension"]["supplied_rows"] == 3
    assert record["synthesis_extension"]["legal_domain_proof"] is False
    with pytest.raises(ValueError, match="two distinct rows"):
        _check_emission(sparse, 2, 8, row_xor=(0, 1, 1))
