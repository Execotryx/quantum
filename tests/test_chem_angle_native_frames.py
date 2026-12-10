from collections.abc import Sequence
from fractions import Fraction

import pytest

from qcompile.chemistry.endpoint_frames import AffineFrame, FrameWires, derive_frame, paired_relations
from tools.chem_angle_bank_frames import BankFrame, analyze_banks, plan_bank_frame
from tools.chem_angle_router_workspace import (
    BoundIdentity,
    PairedSlot,
    emit_reference_xor,
    fits_remaining,
    measured_products,
)
from tools.chem_b128_pad_address import ORBITALS, PADDED_ROWS, RAW_ROWS, emit_route


class TruthBuilder:
    """Replay gates on packed truth columns, including both X-measurement signs."""

    def __init__(self, values: Sequence[int], bits: int, width: int):
        self.full = (1 << len(values)) - 1
        self.wires = [
            sum((value >> bit & 1) << index for index, value in enumerate(values)) for bit in range(bits)
        ] + [0] * (width - bits)
        self.phase = 0
        self.charge = 0
        self.erased = 0
        self.mutate_factor_at: int | None = None
        self.skip_repay_at: int | None = None

    def x(self, target: int | Sequence[int]) -> None:
        for wire in (target,) if isinstance(target, int) else target:
            self.wires[wire] ^= self.full

    def cx(self, control: int, target: int | Sequence[int]) -> None:
        for wire in (target,) if isinstance(target, int) else target:
            self.wires[wire] ^= self.wires[control]

    def ccx(self, left: int, right: int, target: int) -> None:
        self.charge += 1
        self.wires[target] ^= self.wires[left] & self.wires[right]

    def init_and(self, left: int, right: int, target: int) -> None:
        assert self.wires[target] == 0
        self.ccx(left, right, target)

    def del_and(self, left: int, right: int, target: int) -> None:
        if target == self.mutate_factor_at:
            self.x(left)
        product = self.wires[left] & self.wires[right]
        assert self.wires[target] == product, "Stored AND differs from the original live factors"
        # Outcome m=0 contributes sign +1. For m=1, deletion contributes
        # the stored product and guarded CZ repays the same truth column.
        self.phase ^= self.wires[target]
        if target != self.skip_repay_at:
            self.phase ^= product
        self.wires[target] = 0
        self.erased += 1

    def rows(self, bits: int, count: int) -> list[int]:
        return [
            sum((column >> i & 1) << bit for bit, column in enumerate(self.wires[:bits]))
            for i in range(count)
        ]


def test_common_affine_frame_preserves_both_endpoints_and_arbitrary_inverse():
    addresses = (0, 1, 2, 3)
    before = (0, 0b010, 0, 0b010)
    after = tuple(word ^ 0b101 for word in before)
    frame = derive_frame(addresses, before, after, address_bits=2, word_bits=3)
    assert len(frame.clean_indices) == 2
    wires = FrameWires((0, 1), (2, 3, 4))
    trials = tuple(a | (w << 2) for a in range(4) for w in range(8))
    truth = TruthBuilder(trials, 5, 5)
    frame.emit(truth, wires)
    assert truth.rows(5, len(trials)) == [a | (frame.apply(a, w) << 2) for a in range(4) for w in range(8)]
    assert all(lease.wire in wires.words for lease in frame.leases(wires))
    frame.emit(truth, wires, inverse=True)
    assert truth.rows(5, len(trials)) == list(trials)
    for a in range(4):
        for w in range(8):
            assert frame.apply(a, frame.apply(a, w), inverse=True) == w
    with pytest.raises(ValueError, match="not clean"):
        frame.verify_endpoints(addresses, before, (1, *after[1:]))
    with pytest.raises(ValueError, match="invertible"):
        AffineFrame((1, 1), (0, 0), (0, 0), 0)
    with pytest.raises(ValueError, match="alias"):
        FrameWires((0,), (0,))


@pytest.mark.parametrize("compact", (False, True))
def test_router_full_binary_domain_and_live_factor_negative_controls(compact):
    inputs = tuple(range(4096))
    for clean in (False, True):
        builder = TruthBuilder(inputs, 12, 19)
        emit_route(
            builder,
            tuple(range(12)),
            12,
            inverse=False,
            compact_header=compact,
            clean_boundary=clean,
            work=tuple(range(13, 19)),
        )
        expected = []
        for raw in inputs:
            child, low = divmod(raw, PADDED_ROWS)
            parent = (child - int(low < ORBITALS)) // 2 % 16
            if compact and parent & 1:
                parent ^= 6
            expected.append(low | (child & 1) << 7 | parent << 8)
        assert builder.rows(12, len(inputs)) == expected
        assert len(expected[:RAW_ROWS]) == 2380
        assert (builder.wires[12] == 0) is clean
        assert not any(builder.wires[13:])
        assert builder.phase == 0
        emit_route(
            builder,
            tuple(range(12)),
            12,
            inverse=True,
            compact_header=compact,
            clean_boundary=clean,
            work=tuple(range(13, 19)),
        )
        assert builder.rows(12, len(inputs)) == list(inputs)
        assert not any(builder.wires[12:]) and builder.phase == 0
        assert builder.charge == 16
        assert builder.erased == (14 if clean else 12)

    kwargs = {
        "inverse": False,
        "compact_header": compact,
        "clean_boundary": True,
        "work": tuple(range(13, 19)),
    }
    builder = TruthBuilder(inputs, 12, 19)
    builder.mutate_factor_at = 12
    with pytest.raises(AssertionError, match="live factors"):
        emit_route(builder, tuple(range(12)), 12, **kwargs)
    builder = TruthBuilder(inputs, 12, 19)
    builder.skip_repay_at = 12
    emit_route(builder, tuple(range(12)), 12, **kwargs)
    assert builder.phase != 0


def test_coherent_bank_multiplexer_aligns_clean_words_and_prices_controlled_rows():
    # The first bank requires clearing word bit 0, while the third bank
    # requires clearing a different input direction. Bank 3 is partial.
    slot = PairedSlot((0, 1, 4, 5, 6), (0, 0, 1, 4, 5, 6), (0, 1, 0, 2, 2), (2, 3, 1, 3, 0))
    banks = analyze_banks(slot, low_bits=1, word_bits=2)
    assert [(b.label, len(b.rows), b.address_rank) for b in banks] == [(0, 2, 2), (2, 2, 2), (3, 1, 1)]
    assert paired_relations((0,), (0,), (1,), address_bits=1, word_bits=2).relations == (8,)
    plan = plan_bank_frame(slot, banks, address_bits=3, low_bits=1, word_bits=2, clean_count=1)
    wires = FrameWires((0, 1, 2), (3, 4))
    inputs = tuple(a | (w << 3) for a in range(8) for w in range(4))
    truth = TruthBuilder(inputs, 5, 6)
    plan.emit(truth, wires, (5,))
    assert truth.rows(5, len(inputs)) == [a | (plan.apply(a, w) << 3) for a in range(8) for w in range(4)]
    assert truth.phase == 0 and truth.wires[5] == 0
    assert truth.charge == sum(plan.charge())
    assert plan.charge()[1] > 0
    plan.emit(truth, wires, (5,), inverse=True)
    assert truth.rows(5, len(inputs)) == list(inputs) and truth.wires[5] == 0
    wrong = AffineFrame((1, 2), (0, 0), (0, 0), 1, (1,))
    with pytest.raises(ValueError, match="same physical"):
        BankFrame(2, 1, (plan.banks[0], (2, wrong)))
    with pytest.raises(ValueError, match="cannot borrow"):
        plan.emit(truth, wires, (3,))


def test_reference_trie_exchanges_arbitrary_targets_and_restores_phase_free_work():
    table = {0: 3, 1: 0, 2: 5, 5: 1}
    raw = tuple(a | (w << 3) for a in range(8) for w in range(8))
    builder = TruthBuilder(raw, 6, 8)
    emit_reference_xor(builder, (0, 1, 2), (3, 4, 5), (6, 7), table)
    assert builder.rows(6, len(raw)) == [a | ((w ^ table.get(a, 0)) << 3) for a in range(8) for w in range(8)]
    assert not any(builder.wires[6:]) and builder.phase == 0
    emit_reference_xor(builder, (0, 1, 2), (3, 4, 5), (6, 7), table)
    assert builder.rows(6, len(raw)) == list(raw)


def test_serialized_measurement_proof_rejects_stale_outcome_and_wrong_factors():
    assembly = "CCX q1 q2 q3\nHMR q3 b0\nCZ q1 q2 if b0\n"
    assert measured_products(assembly)[0]["repayment"] == 2
    with pytest.raises(ValueError, match="repayment"):
        measured_products(assembly.replace("if b0", "if b1"))
    with pytest.raises(ValueError, match="repayment"):
        measured_products(assembly.replace("CZ q1 q2", "CZ q0 q2"))
    with pytest.raises(ValueError, match="outcome reader"):
        measured_products(assembly + "Z q1 if b0\n")


def test_remaining_slots_allowance_requires_the_same_bound_identity():
    bound = BoundIdentity("table", "frame", "seven-cache", Fraction(16))
    remaining = (Fraction(236),) * 4
    assert fits_remaining(Fraction(1303), (Fraction(359),), remaining, actual=bound, proof=bound)
    assert not fits_remaining(Fraction(1303), (Fraction(360),), remaining, actual=bound, proof=bound)
    assert fits_remaining(
        Fraction(1303), (Fraction(343) + bound.route_charge,), remaining, actual=bound, proof=bound
    )
    with pytest.raises(ValueError, match="does not match"):
        fits_remaining(
            Fraction(1303),
            (Fraction(359),),
            remaining,
            actual=BoundIdentity("other", "frame", "seven-cache", Fraction(16)),
            proof=bound,
        )
