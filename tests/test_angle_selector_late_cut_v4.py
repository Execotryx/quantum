"""Proof-scope controls for an ANGLE cut with a dynamically exposed selector."""

import json
from dataclasses import replace

import pytest

from qcompile.chemistry.common_recovery import RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, replay
from qcompile.chemistry.relative_selector import RelativeCut, _selection
from tools.chem_angle_selector_late_cut_v4 import LateCut, close_cut


def _fixture(
    addresses: tuple[int, ...], targets: tuple[int, ...], before: tuple[int, ...], changes: tuple[int, ...]
) -> LateCut:
    states = tuple(
        _selection(raw, address) | sum(((word >> i) & 1) << wire for i, wire in enumerate(targets))
        for words in (before, tuple(a ^ b for a, b in zip(before, changes, strict=True)))
        for raw, (address, word) in enumerate(zip(addresses, words, strict=True))
    )
    return LateCut.from_reference(RelativeCut(addresses, states, targets, (), {"fixture": "reduced-v4"}))


def test_affine_closure_promotes_non_q22_selector_and_then_pays_other_constants() -> None:
    addresses = (0, 1, 2, 3, 2, 1, 0, 3) * 17
    before = tuple(((address >> 1) & 1) << 2 for address in addresses)
    changes = tuple(
        a | (b << 1) | ((a ^ 1) << 2) | ((b ^ 1) << 3) | ((a ^ b) << 4)
        for a, b in ((x & 1, (x >> 1) & 1) for x in addresses)
    )
    raw = _fixture(addresses, (22, 23, 24, 25, 26), before, changes)
    assert raw.selector is None and raw.rank == 2 and raw.raw_rank == 3
    calls = []
    closed, tape = close_cut(raw.tracked(lambda: calls.append("rank")))
    assert calls == ["rank", "rank"]
    assert closed.selector == 24 and closed.mutable == (22, 23)
    assert tuple(tape) == tuple(
        GateEvent("CX", wires) for wires in ((22, 24), (23, 25), (24, 25), (22, 26), (23, 26))
    )
    assert 0 < (closed.planes[24] & closed.pair_mask) < closed.pair_mask
    assert closed.wire_difference(24) == closed.pair_mask
    assert all(closed.wire_difference(wire) == 0 for wire in (25, 26))
    assert raw.planes[RAW_CHILD] and raw.planes[RAW_CHILD] == closed.planes[RAW_CHILD]
    assert close_cut(closed) == (closed, ())
    assert tuple(replay(tuple(reversed(tape)), list(closed.planes), closed.ones)) == raw.planes

    archived = json.loads(json.dumps(closed.record()))
    assert LateCut.from_record(raw.reference, archived) == closed
    archived["physical_to_folded"].pop()
    with pytest.raises(ValueError, match="aliases"):
        LateCut.from_record(raw.reference, archived)
    with pytest.raises(ValueError, match="restore"):
        closed.advance((GateEvent("X", (24,)),))
    with pytest.raises(ValueError, match="raw-child"):
        closed.advance((GateEvent("CX", (RAW_CHILD, 22)),))


def test_zero_rank_finish_exchanges_all_full_rows_with_actual_selector() -> None:
    cut = _fixture((0, 1, 1, 2), (23, 24), (0, 1, 1, 0), (3, 3, 3, 3))
    terminal, encoder = close_cut(cut)
    assert terminal.rank == 0 and terminal.selector == 23
    body = encoder + (GateEvent("X", (23,)),) + tuple(reversed(encoder))
    observed = replay(body, list(cut.planes), cut.ones)
    assert observed == [((plane & cut.pair_mask) << cut.pairs) | (plane >> cut.pairs) for plane in cut.planes]


def test_missing_label_remains_optional_and_singular_frame_fails() -> None:
    cut = _fixture((1, 2, 3), (22, 23, 24), (0, 0, 0), (5, 6, 3))
    closed, _ = close_cut(cut)
    assert closed.rank == closed.raw_rank == 2
    assert closed.selector is None and closed.mutable == (22, 23)
    archived = closed.record()
    archived["affine_frame"] = replace(
        closed, frame=tuple(1 << 22 if wire == 23 else row for wire, row in enumerate(closed.frame))
    ).record()["affine_frame"]
    with pytest.raises(ValueError, match="singular"):
        LateCut.from_record(cut.reference, archived)
