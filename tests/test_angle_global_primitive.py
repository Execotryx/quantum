"""Pin the exact isolated global-witness value, resources and erasure contract."""

from dataclasses import replace

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, CoordinateOrder
from qcompile.chemistry.endpoint_composition import GateEvent, bitplanes
from qcompile.chemistry.global_tensor_primitive import WITNESS_MASKS, emit_witness_primitive
from tools.chem_angle_global_primitive import (
    WITNESS_BANKS,
    WITNESS_DIRECTION,
    WORK,
    _verify_full_folded_domain,
)

OUTPUTS = tuple(range(22, 117))


def test_portable_global_witness_full_address_and_dirty_domain() -> None:
    primitive = emit_witness_primitive(WITNESS_MASKS, WITNESS_BANKS, WITNESS_DIRECTION, OUTPUTS, WORK, 128)
    assert _verify_full_folded_domain(primitive) == 8192
    receipt = primitive.report()
    assert receipt["touched_work_wires"] == WORK
    assert receipt["maximum_wire_touched"] == 120
    assert len(receipt["output_wires"]) == WITNESS_DIRECTION.bit_count() == 33
    assert receipt["counts"] == {"X": 6, "CX": 78, "CCX": 5, "INIT_AND": 3, "DEL_AND": 3, "charged": 8}


@pytest.mark.parametrize("work", [(7, 118, 119, 120), (22, 118, 119, 120), (117, 118, 119, 119)])
def test_invalid_wire_ownership_rejected(work: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match="ownership"):
        emit_witness_primitive(WITNESS_MASKS, WITNESS_BANKS, WITNESS_DIRECTION, OUTPUTS, work, 128)


def test_dirty_external_wire_cannot_enter_primitive() -> None:
    primitive = emit_witness_primitive(WITNESS_MASKS, WITNESS_BANKS, WITNESS_DIRECTION, OUTPUTS, WORK, 128)
    with pytest.raises(ValueError, match="clean"):
        primitive.verify_visit(bitplanes((1 << WORK[0],), 128), (0,))


def test_arbitrary_low_form_cannot_be_erased_as_a_live_and_product() -> None:
    primitive = emit_witness_primitive(WITNESS_MASKS, WITNESS_BANKS, WITNESS_DIRECTION, OUTPUTS, WORK, 128)
    fabricated = ("low_uncompute", (GateEvent("DEL_AND", (0, 1, WORK[0])),))
    mutated = replace(primitive, stages=(*primitive.stages[:-1], fabricated))
    addresses = (0, 65, 193, 128)
    order = CoordinateOrder(FOLDED_SELECTION)
    states = bitplanes(tuple(order.restore(address) for address in addresses), 128)
    with pytest.raises(ValueError, match="no original initialization"):
        mutated.verify_visit(states, addresses)


def test_non_neighbor_high_pair_requires_a_new_predicate() -> None:
    with pytest.raises(ValueError, match="one bit"):
        emit_witness_primitive(WITNESS_MASKS, (1, 2), WITNESS_DIRECTION, OUTPUTS, WORK, 128)
