"""Common physical ANGLE writer composition and paired-child lookup control."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import cached_property
from itertools import pairwise
from types import MappingProxyType
from typing import Protocol

from qcompile.io import identity

from .common_recovery import (
    B128_WORDS,
    FOLDED_SELECTION,
    RAW_CHILD,
    RAW_SELECTION,
    CommonRecovery,
    RecoveryLease,
    require_injective_projection,
    verify_inverse_entry,
)
from .endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from .endpoint_frames import AffineFrame, FrameWires, set_indices
from .endpoint_shear import TARGET, SelectedShear
from .quadratic_compiler import BooleanQuadratic, compile_correction
from .recovery_quotient import FramedRecovery

WIRES = FrameWires(FOLDED_SELECTION, B128_WORDS)
EXTERNAL = len(RAW_SELECTION) + len(B128_WORDS)
WRITER_WIDTH = 128

type Writer = Callable[[GateTape, Sequence[int], Sequence[int], Sequence[int], Mapping[int, int]], None]
type Router = Callable[[GateTape, tuple[int, ...], bool], None]


class SlotEndpoints(Protocol):
    """Both visits of one member, indexed by folded and physical address."""

    @property
    def folded(self) -> tuple[int, ...]: ...

    @property
    def physical_to_folded(self) -> tuple[int, ...]: ...

    @property
    def before(self) -> tuple[int, ...]: ...

    @property
    def after(self) -> tuple[int, ...]: ...


def lift_common(framed: FramedRecovery) -> CommonRecovery:
    """Fold the quotient direction recode into the full frame and lift its correction."""
    reduction, witness = framed.reduction, framed.recovery
    frame = reduction.frame
    pivot = framed.target - frame.address_bits
    rows, offsets, constants = map(list, (frame.word_rows, frame.address_rows, frame.constants))
    for reduced_index in set_indices(witness.direction ^ (1 << witness.target)):
        index = reduction.retained[reduced_index] - frame.address_bits
        rows[index] ^= frame.word_rows[pivot]
        offsets[index] ^= frame.address_rows[pivot]
        constants[index] ^= frame.constants[pivot]
    combined = AffineFrame(
        tuple(rows), tuple(offsets), tuple(constants), frame.address_bits, frame.clean_indices
    )
    polynomial, retained = witness.compiled.polynomial, reduction.retained
    lifted = BooleanQuadratic(
        frame.address_bits + len(frame.word_rows),
        polynomial.constant,
        sum(1 << retained[i] for i in set_indices(polynomial.linear)),
        tuple((retained[left], retained[right]) for left, right in polynomial.products),
    )
    compiled = compile_correction(lifted, framed.target)
    if compiled.gate_counts != witness.compiled.gate_counts:
        raise ValueError("Lifting the retained recovery changed its compiled gate counts")
    return CommonRecovery(combined, (compiled,))


@dataclass(frozen=True)
class RetainedWitness:
    ledger_sha256: str
    attempt_position_zero_based: int
    historical_disposition: str
    charged_correction: int
    physical_target: int


@dataclass(frozen=True)
class Encoding:
    mapping: AffineFrame | CommonRecovery
    shear: SelectedShear | None = None
    history: RetainedWitness | None = None

    @property
    def frame(self) -> AffineFrame:
        return self.mapping.frame if isinstance(self.mapping, CommonRecovery) else self.mapping

    def __post_init__(self) -> None:
        if self.shear is not None and (
            isinstance(self.mapping, CommonRecovery)
            or self.frame.clean_indices != tuple(range(10))
            or self.frame.address_bits != len(FOLDED_SELECTION)
            or len(self.frame.word_rows) != len(B128_WORDS)
        ):
            raise ValueError("Selected shear requires its ten-word affine frame")

    @property
    def omitted(self) -> tuple[int, ...]:
        if isinstance(self.mapping, CommonRecovery):
            return self.mapping.omitted
        if self.shear is not None:
            return tuple(sorted((*self.frame.clean_indices, TARGET)))
        return self.frame.clean_indices

    @cached_property
    def map_sha256(self) -> str:
        if isinstance(self.mapping, CommonRecovery):
            return self.mapping.map_sha256
        return identity({"frame": asdict(self.frame), "shear": self.shear.map_sha256 if self.shear else None})

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        if isinstance(self.mapping, CommonRecovery):
            return self.mapping.apply(address, word, inverse=inverse)
        if self.shear is not None and inverse:
            word = self.shear.apply(address, word)
        word = self.frame.apply(address, word, inverse=inverse)
        if self.shear is not None and not inverse:
            word = self.shear.apply(address, word)
        return word

    def emit(self, builder: GateTape, *, inverse: bool = False) -> None:
        if isinstance(self.mapping, CommonRecovery):
            self.mapping.emit(builder, WIRES, inverse=inverse)
            return
        if self.shear is not None and inverse:
            self.shear.emit(builder, B128_WORDS + FOLDED_SELECTION, inverse=True)
        self.frame.emit(builder, WIRES, inverse=inverse)
        if self.shear is not None and not inverse:
            self.shear.emit(builder, B128_WORDS + FOLDED_SELECTION)


@dataclass(frozen=True)
class PreparedSlot:
    slot: SlotEndpoints
    encoding: Encoding
    active: tuple[int, ...]
    delta: Mapping[int, int]
    zero_proof_sha256: str

    @property
    def map_sha256(self) -> str:
        return self.encoding.map_sha256

    @cached_property
    def transition_sha256(self) -> str:
        return identity(dict(self.delta))

    @cached_property
    def support_sha256(self) -> str:
        return identity((self.slot.folded, self.slot.physical_to_folded, self.slot.before, self.slot.after))

    @cached_property
    def leases(self) -> tuple[RecoveryLease, ...]:
        return tuple(
            RecoveryLease(B128_WORDS[index], self.map_sha256, self.zero_proof_sha256, 2, 3)
            for index in self.encoding.omitted
        )

    def binding(self) -> dict[str, object]:
        return {
            "support_sha256": self.support_sha256,
            "map_sha256": self.map_sha256,
            "transition_sha256": self.transition_sha256,
            "active": self.active,
            "zero_proof_sha256": self.zero_proof_sha256,
        }

    def check_binding(self, proposed: Mapping[str, object]) -> None:
        if identity(dict(proposed)) != identity(self.binding()):
            raise ValueError("Stale map, endpoint support or writer transition binding")


def prepare_slot(slot: SlotEndpoints, encoding: Encoding) -> PreparedSlot:
    """Regenerate the transition from the verified paired support of this exact map."""
    if (
        encoding.frame.address_bits != len(FOLDED_SELECTION)
        or len(encoding.frame.word_rows) != len(B128_WORDS)
        or not slot.folded
        or len(slot.folded) != len(slot.before)
        or len(slot.folded) != len(slot.after)
        or len(set(slot.folded)) != len(slot.folded)
        or set(slot.physical_to_folded) != set(slot.folded)
    ):
        raise ValueError("Map and slot do not share the folded B128 domain")
    support = tuple(zip(slot.folded * 2, slot.before + slot.after, strict=True))
    framed = tuple((address, encoding.frame.apply(address, word)) for address, word in support)
    require_injective_projection(framed, encoding.omitted)
    recoded = tuple((address, encoding.apply(address, word)) for address, word in support)
    zero = sum(1 << index for index in encoding.omitted)
    for (address, original), (_, word) in zip(support, recoded, strict=True):
        if word & zero or encoding.apply(address, word, inverse=True) != original:
            raise ValueError("Encoding does not clear and restore all leased endpoint words")

    active = tuple(index for index in range(len(B128_WORDS)) if index not in encoding.omitted)
    count = len(slot.folded)
    delta = {}
    for (address, left), (_, right) in zip(recoded[:count], recoded[count:], strict=True):
        difference = left ^ right
        delta[address] = sum((difference >> index & 1) << j for j, index in enumerate(active))
    proof = identity({"map_sha256": encoding.map_sha256, "input": support, "recoded": recoded})
    return PreparedSlot(
        slot, encoding, tuple(B128_WORDS[index] for index in active), MappingProxyType(delta), proof
    )


@dataclass(frozen=True)
class Allocation:
    width: int
    high: tuple[int, ...]
    low: tuple[int, ...]

    @property
    def external(self) -> tuple[int, ...]:
        return tuple(range(EXTERNAL, self.width))

    @property
    def caches(self) -> tuple[int, ...]:
        return self.high + self.low

    def validate(self, prepared: PreparedSlot) -> None:
        available = {*self.external, *(lease.wire for lease in prepared.leases)}
        if (
            not EXTERNAL + 7 <= self.width <= WRITER_WIDTH
            or len(set(self.caches)) != len(self.caches)
            or not set(self.caches) <= available
        ):
            raise ValueError("Cache allocation overlaps ownership or exceeds the physical member")


def default_allocation(prepared: PreparedSlot) -> Allocation:
    """Preserve the historical affine and recovered-map control allocations."""
    affine = len(prepared.leases) == len(prepared.encoding.frame.clean_indices)
    width = 124 if affine else WRITER_WIDTH
    available = (*range(EXTERNAL, width), *(lease.wire for lease in prepared.leases))
    high = len(available) if affine else 14
    return Allocation(width, available[:high], available[high:])


def emit_paired_child(
    builder: GateTape,
    addresses: Sequence[int],
    words: Sequence[int],
    work: Sequence[int],
    delta: Mapping[int, int],
) -> None:
    """Compute one clean child per prefix and repay using its final live factors."""
    width = len(addresses)
    wires = (*addresses, *words, *work)
    if (
        width < 1
        or len(work) < width - 1
        or len(set(wires)) != len(wires)
        or not delta
        or any(
            not 0 <= address < 1 << width or not 0 <= word < 1 << len(words)
            for address, word in delta.items()
        )
    ):
        raise ValueError("Invalid address trie or physical writer workspace")
    prefixes: list[set[int]] = [set() for _ in range(width + 1)]
    for address, value in delta.items():
        if value:
            for depth, layer in enumerate(prefixes):
                layer.add(address >> (width - depth))

    def visit(flag: int, depth: int, prefix: int) -> None:
        if depth == width:
            for index in set_indices(delta[prefix]):
                builder.cx(flag, words[index])
            return
        address = addresses[width - depth - 1]
        child = work[depth - 1]
        zero = prefix << 1
        one = zero | 1
        has_zero = zero in prefixes[depth + 1]
        has_one = one in prefixes[depth + 1]
        if has_zero:
            builder.x(address)
            builder.init_and(flag, address, child)
            if has_one:
                builder.x(address)
            visit(child, depth + 1, zero)
            if has_one:
                builder.cx(flag, child)  # f(1+a) XOR f = f*a, the positive repayment factors.
                visit(child, depth + 1, one)
            builder.del_and(flag, address, child)
            if not has_one:
                builder.x(address)
        elif has_one:
            builder.init_and(flag, address, child)
            visit(child, depth + 1, one)
            builder.del_and(flag, address, child)

    top = addresses[-1]
    for branch in sorted(prefixes[1]):
        if branch == 0:
            builder.x(top)
        visit(top, 1, branch)
        if branch == 0:
            builder.x(top)


@dataclass(frozen=True)
class Member:
    prepared: PreparedSlot
    allocation: Allocation
    stages: tuple[tuple[str, tuple[GateEvent, ...]], ...]

    @cached_property
    def events(self) -> tuple[GateEvent, ...]:
        return tuple(event for _, events in self.stages for event in events)

    def report(self) -> dict[str, object]:
        writer = dict(self.stages)["writer"]
        cache_touches: dict[int, list[int]] = {wire: [] for wire in self.allocation.caches}
        intervals = []
        created: dict[int, tuple[int, tuple[int, ...]]] = {}
        for step, event in enumerate(writer):
            for wire in event.wires:
                if wire in cache_touches:
                    cache_touches[wire].append(step)
            if event.operation == "INIT_AND":
                created[event.wires[-1]] = step, event.wires[:-1]
            elif event.operation == "DEL_AND":
                start, initial = created.pop(event.wires[-1])
                intervals.append(
                    {
                        "wire": event.wires[-1],
                        "start": start,
                        "end": step,
                        "initial_factors": initial,
                        "repayment_factors": event.wires[:-1],
                    }
                )
        return {
            **self.prepared.binding(),
            "retained_witness": asdict(self.prepared.encoding.history)
            if self.prepared.encoding.history
            else None,
            "width": self.allocation.width,
            "maximum_wire_touched": max(wire for event in self.events for wire in event.wires),
            "charges": gate_counts(self.events),
            "stages": {name: gate_counts(events) for name, events in self.stages},
            "leases": [asdict(lease) for lease in self.prepared.leases],
            "high": self.allocation.high,
            "low": self.allocation.low,
            "cache_touches": cache_touches,
            "temporary_and_intervals": intervals,
            "native_verified": False,
        }


def compose_member(prepared: PreparedSlot, allocation: Allocation, writer: Writer, router: Router) -> Member:
    allocation.validate(prepared)
    stages = []
    for label in ("route", "encode", "writer", "decode", "unroute"):
        tape = GateTape()
        if label == "writer":
            writer(tape, FOLDED_SELECTION, prepared.active, allocation.caches, prepared.delta)
            allowed = {*FOLDED_SELECTION, *prepared.active, *allocation.caches}
            if any(not set(event.wires) <= allowed for event in tape.events):
                raise ValueError("Writer uses a wire outside its proved physical ownership")
        elif label in {"encode", "decode"}:
            prepared.encoding.emit(tape, inverse=label == "decode")
        else:
            router(tape, allocation.external, label == "unroute")
        stages.append((label, tuple(tape.events)))
    return Member(prepared, allocation, tuple(stages))


def verify_member(member: Member) -> None:
    """Replay both physical endpoints, including their aliases and every cleanup boundary."""
    prepared, allocation = member.prepared, member.allocation
    slot = prepared.slot
    by_address = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    endpoints = tuple(by_address[folded] for folded in slot.physical_to_folded)
    count = len(endpoints)
    inputs = tuple(raw | (pair[visit] << 12) for visit in (0, 1) for raw, pair in enumerate(endpoints))
    expected = tuple(raw | (pair[1 - visit] << 12) for visit in (0, 1) for raw, pair in enumerate(endpoints))
    ones = (1 << len(inputs)) - 1
    state = bitplanes(inputs, allocation.width)
    child = state[RAW_CHILD]
    routed = bitplanes(
        tuple(
            (folded & 127) | (raw & (1 << RAW_CHILD)) | ((folded >> RAW_CHILD) << (RAW_CHILD + 1))
            for raw, folded in enumerate(slot.physical_to_folded)
        )
        * 2,
        len(RAW_SELECTION),
    )
    inactive = {*allocation.external, *(lease.wire for lease in prepared.leases)}
    for stage, events in member.stages:
        state = replay(events, state, ones)
        if state[RAW_CHILD] != child or (stage != "unroute" and state[:12] != routed):
            raise ValueError(f"Physical route or raw child changed at {stage}")
        if stage in {"encode", "writer"}:
            dirty = {wire for wire in inactive if state[wire]}
            verify_inverse_entry(
                prepared.leases,
                map_sha256=prepared.map_sha256,
                zero_proof_sha256=prepared.zero_proof_sha256,
                dirty=dirty,
            )
            if dirty:
                raise ValueError(f"Dirty temporary or cache at {stage} boundary")
        if stage in {"route", "decode"} and any(state[wire] for wire in allocation.external):
            raise ValueError(f"Dirty router workspace after {stage}")
    if state != bitplanes(expected, allocation.width):
        raise ValueError(
            f"Same member did not exchange and clean both physical endpoints over {count} addresses"
        )


def verify_family(members: Sequence[Member]) -> None:
    if len(members) != 5:
        raise ValueError("A complete B128 family must contain five ordered members")
    first = members[0]
    support = first.prepared.slot.physical_to_folded
    width = first.allocation.width
    if any(
        member.prepared.slot.physical_to_folded != support or member.allocation.width != width
        for member in members
    ):
        raise ValueError("Family members disagree on physical selection or width")
    slots = tuple(member.prepared.slot for member in members)
    if any(slots[0].before) or any(
        left.folded != right.folded or left.after != right.before for left, right in pairwise(slots)
    ):
        raise ValueError("Family stages do not carry the same intermediate word at each ordered boundary")
    initial = bitplanes(tuple(range(len(support))), width)
    state = initial
    ones = (1 << len(support)) - 1
    for member in (*members, *reversed(members)):
        state = replay(member.events, state, ones)
    if state != initial:
        raise ValueError("Complete ordered ANGLE family did not restore selection and zero words/scratch")
