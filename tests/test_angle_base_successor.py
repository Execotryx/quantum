"""Verify centered coordinates and literal reversible BASE mechanism boundaries."""

import json
from collections.abc import Callable, Sequence
from dataclasses import replace

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.completion_factorial import FullTable, WriterLayout
from qcompile.chemistry.endpoint_composition import GateEvent, bitplanes, replay
from qcompile.chemistry.endpoint_frames import set_indices
from qcompile.io import canonical_json
from tools.chem_angle_base_successor import (
    CenteredTensor,
    FactorSchedule,
    FactorScheduleCensored,
    FactorTerm,
    OwnedSpan,
    canonical_terms,
    centered_tensor,
    compile_factor_body,
    initial_terms,
    reconstruct_words,
    verify_factor_body,
    verify_legacy_round_trip,
    verify_terms,
)


def _layout(outputs: int) -> WriterLayout:
    words = tuple(range(12, 12 + outputs))
    work = tuple(range(12 + outputs, 33 + outputs))
    return WriterLayout(FOLDED_SELECTION, words, work, (), raw_child=RAW_CHILD, width=33 + outputs)


def _table(
    layout: WriterLayout,
    constant: int,
    low: Callable[[int], int],
    high: Callable[[int], int],
    terms: Sequence[FactorTerm],
) -> FullTable:
    def word(local: int, bank: int) -> int:
        value = constant ^ low(local) ^ high(bank)
        if local and bank:
            for u, v, direction in terms:
                if (u >> (local - 1)) & (v >> (bank - 1)) & 1:
                    value ^= direction
        return value

    return FullTable(
        layout.address_wires,
        layout.output_wires,
        tuple(word(local, bank) for bank in range(32) for local in range(64)),
    )


def test_centered_diagonal_stays_diagonal_in_historical_round_trip() -> None:
    layout = _layout(95)
    direction = (1 << 94) | (1 << 64) | 1
    expected = ((1, 1, direction), (2, 2, direction))
    table = _table(layout, 4, lambda low: bool(low & 1) << 3, lambda high: bool(high & 2) << 5, expected)
    tensor = centered_tensor(table)
    assert tensor.constant == 4 and tensor.pure_low[0] == tensor.pure_high[0] == 0
    assert len(tensor.mixed) == 63 and len(tensor.mixed[0]) == 31
    assert tensor.mixed[0][:2] == (direction, 0) and tensor.mixed[1][:2] == (0, direction)
    assert initial_terms(tensor) == expected
    assert verify_legacy_round_trip(table, tensor)["words_verified"] == 2048
    assert reconstruct_words(tensor) == table.values
    with pytest.raises(ValueError, match="every mixed coefficient"):
        verify_terms(tensor, ((3, 3, direction),))
    with pytest.raises(ValueError, match="padding"):
        canonical_terms(((1, 1, 1 << 95),))
    assert canonical_terms((expected[0], expected[0])) == ()


@pytest.fixture
def reduced() -> tuple[WriterLayout, FullTable, CenteredTensor, tuple[FactorTerm, ...], FactorSchedule]:
    layout = _layout(3)
    low_a = sum(1 << (local - 1) for local in range(1, 64) if local & 3 == 3)
    low_b = sum(1 << (local - 1) for local in range(1, 64) if local & 5 == 5)
    high = sum(1 << (bank - 1) for bank in range(1, 32) if bank & 3 == 3)
    terms = tuple(sorted(((low_a, high, 0b011), (low_b, high, 0b110))))
    table = _table(
        layout, 1, lambda low: 2 if low & 6 == 6 else 0, lambda high: 4 if high & 9 == 9 else 0, terms
    )
    tensor = centered_tensor(table)
    return layout, table, tensor, terms, compile_factor_body(table, tensor, terms, layout)


def test_literal_schedule_reloads_and_proves_actual_dirty_output(reduced) -> None:
    layout, table, tensor, terms, emitted = reduced
    restored = FactorSchedule.from_record(json.loads(canonical_json(emitted.record())))
    assert restored == emitted
    proof = verify_factor_body(table, tensor, terms, layout, restored)
    row = restored.record()
    assert proof["arbitrary_dirty_output_verified"] and proof["work_restored"]
    assert proof["full_table_rows_verified"] == 2048 and proof["mixed_blocks_verified"] == 2
    assert row["factor_reuses"] >= 1 and row["paid_ccx_by_owner"]["mixed_coupling"] == len(terms)
    assert row["paid_ccx_by_owner"]["low_factor_cleanup"] > 0
    assert (
        row["paid_ccx_by_owner"]["high_factor_prepare"] == row["paid_ccx_by_owner"]["high_factor_cleanup"] > 0
    )
    assert proof["complete_body_cost"] == sum(row["paid_ccx_by_owner"].values())
    addresses = (0, 3 + 64 * 3, 7 + 64 * 7, 63 + 64 * 31)
    dirty = (3, 1, 7, 4)
    states = tuple(
        sum(1 << layout.address_wires[i] for i in set_indices(address))
        | sum(1 << layout.output_wires[i] for i in set_indices(word))
        | ((1 << RAW_CHILD) if index & 1 else 0)
        for index, (address, word) in enumerate(zip(addresses, dirty, strict=True))
    )
    expected = tuple(
        state ^ sum(1 << layout.output_wires[i] for i in set_indices(table.values[address]))
        for state, address in zip(states, addresses, strict=True)
    )
    assert replay(restored.events, bitplanes(states, layout.width), 0xF) == bitplanes(expected, layout.width)


def test_unbalanced_saved_output_block_fails_independent_proof(reduced) -> None:
    layout, table, tensor, terms, schedule = reduced
    first = schedule.blocks[0]
    mutated = list(schedule.events)
    last = first.stop - 1
    assert mutated[last].operation == "CX"
    mutated[last] = GateEvent("CX", tuple(reversed(mutated[last].wires)))
    authenticated_bytes = FactorSchedule.from_record(replace(schedule, events=tuple(mutated)).record())
    with pytest.raises(ValueError, match="exact balanced fanout"):
        verify_factor_body(table, tensor, terms, layout, authenticated_bytes)


def test_dirty_residual_work_fails_independently_of_balanced_blocks(reduced) -> None:
    layout, table, tensor, terms, schedule = reduced
    pos = len(schedule.events)
    polluted = replace(
        schedule,
        events=(*schedule.events, GateEvent("X", (layout.work_wires[-1],))),
        owners=(*schedule.owners, OwnedSpan("pure_low", pos, pos + 1)),
    )
    with pytest.raises(ValueError, match="dirty residual work"):
        verify_factor_body(table, tensor, terms, layout, polluted)


def test_capped_candidate_retains_partial_counts_without_complete_cost(reduced) -> None:
    layout, table, tensor, terms, _ = reduced
    for letters, reason in (
        ({"state_limit": 1}, "schedule_state_limit"),
        ({"event_limit": 1}, "tape_event_limit"),
    ):
        with pytest.raises(FactorScheduleCensored) as captured:
            compile_factor_body(table, tensor, terms, layout, **letters)
        record = captured.value.record()
        assert record["reason"] == reason and record["complete_body_cost"] is None
        assert record["status"] == "resource_censored"
        assert record["emitted_events"] >= 1 and record["scheduler_states"] >= 0


def test_batch_boundaries_charge_shared_factor_recreation() -> None:
    layout = _layout(2)
    planted = tuple(
        sorted({(1 << local, 1, 3) for local in range(9)} | {(1, 1 << bank, 1) for bank in range(1, 7)})
    )
    table = _table(layout, 0, lambda _local: 0, lambda _bank: 0, planted)
    tensor = centered_tensor(table)
    schedule = compile_factor_body(table, tensor, planted, layout)
    proof = verify_factor_body(table, tensor, planted, layout, schedule)
    record = schedule.record()
    assert record["distinct_low_factors"] == 9 and record["distinct_high_factors"] == 7
    assert record["factor_recreations"] == 1
    assert proof["mixed_blocks_verified"] == len(planted)
