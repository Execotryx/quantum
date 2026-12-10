"""Bounded synthesis of measurement-free schedules on both ANGLE slot visits."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import combinations
from sys import getsizeof
from time import monotonic

from qcompile.io import identity
from qcompile.portfolio import is_digest

from .endpoint_frames import FrameWires, column_relations


@dataclass(frozen=True, order=True)
class Gate:
    controls: tuple[int, ...]
    target: int

    def __post_init__(self) -> None:
        if (
            len(self.controls) > 2
            or tuple(sorted(set(self.controls))) != self.controls
            or self.target in self.controls
            or min(self.controls + (self.target,)) < 0
        ):
            raise ValueError("Invalid X/CX/CCX operation")

    def kmx(self) -> str:
        operands = " ".join(f"q{wire}" for wire in (*self.controls, self.target))
        return f"{('X', 'CX', 'CCX')[len(self.controls)]} {operands}\n"


@dataclass(frozen=True)
class CutState:
    address: int
    returning: bool
    before: int
    after: int


def support_identity(rows: Sequence[CutState]) -> str:
    return identity([(row.address, row.returning, row.before, row.after) for row in rows])


@dataclass(frozen=True)
class WindowContract:
    width: int
    frame: FrameWires[int]
    address_count: int
    active: tuple[int, ...]
    writable: tuple[int, ...]
    observers: tuple[int, ...]
    required_observers: tuple[int, ...]
    leased: tuple[int, ...]
    source_sha256: str
    outcome_proof_sha256: str
    support_sha256: str
    support: tuple[CutState, ...]

    def __post_init__(self) -> None:
        physical = set(range(self.width))
        named = set(self.frame.addresses + self.frame.words)
        active = set(self.active)
        if not (1 <= self.width <= 128 and 1 <= self.address_count <= 1 << len(self.frame.addresses)):
            raise ValueError("Invalid physical width or legal address count")
        if not (
            1 <= len(active) <= 12
            and named | active | set(self.observers) <= physical
            and set(self.writable) <= active
        ):
            raise ValueError("Invalid physical window interface")
        for field in (self.active, self.writable, self.observers, self.required_observers, self.leased):
            if tuple(sorted(set(field))) != field:
                raise ValueError("Window wire sets must be ordered and unique")
        if not set(self.required_observers) <= set(self.observers):
            raise ValueError("Window omits a retained observer")
        if not set(self.leased) <= set(self.writable) - named:
            raise ValueError("A clean lease must use unnamed writable workspace")
        if not all(map(is_digest, (self.source_sha256, self.outcome_proof_sha256, self.support_sha256))):
            raise ValueError("Window lacks a source, outcome proof or support digest")
        if (
            len(self.support) != 2 * self.address_count
            or support_identity(self.support) != self.support_sha256
        ):
            raise ValueError("The complete paired support differs from its pin")
        scratch = sum(1 << wire for wire in self.leased)
        editable = sum(1 << wire for wire in self.writable)
        for index, row in enumerate(self.support):
            if (row.address, row.returning) != (index // 2, bool(index % 2)):
                raise ValueError("Both visits are required at every legal physical address")
            if not (0 <= row.before < 1 << self.width and 0 <= row.after < 1 << self.width):
                raise ValueError("Window support exceeds the declared physical width")
            if (row.before | row.after) & scratch or (row.before ^ row.after) & ~editable:
                raise ValueError("Window changes a retained wire or a clean lease endpoint")


@dataclass(frozen=True)
class Schedule:
    gates: tuple[Gate, ...]
    leases: tuple[tuple[int, int, int], ...] = ()  # wire, inclusive start, exclusive stop

    @property
    def charge(self) -> int:
        return sum(len(gate.controls) == 2 for gate in self.gates)

    @property
    def peak_leases(self) -> int:
        return max(
            (
                sum(start <= index < stop for _, start, stop in self.leases)
                for index in range(len(self.gates))
            ),
            default=0,
        )


def planned_schedule(contract: WindowContract, gates: tuple[Gate, ...]) -> Schedule:
    leases = []
    for wire in contract.leased:
        touched = [index for index, gate in enumerate(gates) if wire in (*gate.controls, gate.target)]
        if touched:
            leases.append((wire, touched[0], touched[-1] + 1))
    return Schedule(gates, tuple(leases))


def gate_grammar(contract: WindowContract, *, include_ccx: bool) -> tuple[Gate, ...]:
    return tuple(
        sorted(
            Gate(controls, target)
            for target in contract.writable
            for count in range(3 if include_ccx else 2)
            for controls in combinations(tuple(wire for wire in contract.active if wire != target), count)
        )
    )


def check_schedule(contract: WindowContract, schedule: Schedule) -> int | None:
    """Use scalar classical states independently of the bit-parallel search."""
    if schedule.leases != planned_schedule(contract, schedule.gates).leases:
        raise ValueError("Physical lease intervals do not match the live gate uses")
    for gate in schedule.gates:
        if gate.target not in contract.writable or any(wire not in contract.active for wire in gate.controls):
            raise ValueError("Schedule modifies a retained wire or uses an unregistered dependency")
    lease_ends = {
        stop: sum(1 << wire for wire, _, end in schedule.leases if end == stop)
        for _, _, stop in schedule.leases
    }
    for row_index, row in enumerate(contract.support):
        state = row.before
        for index, gate in enumerate(schedule.gates, start=1):
            if all(state >> wire & 1 for wire in gate.controls):
                state ^= 1 << gate.target
            if state & lease_ends.get(index, 0):
                return row_index
        if state != row.after:
            return row_index
    return None


@dataclass(frozen=True)
class Limits:
    gates: int
    charge: int
    nodes: int
    refinements: int
    wall_seconds: int
    memory_bytes: int

    def __post_init__(self) -> None:
        if (
            not 0 <= self.charge <= self.gates <= 64
            or min(self.nodes, self.wall_seconds, self.memory_bytes) < 1
            or self.refinements < 0
        ):
            raise ValueError("Invalid bounded synthesis limits")


@dataclass(frozen=True)
class SearchResult:
    outcome: str
    diagnostic_code: str
    reason: str
    discovery: tuple[int, ...]
    counterexamples: tuple[int, ...]
    nodes: int
    witness: Schedule | None


class SearchCap(Exception):
    pass


def columns(states: Sequence[int], wires: Sequence[int]) -> tuple[int, ...]:
    """Pack each wire truth table without repeated large integer copying."""
    result = []
    for wire in wires:
        packed = bytearray((len(states) + 7) // 8)
        for index, state in enumerate(states):
            packed[index >> 3] |= (state >> wire & 1) << (index & 7)
        result.append(int.from_bytes(packed, "little"))
    return tuple(result)


@dataclass
class _Accounting:
    limits: Limits
    deadline: float
    nodes: int = 0

    def visit(self) -> None:
        if monotonic() >= self.deadline:
            raise SearchCap("wall_time")
        if self.nodes >= self.limits.nodes:
            raise SearchCap("node_cap")
        self.nodes += 1


def _solve_sample(
    contract: WindowContract, indexes: Sequence[int], grammar: tuple[Gate, ...], accounting: _Accounting
) -> tuple[tuple[Gate, ...] | None, str]:
    all_rows = (1 << len(indexes)) - 1
    local = {wire: index for index, wire in enumerate(contract.active)}
    initial = columns([contract.support[index].before for index in indexes], contract.active)
    goal = columns([contract.support[index].after for index in indexes], contract.active)
    if not any(len(gate.controls) == 2 for gate in grammar):
        rank, _ = column_relations(iter((all_rows, *initial)))
        if column_relations(iter((all_rows, *initial, *goal)))[0] > rank:
            return None, "output_outside_affine_span"
    moves = tuple(
        (gate, tuple(local[wire] for wire in gate.controls), local[gate.target]) for gate in grammar
    )
    exhausted: set[tuple[tuple[int, ...], int, int]] = set()
    memory_bytes = 0

    def search(state: tuple[int, ...], depth: int, charge: int) -> Iterator[tuple[Gate, ...]]:
        nonlocal memory_bytes
        accounting.visit()
        if state == goal:
            yield ()
            return
        key = (state, depth, charge)
        if depth == 0 or key in exhausted:
            return
        for gate, controls, target in moves:
            nonclifford = int(len(controls) == 2)
            if charge < nonclifford:
                continue
            term = all_rows
            for control in controls:
                term &= state[control]
            if term == 0:
                continue
            successor = state[:target] + (state[target] ^ term,) + state[target + 1 :]
            for suffix in search(successor, depth - 1, charge - nonclifford):
                yield (gate, *suffix)
                return
        # Charge even shared truth integers conservatively when retaining memo entries.
        memory_bytes += 96 + getsizeof(key) + getsizeof(state) + sum(map(getsizeof, state))
        if memory_bytes > accounting.limits.memory_bytes:
            raise SearchCap("memo_memory_cap")
        exhausted.add(key)

    for depth in range(accounting.limits.gates + 1):
        result = next(search(initial, depth, accounting.limits.charge), None)
        if result is not None:
            return result, "finite_schedule"
    return None, "exhausted_finite_schedule_space"


def synthesize_window(
    contract: WindowContract, limits: Limits, discovery: tuple[int, ...] | None = None
) -> SearchResult:
    size = len(contract.support)
    initial = (0, 1, size - 2, size - 1) if discovery is None else discovery
    initial = tuple(sorted(set(initial)))
    if not initial or initial[0] < 0 or initial[-1] >= size or {index % 2 for index in initial} != {0, 1}:
        raise ValueError("The discovery subset must include both visits")
    accounting = _Accounting(limits, monotonic() + limits.wall_seconds)
    grammar = gate_grammar(contract, include_ccx=limits.charge > 0)
    counterexamples: list[int] = []
    try:
        while True:
            gates, reason = _solve_sample(contract, (*initial, *counterexamples), grammar, accounting)
            if gates is None:
                return SearchResult(
                    "rejected",
                    "unsat_scoped",
                    reason,
                    initial,
                    tuple(counterexamples),
                    accounting.nodes,
                    None,
                )
            witness = planned_schedule(contract, gates)
            failed = check_schedule(contract, witness)
            if failed is None:
                return SearchResult(
                    "completed",
                    "verified_window",
                    reason,
                    initial,
                    tuple(counterexamples),
                    accounting.nodes,
                    witness,
                )
            if failed in initial or failed in counterexamples:
                return SearchResult(
                    "rejected",
                    "rejected_semantics",
                    "independent_checker_disagreed_on_sample",
                    initial,
                    (*counterexamples, failed),
                    accounting.nodes,
                    None,
                )
            counterexamples.append(failed)
            if len(counterexamples) > limits.refinements:
                raise SearchCap("refinement_cap")
    except SearchCap as error:
        return SearchResult(
            "budget_limited",
            "search_cap",
            str(error),
            initial,
            tuple(counterexamples),
            accounting.nodes,
            None,
        )
