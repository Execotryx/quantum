"""Static reversible XAG scheduling using shared lower-prefix lifetimes.

The address-only XOR discipline follows the XAG oracle methods of Giulia
Meuli, Mathias Soeken, Earl Campbell, Martin Roetteler and Giovanni De
Micheli (2019), and Giulia Meuli, Mathias Soeken and Giovanni De Micheli
(2022). The prefix scheduler is project code and uses no upstream source.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from hashlib import sha256
from heapq import heappop, heappush

from qcompile.io import identity

from .endpoint_composition import GateEvent, gate_counts
from .endpoint_frames import set_indices
from .xag_writer import Xag, _variables, _xor

EVENT_LIMIT = 250_000
STATE_LIMIT = 1_000_000
WORK_LIMIT = 21
POLICY = "shared-lower-prefix-guarded-root-v1"
_NOT_HIGH = -1

type EventOwner = tuple[str, int, str]
type Lifetime = tuple[int, int, int, int | None]


@dataclass(frozen=True)
class Schedule:
    policy: str
    status: str
    events: tuple[GateEvent, ...]
    event_owners: tuple[EventOwner, ...]
    lifetimes: tuple[Lifetime, ...]
    unique_and_nodes: int
    states: int
    peak_clean_work: int

    @property
    def charge(self) -> int:
        return sum(event.operation == "CCX" for event in self.events)

    def record(self) -> dict:
        if len(self.events) != len(self.event_owners):
            raise ValueError("Scheduled events lack ordered ownership")
        paid: dict[str, int] = dict.fromkeys(
            ("lower_compute", "lower_cleanup", "root_compute", "root_cleanup"), 0
        )
        first_products: set[int] = set()
        repeated = 0
        for event, (stage, node, action) in zip(self.events, self.event_owners, strict=True):
            if event.operation == "CCX":
                key = f"{stage}_{action}"
                if key not in paid:
                    raise ValueError("Nonlinear event has no compute or cleanup owner")
                paid[key] += 1
                if action == "compute":
                    repeated += node in first_products
                    first_products.add(node)
        counts = gate_counts(self.events)
        if sum(paid.values()) != counts["charged"]:
            raise ValueError("Scheduled compute and cleanup ledger does not match tape")
        return {
            "policy": self.policy,
            "schedule_disposition": self.status,
            "unique_and_nodes": self.unique_and_nodes,
            "executed_and_evaluations": len(first_products) + repeated,
            "first_and_computations": len(first_products),
            "repeated_and_computations": repeated,
            "unitary_cleanup_ccx": paid["lower_cleanup"] + paid["root_cleanup"],
            "paid_ccx_by_owner": paid,
            "preparation_cliffords": sum(
                stage == "guard" and action == "compute" for stage, _, action in self.event_owners
            ),
            "root_cliffords": sum(
                stage == "root" and event.operation != "CCX"
                for event, (stage, _, _) in zip(self.events, self.event_owners, strict=True)
            ),
            "peak_clean_work": self.peak_clean_work,
            "peak_dirty_work": 0,
            "scheduler_states": self.states,
            "event_count": len(self.events),
            "counts": counts,
            "peak_wire_touched": max((max(event.wires) for event in self.events), default=None),
            "body_event_sha256": identity(tuple((event.operation, event.wires) for event in self.events)),
            "event_owners_sha256": identity(self.event_owners),
            "lifetimes_sha256": identity(self.lifetimes),
        }


def _validate_wires(
    graph: Xag,
    address: Sequence[int],
    outputs: Sequence[int],
    work: Sequence[int],
    protected: Sequence[int],
) -> None:
    wires = (*address, *outputs, *work, *protected)
    if (
        len(address) != graph.input_count
        or len(outputs) != len(graph.outputs)
        or len(work) > WORK_LIMIT
        or len(set(wires)) != len(wires)
        or any(type(wire) is not int or not 0 <= wire < 128 for wire in wires)
    ):
        raise ValueError("Address, output, workspace or protected ownership overlaps or differs")


@dataclass(frozen=True)
class _GraphOwners:
    by_mask: dict[int, int]
    guarded: dict[int, list[tuple[int, bool]]]
    children: dict[int, list[int]]
    roots: frozenset[int]


def _prefix_owners(graph: Xag) -> _GraphOwners:
    high = 1 << graph.input_count
    masks = {1 << (bit + 1): 1 << bit for bit in range(graph.input_count - 1)}
    by_mask = {mask: form.bit_length() - 1 for form, mask in masks.items()}
    guarded: dict[int, list[tuple[int, bool]]] = defaultdict(list)
    roots = {graph.input_count}
    for node, (left, right) in enumerate(graph.ands, start=graph.first_and):
        a, b = masks.get(left), masks.get(right)
        if a is not None and b is not None:
            prefix, highest = sorted((a, b))
            mask = prefix | highest
            if highest.bit_count() != 1 or prefix >= highest or mask in by_mask:
                raise ValueError("Canonical XAG includes a non-prefix or duplicate lower AND")
            masks[1 << node] = mask
            by_mask[mask] = node
            continue
        guard, mask = (left, b) if b is not None else (right, a)
        if mask is None or guard not in (high, high ^ 1):
            raise ValueError("Canonical XAG product is outside the guarded-prefix grammar")
        guarded[mask].append((node, guard != high))
        roots.add(node)
    children: dict[int, list[int]] = defaultdict(list)
    for mask in sorted(by_mask):
        children[mask ^ (1 << (mask.bit_length() - 1))].append(mask)
    return _GraphOwners(by_mask, guarded, children, frozenset(roots))


class _ScheduleStop(RuntimeError):
    pass


class _PrefixScheduler:
    def __init__(
        self,
        graph: Xag,
        address: Sequence[int],
        outputs: Sequence[int],
        work: Sequence[int],
        limits: tuple[int | None, int, int],
    ) -> None:
        self.address = address
        self.free = sorted(work)
        self.work_count = len(work)
        self.layout = _prefix_owners(graph)
        self.charge_limit, self.event_limit, self.state_limit = limits
        self.sinks: dict[int, list[int]] = defaultdict(list)
        for form, target in zip(graph.outputs, outputs, strict=True):
            for node in set_indices(form):
                self.sinks[node].append(target)
        self.events: list[GateEvent] = []
        self.owners: list[EventOwner] = []
        self.open: dict[int, tuple[int, int]] = {}
        self.closed: list[Lifetime] = []
        self.states = self.peak = self.charges = 0
        self.not_high: int | None = None

    def _enter(self) -> None:
        if self.states >= self.state_limit:
            raise _ScheduleStop("state_limit")
        self.states += 1

    def _allocate(self, owner: int) -> int:
        if not self.free:
            raise _ScheduleStop("workspace_limit")
        wire = heappop(self.free)
        self.open[owner] = wire, len(self.events)
        self.peak = max(self.peak, self.work_count - len(self.free))
        return wire

    def _release(self, owner: int) -> None:
        wire, start = self.open.pop(owner)
        self.closed.append((owner, wire, start, len(self.events)))
        heappush(self.free, wire)

    def _push(self, operation: str, wires: tuple[int, ...], owner: EventOwner) -> None:
        if len(self.events) >= self.event_limit:
            raise _ScheduleStop("event_limit")
        self.events.append(GateEvent(operation, wires))
        self.owners.append(owner)
        self.charges += operation == "CCX"
        if self.charge_limit is not None and self.charges > self.charge_limit:
            raise _ScheduleStop("counted_subset_rejected")

    def _fanout(self, owner: int, wire: int | None, stage: str) -> None:
        for target in self.sinks.get(owner, ()):
            operation, wires = ("X", (target,)) if wire is None else ("CX", (wire, target))
            self._push(operation, wires, (stage, owner, "fanout"))

    def _toggle(self, owner: int, inputs: tuple[int, int], wire: int, stage: str, action: str) -> None:
        self._push("CCX", (*inputs, wire), (stage, owner, action))

    def _visit(self, mask: int, previous: int | None) -> None:
        self._enter()
        node = self.layout.by_mask[mask]
        newest = self.address[mask.bit_length() - 1]
        term = newest if previous is None else self._allocate(node)
        if previous is not None:
            self._toggle(node, (previous, newest), term, "lower", "compute")
        self._fanout(node, term, "lower")
        for root, negated in self.layout.guarded.get(mask, ()):
            self._enter()
            guard = self.not_high if negated else self.address[-1]
            if guard is None:
                raise ValueError("Negated top-bit root has no live guard")
            target = self._allocate(root)
            self._toggle(root, (guard, term), target, "root", "compute")
            self._fanout(root, target, "root")
            self._toggle(root, (guard, term), target, "root", "cleanup")
            self._release(root)
        for child in self.layout.children.get(mask, ()):
            self._visit(child, term)
        if previous is not None:
            self._toggle(node, (previous, newest), term, "lower", "cleanup")
            self._release(node)

    def emit(self) -> None:
        high = self.address[-1]
        self._enter()
        if any(negated for owners in self.layout.guarded.values() for _, negated in owners):
            self.not_high = self._allocate(_NOT_HIGH)
            self._push("X", (self.not_high,), ("guard", _NOT_HIGH, "compute"))
            self._push("CX", (high, self.not_high), ("guard", _NOT_HIGH, "compute"))
        self._fanout(0, None, "lower")
        self._fanout(len(self.address), high, "root")
        for mask in self.layout.children.get(0, ()):
            self._visit(mask, None)
        if self.not_high is not None:
            self._push("CX", (high, self.not_high), ("guard", _NOT_HIGH, "cleanup"))
            self._push("X", (self.not_high,), ("guard", _NOT_HIGH, "cleanup"))
            self._release(_NOT_HIGH)
        if self.open:
            raise ValueError("Prefix scheduling left live work at the public boundary")


def schedule_xag(
    graph: Xag,
    address: Sequence[int],
    outputs: Sequence[int],
    work: Sequence[int],
    *,
    protected: Sequence[int] = (),
    charge_limit: int | None = None,
    event_limit: int = EVENT_LIMIT,
    state_limit: int = STATE_LIMIT,
) -> Schedule:
    """Schedule every shared prefix and root owner under a bounded static mask."""
    _validate_wires(graph, address, outputs, work, protected)
    if not 1 <= event_limit <= EVENT_LIMIT or not 1 <= state_limit <= STATE_LIMIT:
        raise ValueError("Unregistered XAG scheduling cap")
    if charge_limit is not None and charge_limit < 0:
        raise ValueError("A counted prefix gate needs nonnegative room")
    worker = _PrefixScheduler(graph, address, outputs, work, (charge_limit, event_limit, state_limit))
    status = "complete"
    try:
        worker.emit()
    except _ScheduleStop as stop:
        status = str(stop)
    lifetime = (*worker.closed, *((owner, wire, start, None) for owner, (wire, start) in worker.open.items()))
    return Schedule(
        POLICY,
        status,
        tuple(worker.events),
        tuple(worker.owners),
        tuple(sorted(lifetime, key=lambda row: row[2])),
        len(graph.ands),
        worker.states,
        worker.peak,
    )


def replay_schedule(
    graph: Xag,
    schedule: Schedule,
    address: Sequence[int],
    outputs: Sequence[int],
    work: Sequence[int],
    *,
    protected: Sequence[int] = (),
) -> dict:
    """Verify physical event ownership and arbitrary-dirty-output XOR."""
    _validate_wires(graph, address, outputs, work, protected)
    if schedule.policy != POLICY or schedule.unique_and_nodes != len(graph.ands):
        raise ValueError("Schedule policy or graph node inventory differs")
    values = _variables(graph.input_count)
    ones = values[0]
    for left, right in graph.ands:
        values.append(_xor(left, values) & _xor(right, values))
    known = dict(zip(address, values[1 : graph.first_and], strict=True))
    planes = dict.fromkeys((*work, *outputs), 0) | known
    controls, scratch = set(address) | set(work), set(work)
    roots = _prefix_owners(graph).roots
    pending = {
        (node, output)
        for form, output in zip(graph.outputs, outputs, strict=True)
        for node in set_indices(form)
    }
    live: dict[int, tuple[int, int]] = {}
    finished: list[Lifetime] = []
    peak = 0
    digest = sha256()
    nbytes = ((1 << graph.input_count) + 7) // 8
    for ordinal, (event, (stage, node, action)) in enumerate(
        zip(schedule.events, schedule.event_owners, strict=True)
    ):
        opcode = {"X": 1, "CX": 2, "CCX": 3}.get(event.operation)
        if opcode is None or opcode != len(event.wires) or len(set(event.wires)) != opcode:
            raise ValueError("Unexpected nonunitary or aliased XAG body event")
        *factors, target = event.wires
        if not set(factors) <= controls or target not in planes or target in known:
            raise ValueError("Invalid output/clean-wire ownership in the XAG body")
        if action == "fanout":
            if (
                (node, target) not in pending
                or opcode != (2 if node else 1)
                or stage != ("root" if node in roots else "lower")
                or (factors and planes[factors[0]] != values[node])
            ):
                raise ValueError("Fanout does not apply its owned XAG signal")
            pending.remove((node, target))
        elif stage == "guard":
            if node != _NOT_HIGH or target not in scratch or opcode not in (1, 2):
                raise ValueError("Invalid complemented top-bit guard event")
            if opcode == 2 and factors != [address[-1]]:
                raise ValueError("Negated guard used a different address wire")
            if event.operation == "X" and action == "compute":
                _enter_lifetime(node, target, ordinal, live, planes)
            elif event.operation == "X" and action == "cleanup":
                _close_lifetime(node, target, ordinal, live, finished, planes, ones)
            elif node not in live or live[node][0] != target or action not in ("compute", "cleanup"):
                raise ValueError("Negated guard has no valid live owner")
        else:
            if (
                opcode != 3
                or target not in scratch
                or not graph.first_and <= node < len(values)
                or stage != ("root" if node in roots else "lower")
            ):
                raise ValueError("Invalid charged XAG product owner")
            operands = graph.ands[node - graph.first_and]
            if sorted(planes[wire] for wire in factors) != sorted(_xor(form, values) for form in operands):
                raise ValueError("XAG product did not use both live owned factors")
            if action == "compute":
                _enter_lifetime(node, target, ordinal, live, planes)
            elif action == "cleanup":
                _close_lifetime(node, target, ordinal, live, finished, planes, values[node])
            else:
                raise ValueError("Charged event lacks its compute or cleanup action")
        peak = max(peak, len(live))
        digest.update(bytes((opcode,)))
        value = ones
        for wire in event.wires:
            digest.update(wire.to_bytes(2, "little"))
            digest.update(planes[wire].to_bytes(nbytes, "little"))
        for wire in factors:
            value &= planes[wire]
        planes[target] ^= value
    complete = schedule.status == "complete"
    if complete and (
        live
        or pending
        or any(planes[wire] for wire in work)
        or tuple(planes[wire] for wire in outputs) != tuple(_xor(form, values) for form in graph.outputs)
        or schedule.peak_clean_work != peak
        or schedule.lifetimes != tuple(sorted(finished, key=lambda row: row[2]))
    ):
        raise ValueError("XAG body failed dirty-XOR, input, or zero-work restoration proof")
    return {
        "logical_actions_sha256": digest.hexdigest(),
        "logical_addresses_replayed": 1 << graph.input_count,
        "dirty_xor": complete,
        "clean_exit": complete,
        "body_phase_proved": complete,
        "body_phase_method": "static X/CX/CCX with target-only outputs",
    }


def _enter_lifetime(
    owner: int, target: int, ordinal: int, live: dict[int, tuple[int, int]], planes: dict[int, int]
) -> None:
    if planes[target] or owner in live or any(target == wire for wire, _ in live.values()):
        raise ValueError("XAG allocation did not use a distinct clean owned wire")
    live[owner] = target, ordinal


def _close_lifetime(
    owner: int,
    target: int,
    ordinal: int,
    live: dict[int, tuple[int, int]],
    finished: list[Lifetime],
    planes: dict[int, int],
    expected: int,
) -> None:
    binding = live.pop(owner, None)
    if binding is None or binding[0] != target or planes[target] != expected:
        raise ValueError("XAG cleanup does not restore its live owner")
    finished.append((owner, target, binding[1], ordinal + 1))
