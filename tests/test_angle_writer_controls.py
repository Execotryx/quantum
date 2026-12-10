"""Portable contract checks for one physical ANGLE writer composition."""

from pathlib import Path
from subprocess import check_output
from sys import executable

import pytest

from qcompile.chemistry.common_recovery import CommonRecovery
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.endpoint_recovery import WordRecovery
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from qcompile.chemistry.recovery_quotient import AffineReduction, FramedRecovery
from qcompile.chemistry.writer_composition import (
    Allocation,
    Encoding,
    compose_member,
    emit_paired_child,
    lift_common,
    prepare_slot,
    verify_family,
    verify_member,
)
from qcompile.io import identity
from tools import chem_angle_writer_controls
from tools.chem_angle_router_workspace import PairedSlot

IDENTITY = AffineFrame(tuple(1 << x for x in range(105)), (0,) * 105, (0,) * 105, 11)
WORK = Allocation(128, (*range(117, 128), 12), ())


def no_route(builder: GateTape, external: tuple[int, ...], inverse: bool) -> None:
    pass


def test_regenerated_x_xor_yz_delta_and_stale_map_rejection():
    # Packed word coordinates 0, 1, 2 are physical wires q12, q13, q14.
    polynomial = BooleanQuadratic(116, 0, 0, ((12, 13),))
    common = CommonRecovery(IDENTITY, (compile_correction(polynomial, 11),))
    encoding = Encoding(common)
    slot = PairedSlot((0,), (0,), (0,), (7,))
    prepared = prepare_slot(slot, encoding)
    assert (encoding.apply(0, 0), encoding.apply(0, 7)) == (0, 6)
    assert prepared.active[:2] == (13, 14)
    assert dict(prepared.delta) == {0: 3}  # Full coded delta 6 with q12 omitted.
    assert len(prepared.leases) == 1
    assert prepared.leases[0].wire == 12
    bound = prepared.binding()
    prepared.check_binding(bound)
    for field in ("map_sha256", "transition_sha256", "support_sha256"):
        with pytest.raises(ValueError, match="Stale map"):
            changed = {**bound, field: identity("new unvalidated record")}
            prepared.check_binding(changed)

    correct = compose_member(prepared, WORK, emit_paired_child, no_route)
    verify_member(correct)

    def obsolete(writer, addresses, words, work, delta):
        writer.x((12, 13, 14))  # The old, full raw delta 7.

    invalid = compose_member(prepared, WORK, obsolete, no_route)
    with pytest.raises(ValueError, match="dirty before inverse entry"):
        verify_member(invalid)
    with pytest.raises(ValueError, match="overlaps ownership"):
        compose_member(prepared, Allocation(128, (*WORK.high, 12), ()), emit_paired_child, no_route)


def test_paired_child_control_checks_clean_targets_live_repayment_and_repeat_invocation():
    tape = GateTape()
    words, work = (2, 3), (4,)
    delta = {0: 1, 1: 2, 2: 3}
    emit_paired_child(tape, (0, 1), words, work, delta)
    assert gate_counts(tape.events)["charged"] == 2  # one creation for the siblings 0 and 1
    assert all(not set(event.wires[:-1]) & set(words) for event in tape.events)
    inputs = tuple((index % 4) | ((index // 4) << 2) for index in range(16))
    expected = tuple(value ^ (delta.get(value & 3, 0) << 2) for value in inputs)
    start, target = bitplanes(inputs, 5), bitplanes(expected, 5)
    ones = (1 << len(inputs)) - 1
    assert replay(tape.events, start, ones) == target
    assert replay(tape.events, target, ones) == start
    with pytest.raises(ValueError, match="not clean"):
        replay(tape.events, [*start[:4], 1], ones)
    repayment = next(i for i, event in enumerate(tape.events) if event.operation == "DEL_AND")
    invalid = list(tape.events)
    invalid[repayment] = GateEvent("DEL_AND", (2, 0, 4))
    with pytest.raises(ValueError, match="repayment"):
        replay(invalid, start, ones)


def test_lifted_word_direction_recodes_exactly_with_a_nontrivial_clean_coordinate():
    # q=x XOR y*z has direction d_x=1; also recode an independent fourth word
    # once it is in the quotient. Use a standalone map with direction affecting
    # the affine linear-only word, so the complete coordinate recode matters.
    reduction = AffineReduction.from_support(((0, 0), (0, 0b1111)), 1, 5, (1 << 6,), required_clean=1)
    witness = WordRecovery(1, 4, 0b10010, 0, 0b00010, ((2, 3),))
    framed = FramedRecovery(reduction, witness)
    common = lift_common(framed)
    states = ((0, 0), (0, 0b1111), (1, 0b1111))
    assert len(common.omitted) == 2
    for address, word in states:
        encoded = common.apply(address, word)
        assert encoded == framed.apply(address, word)
        assert common.apply(address, encoded, inverse=True) == word


def test_family_checks_exact_order_and_route_aliases():
    allocation = Allocation(128, tuple(range(117, 128)), ())
    members = []
    encoding = Encoding(IDENTITY)
    for index in range(5):
        slot = PairedSlot((0, 1), (0, 1), (index, index + 10) if index else (0, 0), (index + 1, index + 11))
        item = prepare_slot(slot, encoding)
        member = compose_member(item, allocation, emit_paired_child, no_route)
        # Both endpoints of the same serialized member and all exits are checked.
        verify_member(member)
        members.append(member)
    verify_family(members)
    with pytest.raises(ValueError, match="ordered boundary"):
        verify_family(tuple(reversed(members)))

    # Same folded address set, wrong raw labels. The actual emitted map is checked
    # before endpoint comparison, so a rehashed table cannot hide the alias swap.
    stale = PairedSlot((0, 1), (1, 0), (0, 0), (1, 11))
    prepared = prepare_slot(stale, encoding)
    member = compose_member(prepared, allocation, emit_paired_child, no_route)
    with pytest.raises(ValueError, match="route or raw child"):
        verify_member(member)


def test_writer_selector_help_is_real(project_root: Path):
    help_text = check_output(
        [executable, "-m", "tools.chem_angle_writer_controls", "--help"], cwd=project_root, text=True
    )
    assert "--encoding {affine,selected560,retained232}" in help_text
    assert "--writer {prefix,paired-child}" in help_text
    assert "--registration-sha256" in help_text


def test_writer_selector_rejects_an_unregistered_control_method(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr(
        chem_angle_writer_controls,
        "verify_execution",
        lambda *args, **kwargs: {
            "methods": {
                "controls": {
                    "lanes": ["original"],
                    "encodings": ["affine"],
                    "writers": ["prefix"],
                }
            }
        },
    )
    monkeypatch.setattr(
        "sys.argv",
        [
            "chem_angle_writer_controls",
            "--lane",
            "original",
            "--review",
            ".",
            "--writer",
            "paired-child",
            "--registration",
            "frozen.json",
            "--registration-sha256",
            "a" * 64,
            "--asset-root",
            ".",
        ],
    )
    with pytest.raises(SystemExit) as result:
        chem_angle_writer_controls.main()
    assert result.value.code == 2
    assert "outside the frozen control method" in capsys.readouterr().err
