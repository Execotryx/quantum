"""Reduced adversarial checks for complete G1 feasibility and emitted directions."""

import json
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import replace
from itertools import product

import pytest

from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.chemistry.relative_selector import RelativeCut
from tools.chem_angle_low_cost_affine_v3 import V3Cut
from tools.chem_angle_low_cost_g1_v3 import (
    G1Oracle,
    emit_directional,
    g1_anchors,
    realize_g1,
    realize_g1_known,
    verify_directional,
    verify_g1_query,
    verify_g1_transition,
)


def _cut(payload: Sequence[int], *, aliases: bool = False) -> V3Cut:
    # Payload planes index eight before-address cases followed by eight
    # after-address cases. The selector has a nonconstant common baseline.
    targets = (22, *range(23, 23 + len(payload)))
    addresses = tuple(range(8)) * (2 if aliases else 1)
    states = []
    for after in (0, 1):
        for address in addresses:
            word = (address & 1) ^ after
            for bit, plane in enumerate(payload, start=1):
                word |= ((plane >> (8 * after + address)) & 1) << bit
            states.append(address | (word << 22))
    reference = RelativeCut(addresses, tuple(states), targets, (), {})
    return V3Cut(reference, reference.planes, targets[1:])


def _planted() -> V3Cut:
    # After the reduction the q23 full discrepancy is one, while its
    # quotient discrepancy is zero. The q22 CX is needed to expose it.
    q23 = 0
    q24 = 0
    for v, a in product(range(2), range(8)):
        low, second, high = a & 1, (a >> 1) & 1, (a >> 2) & 1
        selector = low ^ v
        q23 |= (second ^ v ^ ((selector ^ high) & low)) << (8 * v + a)
        q24 |= (second ^ (v & high)) << (8 * v + a)
    return _cut((q23, q24), aliases=True)


def _mask(controls: Sequence[int], *wires: int) -> int:
    return sum(1 << controls.index(wire) for wire in wires)


def _apply_value(value: int, controls: tuple[int, ...], tape: Sequence[GateEvent]) -> int:
    for event in tape:
        *inputs, target = (controls.index(wire) for wire in event.wires)
        if all(value & (1 << wire) for wire in inputs):
            value ^= 1 << target
    return value


@pytest.mark.parametrize("offsets", tuple(product(range(2), repeat=2)))
def test_sparse_directional_global_identity(offsets: tuple[int, int]) -> None:
    controls = (26, 3, 22, 24, 25)
    left, right = _mask(controls, 22, 26, 24), _mask(controls, 22, 26, 25)
    direction = _mask(controls, 26, 24, 25)
    events = emit_directional(controls, left, right, direction, offsets)
    proof = verify_directional(controls, left, right, direction, events, offsets)
    assert proof["middle_wires"] == (22, 25, 24)
    for value in range(1 << len(controls)):
        L = ((value & left).bit_count() & 1) ^ offsets[0]
        R = ((value & right).bit_count() & 1) ^ offsets[1]
        assert _apply_value(value, controls, events) == value ^ (direction if L & R else 0)


def test_reject_affine_evaluation_and_raw_child_or_unrestored_tapes() -> None:
    with pytest.raises(ValueError, match="homogeneous"):
        emit_directional((0, 1, 2), 1, 2, 1, (1, 0))
    with pytest.raises(ValueError, match="legal direction"):
        emit_directional((0, 1, 7), 1, 2, 4)
    for bad_left in (0, 2):
        with pytest.raises(ValueError, match="distinct nonzero"):
            emit_directional((0, 1, 2), bad_left, 2, 4)
    controls = (0, 1, 2, 22)
    events = emit_directional(controls, 0b1001, 2, 4)
    with pytest.raises(ValueError, match="reverse"):
        verify_directional(controls, 0b1001, 2, 4, (*events[:-1], GateEvent("CX", (22, 1))))
    with pytest.raises(ValueError, match="raw-child"):
        middle = len(events) // 2
        prefix = (GateEvent("CX", (22, 7)), *events[:middle])
        forged = (*prefix, events[middle], *reversed(prefix))
        verify_directional(controls, 0b1001, 2, 4, forged)


def test_planted_search_and_full_constant_lift_with_aliases() -> None:
    cut = _planted()
    left = _mask(cut.controls, 22, 2)
    right = _mask(cut.controls, 0)
    direction = _mask(cut.controls, 23)
    assert cut.rank == 2
    assert cut.quotient(cut.wire_difference(22)) == 0
    assert cut.wire_difference(0) == 0
    assert cut.quotient(cut.difference((cut.planes[22] ^ cut.planes[2]) & cut.planes[0])) != 0

    charges: list[None] = []
    oracle = G1Oracle(cut, lambda: charges.append(None))
    certificate = oracle.query(left)
    assert certificate.witness is not None
    assert len(charges) == 4
    assert certificate.joint_rank < len(cut.controls) + len(cut.mutable)
    candidate = realize_g1(cut, certificate)
    assert candidate.after.rank == 1
    reopened = json.loads(json.dumps(candidate.record()))
    assert verify_g1_transition(cut, reopened).after.support_sha256 == candidate.after.support_sha256

    exact = realize_g1_known(cut, left, right, direction)
    assert exact.events[-1] == GateEvent("CX", (22, 23))
    assert exact.after.wire_difference(23) == 0
    assert exact.after.mutable == (24,)
    assert exact.record()["endpoint_state_cases"] == 32
    with pytest.raises(ValueError, match="planted"):
        verify_g1_transition(cut, exact.record())
    assert verify_g1_transition(cut, exact.record(), allow_known=True).after.rank == 1

    missing_lift = exact.record()
    missing_lift["events"] = missing_lift["events"][:-1]
    with pytest.raises(ValueError, match="quotient-lifting"):
        verify_g1_transition(cut, missing_lift, allow_known=True)
    with pytest.raises(ValueError, match="support|certificate"):
        verify_g1_transition(candidate.after, reopened)


def test_complete_negative_and_truncated_joint_kernel() -> None:
    cut = _planted()
    certificate = G1Oracle(cut).query(_mask(cut.controls, 1))
    assert certificate.witness is None
    assert certificate.vanishing == "A"
    assert len(certificate.kernel) == len(cut.controls) + len(cut.mutable) - certificate.joint_rank
    assert verify_g1_query(cut, certificate.record()) == certificate
    tampered = deepcopy(certificate.record())
    tampered["kernel"] = tampered["kernel"][:-1]
    with pytest.raises(ValueError, match="joint basis"):
        verify_g1_query(cut, tampered)
    with pytest.raises(ValueError, match="positive"):
        realize_g1(cut, certificate)


def test_two_map_witness_requires_xor_of_canonical_basis_witnesses() -> None:
    # Explicit full physical Boolean planes for a rank-three reduced cut.
    cut = _cut((0x4216, 0x72DC, 0xD910))
    assert cut.rank == 3
    certificate = G1Oracle(cut).query(_mask(cut.controls, 0, 25))
    witness = certificate.witness
    assert witness is not None
    selected = witness.right | (witness.z << len(cut.controls))
    assert selected not in certificate.kernel
    assert any(
        left ^ right == selected
        for i, left in enumerate(certificate.kernel)
        for right in certificate.kernel[i + 1 :]
    )
    assert realize_g1(cut, certificate).after.rank == 2
    with pytest.raises(ValueError, match="rowspace membership"):
        realize_g1(cut, replace(certificate, witness=replace(witness, dual=1)))

    malformed = deepcopy(certificate.record())
    malformed["witness"]["row_dual"] = "0x0"
    with pytest.raises(ValueError, match="direction certificate"):
        verify_g1_query(cut, malformed)


def test_frozen_dictionary_counts_and_order() -> None:
    assert tuple(g1_anchors(4)) == (3, 5, 9, 6, 10, 12)
    assert len(tuple(g1_anchors(106))) == 5_565
    assert len(tuple(g1_anchors(106, weights=(1, 2)))) == 5_671


def test_complete_negative_when_only_b_vanishes() -> None:
    cut = _cut((0xC71D, 0x5F66, 0x3DC7))
    certificate = G1Oracle(cut).query(_mask(cut.controls, 0, 23))
    assert certificate.witness is None
    assert certificate.vanishing == "B"
    assert verify_g1_query(cut, certificate.record()) == certificate
