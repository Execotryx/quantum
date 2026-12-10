"""Emit and verify the isolated registered cross-block ANGLE term."""

from collections.abc import Sequence
from dataclasses import dataclass

from qcompile.io import identity

from .block_bilinear import HIGH_BITS, HIGH_ROWS, LOW_ROWS, _fanout
from .common_recovery import FOLDED_SELECTION, RAW_CHILD, WRITER_SPLIT
from .endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from .high_dictionary import verify_equality_repayments

WITNESS_MASKS = (1, 2, 4, 5, 6, 8, 9)


@dataclass(frozen=True)
class Primitive:
    """One encoder-local XOR update, without its residual or chemistry wrappers."""

    low_masks: tuple[int, ...]
    banks: tuple[int, int]
    output_direction: int
    outputs: tuple[int, ...]
    work: tuple[int, ...]
    width: int
    stages: tuple[tuple[str, tuple[GateEvent, ...]], ...]

    @property
    def events(self) -> tuple[GateEvent, ...]:
        return tuple(event for _, events in self.stages for event in events)

    def verify_visit(self, initial: list[int], folded: Sequence[int]) -> list[int]:
        """Check exact value, scratch and preservation, then the repeated invocation."""
        if not folded or any(not 0 <= address < LOW_ROWS * HIGH_ROWS for address in folded):
            raise ValueError("Primitive replay requires valid folded addresses")
        if len(initial) != self.width or any(initial[wire] for wire in self.work):
            raise ValueError("Primitive work must be clean at its physical entry")
        ones = (1 << len(folded)) - 1
        address_planes = bitplanes(folded, len(FOLDED_SELECTION))
        if tuple(initial[wire] for wire in FOLDED_SELECTION) != tuple(address_planes):
            raise ValueError("Primitive replay chart differs from the prepared physical address")
        active = []
        for address in folded:
            bank, low = divmod(address, LOW_ROWS)
            active.append(int(bank in self.banks and sum(low & mask == mask for mask in self.low_masks) % 2))
        flip = bitplanes(active, 1)[0]
        expected = initial.copy()
        for bit, wire in enumerate(self.outputs):
            if self.output_direction >> bit & 1:
                expected[wire] ^= flip
        events = self.events
        verify_equality_repayments(events)
        actual = replay(events, initial, ones)
        if actual != expected or replay(events, actual, ones) != initial:
            raise ValueError("Primitive failed the exact XOR or repeated-use replay")
        return actual

    def report(self) -> dict:
        stages = {label: gate_counts(events) for label, events in self.stages}
        counts = gate_counts(self.events)
        if counts["charged"] != sum(record["charged"] for record in stages.values()):
            raise ValueError("Primitive stage prices differ from the complete tape")
        return {
            "low_masks": self.low_masks,
            "high_banks": self.banks,
            "output_direction": hex(self.output_direction),
            "output_wires": tuple(
                wire for bit, wire in enumerate(self.outputs) if self.output_direction >> bit & 1
            ),
            "touched_work_wires": self.work,
            "allocated_width": self.width,
            "maximum_wire_touched": max(wire for event in self.events for wire in event.wires),
            "stage_counts": stages,
            "counts": counts,
            "charged": counts["charged"],
            "tape_sha256": identity(
                tuple(
                    (label, tuple((event.operation, event.wires) for event in events))
                    for label, events in self.stages
                )
            ),
        }


def emit_witness_primitive(
    low_masks: Sequence[int],
    banks: Sequence[int],
    output_direction: int,
    outputs: Sequence[int],
    work: Sequence[int],
    width: int,
) -> Primitive:
    """Compile the reviewed low ANF and a four-control high-bank subcube."""
    if tuple(low_masks) != WITNESS_MASKS:
        raise ValueError("Low form is outside the registered cross-block primitive")
    if len(banks) != 2 or not 0 <= banks[0] < banks[1] < HIGH_ROWS:
        raise ValueError("Primitive high bank pair must be ordered and in range")
    changed = banks[0] ^ banks[1]
    if changed.bit_count() != 1:
        raise ValueError("Primitive high banks must differ in one bit")
    layout = (*FOLDED_SELECTION, RAW_CHILD, *outputs, *work)
    if (
        len(work) != 4
        or not 0 < output_direction < 1 << len(outputs)
        or len(layout) != len(set(layout))
        or min(layout) < 0
        or max(layout) >= width
    ):
        raise ValueError("Primitive has invalid work or output ownership")

    flag, parity, carry, high = work
    low_address, high_address = WRITER_SPLIT
    x0, x1, x2, x3 = low_address[:4]
    low_tape = GateTape()
    low_tape.cx(x0, parity)
    low_tape.cx(x1, parity)
    low_tape.cx(parity, flag)
    low_tape.cx(x2, flag)
    low_tape.cx(x3, flag)
    low_tape.ccx(parity, x2, flag)
    low_tape.ccx(x0, x3, flag)
    low_tape.cx(x1, parity)
    low_tape.cx(x0, parity)

    fixed = tuple((index, high_address[index]) for index in range(HIGH_BITS) if not changed >> index & 1)
    inversions = tuple(wire for index, wire in fixed if not banks[0] >> index & 1)
    a, b, c, d = (wire for _, wire in fixed)
    products = ((a, b, parity), (parity, c, carry), (carry, d, high))
    high_tape, write_tape, repay_tape = GateTape(), GateTape(), GateTape()
    for wire in inversions:
        high_tape.x(wire)
    for product in products:
        high_tape.init_and(*product)
    _fanout(write_tape, outputs, output_direction, flag, high)
    for product in reversed(products):
        repay_tape.del_and(*product)
    for wire in reversed(inversions):
        repay_tape.x(wire)

    stages = (
        ("low_prepare", tuple(low_tape.events)),
        ("high_prepare", tuple(high_tape.events)),
        ("output_xor", tuple(write_tape.events)),
        ("high_repay", tuple(repay_tape.events)),
        ("low_uncompute", tuple(reversed(low_tape.events))),
    )
    return Primitive(
        WITNESS_MASKS, (banks[0], banks[1]), output_direction, tuple(outputs), tuple(work), width, stages
    )
