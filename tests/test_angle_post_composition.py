from dataclasses import replace
from fractions import Fraction

import pytest

from qcompile.chemistry.common_recovery import (
    FOLDED,
    RAW_ROUTED,
    SAVED_SHEAR,
    SHEAR_SPLIT,
    WRITER_SPLIT,
    CommonRecovery,
    CoordinateOrder,
    JointProjectionError,
    RecoveryLease,
    require_injective_projection,
    verify_folded_aliases,
    verify_inverse_entry,
)
from qcompile.chemistry.endpoint_composition import (
    EightCacheLayout,
    GateTape,
    WriterBoundPremises,
    bitplanes,
    replay,
    separated_writer_bound,
)
from qcompile.chemistry.endpoint_frames import AffineFrame, FrameWires
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from tools.chem_angle_selected_screen import saved_lanes


def unit_frame(address: int, words: int) -> AffineFrame:
    return AffineFrame(tuple(1 << i for i in range(words)), (0,) * words, (0,) * words, address)


def test_individual_nonlinear_recovery_does_not_make_joint_leases():
    support = ((0, 0), (1, 1), (2, 2), (3, 1), (3, 2))
    first = compile_correction(BooleanQuadratic(4, 0, 1, ((0, 3),)), 2)
    second = compile_correction(BooleanQuadratic(4, 0, 2, ((1, 2),)), 3)
    for one in (first, second):
        assert CommonRecovery(unit_frame(2, 2), (one,)).qualify(support)
    for left, right in ((first, second), (second, first)):
        assert any(right.apply(left.apply(a | (w << 2))) >> 2 for a, w in support)
    with pytest.raises(JointProjectionError, match="address 3") as rejected:
        require_injective_projection(support, (0, 1))
    assert {rejected.value.first, rejected.value.second} == {1, 2}
    with pytest.raises(ValueError, match="same retained coordinates"):
        CommonRecovery(unit_frame(2, 2), (first, second))


def test_common_recovery_uses_one_invertible_frame_and_retained_operands():
    # Frame w0 = old_w0 XOR a. Recover framed w0=a*b and framed w1=b*c.
    frame = AffineFrame((1, 2), (1, 0), (0, 0), 3)
    first = compile_correction(BooleanQuadratic(5, 0, 0, ((0, 1),)), 3)
    second = compile_correction(BooleanQuadratic(5, 0, 0, ((1, 2),)), 4)
    mapping = CommonRecovery(frame, (first, second))
    support = tuple(
        (
            address,
            ((address & 1) & (address >> 1 & 1)) ^ (address & 1)
            | (((address >> 1 & 1) & (address >> 2 & 1)) << 1),
        )
        for address in range(8)
    )
    physical = FrameWires((0, 1, 2), (3, 4))
    forward, backward = GateTape(), GateTape()
    mapping.emit(forward, physical)
    mapping.emit(backward, physical, inverse=True)
    initial = bitplanes(tuple(address | (word << 3) for address, word in support), 5)
    encoded = replay(forward.events, initial, 255)
    assert encoded == initial[:3] + [0, 0]
    assert replay(backward.events, encoded, 255) == initial
    leases = mapping.leases(support, physical, 10, 20)
    assert len(leases) == 2
    proofs = {"map_sha256": mapping.map_sha256, "zero_proof_sha256": mapping.qualify(support)}
    verify_inverse_entry(leases, **proofs, dirty=set())
    with pytest.raises(ValueError, match="dirty"):
        verify_inverse_entry(leases, **proofs, dirty={4})
    with pytest.raises(ValueError, match="Stale"):
        verify_inverse_entry((replace(leases[0], map_sha256="stale"),), **proofs, dirty=set())
    with pytest.raises(ValueError, match="overlap"):
        verify_inverse_entry((*leases, replace(leases[0], start=19, end=22)), **proofs, dirty=set())
    with pytest.raises(ValueError, match="observer"):
        replace(leases[0], protected_observers=(11,))
    with pytest.raises(ValueError, match="canonical"):
        CommonRecovery(frame, (replace(first, factors=()), second))
    with pytest.raises(ValueError, match="Invalid physical"):
        RecoveryLease(7, mapping.map_sha256, mapping.qualify(support), 10, 20)


def test_packed_orders_keep_child_and_the_shear_writer_split_distinct():
    packed = (1 << 7) | (1 << 5) | (1 << (12 + 39))
    assert FOLDED.project(packed) == (1 << 5) | (1 << (11 + 39))
    saved = RAW_ROUTED.transport(packed, SAVED_SHEAR)
    assert saved == (1 << 39) | (1 << (105 + 5))
    assert SAVED_SHEAR.transport(saved, RAW_ROUTED, retained=(1 << 7)) == packed
    with pytest.raises(ValueError, match="explicit retained"):
        SAVED_SHEAR.transport(saved, RAW_ROUTED)
    assert 5 in SHEAR_SPLIT[1] and 5 in WRITER_SPLIT[0]
    assert verify_folded_aliases(((0x106, 15), (0x186, 15))) == {0x86: 15}
    with pytest.raises(ValueError, match="Unequal folded"):
        verify_folded_aliases(((0x106, 15), (0x186, 14)))
    with pytest.raises(ValueError, match="Invalid coordinate"):
        CoordinateOrder((1, 1))


def test_selected_port_recomputes_all_ten_streams_and_detects_missing_restoration():
    formulas = saved_lanes()
    for lane in ("original", "completed"):
        slots = formulas[lane]
        assert 2 * sum(shear.charge for _, shear, _ in slots) == 560
        assert all(len(archived) == 64 for _, _, archived in slots)
        for index, (_, shear, _) in enumerate(slots):
            assert shear.temporaries == ((0,) if index == 0 else (0, 1))
    _, shear, _ = formulas["completed"][1]
    cut = max(i for i, gate in enumerate(shear.gates) if len(gate) == 3 and gate[-1] in shear.temporaries)
    with pytest.raises(ValueError, match="Saved shear"):
        shear.verify_map(shear.gates[:cut] + shear.gates[cut + 1 :])


def test_eight_cache_ownership_and_all_three_preparation_cases():
    layout = EightCacheLayout()
    assert len(layout.roles((0, 1))["writer"]["active"]) == 94
    state = [0] * 128
    layout.check_boundary("writer_entry", state)
    for wire in (layout.high[0], layout.low[0]):
        state[wire] = 1
        with pytest.raises(ValueError, match="Dirty temporary or unrepaid cache"):
            layout.check_boundary("shear_inverse_entry", state)
        state[wire] = 0
    with pytest.raises(ValueError, match="raw-child"):
        replace(layout, low=(7, *layout.low[1:]))
    with pytest.raises(ValueError, match="ownership"):
        replace(layout, low=(layout.high[0], *layout.low[1:]))
    with pytest.raises(ValueError, match="eleven"):
        replace(layout, external=layout.external[:7])
    for caps, expected in ((6, (1450, 1745, 1815)), (7, (1335, 1620, 1690)), (8, (1245, 1530, 1600))):
        model = WriterBoundPremises(
            "table",
            "transition",
            "encoding",
            "frame",
            tuple(range(6)),
            967,
            caps,
            "separated natural address monomials",
            "fixed output",
            57,
            14,
            True,
            True,
            "unconditional",
        )
        result = separated_writer_bound(model, model, Fraction(2500), overhead=640)
        per_traversal = result["per_traversal"]
        assert isinstance(per_traversal, dict)
        assert tuple(per_traversal.values()) == expected
        assert result["achieved_candidate"] is False
        for mutation in (
            replace(model, chart=(0, 1, 3)),
            replace(model, cache_grammar="prefix trie"),
            replace(model, disjoint_overhead=False),
            replace(model, mean_transfer="guessed"),
        ):
            assert (
                separated_writer_bound(mutation, model, Fraction(2500), overhead=640)["outcome"]
                == "not_applicable"
            )
