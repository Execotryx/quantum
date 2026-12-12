"""Exact projected directional oracles and reversible selector-late proofs."""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import cached_property
from hashlib import sha256
from typing import Any

from qcompile.chemistry.common_recovery import RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts, replay
from qcompile.chemistry.endpoint_frames import column_relations, set_indices
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from qcompile.io import identity
from tools.chem_angle_selector_late_cut_v4 import LateCut, close_cut
from tools.chem_angle_successor_contract import static_body, tape_rows

QUERY_SCHEMA = "angle-selector-late-query-v4"
PROOF_SCHEMA = "angle-selector-late-direction-v4"
MAX_CACHED_FACTOR_BLOCKS = 79


def _xor(values: Sequence[int], mask: int) -> int:
    result = 0
    for i in set_indices(mask):
        result ^= values[i]
    return result


def _dot(left: int, right: int) -> int:
    return (left & right).bit_count() & 1


def _count(charge: Callable[[], None] | None) -> None:
    if charge is not None:
        charge()


class _Projection:
    """Registered highest-row echelon basis with original-column coordinates."""

    def __init__(self, columns: Iterable[int], charge: Callable[[], None] | None = None) -> None:
        _count(charge)
        pivots: dict[int, tuple[int, int]] = {}
        for index, column in enumerate(columns):
            z = 1 << index
            while column:
                pivot = 1 << (column.bit_length() - 1)
                previous = pivots.get(pivot)
                if previous is None:
                    pivots[pivot] = column, z
                    break
                value, provenance = previous
                column ^= value
                z ^= provenance
        self.rows = tuple((pivot, *pivots[pivot]) for pivot in sorted(pivots, reverse=True))

    def project(self, value: int) -> tuple[int, int]:
        z = 0
        for pivot, column, provenance in self.rows:
            if value & pivot:
                value ^= column
                z ^= provenance
        return value, z

    def dual(self, direction: int) -> int:
        y = 0
        for pivot, column, provenance in reversed(self.rows):
            if _dot(y, column) != _dot(direction, provenance):
                y |= pivot
        return y


@dataclass(frozen=True)
class DirectionWitness:
    rights: tuple[int, ...]
    direction: int
    z: int
    dual: int
    product: int

    def record(self) -> dict[str, Any]:
        return {
            "rights": tuple(map(hex, self.rights)),
            "mutable_direction": hex(self.direction),
            "preimage": hex(self.z),
            "row_dual": hex(self.dual),
            "quotient_product": hex(self.product),
        }


@dataclass(frozen=True)
class Outcome:
    lefts: tuple[int, ...]
    witness: DirectionWitness | None
    evidence: dict[str, Any]

    @property
    def status(self) -> str:
        return "no_witness" if self.witness is None else "found"

    def record(self) -> dict[str, Any]:
        return {
            "schema": QUERY_SCHEMA,
            "status": self.status,
            "lefts": tuple(map(hex, self.lefts)),
            **self.evidence,
            "witness": None if self.witness is None else self.witness.record(),
        }


@dataclass(frozen=True)
class Reduction:
    cut: LateCut
    events: tuple[GateEvent, ...]
    block_events: tuple[GateEvent, ...]
    outcome: Outcome
    proof: dict[str, Any]

    @cached_property
    def counts(self) -> dict[str, int]:
        return gate_counts(self.events)

    def record(self) -> dict[str, Any]:
        return {
            "schema": PROOF_SCHEMA,
            "query": self.outcome.record(),
            "input_support_sha256": self.outcome.evidence["support_sha256"],
            "input_frame_sha256": self.outcome.evidence["frame_sha256"],
            "input_rank": len(self.outcome.evidence["mutable"]),
            "output_support_sha256": self.cut.support_sha256,
            "output_frame_sha256": self.cut.frame_sha256,
            "output_rank": self.cut.rank,
            "output_selector": self.cut.selector,
            "counts": self.counts,
            "events": tape_rows(self.events),
            "block_events": tape_rows(self.block_events),
            "proof": self.proof,
        }


@dataclass(frozen=True)
class _Products:
    residuals: tuple[int, ...]
    coordinates: tuple[int, ...]
    digest: str


def _stack_maps(maps: Sequence[Sequence[int]], width: int) -> tuple[tuple[int, ...], ...]:
    """Build one packed column system per subset of zero-map equations."""
    systems = [[] for _ in range((1 << len(maps)) - 1)]
    for column in zip(*maps, strict=True):
        shifted = tuple(value << (j * width) for j, value in enumerate(column))
        for subset, system in enumerate(systems, 1):
            system.append(_xor(shifted, subset))
    return tuple(tuple(columns) for columns in systems)


def _survivors(
    systems: tuple[tuple[int, ...], ...],
    rhs: tuple[int, ...],
    start: int,
    charge: Callable[[], None] | None,
) -> tuple[int, tuple[tuple[int, bool], ...]]:
    """Count exact subset intersections on a free suffix of an affine slice."""
    free = len(systems[0]) - start
    total = 1 << free
    proof = [(0, True)]
    for subset, (columns, value) in enumerate(zip(systems, rhs, strict=True), 1):
        _count(charge)
        rank, relations = column_relations((*columns[start:], value))
        consistent = bool(relations and relations[-1] & (1 << free))
        if consistent:
            count = 1 << (free - rank)
            total += -count if subset.bit_count() & 1 else count
        proof.append((rank if consistent else rank - 1, consistent))
    if not 0 <= total <= (1 << free):
        raise ValueError("Inconsistent four-map count")
    return total, tuple(proof)


def _joint_candidate(
    maps: Sequence[Sequence[int]], width: int, charge: Callable[[], None] | None
) -> tuple[int | None, dict[str, Any]]:
    vanishing = tuple(i for i, columns in enumerate(maps) if not any(columns))
    if vanishing:
        return None, {"vanishing_maps": vanishing, "survivor_count": "0x0"}
    systems = _stack_maps(maps, width)
    rhs = (0,) * len(systems)
    count, ranks = _survivors(systems, rhs, 0, charge)
    proof: dict[str, Any] = {"survivor_count": hex(count), "subset_ranks": ranks}
    if not count:
        return None, proof
    candidate = 0
    conditionals = []
    for index in range(len(maps[0])):
        zero_count, zero_ranks = _survivors(systems, rhs, index + 1, charge)
        conditionals.append((hex(zero_count), zero_ranks))
        if not zero_count:
            candidate |= 1 << index
            rhs = tuple(value ^ cols[index] for value, cols in zip(rhs, systems, strict=True))
    if any(not _xor(columns, candidate) for columns in maps):
        raise ValueError("Conditioned four-map survivor failed substitution")
    proof["conditional_zero_counts"] = tuple(conditionals)
    return candidate, proof


def _single_candidate(maps: Sequence[Sequence[int]]) -> tuple[int | None, dict[str, Any]]:
    both = next((i for i, (a, b) in enumerate(zip(*maps, strict=True)) if a and b), None)
    if both is not None:
        return 1 << both, {}
    first = tuple(next((i for i, value in enumerate(columns) if value), None) for columns in maps)
    a, b = first
    if a is None or b is None:
        return None, {"vanishing_maps": tuple(i for i, item in enumerate(first) if item is None)}
    return (1 << a) ^ (1 << b), {}


def _solve(columns: Sequence[int], rhs: int, charge: Callable[[], None] | None) -> int | None:
    _count(charge)
    _, dependencies = column_relations((*columns, rhs))
    extra = 1 << len(columns)
    if dependencies and dependencies[-1] & extra:
        return dependencies[-1] ^ extra
    return None


class LateOracle:
    """Use the actual paired truth columns and the complete ordered right space."""

    def __init__(self, cut: LateCut, charge: Callable[[], None] | None = None) -> None:
        self.cut = cut if charge is None else cut.tracked(charge)
        self.charge = charge
        self.width = len(cut.controls)
        self.control_mask = (1 << self.width) - 1
        self.planes = tuple(cut.planes[w] for w in cut.controls)
        self.delta = _Projection(cut.columns, charge)
        if len(self.delta.rows) != len(cut.mutable):
            raise ValueError("Late oracle requires the complete closed mutable column basis")
        self.control_coordinates = tuple(self._coordinate(wire) for wire in cut.controls)
        self.mutable_indices = tuple(cut.controls.index(wire) for wire in cut.mutable)
        self.products: dict[int, _Products] = {}

    def _coordinate(self, wire: int) -> int:
        exterior, coordinate = self.delta.project(self.cut.quotient(self.cut.wire_difference(wire)))
        if exterior:
            raise ValueError("Late control difference lies outside the registered mutable span")
        return coordinate

    def _block(self, left: int) -> _Products:
        if left not in self.products:
            plane = _xor(self.planes, left)
            columns = tuple(self.cut.quotient(self.cut.difference(plane & wire)) for wire in self.planes)
            residuals, coordinates = zip(*(self.delta.project(c) for c in columns), strict=True)
            nbytes = (self.cut.pairs + 7) // 8
            digest = sha256(b"".join(column.to_bytes(nbytes, "little") for column in columns)).hexdigest()
            # The matched bank fits in this cache. A large singleton census
            # should not retain thousands of unused factor matrices.
            if len(self.products) == MAX_CACHED_FACTOR_BLOCKS:
                self.products.pop(next(iter(self.products)))
            self.products[left] = _Products(residuals, coordinates, digest)
        return self.products[left]

    def _rights(self, mask: int, factors: int) -> tuple[int, ...]:
        return tuple((mask >> (self.width * i)) & self.control_mask for i in range(factors))

    def _direction(self, masks: tuple[int, ...], z: int) -> int:
        constraints = tuple(_xor(self.control_coordinates, mask) for mask in masks) + (z,)
        columns = tuple(
            sum(((term >> i) & 1) << j for j, term in enumerate(constraints))
            for i in range(len(self.cut.mutable))
        )
        direction = _solve(columns, 1 << (len(constraints) - 1), self.charge)
        if not direction:
            raise ValueError("Exact four-map survivor has no common rank-reducing direction")
        return direction

    def _truth(self, lefts: tuple[int, ...], rights: tuple[int, ...]) -> int:
        truth = 0
        for a, b in zip(lefts, rights, strict=True):
            truth ^= _xor(self.planes, a) & _xor(self.planes, b)
        return truth

    def _maps(
        self,
        lefts: tuple[int, ...],
        coordinates: tuple[int, ...],
        basis: Sequence[int],
        verify: bool,
    ) -> tuple[tuple[int, ...], ...]:
        quotient = _Projection((_xor(self.control_coordinates, left) for left in lefts), self.charge)
        rows = []
        for vector in basis:
            rights = self._rights(vector, len(lefts))
            z = _xor(coordinates, vector)
            if verify:
                actual = self.cut.quotient(self.cut.difference(self._truth(lefts, rights)))
                if actual != _xor(self.cut.columns, z):
                    raise ValueError("Saved joint basis fails direct paired product substitution")
            right_rows = tuple(_xor(self.control_coordinates, right) for right in rights)
            rows.append(
                tuple(quotient.project(z ^ _xor(right_rows, mask))[0] for mask in range(1 << len(rights)))
            )
        if not rows:
            return ((),) * (1 << len(lefts))
        return tuple(zip(*rows, strict=True))

    def _query(self, lefts: tuple[int, ...], *, verify: bool = False) -> Outcome:
        if (
            len(lefts) not in (1, 2)
            or len(set(lefts)) != len(lefts)
            or any(type(left) is not int or not 0 < left <= self.control_mask for left in lefts)
        ):
            raise ValueError("Late oracle needs one or two distinct nonzero left masks")
        blocks = tuple(self._block(left) for left in lefts)
        residuals = tuple(res for block in blocks for res in block.residuals)
        coordinates = tuple(coord for block in blocks for coord in block.coordinates)
        _count(self.charge)
        rank, kernel = column_relations(residuals)
        if len(kernel) + rank != len(residuals) or any(_xor(residuals, vector) for vector in kernel):
            raise ValueError("Late joint kernel certificate has the wrong dimension or a nonzero residual")
        maps = self._maps(lefts, coordinates, kernel, verify)
        if len(lefts) == 1:
            candidate, decision = _single_candidate(maps)
        else:
            candidate, decision = _joint_candidate(maps, len(self.cut.mutable), self.charge)
        witness = None
        if candidate is not None:
            vector = _xor(kernel, candidate)
            rights = self._rights(vector, len(lefts))
            z = _xor(coordinates, vector)
            direction = self._direction((*lefts, *rights), z)
            witness = DirectionWitness(
                rights,
                direction,
                z,
                self.delta.dual(direction),
                self.cut.quotient(self.cut.difference(self._truth(lefts, rights))),
            )
        evidence = {
            "support_sha256": self.cut.support_sha256,
            "frame_sha256": self.cut.frame_sha256,
            "controls": self.cut.controls,
            "mutable": self.cut.mutable,
            "selector": self.cut.selector,
            "physical_pairs": self.cut.pairs,
            "product_columns_sha256": tuple(block.digest for block in blocks),
            "joint_rank": rank,
            "kernel_dimension": len(kernel),
            "kernel_sha256": identity(tuple(map(hex, kernel))),
            "map_order": "right-factor subset in increasing binary-mask order",
            **decision,
        }
        return Outcome(lefts, witness, evidence)

    def query(self, left: int, second: int | None = None) -> Outcome:
        return self._query((left,) if second is None else (left, second))

    def reopen_query(self, record: dict[str, Any]) -> Outcome:
        """Rebuild the canonical certificate and substitute every basis vector."""
        try:
            lefts = tuple(int(value, 16) for value in record["lefts"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Malformed late directional query") from exc
        outcome = self._query(lefts, verify=True)
        if identity(outcome.record()) != identity(record):
            raise ValueError("Late saved query does not match exact independent recomputation")
        return outcome

    def realize(self, outcome: Outcome) -> Reduction:
        return _realize(self, outcome)

    def reopen(self, record: dict[str, Any]) -> Reduction:
        """Independently solve again and verify the actual saved tape."""
        if record.get("schema") != PROOF_SCHEMA:
            raise ValueError("Malformed late reduction schema")
        try:
            outcome = self.reopen_query(record["query"])
            saved = static_body(record["block_events"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Malformed saved directional reduction") from exc
        result = _realize(self, outcome, saved)
        if identity(result.record()) != identity(record):
            raise ValueError("Late saved reduction does not match independent replay")
        return result


def _polynomial(width: int, lefts: Sequence[int], rights: Sequence[int]) -> BooleanQuadratic:
    linear = 0
    polar = [0] * width
    for left, right in zip(lefts, rights, strict=True):
        linear ^= left & right
        for index in set_indices(left):
            polar[index] ^= right
        for index in set_indices(right):
            polar[index] ^= left
    products = tuple((i, j) for i, row in enumerate(polar) for j in set_indices(row) if i < j)
    return BooleanQuadratic(width, 0, linear, products)


def _independent_anf(controls: tuple[int, ...], target: int, events: Sequence[GateEvent]) -> set[int]:
    """Propagate affine control forms and evaluate the target's square-free terms."""
    forms = {wire: 1 << index for index, wire in enumerate(controls) if wire != target}
    output: set[int] = set()
    for event in events:
        if (
            event.operation not in ("CX", "CCX")
            or len(event.wires) != (2 if event.operation == "CX" else 3)
            or len(set(event.wires)) != len(event.wires)
            or any(wire not in forms for wire in event.wires[:-1])
            or event.wires[-1] not in controls
        ):
            raise ValueError("Saved directional operator violates the target-free parity contract")
        *sources, out = event.wires
        first = forms[sources[0]]
        if event.operation == "CX":
            if out == target:
                output.symmetric_difference_update(1 << i for i in set_indices(first))
            else:
                forms[out] ^= first
        elif out == target:
            second = forms[sources[1]]
            for i in set_indices(first):
                for j in set_indices(second):
                    output.symmetric_difference_update(((1 << i) | (1 << j),))
        else:
            raise ValueError("Saved nonlinear gate touches a control wire")
    if any(value != 1 << controls.index(wire) for wire, value in forms.items()):
        raise ValueError("Saved directional tape failed exact restoration of a control")
    return output


def _verify_witness(oracle: LateOracle, outcome: Outcome) -> tuple[int, int]:
    cut = oracle.cut
    witness = outcome.witness
    if witness is None:
        raise ValueError("Cannot lower a negative directional query")
    if (
        outcome.evidence["support_sha256"] != cut.support_sha256
        or outcome.evidence["frame_sha256"] != cut.frame_sha256
        or outcome.evidence["selector"] != cut.selector
        or outcome.evidence["mutable"] != cut.mutable
        or len(outcome.lefts) != len(witness.rights)
        or any(not 0 <= term <= oracle.control_mask for term in (*outcome.lefts, *witness.rights))
        or not 0 < witness.direction < (1 << len(cut.mutable))
        or not 0 < witness.z < (1 << len(cut.mutable))
        or not 0 < witness.dual <= cut.pair_mask
    ):
        raise ValueError("Directional witness does not bind the current support or mask order")
    direction = sum(1 << oracle.mutable_indices[i] for i in set_indices(witness.direction))
    if any(_dot(parity, direction) for parity in (*outcome.lefts, *witness.rights)):
        raise ValueError("Directional witness does not preserve a homogeneous control derivative")
    truth = oracle._truth(outcome.lefts, witness.rights)
    actual = cut.quotient(cut.difference(truth))
    bound_direction = sum(_dot(column, witness.dual) << i for i, column in enumerate(cut.columns))
    if (
        actual != witness.product
        or actual != _xor(cut.columns, witness.z)
        or bound_direction != witness.direction
        or not _dot(witness.z, witness.direction)
    ):
        raise ValueError("Late common direction failed the complete discrepancy or dual identity")
    return direction, truth


def _block_tape(
    oracle: LateOracle,
    outcome: Outcome,
    direction: int,
    saved: tuple[GateEvent, ...] | None,
) -> tuple[tuple[GateEvent, ...], dict[str, Any]]:
    controls = oracle.cut.controls
    if RAW_CHILD in controls:
        raise ValueError("Raw child is outside the directional body")
    ordered = sorted(set_indices(direction), key=controls.__getitem__)
    pivot, *rest = ordered
    physical_target = controls[pivot]
    prefix = tuple(GateEvent("CX", (physical_target, controls[index])) for index in rest)
    if outcome.witness is None:
        raise ValueError("Missing directional witness")
    # The same involutive affine map straightens the direction and removes
    # the pivot coefficient in each parity whose derivative vanished.
    keep = oracle.control_mask ^ (1 << pivot)
    polynomial = _polynomial(
        len(controls),
        tuple(left & keep for left in outcome.lefts),
        tuple(right & keep for right in outcome.witness.rights),
    )
    _count(oracle.charge)
    compiled = compile_correction(polynomial, pivot)
    middle = tuple(
        GateEvent(("X", "CX", "CCX")[len(gate) - 1], tuple(controls[index] for index in gate))
        for gate in compiled.gates
    )
    emitted = (*prefix, *middle, *reversed(prefix))
    events = emitted if saved is None else saved
    end = len(events) - len(prefix)
    if end < len(prefix) or events[: len(prefix)] != prefix or events[end:] != prefix[::-1]:
        raise ValueError("Saved directional tape does not straighten the direction and restore its frame")
    actual = _independent_anf(controls, physical_target, events[len(prefix) : end])
    expected = {1 << i for i in set_indices(polynomial.linear)}
    expected.update((1 << a) | (1 << b) for a, b in polynomial.products)
    if actual != expected or events != emitted:
        raise ValueError("Saved physical operator differs from the normalized polynomial or canonical tape")
    _count(oracle.charge)
    polar_rank, _ = column_relations(polynomial.polar_rows())
    charge = gate_counts(events).get("CCX", 0)
    if not 1 <= charge <= len(outcome.lefts) or polar_rank != 2 * charge:
        raise ValueError(
            "Actual directional gate charge disagrees with the independently measured polar rank"
        )
    proof = {
        "direction": hex(direction),
        "physical_target": physical_target,
        "normalized_linear": hex(polynomial.linear),
        "normalized_products": polynomial.products,
        "independent_polar_rank": polar_rank,
        "block_tape_sha256": identity(tape_rows(events)),
        "global_anf_checked": True,
        "restored_controls": True,
        "peak_work": 0,
    }
    return events, proof


def _realize(oracle: LateOracle, outcome: Outcome, saved: tuple[GateEvent, ...] | None = None) -> Reduction:
    cut = oracle.cut
    direction, truth = _verify_witness(oracle, outcome)
    block, proof = _block_tape(oracle, outcome, direction, saved)
    expected = list(cut.planes)
    for index in set_indices(direction):
        expected[cut.controls[index]] ^= truth
    moved = cut.advance(block)
    if moved.planes != tuple(expected) or moved.rank != len(cut.mutable) - 1:
        raise ValueError("Late physical tape does not implement the proved one-rank reduction")
    final, closure = close_cut(moved)
    events = (*block, *closure)
    if final.rank != moved.rank or len(final.mutable) != final.rank:
        raise ValueError("Late affine closure did not expose the verified null discrepancy")
    if tuple(replay(events[::-1], list(final.planes), cut.ones)) != cut.planes:
        raise ValueError("Late directional tape does not restore both full endpoint families under inversion")
    return Reduction(
        final,
        events,
        block,
        outcome,
        {
            **proof,
            "forward_cases": 2 * cut.pairs,
            "inverse_cases": 2 * cut.pairs,
            "portable_phase_free": True,
        },
    )
