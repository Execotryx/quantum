"""Exact fixed-left G1 feasibility and sparse direction-aware ANGLE proofs."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from typing import Any

from qcompile.chemistry.common_recovery import RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.chemistry.endpoint_frames import column_relations, set_indices
from qcompile.io import canonical_json, identity
from tools.chem_angle_low_cost_affine_v3 import V3Cut, expose_invariant
from tools.chem_angle_successor_contract import static_body, tape_rows

type CountElimination = Callable[[], None] | None
QUERY_SCHEMA = "angle-low-cost-payload-v3-g1-query"
TRANSITION_SCHEMA = "angle-low-cost-payload-v3-g1-transition"


def _count(callback: CountElimination) -> None:
    if callback is not None:
        callback()


def _xor(columns: Sequence[int], mask: int) -> int:
    result = 0
    for index in set_indices(mask):
        result ^= columns[index]
    return result


def _dot(left: int, right: int) -> int:
    return (left & right).bit_count() & 1


def _geometry(controls: Sequence[int], left: int, right: int, direction: int) -> None:
    n = len(controls)
    if (
        len(set(controls)) != n
        or any(type(wire) is not int or not 0 <= wire < 128 or wire == RAW_CHILD for wire in controls)
        or any(type(mask) is not int or not 0 < mask < 1 << n for mask in (left, right, direction))
        or left == right
    ):
        raise ValueError("G1 requires distinct nonzero controls and a nonzero legal direction")
    if _dot(left, direction) or _dot(right, direction):
        raise ValueError("G1 homogeneous control derivative is nonzero along the direction")


def _ascending(mask: int, controls: Sequence[int]) -> list[int]:
    return sorted(set_indices(mask), key=controls.__getitem__)


def emit_directional(
    controls: tuple[int, ...],
    left: int,
    right: int,
    direction: int,
    offsets: tuple[int, int] = (0, 0),
) -> tuple[GateEvent, ...]:
    """Emit the scratch-free canonical direction-straightening conjugation."""
    _geometry(controls, left, right, direction)
    if len(offsets) != 2 or any(type(offset) is not int or offset not in (0, 1) for offset in offsets):
        raise ValueError("Invalid G1 affine-control offsets")

    ordered_direction = _ascending(direction, controls)
    target, *changed = ordered_direction
    prefix = [GateEvent("CX", (controls[target], controls[index])) for index in changed]

    # Straightening moves the direction onto target. Both adapted controls
    # have zero coefficient there by the homogeneous annihilation checks.
    left &= ~(1 << target)
    right &= ~(1 << target)
    first, *gather = _ascending(left, controls)
    prefix.extend(GateEvent("CX", (controls[index], controls[first])) for index in gather)
    if right & (1 << first):
        right ^= left ^ (1 << first)
    second = _ascending(right & ~(1 << first), controls)[0]
    prefix.extend(
        GateEvent("CX", (controls[index], controls[second]))
        for index in _ascending(right & ~(1 << second), controls)
    )
    prefix.extend(
        GateEvent("X", (controls[index],))
        for index, offset in zip((first, second), offsets, strict=True)
        if offset
    )
    middle = GateEvent("CCX", (controls[first], controls[second], controls[target]))
    return (*prefix, middle, *reversed(prefix))


def verify_directional(
    controls: tuple[int, ...],
    left: int,
    right: int,
    direction: int,
    events: Sequence[GateEvent],
    offsets: tuple[int, int] = (0, 0),
) -> dict[str, Any]:
    """Check the literal conjugating tape by propagating symbolic affine forms."""
    _geometry(controls, left, right, direction)
    if len(offsets) != 2 or any(type(offset) is not int or offset not in (0, 1) for offset in offsets):
        raise ValueError("Invalid G1 affine-control offsets")
    forms = {wire: 1 << index for index, wire in enumerate(controls)}
    n = len(forms)
    constant = 1 << n
    center = len(events) // 2
    if not events or len(events) != 2 * center + 1 or events[center + 1 :] != events[:center][::-1]:
        raise ValueError("G1 cleanup is not the literal reverse of its affine prefix")
    for event in events[:center]:
        wires = event.wires
        if len(set(wires)) != len(wires) or any(wire not in forms for wire in wires):
            raise ValueError("G1 uses an unowned, raw-child or repeated wire")
        if event.operation == "X" and len(wires) == 1:
            forms[wires[0]] ^= constant
        elif event.operation == "CX" and len(wires) == 2:
            forms[wires[1]] ^= forms[wires[0]]
        else:
            raise ValueError("G1 conjugating prefix is not an affine X/CX tape")

    middle = events[center]
    if (
        middle.operation != "CCX"
        or len(middle.wires) != 3
        or len(set(middle.wires)) != 3
        or any(wire not in forms for wire in middle.wires)
    ):
        raise ValueError("G1 requires exactly one owned, distinct CCX triple")
    a, b, target = middle.wires
    if forms[a] != left | (offsets[0] << n) or forms[b] != right | (offsets[1] << n):
        raise ValueError("G1 actual conjugated control parities differ from the witness")
    direction_image = tuple(wire for wire in controls if _dot(forms[wire], direction))
    if direction_image != (target,):
        raise ValueError("G1 actual affine prefix does not straighten the direction")
    counts = gate_counts(events)
    cx_limit = 2 * (direction.bit_count() - 1 + 2 * (len(controls) - 2))
    if counts.get("CCX") != 1 or counts.get("CX", 0) > cx_limit or counts.get("X", 0) > 4:
        raise ValueError("G1 exceeds the sparse one-CCX construction bound")
    return {
        "schema": "angle-low-cost-payload-v3-directional-operator",
        "mask_order": "ordered parity pool",
        "control_wires": controls,
        "left": hex(left),
        "right": hex(right),
        "direction": hex(direction),
        "offsets": offsets,
        "affine_map_controls": tuple(hex(forms[wire]) for wire in (a, b)),
        "affine_direction_image": direction_image,
        "middle_wires": middle.wires,
        "ordered_tape_sha256": identity(tape_rows(events)),
        "price": counts,
        "max_CX": cx_limit,
        "peak_work": 0,
    }


def g1_anchors(width: int, weights: tuple[int, ...] = (2,)) -> Iterator[int]:
    """Enumerate the frozen literal or lexicographic weight-two left dictionary."""
    if type(width) is not int or width < 0 or weights not in ((1,), (2,), (1, 2)):
        raise ValueError("Unregistered G1 anchor dictionary")
    for weight in weights:
        for indices in combinations(range(width), weight):
            yield sum(1 << index for index in indices)


def _augmented_solve(columns: Sequence[int], rhs: int, count: CountElimination) -> int | None:
    _count(count)
    _, relations = column_relations((*columns, rhs))
    rhs_bit = 1 << len(columns)
    if relations and relations[-1] & rhs_bit:
        return relations[-1] ^ rhs_bit
    return None


@dataclass(frozen=True)
class DirectionWitness:
    right: int
    z: int
    direction: int
    dual: int
    product: int
    direction_basis: tuple[tuple[int, int], ...]

    def record(self) -> dict[str, Any]:
        return {
            "right": hex(self.right),
            "z": hex(self.z),
            "direction": hex(self.direction),
            "row_dual": hex(self.dual),
            "product_quotient": hex(self.product),
            "direction_basis": tuple((hex(row), hex(rows)) for row, rows in self.direction_basis),
        }


@dataclass(frozen=True)
class G1Certificate:
    support_sha256: str
    frame_sha256: str
    controls: tuple[int, ...]
    mutable: tuple[int, ...]
    pairs: int
    left: int
    matrix_sha256: str
    joint_rank: int
    kernel: tuple[int, ...]
    vanishing: str | None
    witness: DirectionWitness | None

    def record(self) -> dict[str, Any]:
        return {
            "schema": QUERY_SCHEMA,
            "support_sha256": self.support_sha256,
            "frame_sha256": self.frame_sha256,
            "controls": self.controls,
            "mutable": self.mutable,
            "physical_pairs": self.pairs,
            "quotient": "full paired differences xor their first row times the all-one column",
            "variable_order": "right parity in control order, then z in increasing mutable order",
            "pivot": "highest physical pair row, kernel basis in increasing free column",
            "left": hex(self.left),
            "joint_matrix_sha256": self.matrix_sha256,
            "joint_rank": self.joint_rank,
            "kernel": tuple(hex(term) for term in self.kernel),
            "vanishing_map": self.vanishing,
            "witness": None if self.witness is None else self.witness.record(),
        }


class G1Oracle:
    """One exact reusable fixed-cut oracle. Every query covers the full right space."""

    def __init__(self, cut: V3Cut, count_elimination: CountElimination = None) -> None:
        self.cut = cut
        self.count_elimination = count_elimination
        self.controls = cut.controls
        self.mutable = cut.mutable
        self.planes = tuple(cut.planes[wire] for wire in self.controls)
        self.deltas = tuple(cut.quotient(cut.wire_difference(wire)) for wire in self.controls)
        self.columns = cut.columns
        _count(count_elimination)
        rank, _ = column_relations(self.columns)
        if rank != len(self.mutable):
            raise ValueError("G1 oracle requires the independent mutable columns of an affine-closed cut")
        self.control_mask = (1 << len(self.controls)) - 1
        self.mutable_indices = tuple(self.controls.index(wire) for wire in self.mutable)
        self._basis: tuple[tuple[int, int], ...] | None = None

    def _products(self, left: int) -> tuple[int, ...]:
        if type(left) is not int or not 0 < left <= self.control_mask:
            raise ValueError("G1 left parity is outside the frozen control pool")
        plane = _xor(self.planes, left)
        return tuple(self.cut.quotient(self.cut.difference(plane & wire)) for wire in self.planes)

    def _matrix_sha256(self, left: int, joint: Sequence[int]) -> str:
        digest = sha256(
            canonical_json(
                {
                    "schema": QUERY_SCHEMA,
                    "controls": self.controls,
                    "mutable": self.mutable,
                    "physical_pairs": self.cut.pairs,
                    "left": hex(left),
                    "support": self.cut.support_sha256,
                    "frame": self.cut.frame_sha256,
                    "column_format": "fixed-width little-endian full quotient rows",
                }
            )
        )
        size = (self.cut.pairs + 7) // 8
        for column in joint:
            digest.update(column.to_bytes(size, "little"))
        return digest.hexdigest()

    def _maps(
        self, left: int, products: Sequence[int], kernel: Sequence[int]
    ) -> tuple[int | None, str | None]:
        a = _xor(self.deltas, left)
        first_a: tuple[int, bool] | None = None
        first_b: tuple[int, bool] | None = None
        for candidate in kernel:
            right = candidate & self.control_mask
            f = _xor(products, right)
            nonzero_a = f not in (0, a)
            nonzero_b = (f ^ _xor(self.deltas, right)) not in (0, a)
            if nonzero_a and first_a is None:
                first_a = candidate, nonzero_b
            if nonzero_b and first_b is None:
                first_b = candidate, nonzero_a
            if first_a is not None and first_b is not None:
                if first_a[1]:
                    return first_a[0], None
                if first_b[1]:
                    return first_b[0], None
                return first_a[0] ^ first_b[0], None
        return None, "A" if first_a is None else "B"

    def _rowspace(self) -> tuple[tuple[int, int], ...]:
        if self._basis is not None:
            return self._basis
        _count(self.count_elimination)
        pivots: dict[int, tuple[int, int]] = {}
        for row_index in range(self.cut.pairs):
            if len(pivots) == len(self.mutable):
                break
            coeff = 1 << row_index
            row = sum(1 << i for i, column in enumerate(self.columns) if column & coeff)
            source = coeff
            while row:
                pivot = row.bit_length() - 1
                if pivot not in pivots:
                    pivots[pivot] = row, source
                    break
                value, provenance = pivots[pivot]
                row ^= value
                source ^= provenance
        self._basis = tuple(pivots.values())
        if len(self._basis) != len(self.mutable):
            raise ValueError("G1 must consume affine-closed independent mutable columns")
        return self._basis

    def _mutable_mask(self, control_mask: int) -> int:
        return sum(1 << i for i, j in enumerate(self.mutable_indices) if control_mask & (1 << j))

    def _solve_direction(self, left: int, right: int, z: int) -> tuple[int, int, tuple[tuple[int, int], ...]]:
        basis = self._rowspace()
        ell, r = self._mutable_mask(left), self._mutable_mask(right)
        constraint_columns = tuple(
            _dot(row, ell) | (_dot(row, r) << 1) | (_dot(row, z) << 2) for row, _ in basis
        )
        combination = _augmented_solve(constraint_columns, 0b100, self.count_elimination)
        if combination is None:
            raise ValueError("Nonzero G1 maps did not yield a reversible rank-reducing direction")
        return (
            _xor(tuple(row for row, _ in basis), combination),
            _xor(tuple(rows for _, rows in basis), combination),
            basis,
        )

    def query(self, left: int) -> G1Certificate:
        products = self._products(left)
        joint = (*products, *self.columns)
        _count(self.count_elimination)
        rank, raw_kernel = column_relations(joint)
        kernel = tuple(raw_kernel)
        selected, vanished = self._maps(left, products, kernel)
        witness = None
        if selected is not None:
            right, z = selected & self.control_mask, selected >> len(self.controls)
            direction, dual, basis = self._solve_direction(left, right, z)
            f = _xor(products, right)
            witness = DirectionWitness(right, z, direction, dual, f, basis)
        return G1Certificate(
            self.cut.support_sha256,
            self.cut.frame_sha256,
            self.controls,
            self.mutable,
            self.cut.pairs,
            left,
            self._matrix_sha256(left, joint),
            rank,
            kernel,
            vanished,
            witness,
        )


def verify_g1_query(
    cut: V3Cut,
    record: dict[str, Any],
    count_elimination: CountElimination = None,
) -> G1Certificate:
    """Recover and check the entire canonical kernel from independently reopened bytes."""
    if record.get("schema") != QUERY_SCHEMA:
        raise ValueError("G1 query schema mismatch")
    left = int(record["left"], 16)
    oracle = G1Oracle(cut, count_elimination)
    expected = oracle.query(left)
    if identity(expected.record()) != identity(record):
        raise ValueError("G1 saved joint basis or direction certificate differs from exact recomputation")

    # Substitution into the full joint matrix without using the query's
    # product-column assembly. A rank/dimension check alone is insufficient.
    left_plane = _xor(oracle.planes, left)
    for relation in expected.kernel:
        right = relation & oracle.control_mask
        z = relation >> len(oracle.controls)
        right_plane = _xor(oracle.planes, right)
        actual = cut.quotient(cut.difference(left_plane & right_plane))
        if actual != _xor(cut.columns, z):
            raise ValueError("G1 stored kernel vector fails complete physical substitution")
    return expected


def _embed(source: Sequence[int], target: Sequence[int], mask: int) -> int:
    return sum(1 << target.index(source[index]) for index in set_indices(mask))


def _check_witness(cut: V3Cut, left: int, witness: DirectionWitness) -> int:
    d = witness.direction
    if (
        not 0 < witness.z < 1 << len(cut.mutable)
        or not 0 < d < 1 << len(cut.mutable)
        or not 0 < witness.dual <= cut.pair_mask
    ):
        raise ValueError("G1 witness has a nonmutable direction, missing quotient lift or invalid dual")
    direction = _embed(cut.mutable, cut.controls, d)
    _geometry(cut.controls, left, witness.right, direction)

    planes = tuple(cut.planes[wire] for wire in cut.controls)
    left_plane, right_plane = (_xor(planes, mask) for mask in (left, witness.right))
    product = cut.quotient(cut.difference(left_plane & right_plane))
    bound_d = sum(1 << i for i, column in enumerate(cut.columns) if _dot(column, witness.dual))
    if product != witness.product or product != _xor(cut.columns, witness.z):
        raise ValueError("G1 product difference does not match the saved quotient preimage")
    if bound_d != d or not _dot(witness.z, d):
        raise ValueError("G1 dual fails mutable-rowspace membership or the rank-loss identity")
    return direction


@dataclass(frozen=True)
class G1Transition:
    after: V3Cut
    events: tuple[GateEvent, ...]
    proof: dict[str, Any]

    def record(self) -> dict[str, Any]:
        return {**self.proof, "events": tape_rows(self.events)}


def _realize(
    cut: V3Cut,
    left: int,
    witness: DirectionWitness,
    query: G1Certificate | None,
    count_elimination: CountElimination,
    saved: tuple[GateEvent, ...] | None = None,
) -> G1Transition:
    # Compute ranks independently from the actual current columns and the
    # replayed physical operator, rather than assigning an analytic decrement.
    if count_elimination is not None:
        cut = cut.tracked(count_elimination)
    rank_before = cut.rank
    if rank_before != len(cut.mutable):
        raise ValueError("G1 directional realization requires affine closure before the paid block")

    direction = _check_witness(cut, left, witness)
    expected = emit_directional(cut.controls, left, witness.right, direction)
    operator = expected if saved is None else saved[: len(expected)]
    if operator != expected:
        raise ValueError("G1 saved operator differs from the canonical sparse conjugation")
    operator_proof = verify_directional(cut.controls, left, witness.right, direction, operator)
    raw_after = cut.advance(operator)
    expected_columns = tuple(
        column ^ (witness.product if witness.direction & (1 << i) else 0)
        for i, column in enumerate(cut.columns)
    )
    if raw_after.columns != expected_columns:
        raise ValueError("G1 tape replay does not reproduce the full directional discrepancy update")
    if _xor(raw_after.columns, witness.z):
        raise ValueError("G1 proposed invariant fails the quotient identity")

    rank_after = raw_after.rank
    if rank_after + 1 != rank_before:
        raise ValueError("G1 emitted operator did not reduce exact quotient rank by one")

    parity = sum(1 << cut.mutable[i] for i in set_indices(witness.z))
    after, closure, exposure = expose_invariant(raw_after, parity)
    if saved is not None and saved[len(operator) :] != closure:
        raise ValueError("G1 saved tape omits or changes the quotient-lifting affine exposure")
    events = (*operator, *closure) if saved is None else saved
    final_rank = after.rank
    pivot = parity.bit_length() - 1
    if final_rank != rank_after or after.mutable != tuple(wire for wire in cut.mutable if wire != pivot):
        raise ValueError("G1 coalesced support lacks the registered materialized invariant")
    counts = gate_counts(events)
    if counts["charged"] != 1:
        raise ValueError("G1 block price is not exactly one emitted CCX")

    return G1Transition(
        after,
        events,
        {
            "schema": TRANSITION_SCHEMA,
            "input_support_sha256": cut.support_sha256,
            "output_support_sha256": after.support_sha256,
            "input_frame_sha256": cut.frame_sha256,
            "output_frame_sha256": after.frame_sha256,
            "endpoint_state_cases": 2 * cut.pairs,
            "physical_pair_order": "all before then all after in complete physical alias order",
            "rank_before": rank_before,
            "rank_after": rank_after,
            "query": query.record() if query is not None else None,
            "known_witness": None if query is not None else witness.record(),
            "operator_proof": operator_proof,
            "invariant_exposure": exposure,
            "quotient_update_sha256": identity(tuple(hex(column) for column in raw_after.columns)),
            "ordered_tape_sha256": identity(tape_rows(events)),
            "price": counts,
            "peak_work": 0,
        },
    )


def realize_g1(
    cut: V3Cut,
    certificate: G1Certificate,
    count_elimination: CountElimination = None,
) -> G1Transition:
    witness = certificate.witness
    if (
        witness is None
        or certificate.vanishing is not None
        or certificate.support_sha256 != cut.support_sha256
        or certificate.frame_sha256 != cut.frame_sha256
        or certificate.controls != cut.controls
        or certificate.mutable != cut.mutable
        or certificate.pairs != cut.pairs
    ):
        raise ValueError("G1 realization requires a positive query bound to this exact cut")
    return _realize(cut, certificate.left, witness, certificate, count_elimination)


def _known(
    cut: V3Cut,
    left: int,
    right: int,
    direction: int,
    count_elimination: CountElimination,
    saved: tuple[GateEvent, ...] | None = None,
) -> G1Transition:
    _geometry(cut.controls, left, right, direction)
    oracle = G1Oracle(cut, count_elimination)
    mutable_direction = oracle._mutable_mask(direction)
    if _embed(cut.mutable, cut.controls, mutable_direction) != direction:
        raise ValueError("G1 planted direction is not contained in the mutable wires")
    f = cut.quotient(cut.difference(_xor(oracle.planes, left) & _xor(oracle.planes, right)))
    z = _augmented_solve(cut.columns, f, count_elimination)
    if z is None:
        raise ValueError("G1 planted product has no exact quotient preimage")
    basis = oracle._rowspace()
    coefficients = _augmented_solve(tuple(row for row, _ in basis), mutable_direction, count_elimination)
    if coefficients is None:
        raise ValueError("G1 planted direction has no rowspace dual")
    dual = _xor(tuple(rows for _, rows in basis), coefficients)
    return _realize(
        cut,
        left,
        DirectionWitness(right, z, mutable_direction, dual, f, basis),
        None,
        count_elimination,
        saved,
    )


def realize_g1_known(
    cut: V3Cut,
    left: int,
    right: int,
    direction: int,
    count_elimination: CountElimination = None,
) -> G1Transition:
    """Prove a planted capability step with all masks in the ordered parity pool."""
    return _known(cut, left, right, direction, count_elimination)


def verify_g1_transition(
    cut: V3Cut,
    record: dict[str, Any],
    count_elimination: CountElimination = None,
    *,
    allow_known: bool = False,
) -> G1Transition:
    """Reopen a saved G1 literal tape and replay it on the full bound physical cut."""
    if record.get("schema") != TRANSITION_SCHEMA:
        raise ValueError("G1 transition schema mismatch")
    saved = static_body(record["events"])
    query = record.get("query")
    if query is not None:
        certificate = verify_g1_query(cut, query, count_elimination)
        if certificate.witness is None:
            raise ValueError("A negative G1 query does not certify a paid transition")
        result = _realize(cut, certificate.left, certificate.witness, certificate, count_elimination, saved)
    elif allow_known:
        operator = record["operator_proof"]
        left, right, direction = (int(operator[key], 16) for key in ("left", "right", "direction"))
        result = _known(cut, left, right, direction, count_elimination, saved)
    else:
        raise ValueError("A planted G1 trajectory does not substitute for a searched candidate")
    if identity(record) != identity(result.record()):
        raise ValueError("G1 saved output support, proof or tape identity differs from independent replay")
    return result
