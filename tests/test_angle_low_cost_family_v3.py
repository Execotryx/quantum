"""Reduced live family checks for exact ANGLE packet handoffs."""

from dataclasses import replace
from pathlib import Path

import pytest

from qcompile.chemistry.common_recovery import RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape
from qcompile.chemistry.endpoint_frames import AffineFrame, set_indices
from qcompile.chemistry.writer_composition import Allocation, Encoding, compose_member, prepare_slot
from tools.chem_angle_low_cost_family_v3 import (
    FamilyCompositionUnavailable,
    _consumer,
    _live_composition,
    _member_ledger,
)
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_writer_controls import route_b128
from tools.chem_b128_pad_address import PADDED_ROWS, addresses

_ALLOCATION = Allocation(128, tuple(range(117, 128)), ())
_IDENTITY = tuple(1 << bit for bit in range(105))
_ZERO = (0,) * 105


def _no_route(builder: GateTape, external: tuple[int, ...], inverse: bool) -> None:
    pass


def _writer(builder, addresses_, words, work, deltas) -> None:
    for address, delta in sorted(deltas.items()):
        control = addresses_[0]
        if address == 0:
            builder.x(control)
        for index in set_indices(delta):
            builder.cx(control, words[index])
        if address == 0:
            builder.x(control)


def _small_family():
    slots = (
        PairedSlot((0, 1), (0, 1), (0, 0), (1, 2)),
        PairedSlot((0, 1), (0, 1), (1, 2), (2, 3)),
    )
    mapping = Encoding(AffineFrame(_IDENTITY, _ZERO, _ZERO, 11))
    members = tuple(
        compose_member(prepare_slot(slot, mapping), _ALLOCATION, _writer, _no_route) for slot in slots
    )
    return members, slots


def test_live_handoff_uses_the_readout_word_order() -> None:
    members, slots = _small_family()
    words, trace = _live_composition(members, slots, bits=1, words=2)
    assert words.tolist() == [[1, 0, 0, 1], [0, 1, 1, 1]]
    assert [visit["member"] for visit in trace] == [0, 1, 1, 0]
    assert trace[1]["consumer_word_interval"] == (2, 4)
    assert trace[2]["consumer_word_interval"] is None
    assert trace[0]["entry_sha256"] == trace[-1]["exit_sha256"]


def test_live_handoff_rejects_member_order_and_wrong_public_input() -> None:
    members, slots = _small_family()
    with pytest.raises(ValueError, match="order, aliases or consumer handoff"):
        _live_composition(members[::-1], slots, bits=1, words=2)
    bad_slots = (slots[0], replace(slots[1], before=(0, 0)))
    with pytest.raises(ValueError, match="reference handoffs"):
        _live_composition(members, bad_slots, bits=1, words=2)


@pytest.mark.parametrize("wire", [RAW_CHILD, 117])
def test_live_handoff_rejects_public_stage_damage_even_if_later_restored(wire: int) -> None:
    members, slots = _small_family()
    bad = replace(
        members[0],
        stages=tuple(
            (name, (GateEvent("X", (wire,)),) if name in {"route", "unroute"} else events)
            for name, events in members[0].stages
        ),
    )
    with pytest.raises(ValueError, match="route selection, words or scratch"):
        _live_composition((bad, members[1]), slots, bits=1, words=2)


def test_live_trace_replays_the_fixed_router_clean_borrow_repayment() -> None:
    parent, local = addresses(compact_header=True)
    first = int(parent[0] * PADDED_ROWS + local[0])
    slot = PairedSlot((first,), (first,), (0,), (1 << 10,))
    mapping = Encoding(AffineFrame(_IDENTITY, _ZERO, _ZERO, 11, tuple(range(10))))

    def writer(builder, *unused) -> None:
        builder.x(22)

    member = compose_member(prepare_slot(slot, mapping), _ALLOCATION, writer, route_b128)
    ledger = _member_ledger(member, 0)
    assert ledger["per_visit_wrapper_ccx"] == 16
    assert ledger["per_visit_body_ccx"] == 0
    words, trace = _live_composition((member,), (slot,), bits=1, words=11)
    assert words.tolist() == [[0] * 10 + [1]]
    assert trace[0]["phases"][0]["checked_phase_repayments"] > 0
    assert trace[0]["entry_sha256"] == trace[1]["exit_sha256"]
    with pytest.raises(ValueError, match="charge disagrees"):
        _member_ledger(member, 1)


def test_original_consumer_distinguishes_missing_and_changed_input(tmp_path: Path) -> None:
    path = tmp_path / "consumer.npz"
    with pytest.raises(FamilyCompositionUnavailable, match="input unavailable"):
        _consumer(path)
    path.write_bytes(b"unregistered input")
    with pytest.raises(ValueError, match="SHA-256 differs"):
        _consumer(path)
