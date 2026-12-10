"""Physical ownership, exact portable gate accounting and scoped writer bounds."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from .common_recovery import B128_WORDS, FOLDED_SELECTION, RAW_CHILD, RAW_SELECTION
from .endpoint_shear import TARGET


def require_wire_partition(roles: dict[str, tuple[int, ...]], width: int) -> None:
    wires = [wire for group in roles.values() for wire in group]
    if len(wires) != len(set(wires)) or set(wires) != set(range(width)):
        raise ValueError("Physical wire ownership overlaps or leaves an allocation gap")


@dataclass(frozen=True)
class EightCacheLayout:
    """The selected shear exposes eleven clean words before the writer starts."""

    external: tuple[int, ...] = tuple(range(117, 128))
    high: tuple[int, ...] = (*tuple(range(117, 128)), *B128_WORDS[:3])
    low: tuple[int, ...] = (*B128_WORDS[3:10], B128_WORDS[TARGET])

    def __post_init__(self) -> None:
        if self.external != tuple(range(117, 128)):
            raise ValueError("Eight-cache mode needs eleven external work wires")
        if RAW_CHILD in self.high + self.low or len(self.high) != 14 or len(self.low) != 8:
            raise ValueError("Invalid cache capacity or raw-child lease")
        require_wire_partition(
            {
                "folded": FOLDED_SELECTION,
                "child": (RAW_CHILD,),
                "active": self.active,
                "high": self.high,
                "low": self.low,
            },
            128,
        )

    @property
    def active(self) -> tuple[int, ...]:
        return tuple(wire for index, wire in enumerate(B128_WORDS) if index >= 10 and index != TARGET)

    @property
    def clean_words(self) -> tuple[int, ...]:
        return (*B128_WORDS[:10], B128_WORDS[TARGET])

    def check_boundary(self, stage: str, state: Sequence[int]) -> None:
        if len(state) != 128:
            raise ValueError("Wrong physical width for selected cache ownership")
        if stage in {"affine_entry", "route_inverse_entry"}:
            clean = self.external
        elif stage in {"shear_entry", "frame_inverse_entry"}:
            clean = (*self.external, *B128_WORDS[:10])
        elif stage in {"writer_entry", "shear_inverse_entry"}:
            clean = (*self.high, *self.low)
        else:
            raise ValueError(f"Unknown ownership boundary {stage}")
        if any(state[wire] for wire in clean):
            raise ValueError(f"Dirty temporary or unrepaid cache at {stage}")

    def roles(self, shear_temporary: tuple[int, ...]) -> dict[str, dict[str, tuple[int, ...]]]:
        if shear_temporary not in {(0,), (0, 1)}:
            raise ValueError("Selected shear expects its first one or two affine-clean words")
        temporaries = tuple(B128_WORDS[item] for item in shear_temporary)
        route = {
            "selection": RAW_SELECTION,
            "raw_words": B128_WORDS,
            "borrow": self.external[:1],
            "comparator": self.external[1:5],
            "carry": self.external[5:7],
            "unused": self.external[7:],
        }
        shear = {
            "selection": RAW_SELECTION,
            "active": self.active,
            "target": (B128_WORDS[TARGET],),
            "temporaries": temporaries,
            "old_clean": tuple(w for w in B128_WORDS[:10] if w not in temporaries),
            "external": self.external,
        }
        writer = {
            "folded": FOLDED_SELECTION,
            "raw_child": (RAW_CHILD,),
            "active": self.active,
            "high_caches": self.high,
            "low_caches": self.low,
        }
        for roles in (route, shear, writer):
            require_wire_partition(roles, 128)
        return {"router": route, "shear": shear, "writer": writer}


@dataclass(frozen=True)
class GateEvent:
    operation: str
    wires: tuple[int, ...]

    @property
    def charge(self) -> int:
        return int(self.operation in {"CCX", "INIT_AND"})


class GateTape:
    """A recording builder that replays exact Boolean values and checks AND repayment operands."""

    def __init__(self) -> None:
        self.events: list[GateEvent] = []

    def _record(self, operation: str, *wires: int) -> None:
        if min(wires) < 0 or len(wires) != len(set(wires)):
            raise ValueError("Portable B128 operation aliases a wire")
        self.events.append(GateEvent(operation, wires))

    def x(self, target: int | Sequence[int]) -> None:
        for wire in (target,) if isinstance(target, int) else target:
            self._record("X", wire)

    def cx(self, control: int, target: int | Sequence[int]) -> None:
        for wire in (target,) if isinstance(target, int) else target:
            self._record("CX", control, wire)

    def ccx(self, left: int, right: int, target: int) -> None:
        self._record("CCX", left, right, target)

    def init_and(self, left: int, right: int, target: int) -> None:
        self._record("INIT_AND", left, right, target)

    def del_and(self, left: int, right: int, target: int) -> None:
        self._record("DEL_AND", left, right, target)


def bitplanes(states: Sequence[int], width: int) -> list[int]:
    rows = len(states)
    if rows < 1 or any(not 0 <= state < 1 << width for state in states):
        raise ValueError("Portable replay requires a nonempty in-range support")
    planes = []
    for bit in range(width):
        result = bytearray((rows + 7) // 8)
        for row, state in enumerate(states):
            result[row // 8] |= (state >> bit & 1) << (row % 8)
        planes.append(int.from_bytes(result, "little"))
    return planes


def replay(events: Sequence[GateEvent], state: list[int], ones: int) -> list[int]:
    result = state.copy()
    for event in events:
        *controls, target = event.wires
        update = ones
        for control in controls:
            update &= result[control]
        if event.operation == "INIT_AND" and result[target] != 0:
            raise ValueError("AND cache is not clean before initialization")
        if event.operation == "DEL_AND" and result[target] != update:
            raise ValueError("AND repayment factors differ from the live stored value")
        result[target] ^= update
    return result


def gate_counts(events: Sequence[GateEvent]) -> dict[str, int]:
    counts = dict(Counter(event.operation for event in events))
    return {**counts, "charged": sum(event.charge for event in events)}


@dataclass(frozen=True)
class WriterBoundPremises:
    """Identity of the separated-cache theorem and its static-to-mean transfer."""

    table_sha256: str
    transitions_sha256: str
    encoding_sha256: str
    frame_sha256: str
    chart: tuple[int, ...]
    projected_rank_sum: int
    capacity: int
    cache_grammar: str
    directions: str
    low_first: int
    high_first: int
    clean_boundaries: bool
    disjoint_overhead: bool
    mean_transfer: str


def separated_writer_bound(
    actual: WriterBoundPremises,
    proof: WriterBoundPremises,
    allowance: Fraction,
    *,
    overhead: int,
) -> dict[str, object]:
    """Apply only the matched five-member natural-cache lower bound."""
    if (
        actual != proof
        or not actual.clean_boundaries
        or not actual.disjoint_overhead
        or actual.mean_transfer not in {"unconditional", "branchwise_bound"}
    ):
        return {"outcome": "not_applicable", "achieved_candidate": False}
    if actual.capacity not in {6, 7, 8} or min(allowance, overhead, actual.low_first, actual.high_first) < 0:
        raise ValueError("Invalid registered separated-writer resource premises")
    capacity = actual.capacity
    mixed = (actual.projected_rank_sum + capacity - 1) // capacity
    repeated = min(
        repeats + max(mixed, 17 * ((max(0, 56 - repeats) + capacity - 1) // capacity))
        for repeats in range(57)
    )
    free = overhead + 5 * mixed
    first_low = overhead + 5 * (repeated + actual.low_first)
    all_first = first_low + 5 * actual.high_first
    cases = {
        "all_preparation_free": free,
        "first_low_creations_only": first_low,
        "first_low_and_high_creations": all_first,
    }
    return {
        "outcome": "conditional_lower_bound",
        "achieved_candidate": False,
        "mixed_per_member": mixed,
        "repeat_plus_mixed_per_member": repeated,
        "per_traversal": cases,
        "combined": {name: 2 * value for name, value in cases.items()},
        "excludes": {name: 2 * value > allowance for name, value in cases.items()},
    }
