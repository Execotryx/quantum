"""Exact reduced controls for the v3 current-support and quotient proof."""

import json

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent
from tools.chem_angle_low_cost_affine_v3 import (
    V3Cut,
    expose_affine,
    expose_invariant,
    reduced_cut,
    reduced_two_product_fixture,
    verify_affine_proof,
)


def _dependent_fixture() -> V3Cut:
    folded = (2, 0, 2, 1, 3, 1, 0, 3) * 17
    before = []
    after = []
    for address in folded:
        a0, a1 = address & 1, (address >> 1) & 1
        before.append(a1)
        after.append((a1 ^ 1) | (a0 << 1) | ((a0 ^ 1) << 2) | (a1 << 3) | ((a0 ^ a1) << 4))
    return reduced_cut(before, after, tuple(range(22, 27)), folded)


def test_affine_closure_lifts_the_constant_and_preserves_every_alias() -> None:
    cut = _dependent_fixture()
    assert cut.rank == 2
    assert cut.reference.planes[RAW_CHILD]
    assert 0 < (cut.planes[22] & cut.pair_mask) < cut.pair_mask
    assert cut.wire_difference(23) ^ cut.wire_difference(24) == cut.pair_mask

    observed, gates, proof = expose_affine(cut)
    assert gates == (
        GateEvent("CX", (23, 24)),
        GateEvent("CX", (22, 24)),
        GateEvent("CX", (23, 26)),
        GateEvent("CX", (25, 26)),
    )
    assert observed.mutable == (23, 25)
    assert observed.rank == 2
    assert all(observed.wire_difference(wire) == 0 for wire in (24, 26))
    assert observed.planes[22] == cut.planes[22]
    assert observed.planes[RAW_CHILD] == cut.planes[RAW_CHILD]
    assert observed.frame[24] == (1 << 22) | (1 << 23) | (1 << 24)
    reopened = json.loads(json.dumps(proof))
    assert verify_affine_proof(cut, reopened) == observed
    reopened["lifts"][0][2] = 0
    with pytest.raises(ValueError, match="proof changed"):
        verify_affine_proof(cut, reopened)


def test_saved_cut_rejects_dropped_alias_and_singular_frame() -> None:
    cut, _, _ = expose_affine(_dependent_fixture())
    record = json.loads(json.dumps(cut.record()))
    calls = []
    assert V3Cut.from_record(cut.reference, record, count=lambda: calls.append("basis")) == cut
    assert calls == ["basis", "basis"]
    record["physical_to_folded"].pop()
    with pytest.raises(ValueError, match="aliases"):
        V3Cut.from_record(cut.reference, record)
    frame = cut.record()
    frame["affine_frame"] = tuple(
        hex(1 << 23) if wire == 24 else row for wire, row in enumerate(frame["affine_frame"])
    )
    with pytest.raises(ValueError, match="singular"):
        V3Cut.from_record(cut.reference, frame)


def test_materialize_on_largest_wire_and_protect_its_entire_plane() -> None:
    cut = _dependent_fixture()
    mask = (1 << 23) | (1 << 24)
    observed, gates, proof = expose_invariant(cut, mask)
    assert gates[-1] == GateEvent("CX", (22, 24))
    assert 24 in observed.protected
    assert verify_affine_proof(cut, proof) == observed
    with pytest.raises(ValueError, match="protected control"):
        observed.advance((GateEvent("X", (24,)),))
    with pytest.raises(ValueError, match="raw-child"):
        observed.advance((GateEvent("CX", (RAW_CHILD, 23)),))
    with pytest.raises(ValueError, match="constant full discrepancy"):
        expose_invariant(cut, 1 << 23)


def test_full_value_product_is_not_the_product_of_differences() -> None:
    cut = _dependent_fixture()
    address = FOLDED_SELECTION[0]
    assert cut.difference(cut.planes[22] & cut.planes[address]) == (cut.planes[address] & cut.pair_mask)
    assert cut.wire_difference(address) == 0
    assert cut.quotient(cut.difference(cut.planes[22] & cut.planes[address])) != 0


def test_only_performed_basis_eliminations_are_charged() -> None:
    counted = []
    cut = _dependent_fixture().tracked(lambda: counted.append("basis"))
    assert len(cut.columns) == 4 and counted == []
    assert cut.rank == cut.rank == 2 and counted == ["basis"]
    observed, _, _ = expose_affine(cut)
    assert observed.rank == 2 and counted == ["basis", "basis"]


def test_reduced_two_product_terms_escape_useful_span_individually() -> None:
    cut, target, left_pair = reduced_two_product_fixture()
    useful = {0, *cut.columns, cut.columns[0] ^ cut.columns[1]}
    a0 = FOLDED_SELECTION[0]
    left1, left2 = left_pair
    f1 = cut.difference(cut.planes[left1] & cut.planes[24])
    f2 = cut.difference(cut.planes[left2] & cut.planes[a0])
    assert cut.quotient(f1) not in useful
    assert cut.quotient(f2) not in useful
    assert f1 ^ f2 == cut.wire_difference(target)
