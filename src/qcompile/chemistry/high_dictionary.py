"""Exact high-row dictionary for a frozen low-block ANGLE writer schedule."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from qcompile.io import identity

from .block_bilinear import (
    HIGH_BITS,
    HIGH_ROWS,
    HIGH_WORK_REQUIRED,
    LOW_BITS,
    LOW_ROWS,
    Coefficients,
    RowXor,
    _blocks,
    _check_choice,
    _fanout,
    _monomial_charge,
    _xor_monomial,
    coefficient_planes,
    factor_columns,
)
from .endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay


@dataclass(frozen=True)
class Equality:
    """Five-bit predicate with an explicit negative-control and repayment frame."""

    inversions: tuple[int, ...]
    products: tuple[tuple[int, int, int], ...]

    @property
    def flag(self) -> int:
        return self.products[-1][-1]

    def repay(self, tape: GateTape) -> None:
        for product in reversed(self.products):
            tape.del_and(*product)
        for wire in reversed(self.inversions):
            tape.x(wire)


def prepare_equality(tape: GateTape, address: Sequence[int], work: Sequence[int], row: int) -> Equality:
    if (
        len(address) != HIGH_BITS
        or len(work) != HIGH_WORK_REQUIRED
        or len(set((*address, *work))) != HIGH_BITS + HIGH_WORK_REQUIRED
        or min(*address, *work) < 0
        or not 0 <= row < HIGH_ROWS
    ):
        raise ValueError("Invalid high dictionary equality layout")
    a, b, c, d, e = address
    flag, w1, w2, w3 = work
    inversions = tuple(wire for bit, wire in enumerate(address) if not row >> bit & 1)
    products = ((a, b, w1), (w1, c, w2), (w2, d, w3), (w3, e, flag))
    for wire in inversions:
        tape.x(wire)
    for product in products:
        tape.init_and(*product)
    return Equality(inversions, products)


def verify_equality_repayments(events: Sequence[GateEvent]) -> None:
    """Prove unchanged live factors and explicit INIT ownership for every DEL."""
    last_write: dict[int, int] = {}
    live: dict[int, tuple[int, tuple[int, ...]]] = {}
    for position, event in enumerate(events):
        target = event.wires[-1]
        if event.operation == "DEL_AND":
            original = live.pop(target, None)
            if original is None:
                raise ValueError("Dictionary repayment has no original initialization")
            created, factors = original
            if event.wires[:-1] != factors or any(last_write.get(wire, -1) > created for wire in factors):
                raise ValueError("Dictionary repayment differs from its original live factors")
        elif target in live:
            raise ValueError("Dictionary operation overwrites a live equality product")
        elif event.operation == "INIT_AND":
            live[target] = position, event.wires[:-1]
        last_write[target] = position
    if live:
        raise ValueError("Dictionary left a live equality product")


def verify_equality_primitive() -> int:
    """Cover both values of the low control and dirty output for every high row."""
    states = tuple(range(1 << (HIGH_BITS + 2)))
    inputs = tuple((state & (HIGH_ROWS - 1)) | ((state >> HIGH_BITS) << 9) for state in states)
    initial = bitplanes(inputs, 11)
    ones = (1 << len(inputs)) - 1
    for row in range(HIGH_ROWS):
        tape = GateTape()
        equality = prepare_equality(tape, tuple(range(5)), (5, 6, 7, 8), row)
        tape.ccx(equality.flag, 9, 10)
        equality.repay(tape)
        verify_equality_repayments(tape.events)
        expected = tuple(
            state ^ ((int(state & (HIGH_ROWS - 1) == row) & (state >> 9 & 1)) << 10) for state in inputs
        )
        result = replay(tape.events, initial, ones)
        if result != bitplanes(expected, 11) or replay(tape.events, result, ones) != initial:
            raise ValueError("Dictionary equality failed dirty-output or repeated-use replay")
    return HIGH_ROWS * len(inputs)


def emit_high_dictionary(
    tape: GateTape,
    addresses: Sequence[int],
    outputs: Sequence[int],
    high_work: Sequence[int],
    low_caches: Sequence[int],
    delta: Mapping[int, int],
    *,
    order: str,
    row_xor: RowXor | None = None,
) -> dict:
    """Emit the complete address-conditioned XOR, retaining the registered low schedule."""
    layout = (*addresses, *outputs, *high_work, *low_caches)
    if (
        len(addresses) != LOW_BITS + HIGH_BITS
        or len(high_work) < HIGH_WORK_REQUIRED
        or len(set(layout)) != len(layout)
        or min(layout) < 0
        or any(word >= 1 << len(outputs) for word in delta.values())
    ):
        raise ValueError("Invalid physical high dictionary chart or writer output")
    planes = coefficient_planes(delta)
    blocks = _blocks(planes, len(low_caches), order)
    _check_choice(row_xor, blocks)
    first = len(tape.events)
    low_addresses, high_addresses = addresses[:LOW_BITS], addresses[LOW_BITS:]
    work = high_work[:HIGH_WORK_REQUIRED]
    predicates = []
    low_preparation = terms = mixed = rank = 0

    def serve(block: int | None, matrices: Sequence[Coefficients], controls: Sequence[int | None]) -> None:
        nonlocal rank, terms, mixed
        rank += sum(len(factor_columns(matrix)) for matrix in matrices)
        for row, directions in enumerate(zip(*matrices, strict=True)):
            products = tuple(
                (control, direction)
                for control, direction in zip(controls, directions, strict=True)
                if direction
            )
            if not products:
                continue
            start = len(tape.events) - first
            equality = prepare_equality(tape, high_addresses, work, row)
            write = len(tape.events) - first
            for control, direction in products:
                _fanout(tape, outputs, direction, control, equality.flag)
                mixed += control is not None
            repay = len(tape.events) - first
            equality.repay(tape)
            predicates.append(
                {
                    "block": block,
                    "high_row": row,
                    "wire": equality.flag,
                    "products": [(control, hex(direction)) for control, direction in products],
                    "prepare_write_repay_cuts": (start, write, repay, len(tape.events) - first),
                }
            )
            terms += len(products)

    serve(None, (planes[0],), (None,))
    for block, masks in enumerate(blocks):
        controls = low_caches[: len(masks)]
        pairs = tuple(zip(masks, controls, strict=True))
        for mask, target in pairs:
            _xor_monomial(tape, low_addresses, mask, target, work)
            low_preparation += _monomial_charge(mask.bit_count())
        matrices = [planes[mask] for mask in masks]
        transform = row_xor[1:] if row_xor is not None and block == row_xor[0] else None
        if transform is not None:
            source, target = transform
            tape.cx(controls[source], controls[target])
            matrices[source] = tuple(a ^ b for a, b in zip(matrices[source], matrices[target], strict=True))
        serve(block, matrices, controls)
        if transform is not None:
            source, target = transform
            tape.cx(controls[source], controls[target])
        for mask, target in reversed(pairs):
            _xor_monomial(tape, low_addresses, mask, target, work)

    events = tape.events[first:]
    verify_equality_repayments(events)
    counts = gate_counts(events)
    high_preparation = HIGH_WORK_REQUIRED * len(predicates)
    if (
        counts["charged"] != high_preparation + mixed + 2 * low_preparation
        or counts.get("INIT_AND", 0) != high_preparation
        or counts.get("DEL_AND", 0) != high_preparation
    ):
        raise ValueError("Dictionary charged objective and emitted event counts disagree")
    used = {wire for event in events for wire in event.wires}
    return {
        "backend": "shared_high_row_dictionary",
        "binding_sha256": identity(
            (
                dict(delta),
                tuple(addresses),
                tuple(outputs),
                tuple(high_work),
                tuple(low_caches),
                blocks,
                row_xor,
                "zero_outside_supplied_folded_rows",
            )
        ),
        "order": order,
        "row_xor": row_xor,
        "block_masks": blocks,
        "synthesis_extension": {
            "policy": "zero_outside_supplied_folded_rows",
            "domain_size": LOW_ROWS * HIGH_ROWS,
            "supplied_rows": len(delta),
        },
        "counts": counts,
        "high_preparations": len(predicates),
        "high_prepare_and_cleanup_charge": high_preparation,
        "low_preparation_and_cleanup": 2 * low_preparation,
        "mixed_products": mixed,
        "dictionary_terms": terms,
        "coefficient_rank_sum": rank,
        "dictionary_extra_terms_over_rank": terms - rank,
        "used_high_wires": tuple(wire for wire in high_work if wire in used),
        "used_low_wires": tuple(wire for wire in low_caches if wire in used),
        "predicate_lifetimes": predicates,
    }
