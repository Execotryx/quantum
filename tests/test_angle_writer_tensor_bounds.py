"""Decisive independent-rank and candidate-scope regressions."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from qcompile.chemistry.block_bilinear import emit_block_bilinear
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.writer_composition import Allocation, Encoding, compose_member, prepare_slot
from qcompile.chemistry.writer_tensor_bounds import (
    BasisBlock,
    DirectionalFloor,
    FlatBlock,
    ObservedTensorMember,
    TensorInputs,
    Wrapper,
    check_member_applicability,
    ordered_floors,
    scoped_tensor_gate,
    tensor_certificate,
    verify_tensor_certificate,
    wrapper,
)
from qcompile.io import identity, sha256
from tools.chem_angle_router_workspace import PairedSlot

WRAPPER = Wrapper(identity("known wrapper"), 16)


def _word(low: int, high: int) -> int:
    # Equal high/output factors on masks 1 and 2. Selecting their sum costs zero.
    return 3 * ((low & 1) ^ (low >> 1 & 1)) * (high & 1)


def _source() -> TensorInputs:
    words = tuple(_word(address % 64, address // 64) if address < 1228 else 0 for address in range(2048))
    return TensorInputs(words, (12, 13), identity("actual affine mapping"))


def test_common_basis_and_flattening_recheck_a_nontrivial_dependency():
    source = _source()
    common = tensor_certificate(
        source, WRAPPER, ((1, 2),), model="fixed_common_basis", domain="complete_legal_banks"
    )
    flat = tensor_certificate(source, WRAPPER, ((1, 2),), model="block_local", domain="complete_legal_banks")
    assert common.witnesses == (BasisBlock((1, 1, 0), (3, 1), (1,)),)
    assert flat.witnesses == (FlatBlock((0,)),)
    assert common.mixed_floor == flat.mixed_floor == 1
    verify_tensor_certificate(common, source, WRAPPER)
    verify_tensor_certificate(flat, source, WRAPPER)
    bad = replace(common, witnesses=(BasisBlock((1, 1, 0), (1, 2), (1,)),))
    with pytest.raises(ValueError, match="threshold/rank"):
        verify_tensor_certificate(bad, source, WRAPPER)
    with pytest.raises(ValueError, match="Transposed-rank"):
        verify_tensor_certificate(replace(flat, witnesses=(FlatBlock((0, 0)),)), source, WRAPPER)
    with pytest.raises(ValueError, match="Blocks must cover"):
        verify_tensor_certificate(replace(flat, blocks=((1,),)), source, WRAPPER)


def test_legal_proof_excludes_only_its_projection_and_bound_wrapper():
    source = _source()
    legal = tensor_certificate(source, WRAPPER, ((1, 2),), model="block_local", domain="complete_legal_banks")
    # This function gives a zero extension without an active partial-bank correction.
    zero = replace(source, words=(*source.words[:1216], *(0,) * 832))
    full = tensor_certificate(zero, WRAPPER, ((1, 2),), model="fixed_common_basis", domain="zero_extension")
    changed = replace(zero, words=(*zero.words[:-1], 1))
    assert legal == tensor_certificate(changed, WRAPPER, legal.blocks, model=legal.model, domain=legal.domain)
    verify_tensor_certificate(legal, changed, WRAPPER)
    with pytest.raises(ValueError, match="declared zero extension"):
        verify_tensor_certificate(full, changed, WRAPPER)
    for mismatch in (
        replace(source, map_sha256=identity("another map")),
        replace(source, outputs=source.outputs[::-1]),
    ):
        with pytest.raises(ValueError, match="projection or wrapper"):
            verify_tensor_certificate(legal, mismatch, WRAPPER)
    with pytest.raises(ValueError, match="projection or wrapper"):
        verify_tensor_certificate(legal, source, replace(WRAPPER, charge=15))
    with pytest.raises(ValueError, match="chart"):
        replace(source, chart=tuple(part[::-1] for part in source.chart))  # type: ignore[arg-type]


def _router(_tape: GateTape, _work: tuple[int, ...], _inverse: bool) -> None:
    pass


def test_applicability_uses_source_reemission_and_rejects_stale_candidate_receipt():
    root = Path(__file__).resolve().parents[1]
    pin_names = (
        "block_bilinear.py",
        "writer_composition.py",
        "writer_tensor_bounds.py",
        "endpoint_composition.py",
    )
    pins = {
        f"src/qcompile/chemistry/{file}": sha256(root / "src/qcompile/chemistry" / file) for file in pin_names
    }
    frame = AffineFrame(tuple(1 << x for x in range(105)), (0,) * 105, (0,) * 105, 11)
    support = tuple(range(128))
    slot = PairedSlot(support, support, (0,) * 128, tuple(_word(i % 64, i // 64) for i in support))
    prepared = prepare_slot(slot, Encoding(frame))
    allocation = Allocation(128, (117, 118, 119, 120), (121, 122))

    def writer(tape, addresses, outputs, work, delta):
        emit_block_bilinear(tape, addresses, outputs, work[:4], work[4:], delta, order="mask")

    member = compose_member(prepared, allocation, writer, _router)
    wrapped = wrapper(member.stages, allocation.width)
    words = tuple(prepared.delta.get(i, 0) for i in range(2048))
    source = TensorInputs(words, prepared.active, prepared.map_sha256)
    proof = tensor_certificate(source, wrapped, ((1, 2),), model="block_local", domain="complete_legal_banks")

    def apply(candidate, **options):
        return check_member_applicability(
            proof,
            candidate,
            root=root,
            source_pins=options.pop("source_pins", pins),
            order=options.pop("order", "mask"),
            **options,
        )

    receipt = apply(member)
    assert receipt["outcome"] == "applicable"
    assert apply(member, order=None)["outcome"] == "premise_unproved"
    assert (
        apply(member, source_pins={**pins, next(iter(pins)): identity("stale source")})["outcome"]
        == "not_applicable"
    )
    core = dict(member.stages)
    for forged in (GateEvent("IF", (0,)), GateEvent("CCX", (117, 121, 12))):
        corrupted = replace(
            member,
            stages=tuple(
                (stage, (*events, forged) if stage == "writer" else events) for stage, events in member.stages
            ),
        )
        assert apply(corrupted)["outcome"] == "not_applicable"
    wrapper_changed = replace(member, stages=(("route", (GateEvent("X", (0,)),) * 2), *member.stages[1:]))
    assert apply(wrapper_changed)["outcome"] == "not_applicable"
    # Independently re-emit a different off-domain extension with the same legal rows and blocks.
    delta = {**prepared.delta, **{1984 + i: _word(i, 1) for i in range(64)}}
    new_member = compose_member(replace(prepared, delta=delta), allocation, writer, _router)
    fresh = apply(new_member)
    assert fresh["outcome"] == "applicable"
    assert fresh["receipt"]["full_table_sha256"] != receipt["receipt"]["full_table_sha256"]
    assert apply(new_member, require_receipt=receipt["receipt"])["outcome"] == "not_applicable"
    assert core["writer"] != dict(new_member.stages)["writer"]

    swapped = replace(slot, before=slot.after, after=slot.before)
    inverse_entry = compose_member(prepare_slot(swapped, Encoding(frame)), allocation, writer, _router)
    visits = tuple(
        ObservedTensorMember(i, proof, member if i % 2 == 0 else inverse_entry, "mask") for i in range(5)
    )
    exclusion = scoped_tensor_gate(visits, tuple(reversed(visits)), Fraction(9), root=root, source_pins=pins)
    assert exclusion["outcome"] == "scoped_exclusion"
    assert exclusion["combined"] == 10 and not exclusion["budget_admitted"]
    assert (
        scoped_tensor_gate(visits[:1], visits[:1], Fraction(9), root=root, source_pins=pins)["outcome"]
        == "not_applicable"
    )


def test_exact_ordered_floors_distinguish_unequal_traversals():
    pin = identity("verified certificate")
    forward = (DirectionalFloor(0, pin, 1, 2), DirectionalFloor(1, pin, 4, 5))
    reverse = (DirectionalFloor(1, pin, 5, 6), DirectionalFloor(0, pin, 7, 9))
    result = ordered_floors(forward, reverse, Fraction(439, 20))
    assert result["forward"] == 7 and result["reverse"] == 15
    assert result["outcome"] == "scoped_exclusion"
    assert ordered_floors(forward, reverse, Fraction(22))["outcome"] == "inconclusive"
    with pytest.raises(ValueError, match="directional"):
        ordered_floors(forward, tuple(reversed(reverse)), Fraction(439, 20))
