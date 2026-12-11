"""Reconstruct centered BASE factors and prove their fully paid ANGLE body."""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import astuple, dataclass
from functools import cached_property
from itertools import batched

from qcompile.chemistry.block_bilinear import _fanout, coefficient_planes
from qcompile.chemistry.completion_factorial import FullTable, WriterLayout
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts
from qcompile.chemistry.endpoint_frames import set_indices
from qcompile.chemistry.xag_writer import anf_transform
from qcompile.io import identity

LOW_BITS = 6
HIGH_BITS = 5
LOW_ROWS, HIGH_ROWS = 1 << LOW_BITS, 1 << HIGH_BITS
TERM_CAP = 4096
STATE_CAP = 100_000
EVENT_CAP = 250_000
LOW_CACHE, HIGH_CACHE = 8, 6
SCHEDULE_SCHEMA = "angle-base-paid-factor-schedule-v2"
SCHEDULER = "ascending-indicator-batches-shared-anf-prefix-v1"
SCHEDULER_POLICY = {
    "id": SCHEDULER,
    "low_cache_flags": LOW_CACHE,
    "high_cache_flags": HIGH_CACHE,
    "address_variable_order": "recorded physical axis order ascending",
    "batch_order": "ascending compact indicator integers, first low then high",
    "prefix_edge_order": "ascending mask with its highest-index variable added last",
    "mixed_output_pivot": "first set output bit in registered wire order",
    "counted_scheduler_states": "each visited prefix node and each mixed-coupling attempt",
    "factor_retention": "reuse identical live axis factors within a batch, literal reverse cleanup",
    "candidate_state_cap": STATE_CAP,
    "candidate_event_cap": EVENT_CAP,
}
_ARITY = {"X": 1, "CX": 2, "CCX": 3}
_OWNERS = {
    "constant",
    "pure_low",
    "pure_high",
    "low_factor_prepare",
    "low_factor_cleanup",
    "high_factor_prepare",
    "high_factor_cleanup",
    "mixed_coupling",
}

type FactorTerm = tuple[int, int, int]
type Events = tuple[GateEvent, ...]


@dataclass(frozen=True)
class CenteredTensor:
    """Zero-axis-centered truth basis, with compact nonzero low/high indices."""

    table_sha256: str
    output_bits: int
    constant: int
    pure_low: tuple[int, ...]
    pure_high: tuple[int, ...]
    mixed: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if (
            not 1 <= self.output_bits <= 95
            or len(self.pure_low) != LOW_ROWS
            or len(self.pure_high) != HIGH_ROWS
            or self.pure_low[0] != 0
            or self.pure_high[0] != 0
            or len(self.mixed) != LOW_ROWS - 1
            or any(len(row) != HIGH_ROWS - 1 for row in self.mixed)
        ):
            raise ValueError("Invalid centered BASE coordinates or zero axes")
        for word in (self.constant, *self.pure_low, *self.pure_high, *(v for row in self.mixed for v in row)):
            if type(word) is not int or not 0 <= word < 1 << self.output_bits:
                raise ValueError("BASE coordinate exceeds its ordered output bits")

    def record(self) -> dict:
        return {
            "schema": "angle-base-centered-truth-tensor-v2",
            "table_sha256": self.table_sha256,
            "axis_order": ("nonzero_low_truth_index", "nonzero_high_truth_index", "output_wire_index"),
            "basis": "bit i is low/high truth index i+1, bit k is physical output index k",
            "shape": (LOW_ROWS - 1, HIGH_ROWS - 1, self.output_bits),
            "constant": self.constant,
            "pure_low": self.pure_low,
            "pure_high": self.pure_high,
            "mixed": self.mixed,
        }

    @cached_property
    def sha256(self) -> str:
        return identity(self.record())


def reconstruct_words(
    tensor: CenteredTensor, mixed: Sequence[Sequence[int]] | None = None
) -> tuple[int, ...]:
    centered = tensor.mixed if mixed is None else mixed
    return tuple(
        tensor.constant
        ^ tensor.pure_low[low]
        ^ tensor.pure_high[high]
        ^ (centered[low - 1][high - 1] if low and high else 0)
        for high in range(HIGH_ROWS)
        for low in range(LOW_ROWS)
    )


def _legacy_coordinates(tensor: CenteredTensor) -> dict:
    """Match GlobalTensor's pure-high, low ANF index m-1 and unshifted high banks."""
    return {
        "pure_high": tuple(tensor.constant ^ word for word in tensor.pure_high),
        "pure_low": anf_transform(tensor.pure_low)[1:],
        "slices": (
            (0,) * (LOW_ROWS - 1),
            *(anf_transform((0, *(row[high] for row in tensor.mixed)))[1:] for high in range(HIGH_ROWS - 1)),
        ),
    }


def verify_legacy_round_trip(table: FullTable, tensor: CenteredTensor) -> dict:
    """Independently compare to the historical low-ANF transform and invert every bank."""
    if table.sha256 != tensor.table_sha256 or len(table.values) != LOW_ROWS * HIGH_ROWS:
        raise ValueError("BASE tensor does not bind the same full table")
    legacy = _legacy_coordinates(tensor)
    planes = coefficient_planes(dict(enumerate(table.values)))
    forward_reference = {
        "pure_high": planes[0],
        "pure_low": tuple(row[0] for row in planes[1:]),
        "slices": tuple(tuple(row[high] ^ row[0] for row in planes[1:]) for high in range(HIGH_ROWS)),
    }
    if legacy != forward_reference:
        raise ValueError("BASE truth coordinates disagree with the historical low-ANF/high-truth basis")
    constant = legacy["pure_high"][0]
    banks = tuple(anf_transform((0, *row)) for row in legacy["slices"])
    round_trip = CenteredTensor(
        table.sha256,
        tensor.output_bits,
        constant,
        anf_transform((0, *legacy["pure_low"])),
        tuple(constant ^ word for word in legacy["pure_high"]),
        tuple(tuple(bank[low] for bank in banks[1:]) for low in range(1, LOW_ROWS)),
    )
    if round_trip != tensor or reconstruct_words(round_trip) != table.values:
        raise ValueError("Historical coordinate inverse did not reproduce all registered table words")
    return {
        "schema": "angle-base-legacy-coordinate-round-trip-v2",
        "full_table_sha256": table.sha256,
        "centered_tensor_sha256": tensor.sha256,
        "historical_coordinates_sha256": identity(legacy),
        "words_verified": len(table.values),
        "zero_axes_verified": True,
        "low_anf_mask_lsb": 1,
        "historical_high_bank_keeps_zero_bit": True,
        "pure_high_includes_constant": True,
    }


def centered_tensor(table: FullTable) -> CenteredTensor:
    if len(table.address_wires) != LOW_BITS + HIGH_BITS:
        raise ValueError("BASE requires the fixed 6+5 physical address partition")
    words = table.values
    constant = words[0]
    low = tuple(value ^ constant for value in words[:LOW_ROWS])
    high = tuple(words[bank * LOW_ROWS] ^ constant for bank in range(HIGH_ROWS))
    mixed = tuple(
        tuple(
            words[local + LOW_ROWS * bank] ^ constant ^ low[local] ^ high[bank]
            for bank in range(1, HIGH_ROWS)
        )
        for local in range(1, LOW_ROWS)
    )
    tensor = CenteredTensor(table.sha256, len(table.output_wires), constant, low, high, mixed)
    verify_legacy_round_trip(table, tensor)
    return tensor


def canonical_terms(terms: Sequence[FactorTerm], *, output_bits: int = 95) -> tuple[FactorTerm, ...]:
    """For the mathematical canonical form, cancel identical triples over GF(2)."""
    if len(terms) > TERM_CAP or not 1 <= output_bits <= 95:
        raise ValueError("BASE decomposition exceeds its registered term or output cap")
    present: set[FactorTerm] = set()
    for low, high, direction in terms:
        if (
            any(type(value) is not int for value in (low, high, direction))
            or not 0 < low < 1 << (LOW_ROWS - 1)
            or not 0 < high < 1 << (HIGH_ROWS - 1)
            or not 0 < direction < 1 << output_bits
        ):
            raise ValueError("BASE factor has a zero component, invalid truth index or output padding")
        present.symmetric_difference_update(((low, high, direction),))
    return tuple(sorted(present))


def verify_terms(tensor: CenteredTensor, terms: Sequence[FactorTerm]) -> str:
    """Reconstruct every mixed coefficient from canonical full-rank-one terms."""
    canonical = canonical_terms(terms, output_bits=tensor.output_bits)
    if tuple(terms) != canonical:
        raise ValueError("Stored BASE factors are not in canonical XOR-cancelled order")
    actual = [[0] * (HIGH_ROWS - 1) for _ in range(LOW_ROWS - 1)]
    for low, high, direction in canonical:
        high_indices = tuple(set_indices(high))
        for row in set_indices(low):
            values = actual[row]
            for col in high_indices:
                values[col] ^= direction
    if tuple(map(tuple, actual)) != tensor.mixed:
        raise ValueError("BASE factors do not reconstruct every mixed coefficient")
    return identity(canonical)


def initial_terms(tensor: CenteredTensor) -> tuple[FactorTerm, ...]:
    """Group equal nonzero output directions only within the same low row."""
    result = []
    for low, row in enumerate(tensor.mixed):
        groups: dict[int, int] = {}
        for high, direction in enumerate(row):
            if direction:
                groups[direction] = groups.get(direction, 0) | 1 << high
        result.extend((1 << low, indicator, direction) for direction, indicator in groups.items())
    terms = tuple(sorted(result))
    verify_terms(tensor, terms)
    return terms


@dataclass(frozen=True)
class OwnedSpan:
    owner: str
    start: int
    stop: int


@dataclass(frozen=True)
class FactorLifetime:
    axis: str
    indicator: int
    wire: int
    start: int
    ready: int
    cleanup: int
    stop: int


@dataclass(frozen=True)
class Coupling:
    start: int
    stop: int
    low_lifetime: int
    high_lifetime: int
    direction: int


@dataclass(frozen=True)
class FactorSchedule:
    """Saved event tape plus disjoint owners and the mixed-control lifetimes."""

    tensor_sha256: str
    factor_sha256: str
    events: Events
    owners: tuple[OwnedSpan, ...]
    lifetimes: tuple[FactorLifetime, ...]
    blocks: tuple[Coupling, ...]
    scheduler_states: int
    peak_work: int

    @cached_property
    def serialized_events(self) -> tuple[tuple[str, tuple[int, ...]], ...]:
        return tuple((event.operation, event.wires) for event in self.events)

    @cached_property
    def tape_sha256(self) -> str:
        return identity(self.serialized_events)

    def record(self) -> dict:
        counts = gate_counts(self.events)
        paid = Counter({owner: 0 for owner in sorted(_OWNERS)})
        for span in self.owners:
            paid[span.owner] += sum(event.charge for event in self.events[span.start : span.stop])
        distinct = {
            axis: {item.indicator for item in self.lifetimes if item.axis == axis} for axis in ("low", "high")
        }
        return {
            "schema": SCHEDULE_SCHEMA,
            "scheduler": SCHEDULER,
            "scheduler_policy": SCHEDULER_POLICY,
            "tensor_sha256": self.tensor_sha256,
            "factor_sha256": self.factor_sha256,
            "tape_sha256": self.tape_sha256,
            "events": self.serialized_events,
            "owners": tuple(astuple(span) for span in self.owners),
            "lifetimes": tuple(astuple(row) for row in self.lifetimes),
            "coupling_blocks": tuple(astuple(block) for block in self.blocks),
            "scheduler_states": self.scheduler_states,
            "emitted_events": len(self.events),
            "complete_body_cost": counts["charged"],
            "executed_nonlinear_evaluations": counts.get("CCX", 0),
            "peak_work": self.peak_work,
            "gate_counts": counts,
            "paid_ccx_by_owner": dict(paid),
            "distinct_low_factors": len(distinct["low"]),
            "distinct_high_factors": len(distinct["high"]),
            "factor_preparations": len(self.lifetimes),
            "factor_recreations": len(self.lifetimes) - sum(map(len, distinct.values())),
            "factor_reuses": 2 * len(self.blocks) - len(self.lifetimes),
        }

    @classmethod
    def from_record(cls, record: Mapping) -> "FactorSchedule":
        if record.get("schema") != SCHEDULE_SCHEMA or record.get("scheduler") != SCHEDULER:
            raise ValueError("Unsupported saved BASE factor schedule")
        if len(record["events"]) > EVENT_CAP or len(record["coupling_blocks"]) > TERM_CAP:
            raise ValueError("Saved BASE schedule exceeds the frozen tape or mixed-block cap")
        schedule = cls(
            record["tensor_sha256"],
            record["factor_sha256"],
            tuple(GateEvent(operation, tuple(wires)) for operation, wires in record["events"]),
            tuple(OwnedSpan(*row) for row in record["owners"]),
            tuple(FactorLifetime(*row) for row in record["lifetimes"]),
            tuple(Coupling(*row) for row in record["coupling_blocks"]),
            record["scheduler_states"],
            record["peak_work"],
        )
        if identity(schedule.record()) != identity(dict(record)):
            raise ValueError("Saved BASE tape, schedule ownership or claimed metrics do not match")
        return schedule


class FactorScheduleCensored(RuntimeError):
    """A capped physical scheduling attempt with no complete body price."""

    def __init__(self, reason: str, states: int, events: Sequence[GateEvent]) -> None:
        super().__init__(reason)
        self.reason = reason
        self.states = states
        self.emitted = len(events)
        self.partial_charge = sum(event.charge for event in events)

    def record(self) -> dict:
        return {
            "status": "resource_censored",
            "reason": self.reason,
            "scheduler_states": self.states,
            "emitted_events": self.emitted,
            "partial_paid_ccx": self.partial_charge,
            "complete_body_cost": None,
        }


class _Builder:
    def __init__(self, layout: WriterLayout, state_limit: int, event_limit: int) -> None:
        self.layout = layout
        self.state_limit = state_limit
        self.event_limit = event_limit
        self.events: list[GateEvent] = []
        self.owners: list[OwnedSpan] = []
        self.lifetimes: list[FactorLifetime] = []
        self.blocks: list[Coupling] = []
        self.states = 0
        self.peak_work = 0

    def state(self) -> None:
        if self.states == self.state_limit:
            raise FactorScheduleCensored("schedule_state_limit", self.states, self.events)
        self.states += 1

    def emit(self, owner: str, events: Sequence[GateEvent]) -> None:
        if len(self.events) + len(events) > self.event_limit:
            raise FactorScheduleCensored("tape_event_limit", self.states, self.events)
        if events:
            start = len(self.events)
            self.events.extend(events)
            self.owners.append(OwnedSpan(owner, start, len(self.events)))

    def prefix(
        self,
        owner: str,
        addresses: Sequence[int],
        targets: Sequence[int],
        words: Sequence[int],
        reserved: int,
    ) -> Events:
        """One ordered DFS evaluates each shared low/high monomial prefix once."""
        coefficient = anf_transform(words)
        children: dict[int, set[int]] = defaultdict(set)
        for mask, value in enumerate(coefficient):
            if value:
                while mask:
                    prior = mask ^ (1 << (mask.bit_length() - 1))
                    children[prior].add(mask)
                    mask = prior
        scratch = self.layout.work_wires[LOW_CACHE + HIGH_CACHE :]
        tape = GateTape()

        def visit(mask: int, control: int | None, depth: int) -> None:
            self.state()
            direction = coefficient[mask]
            for target in set_indices(direction):
                if control is None:
                    tape.x(targets[target])
                else:
                    tape.cx(control, targets[target])
            for child in sorted(children.get(mask, ())):
                high_bit = addresses[child.bit_length() - 1]
                if control is None:
                    visit(child, high_bit, depth)
                else:
                    if depth == len(scratch):
                        raise FactorScheduleCensored("work_limit", self.states, self.events)
                    product = scratch[depth]
                    self.peak_work = max(self.peak_work, reserved + depth + 1)
                    tape.ccx(control, high_bit, product)
                    visit(child, product, depth + 1)
                    tape.ccx(control, high_bit, product)

        if children or coefficient[0]:
            visit(0, None, 0)
        self.emit(owner, tape.events)
        return tuple(tape.events)

    def prepare(
        self, axis: str, factors: Sequence[int], wires: Sequence[int], reserved: int
    ) -> tuple[int, int, Events]:
        begin = len(self.events)
        low = axis == "low"
        addresses = self.layout.address_wires[:LOW_BITS] if low else self.layout.address_wires[LOW_BITS:]
        words = tuple(
            sum((((factor << 1) >> row) & 1) << index for index, factor in enumerate(factors))
            for row in range(1 << len(addresses))
        )
        self.peak_work = max(self.peak_work, reserved)
        ops = self.prefix(f"{axis}_factor_prepare", addresses, wires, words, reserved)
        return begin, len(self.events), ops

    def group(self, terms: Sequence[FactorTerm]) -> None:
        by_low: dict[int, list[tuple[int, int]]] = defaultdict(list)
        for low, high, direction in terms:
            by_low[low].append((high, direction))
        for lows in batched(sorted(by_low), LOW_CACHE):
            low_wires = self.layout.work_wires[: len(lows)]
            low_setup, low_ready, low_events = self.prepare("low", lows, low_wires, len(lows))
            lows_start = len(self.lifetimes)
            self.lifetimes.extend(
                FactorLifetime("low", indicator, wire, low_setup, low_ready, -1, -1)
                for indicator, wire in zip(lows, low_wires, strict=True)
            )
            by_high: dict[int, list[tuple[int, int]]] = defaultdict(list)
            for index, low in enumerate(lows, lows_start):
                for high, direction in by_low[low]:
                    by_high[high].append((index, direction))
            for highs in batched(sorted(by_high), HIGH_CACHE):
                high_wires = self.layout.work_wires[LOW_CACHE : LOW_CACHE + len(highs)]
                high_setup, high_ready, high_events = self.prepare(
                    "high", highs, high_wires, len(lows) + len(highs)
                )
                highs_start = len(self.lifetimes)
                for high_index, (indicator, wire) in enumerate(
                    zip(highs, high_wires, strict=True), highs_start
                ):
                    for low_index, direction in by_high[indicator]:
                        self.state()
                        gate = GateTape()
                        _fanout(
                            gate, self.layout.output_wires, direction, self.lifetimes[low_index].wire, wire
                        )
                        start = len(self.events)
                        self.emit("mixed_coupling", gate.events)
                        self.blocks.append(
                            Coupling(start, len(self.events), low_index, high_index, direction)
                        )
                high_cleanup = len(self.events)
                self.emit("high_factor_cleanup", tuple(reversed(high_events)))
                self.lifetimes.extend(
                    FactorLifetime(
                        "high", indicator, wire, high_setup, high_ready, high_cleanup, len(self.events)
                    )
                    for indicator, wire in zip(highs, high_wires, strict=True)
                )
            low_cleanup = len(self.events)
            self.emit("low_factor_cleanup", tuple(reversed(low_events)))
            for index, (indicator, wire) in enumerate(zip(lows, low_wires, strict=True), lows_start):
                self.lifetimes[index] = FactorLifetime(
                    "low", indicator, wire, low_setup, low_ready, low_cleanup, len(self.events)
                )


def _check_inputs(table: FullTable, tensor: CenteredTensor, layout: WriterLayout) -> None:
    if (
        table.sha256 != tensor.table_sha256
        or reconstruct_words(tensor) != table.values
        or (table.address_wires, table.output_wires) != (layout.address_wires, layout.output_wires)
        or len(layout.address_wires) != LOW_BITS + HIGH_BITS
        or len(layout.output_wires) != tensor.output_bits
        or len(layout.work_wires) != 21
    ):
        raise ValueError("BASE body layout or reconstructed tensor differs from the frozen table")


def compile_factor_body(
    table: FullTable,
    tensor: CenteredTensor,
    terms: Sequence[FactorTerm],
    layout: WriterLayout,
    *,
    state_limit: int = STATE_CAP,
    event_limit: int = EVENT_CAP,
) -> FactorSchedule:
    """Emit the complete paid body, or raise a scoped no-cost scheduling censor."""
    _check_inputs(table, tensor, layout)
    if (
        type(state_limit) is not int
        or type(event_limit) is not int
        or not 0 <= state_limit <= STATE_CAP
        or not 0 <= event_limit <= EVENT_CAP
    ):
        raise ValueError("BASE scheduler limits exceed the frozen candidate policy")
    factor_digest = verify_terms(tensor, terms)
    builder = _Builder(layout, state_limit, event_limit)
    builder.emit(
        "constant", tuple(GateEvent("X", (layout.output_wires[i],)) for i in set_indices(tensor.constant))
    )
    builder.prefix("pure_low", layout.address_wires[:LOW_BITS], layout.output_wires, tensor.pure_low, 0)
    builder.prefix("pure_high", layout.address_wires[LOW_BITS:], layout.output_wires, tensor.pure_high, 0)
    builder.group(terms)
    return FactorSchedule(
        tensor.sha256,
        factor_digest,
        tuple(builder.events),
        tuple(builder.owners),
        tuple(builder.lifetimes),
        tuple(builder.blocks),
        builder.states,
        builder.peak_work,
    )


def _check_ledger(schedule: FactorSchedule, layout: WriterLayout) -> dict[int, OwnedSpan]:
    if (
        type(schedule.scheduler_states) is not int
        or not len(schedule.blocks) <= schedule.scheduler_states <= STATE_CAP
        or len(schedule.events) > EVENT_CAP
        or len(schedule.blocks) > TERM_CAP
        or not 0 <= schedule.peak_work <= len(layout.work_wires)
    ):
        raise ValueError("BASE saved tape exceeds its registered scheduler, event or work cap")
    cursor = 0
    by_start = {}
    for span in schedule.owners:
        if span.owner not in _OWNERS or not cursor == span.start < span.stop <= len(schedule.events):
            raise ValueError("BASE paid event owners do not form one disjoint chronological partition")
        by_start[span.start] = span
        cursor = span.stop
    if cursor != len(schedule.events):
        raise ValueError("BASE paid event owners omit part of the tape")
    for item in schedule.lifetimes:
        allowed = (
            layout.work_wires[:LOW_CACHE]
            if item.axis == "low"
            else layout.work_wires[LOW_CACHE : LOW_CACHE + HIGH_CACHE]
        )
        masks = LOW_ROWS if item.axis == "low" else HIGH_ROWS
        if (
            item.axis not in {"low", "high"}
            or item.wire not in allowed
            or not 0 < item.indicator < 1 << (masks - 1)
            or not 0 <= item.start < item.ready < item.cleanup < item.stop <= cursor
            or by_start.get(item.start) != OwnedSpan(f"{item.axis}_factor_prepare", item.start, item.ready)
            or by_start.get(item.cleanup) != OwnedSpan(f"{item.axis}_factor_cleanup", item.cleanup, item.stop)
        ):
            raise ValueError("BASE factor lifetime exceeds its owned physical flag or preparation ledger")
        if schedule.events[item.cleanup : item.stop] != tuple(
            reversed(schedule.events[item.start : item.ready])
        ):
            raise ValueError("BASE factor cleanup is not the literal inverse of its saved preparation")
    return by_start


def _indicator_plane(axis: str, mask: int) -> int:
    word = mask << 1
    if axis == "low":
        return sum(word << (high * LOW_ROWS) for high in range(HIGH_ROWS))
    return sum(((1 << LOW_ROWS) - 1) << (bank * LOW_ROWS) for bank in set_indices(word))


class _SavedProof:
    """Track exact address truth, reached work lifetimes and admitted output blocks."""

    def __init__(self, table: FullTable, layout: WriterLayout, schedule: FactorSchedule) -> None:
        self.table = table
        self.layout = layout
        self.schedule = schedule
        self.rows = len(table.values)
        self.ones = (1 << self.rows) - 1
        self.initial = bitplanes(
            tuple(
                sum(1 << layout.address_wires[bit] for bit in set_indices(address))
                for address in range(self.rows)
            ),
            layout.width,
        )
        self.state = self.initial.copy()
        self.allowed_inputs = set(layout.address_wires) | set(layout.work_wires)
        self.outputs = set(layout.output_wires)
        self.scratch = set(layout.work_wires[LOW_CACHE + HIGH_CACHE :])
        self.scratch_live: set[int] = set()
        self.owned: dict[int, int] = {}
        self.live: set[int] = set()
        self.peak_work = 0
        self.edges: dict[int, list[tuple[str, int]]] = defaultdict(list)
        for index, life in enumerate(schedule.lifetimes):
            for name in ("start", "ready", "cleanup", "stop"):
                self.edges[getattr(life, name)].append((name, index))
        order = {"stop": 0, "start": 1, "ready": 2, "cleanup": 3}
        for edges in self.edges.values():
            edges.sort(key=lambda edge: order[edge[0]])

    def _peak(self) -> None:
        self.peak_work = max(self.peak_work, len(self.owned) + len(self.scratch_live))

    def boundary(self, position: int) -> None:
        for name, index in self.edges.pop(position, ()):
            item = self.schedule.lifetimes[index]
            if name == "start":
                if item.wire in self.owned or self.state[item.wire]:
                    raise ValueError("BASE factor preparation borrowed an owned or dirty work flag")
                self.owned[item.wire] = index
            elif name == "stop":
                if self.state[item.wire] or self.owned.pop(item.wire, None) != index:
                    raise ValueError("BASE factor cleanup failed to restore its work flag")
            elif self.state[item.wire] != _indicator_plane(item.axis, item.indicator):
                raise ValueError("BASE factor truth differs at its registered ready or cleanup boundary")
            elif name == "ready":
                self.live.add(index)
            else:
                self.live.remove(index)
        self._peak()

    def plain(self, event: GateEvent, owner: str) -> None:
        wires = event.wires
        if (
            _ARITY.get(event.operation) != len(wires)
            or len(set(wires)) != len(wires)
            or any(control not in self.allowed_inputs for control in wires[:-1])
        ):
            raise ValueError(
                "BASE tape has nonstatic gates, coincident operands or an unproved output control"
            )
        target = wires[-1]
        if target in self.outputs:
            if owner not in {"constant", "pure_low", "pure_high"}:
                raise ValueError("BASE factor preparation wrote a dirty output")
        elif target not in self.scratch and (target not in self.owned or self.owned[target] in self.live):
            raise ValueError("BASE tape wrote an address, raw child, unowned flag or live factor")
        for control in wires[:-1]:
            if (
                control not in self.layout.address_wires
                and control not in self.scratch_live
                and control not in self.owned
            ):
                raise ValueError("BASE tape read a released or unowned work value")
        delta = self.ones
        for control in wires[:-1]:
            delta &= self.state[control]
        self.state[target] ^= delta
        if target in self.scratch:
            if self.state[target]:
                self.scratch_live.add(target)
            else:
                self.scratch_live.discard(target)
            self._peak()

    def coupling(self, block: Coupling) -> FactorTerm:
        if (
            block.low_lifetime not in self.live
            or block.high_lifetime not in self.live
            or self.scratch_live
            or any(position in self.edges for position in range(block.start + 1, block.stop))
            or not 0 < block.direction < 1 << len(self.layout.output_wires)
        ):
            raise ValueError("BASE coupling crossed a factor lifetime or observed unresolved scratch")
        low, high = (self.schedule.lifetimes[index] for index in (block.low_lifetime, block.high_lifetime))
        if low.axis != "low" or high.axis != "high" or low.wire == high.wire:
            raise ValueError("BASE coupling requires distinct live low and high factors")
        targets = tuple(self.layout.output_wires[index] for index in set_indices(block.direction))
        pivot, *others = targets
        fanout = tuple(GateEvent("CX", (pivot, other)) for other in others)
        expected = (*fanout, GateEvent("CCX", (low.wire, high.wire, pivot)), *reversed(fanout))
        if self.schedule.events[block.start : block.stop] != expected:
            raise ValueError("BASE dirty-output conjugation is not the exact balanced fanout block")

        # For arbitrary dirty values, CX(p,t); p ^= product; CX(p,t)
        # cancels the old p while adding product to t. The pivot itself gains
        # the same product. No gate may observe an intermediate basis.
        delta = self.state[low.wire] & self.state[high.wire]
        for wire in targets:
            self.state[wire] ^= delta
        return low.indicator, high.indicator, block.direction

    def finish(self) -> None:
        self.boundary(len(self.schedule.events))
        if (
            self.edges
            or self.owned
            or self.live
            or self.scratch_live
            or any(self.state[wire] for wire in self.layout.work_wires)
        ):
            raise ValueError("BASE body ended with incomplete cleanup or dirty residual work")
        if any(
            self.state[wire] != self.initial[wire]
            for wire in (*self.layout.address_wires, self.layout.raw_child)
        ):
            raise ValueError("BASE body altered a frozen address or raw child")
        expected = bitplanes(self.table.values, len(self.layout.output_wires))
        if any(
            self.state[wire] != mask for wire, mask in zip(self.layout.output_wires, expected, strict=True)
        ):
            raise ValueError("BASE saved tape does not reproduce every frozen full-table word")
        if self.peak_work != self.schedule.peak_work:
            raise ValueError("BASE peak live work differs from the schedule claim")


def verify_factor_body(
    table: FullTable,
    tensor: CenteredTensor,
    terms: Sequence[FactorTerm],
    layout: WriterLayout,
    schedule: FactorSchedule,
) -> dict:
    """Independently recognize literal dirty-output blocks and replay the saved body."""
    _check_inputs(table, tensor, layout)
    factors = verify_terms(tensor, terms)
    if (schedule.tensor_sha256, schedule.factor_sha256) != (tensor.sha256, factors):
        raise ValueError("BASE saved schedule belongs to a different tensor or factor snapshot")
    _check_ledger(schedule, layout)
    blocks = {block.start: block for block in schedule.blocks}
    if len(blocks) != len(schedule.blocks):
        raise ValueError("BASE schedule contains duplicate mixed block starts")
    proof = _SavedProof(table, layout, schedule)
    constructed = []
    uses: set[int] = set()
    for span in schedule.owners:
        if span.owner == "mixed_coupling":
            proof.boundary(span.start)
            block = blocks.pop(span.start, None)
            if block is None or block.stop != span.stop:
                raise ValueError("BASE coupling does not match exactly one paid owner")
            constructed.append(proof.coupling(block))
            uses.update((block.low_lifetime, block.high_lifetime))
        else:
            for index in range(span.start, span.stop):
                proof.boundary(index)
                proof.plain(schedule.events[index], span.owner)
    if blocks or tuple(sorted(constructed)) != tuple(terms) or len(uses) != len(schedule.lifetimes):
        raise ValueError("BASE literal mixed-block inventory differs from the exact factors or live work")
    proof.finish()
    record = schedule.record()
    if (
        record["paid_ccx_by_owner"]["mixed_coupling"] != len(terms)
        or sum(record["paid_ccx_by_owner"].values()) != record["complete_body_cost"]
    ):
        raise ValueError("BASE actual gate prices do not reconcile with disjoint static owners")
    return {
        "schema": "angle-base-dirty-output-body-proof-v2",
        "full_table_sha256": table.sha256,
        "tensor_sha256": tensor.sha256,
        "factor_sha256": factors,
        "tape_sha256": record["tape_sha256"],
        "full_table_rows_verified": len(table.values),
        "arbitrary_output_bits": len(layout.output_wires),
        "arbitrary_dirty_output_verified": True,
        "static_body_phase_proved": True,
        "work_restored": True,
        "mixed_blocks_verified": len(terms),
        "peak_work": proof.peak_work,
        "gate_counts": record["gate_counts"],
        "complete_body_cost": record["complete_body_cost"],
    }
