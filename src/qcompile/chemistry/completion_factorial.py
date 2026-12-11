"""Freeze the ANGLE completion tables and independently verify emitted writer tapes."""

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import cached_property
from hashlib import sha256
from typing import Any

from qcompile.io import canonical_json, identity

from .common_recovery import FOLDED_SELECTION, RAW_CHILD
from .endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay, require_wire_partition
from .endpoint_frames import set_indices
from .writer_composition import (
    EXTERNAL,
    WRITER_WIDTH,
    Allocation,
    Member,
    PreparedSlot,
    Router,
    compose_member,
    verify_member,
)
from .xag_writer import anf_transform

LEGAL_FOLDED_ROWS = 1228
PHYSICAL_ROWS = 2380
BODY_WORK_WIRES = 21
BODY_OUTPUT_WIRES = 95
WRAPPER_CHARGE = 16
_STATIC_ARITY = {"X": 1, "CX": 2, "CCX": 3}


@dataclass(frozen=True)
class FullTable:
    """Canonical JSON binds increasing address indices and physical wire order.

    Bit i of an address or output word denotes element i of its named wire
    order. The sequence of values is indexed by the unsigned integer address.
    """

    address_wires: tuple[int, ...]
    output_wires: tuple[int, ...]
    values: tuple[int, ...]

    def __post_init__(self) -> None:
        wires = (*self.address_wires, *self.output_wires)
        if not self.address_wires or not self.output_wires or len(wires) != len(set(wires)):
            raise ValueError("Completion requires distinct address and output wires")
        if len(self.values) != 1 << len(self.address_wires):
            raise ValueError("Completion table does not cover its full address domain")
        if any(type(word) is not int or not 0 <= word < 1 << len(self.output_wires) for word in self.values):
            raise ValueError("Completion value exceeds the registered output word")

    @cached_property
    def canonical_bytes(self) -> bytes:
        return canonical_json(
            {
                "schema": "angle-full-completion-table-v1",
                "address_wires": self.address_wires,
                "output_wires": self.output_wires,
                "values": self.values,
            }
        )

    @cached_property
    def sha256(self) -> str:
        return sha256(self.canonical_bytes).hexdigest()

    @cached_property
    def anf(self) -> tuple[int, ...]:
        return anf_transform(self.values)

    def cofactors(self) -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
        half = len(self.values) // 2
        low, high = self.values[:half], self.values[half:]
        return low, high, tuple(left ^ right for left, right in zip(low, high, strict=True))


@dataclass(frozen=True)
class CompletionTables:
    zero: FullTable
    alternate: FullTable

    def select(self, extension: str) -> FullTable:
        match extension:
            case "zero":
                return self.zero
            case "alternate":
                return self.alternate
            case _:
                raise ValueError(f"Unknown ANGLE completion: {extension}")


@dataclass(frozen=True)
class WriterLayout:
    address_wires: tuple[int, ...]
    output_wires: tuple[int, ...]
    work_wires: tuple[int, ...]
    lease_wires: tuple[int, ...]
    raw_child: int = RAW_CHILD
    width: int = WRITER_WIDTH

    def __post_init__(self) -> None:
        require_wire_partition(
            {
                "address": self.address_wires,
                "output": self.output_wires,
                "work": self.work_wires,
                "raw_child": (self.raw_child,),
            },
            self.width,
        )
        if len(set(self.lease_wires)) != len(self.lease_wires) or not set(self.lease_wires) <= set(
            self.work_wires
        ):
            raise ValueError("Completion leases must be separately owned work wires")

    def record(self) -> dict[str, object]:
        return asdict(self)


def writer_layout(prepared: PreparedSlot) -> WriterLayout:
    """Admit exactly the fixed B128 allocation and affine clean leases."""
    leases = tuple(lease.wire for lease in prepared.leases)
    if len(prepared.active) != BODY_OUTPUT_WIRES or len(prepared.slot.physical_to_folded) != PHYSICAL_ROWS:
        raise ValueError("Completion requires the fixed 95-output B128 physical member")
    work = (*range(EXTERNAL, WRITER_WIDTH), *leases)
    if len(work) != BODY_WORK_WIRES:
        raise ValueError("Completion requires eleven external work wires and ten affine leases")
    return WriterLayout(FOLDED_SELECTION, prepared.active, work, leases)


def completion_tables(prepared: PreparedSlot) -> CompletionTables:
    """Freeze both legal extensions and check the ANF completion round trip."""
    layout = writer_layout(prepared)
    legal = tuple(range(LEGAL_FOLDED_ROWS))
    if set(prepared.slot.folded) != set(legal) or set(prepared.delta) != set(legal):
        raise ValueError("Completion requires the exact contiguous legal folded support")
    size = 1 << len(layout.address_wires)
    off_support = (0,) * (size - LEGAL_FOLDED_ROWS)
    zero = FullTable(
        layout.address_wires,
        layout.output_wires,
        tuple(prepared.delta[address] for address in legal) + off_support,
    )
    alternate_anf = zero.anf[:LEGAL_FOLDED_ROWS] + off_support
    alternate = FullTable(layout.address_wires, layout.output_wires, anf_transform(alternate_anf))
    if (
        anf_transform(zero.anf) != zero.values
        or alternate.anf != alternate_anf
        or alternate.values[:LEGAL_FOLDED_ROWS] != zero.values[:LEGAL_FOLDED_ROWS]
    ):
        raise ValueError("Alternate ANF completion does not preserve the full legal table")
    return CompletionTables(zero, alternate)


def _cofactor_diagnostic(words: tuple[int, ...]) -> dict[str, object]:
    bit_count = len(words).bit_length() - 1
    return {
        "nonzero_rows": sum(word != 0 for word in words),
        "unique_words": len(set(words)),
        "essential_bits": [
            bit
            for bit in range(bit_count)
            if any(word != words[row ^ (1 << bit)] for row, word in enumerate(words))
        ],
    }


def diagnostics(tables: CompletionTables) -> dict[str, dict[str, Any]]:
    """Reproduce the separate-ladder price and cofactor structure as diagnostics."""
    return {
        extension: {
            "table_sha256": table.sha256,
            "literal_charge": sum(
                max(0, 2 * mask.bit_count() - 3) for mask, word in enumerate(table.anf) if word
            ),
            "cofactors": {
                name: _cofactor_diagnostic(values)
                for name, values in zip(("low", "high", "difference"), table.cofactors(), strict=True)
            },
        }
        for extension, table in (("zero", tables.zero), ("alternate", tables.alternate))
    }


def verify_reference_diagnostics(
    lanes: Mapping[str, CompletionTables], findings: Mapping[str, Any]
) -> dict[str, dict[str, dict[str, Any]]]:
    """Require the actual two slot-zero lanes to reproduce the pinned review."""
    reported_literal = findings["point2"]["literal_prices_by_lane"]
    reported_cofactors = findings["structure_observations"]
    if lanes.keys() != reported_literal.keys() or lanes.keys() != reported_cofactors.keys():
        raise ValueError("Completion diagnostics do not bind both reviewed physical lanes")
    observations = {lane: diagnostics(tables) for lane, tables in lanes.items()}
    for lane, observed in observations.items():
        if (
            [observed["zero"]["literal_charge"], observed["alternate"]["literal_charge"]]
            != reported_literal[lane]
            or observed["zero"]["cofactors"] != reported_cofactors[lane]["old"]
            or observed["alternate"]["cofactors"] != reported_cofactors[lane]["alternate"]
        ):
            raise ValueError(f"Completion diagnostics differ from the pinned {lane} observations")
    return observations


def _ordered_events(events: Sequence[GateEvent]) -> tuple[tuple[str, tuple[int, ...]], ...]:
    return tuple((event.operation, event.wires) for event in events)


def _verify_discipline(layout: WriterLayout, events: Sequence[GateEvent]) -> None:
    controls = set(layout.address_wires) | set(layout.work_wires)
    targets = set(layout.output_wires) | set(layout.work_wires)
    for event in events:
        if len(event.wires) != _STATIC_ARITY.get(event.operation) or len(set(event.wires)) != len(
            event.wires
        ):
            raise ValueError("Completion tape has an invalid static gate or aliased operands")
        *inputs, target = event.wires
        if target not in targets or any(wire not in controls for wire in inputs):
            raise ValueError("Completion tape violates address-only controls or write-only output ownership")


def verify_full_table(
    table: FullTable, layout: WriterLayout, events: Sequence[GateEvent]
) -> dict[str, object]:
    """Check all full-table values plus an arbitrary dirty-output proof.

    Each gate leaves address and raw-child wires unchanged. All work updates
    are independent of every output because no output is a control. Each
    output is only XORed with a function of address and initially clean work.
    Exhaustively replaying zero output therefore proves the same XOR on every
    dirty output word, while the independent boundary check proves clean work.
    """
    if (table.address_wires, table.output_wires) != (layout.address_wires, layout.output_wires):
        raise ValueError("Completion table wire order differs from the writer layout")
    _verify_discipline(layout, events)
    rows = len(table.values)
    initial = bitplanes(
        tuple(sum(1 << layout.address_wires[bit] for bit in set_indices(address)) for address in range(rows)),
        layout.width,
    )
    final = replay(events, initial, (1 << rows) - 1)
    expected = bitplanes(table.values, len(layout.output_wires))
    if any(final[wire] != plane for wire, plane in zip(layout.output_wires, expected, strict=True)):
        raise ValueError("Completion tape does not reproduce the registered full table")
    if any(final[wire] != initial[wire] for wire in (*layout.address_wires, layout.raw_child)):
        raise ValueError("Completion tape did not preserve the address or raw child")
    if any(final[wire] for wire in layout.work_wires):
        raise ValueError("Completion tape left dirty work at the public boundary")
    return {
        "schema": "angle-static-write-only-output-proof-v1",
        "full_table_sha256": table.sha256,
        "ordered_body_event_sha256": identity(_ordered_events(events)),
        "full_table_rows_verified": rows,
        "arbitrary_output_bits": len(layout.output_wires),
        "arbitrary_dirty_output_verified": True,
        "work_restored": True,
        "static_body_phase_proved": True,
    }


def _compose_body(prepared: PreparedSlot, events: Sequence[GateEvent], router: Router) -> Member:
    layout = writer_layout(prepared)
    _verify_discipline(layout, events)

    def write(tape: GateTape, *_: object) -> None:
        tape.events.extend(events)

    allocation = Allocation(layout.width, layout.work_wires, ())
    return compose_member(prepared, allocation, write, router)


def wrapper_record(prepared: PreparedSlot, router: Router) -> dict[str, object]:
    """Pin the exact untouched stages measured from the existing member composer."""
    member = _compose_body(prepared, (), router)
    stages = tuple((name, _ordered_events(events)) for name, events in member.stages if name != "writer")
    counts = {name: gate_counts(events) for name, events in member.stages if name != "writer"}
    charge = sum(stage["charged"] for stage in counts.values())
    if charge != WRAPPER_CHARGE:
        raise ValueError("Completion wrappers differ from the fixed budget premise")
    return {"ordered_stage_sha256": identity(stages), "stages": counts, "charge": charge}


def compose_verified_member(prepared: PreparedSlot, events: Sequence[GateEvent], router: Router) -> Member:
    """Independently replay both physical endpoints through the fixed member wrappers."""
    member = _compose_body(prepared, events, router)
    charge = sum(event.charge for name, stage in member.stages if name != "writer" for event in stage)
    if charge != WRAPPER_CHARGE:
        raise ValueError("Completion wrappers differ from the fixed budget premise")
    verify_member(member)
    return member
