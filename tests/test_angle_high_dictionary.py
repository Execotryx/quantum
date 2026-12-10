"""Portable high dictionary arithmetic and measurement-product ownership."""

import pytest

from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, replay
from qcompile.chemistry.high_dictionary import (
    emit_high_dictionary,
    prepare_equality,
    verify_equality_primitive,
    verify_equality_repayments,
)


def test_all_equality_rows_with_dirty_targets_and_repeat() -> None:
    assert verify_equality_primitive() == 4096


def test_dirty_product_cache_rejected() -> None:
    tape = GateTape()
    equality = prepare_equality(tape, (0, 1, 2, 3, 4), (5, 6, 7, 8), 0)
    equality.repay(tape)
    with pytest.raises(ValueError, match="not clean"):
        replay(tape.events, bitplanes((1 << 6,), 9), 1)


@pytest.mark.parametrize("mutation", ["early_inversion", "different_factor", "overwritten_target", "unowned"])
def test_product_contract_mutations(mutation: str) -> None:
    tape = GateTape()
    equality = prepare_equality(tape, (0, 1, 2, 3, 4), (5, 6, 7, 8), 0)
    cut = len(tape.events)
    equality.repay(tape)
    if mutation == "early_inversion":
        tape.events.insert(cut, GateEvent("X", (4,)))
    elif mutation == "different_factor":
        tape.events[cut] = GateEvent("DEL_AND", (8, 3, 5))
    elif mutation == "overwritten_target":
        tape.events.insert(cut, GateEvent("X", (5,)))
    else:
        tape.events.pop(cut - 1)
    with pytest.raises(ValueError, match="live equality product|original"):
        verify_equality_repayments(tape.events)


@pytest.mark.parametrize("order", ["mask", "degree"])
def test_dictionary_replays_basis_change_pure_terms_and_dirty_fanout(order: str) -> None:
    addresses = tuple(range(11))
    work, low, outputs = (11, 12, 13, 14), (15, 16), (17, 18)
    delta = {
        row: 3 ^ ((row >> 1 & 1) ^ (row >> 6 & 1)) ^ (3 * ((row & 1) & (row >> 7 & 1))) for row in range(2048)
    }
    tape = GateTape()
    result = emit_high_dictionary(tape, addresses, outputs, work, low, delta, order=order, row_xor=(0, 0, 1))
    inputs = tuple(row | (((row & 1) + 1) << 17) for row in range(2048))
    expected = tuple(value ^ (delta[row] << 17) for row, value in enumerate(inputs))
    initial = bitplanes(inputs, 19)
    final = replay(tape.events, initial, (1 << len(inputs)) - 1)
    assert final == bitplanes(expected, 19)
    assert replay(tape.events, final, (1 << len(inputs)) - 1) == initial
    assert result["mixed_products"] > 0
    assert result["counts"]["INIT_AND"] == result["counts"]["DEL_AND"]
