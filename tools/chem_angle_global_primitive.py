"""Price the isolated cross-block term at the original affine slot-0 writer boundary."""

from collections.abc import Mapping, Sequence
from random import Random

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD, RAW_SELECTION, CoordinateOrder
from qcompile.chemistry.endpoint_composition import GateTape, bitplanes, replay
from qcompile.chemistry.global_tensor_primitive import Primitive, emit_witness_primitive
from qcompile.chemistry.writer_composition import Allocation, Member, PreparedSlot, compose_member
from qcompile.io import identity
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_foundation import stage_identity

PARENT_TAPE = "73592d933f0b3cee9cefe225a38c5cf89b4768c95c8b5d815b266e1ad8e3c4fd"
PARENT_BINDING = "e2eeac208c3db026f209593850417089f5ce367c32b2ca5fa4a5e07143ccf8d4"
PARENT_WRAPPER = "517c212af9c4bf6801d98f07f5c2536e4694ae9e45568aad4a7dab3e3820dc53"
WITNESS_BANKS = (1, 3)
WITNESS_DIRECTION = 0x4EAA5610CD75D9E5
WORK = (117, 118, 119, 120)
WIDTH = 128


def _verify_full_folded_domain(primitive: Primitive) -> int:
    address_order = CoordinateOrder(FOLDED_SELECTION)
    outputs = CoordinateOrder(primitive.outputs)
    folded = tuple(range(1 << len(FOLDED_SELECTION))) * 4
    rng = Random(11122026)
    states = []
    for dirty in (False, True):
        for raw_child in (0, 1):
            for address in range(1 << len(FOLDED_SELECTION)):
                state = address_order.restore(address, raw_child << RAW_CHILD)
                states.append(
                    outputs.restore((rng.getrandbits(len(primitive.outputs)) or 1) if dirty else 0, state)
                )
    primitive.verify_visit(bitplanes(states, primitive.width), folded)
    return len(states)


def _verify_physical_entries(member: Member, primitive: Primitive) -> int:
    slot = member.prepared.slot
    endpoints = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    folded = tuple(slot.physical_to_folded) * 2
    inputs = tuple(
        raw | (endpoints[address][visit] << len(RAW_SELECTION))
        for visit in (0, 1)
        for raw, address in enumerate(slot.physical_to_folded)
    )
    ones = (1 << len(inputs)) - 1
    initial = bitplanes(inputs, member.allocation.width)
    stages = dict(member.stages)
    prepared = initial
    for boundary in ("route", "encode"):
        prepared = replay(stages[boundary], prepared, ones)
        if prepared[RAW_CHILD] != initial[RAW_CHILD] or any(
            prepared[wire] for wire in member.allocation.external
        ):
            raise ValueError(f"Primitive cannot borrow external wires at the {boundary} boundary")
    primitive.verify_visit(prepared, folded)
    # verify_visit checked two applications restore the encoded state exactly.
    decoded = replay(stages["decode"], prepared, ones)
    if replay(stages["unroute"], decoded, ones) != initial:
        raise ValueError("Primitive wrapper failed to restore the two physical endpoint inputs")
    return len(inputs)


def price_and_verify(
    prepared: PreparedSlot,
    *,
    low_masks: Sequence[int],
    banks: Sequence[int],
    output_direction: int,
) -> dict:
    """Check clean entry and restore the entire state for the frozen primitive scope."""
    if (
        identity(prepared.binding()) != PARENT_BINDING
        or tuple(banks) != WITNESS_BANKS
        or output_direction != WITNESS_DIRECTION
    ):
        raise ValueError("Primitive requires the reviewed affine slot, banks and physical output direction")
    allocation = Allocation(WIDTH, WORK, ())
    primitive = emit_witness_primitive(low_masks, banks, output_direction, prepared.active, WORK, WIDTH)

    def writer(
        tape: GateTape,
        addresses: Sequence[int],
        outputs: Sequence[int],
        work: Sequence[int],
        _delta: Mapping[int, int],
    ) -> None:
        if (tuple(addresses), tuple(outputs), tuple(work)) != (FOLDED_SELECTION, primitive.outputs, WORK):
            raise ValueError("Primitive cannot reuse a different physical writer layout")
        tape.events.extend(primitive.events)

    member = compose_member(prepared, allocation, writer, route_b128)
    wrapper_charge, wrapper_sha256 = stage_identity(member)
    if wrapper_sha256 != PARENT_WRAPPER:
        raise ValueError("Primitive entry wrappers differ from the frozen original affine member")
    folded_cases = _verify_full_folded_domain(primitive)
    physical_entries = _verify_physical_entries(member, primitive)
    return {
        "schema": "angle-writer-global-primitive-v1",
        "scope": "isolated encoder-local witness, excludes residual and wrapper cost",
        "source_member_tape_sha256": PARENT_TAPE,
        "source_member_binding_sha256": PARENT_BINDING,
        "source_map_sha256": prepared.map_sha256,
        "matching_wrapper_sha256": wrapper_sha256,
        "wrapper_charge_excluded": wrapper_charge,
        "folded_addresses": 1 << len(FOLDED_SELECTION),
        "folded_cases_with_child_and_dirty_output": folded_cases,
        "physical_addresses_per_endpoint": physical_entries // 2,
        "physical_endpoints": 2,
        "raw_child_wire_preserved": RAW_CHILD,
        "repeated_visit_restored": True,
        "portable_live_factor_repayment": True,
        "native_verified": False,
        **primitive.report(),
    }
