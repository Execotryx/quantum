"""Exact ANGLE relative selectors on the full physical paired support."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from hashlib import sha256
from itertools import combinations

from qcompile.io import canonical_json, identity

from .common_recovery import B128_WORDS, FOLDED_SELECTION, RAW_CHILD
from .endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from .endpoint_frames import set_indices
from .endpoint_normal_form import verify_factorization
from .quadratic_compiler import BooleanQuadratic, CompiledQuadratic, compile_correction
from .writer_composition import EXTERNAL, WRITER_WIDTH, PreparedSlot

_GRAMMAR = "constant, then control-order singles, then lexicographic control-index pairs"
_ARITY = {"X": 1, "CX": 2, "CCX": 3}


@dataclass(frozen=True)
class RelativeCut:
    """Routed and encoded physical states, with all before rows then all after rows."""

    physical_to_folded: tuple[int, ...]
    states: tuple[int, ...]
    targets: tuple[int, ...]
    work: tuple[int, ...]
    binding: Mapping[str, object]

    def __post_init__(self) -> None:
        if (
            not self.targets
            or not self.physical_to_folded
            or len(self.states) != 2 * len(self.physical_to_folded)
            or any(not 0 <= address < 1 << len(FOLDED_SELECTION) for address in self.physical_to_folded)
            or len(set(self.targets + self.work)) != len(self.targets) + len(self.work)
            or not set(self.targets) <= set(B128_WORDS)
            or len(self.work) > 21
            or any(not B128_WORDS[0] <= wire < WRITER_WIDTH for wire in self.work)
        ):
            raise ValueError("Invalid ANGLE physical support or selector wire ownership")
        for raw, folded in enumerate(self.physical_to_folded):
            selection = _selection(raw, folded)
            for state in (self.states[raw], self.states[self.pairs + raw]):
                if state & ((1 << B128_WORDS[0]) - 1) != selection:
                    raise ValueError("Selector pair does not preserve the routed address and raw child")
        if any(self.planes[wire] for wire in self.work):
            raise ValueError("Selector work is not clean on the entire promised support")

    @property
    def pairs(self) -> int:
        return len(self.physical_to_folded)

    @cached_property
    def planes(self) -> tuple[int, ...]:
        return tuple(bitplanes(self.states, WRITER_WIDTH))

    @cached_property
    def pair_mask(self) -> int:
        return (1 << self.pairs) - 1

    def difference(self, column: int) -> int:
        return (column ^ (column >> self.pairs)) & self.pair_mask

    @cached_property
    def plane_hex(self) -> tuple[str, ...]:
        return tuple(hex(plane) for plane in self.planes)

    @cached_property
    def points_sha256(self) -> str:
        return identity(
            {
                "physical_to_folded": self.physical_to_folded,
                "paired_state_planes_lsb_hex": self.plane_hex,
            }
        )

    def record(self) -> dict[str, object]:
        return {
            "schema": "angle-relative-selector-physical-cut-v1",
            "binding": dict(self.binding),
            "physical_addresses": self.pairs,
            "folded_addresses": len(set(self.physical_to_folded)),
            "endpoint_state_cases": len(self.states),
            "endpoint_order": "all-before-then-all-after, physical-address order",
            "physical_width": WRITER_WIDTH,
            "selection_wires": FOLDED_SELECTION,
            "raw_child": RAW_CHILD,
            "target_candidates": self.targets,
            "available_work": self.work,
            "points_sha256": self.points_sha256,
            "physical_to_folded": self.physical_to_folded,
            "paired_state_planes_lsb_hex": self.plane_hex,
        }


def _selection(raw: int, folded: int) -> int:
    low = (1 << RAW_CHILD) - 1
    return (folded & low) | (raw & (1 << RAW_CHILD)) | ((folded & ~low) << 1)


def physical_cut(prepared: PreparedSlot) -> RelativeCut:
    """Expand every alias of the registered paired word and prove clean leases."""
    slot = prepared.slot
    work = (*range(EXTERNAL, WRITER_WIDTH), *(lease.wire for lease in prepared.leases))
    if len(work) != 21:
        raise ValueError("Relative selector requires the registered 21-wire affine interior")
    states: list[int] = []
    for words in (slot.before, slot.after):
        encoded = {
            address: prepared.encoding.apply(address, word) << B128_WORDS[0]
            for address, word in zip(slot.folded, words, strict=True)
        }
        states.extend(
            _selection(raw, folded) | encoded[folded] for raw, folded in enumerate(slot.physical_to_folded)
        )
    return RelativeCut(slot.physical_to_folded, tuple(states), prepared.active, work, prepared.binding())


@dataclass(frozen=True)
class DifferentialMatrix:
    """Complete target-excluded grammar in ordered packed physical pair rows."""

    controls: tuple[int, ...]
    features: tuple[tuple[int, ...], ...]
    columns: tuple[int, ...]
    target: int
    rows: int
    rhs: int

    @cached_property
    def sha256(self) -> str:
        header = {
            "schema": "angle-relative-selector-matrix-v1",
            "controls": self.controls,
            "feature_order": _GRAMMAR,
            "target": self.target,
            "rows": self.rows,
            "rhs": hex(self.rhs),
            "format": "canonical JSON header then fixed-width little-endian columns",
        }
        digest = sha256(canonical_json(header))
        size = (self.rows + 7) // 8
        for column in self.columns:
            digest.update(column.to_bytes(size, "little"))
        return digest.hexdigest()


def _control_order(cut: RelativeCut, target: int) -> tuple[int, ...]:
    if target not in cut.targets:
        raise ValueError("A relative selector target must be an active physical word wire")
    return FOLDED_SELECTION + tuple(wire for wire in cut.targets if wire != target)


def differential_matrix(cut: RelativeCut, target: int) -> DifferentialMatrix:
    """Build every degree-at-most-two square-free feature with the target excluded."""
    controls = _control_order(cut, target)
    indices = range(len(controls))
    features = ((), *((wire,) for wire in indices), *combinations(indices, 2))
    values = tuple(cut.planes[wire] for wire in controls)
    columns = (
        0,
        *(cut.difference(value) for value in values),
        *(cut.difference(values[left] & values[right]) for left, right in combinations(indices, 2)),
    )
    return DifferentialMatrix(
        controls, features, columns, target, cut.pairs, cut.difference(cut.planes[target]) ^ cut.pair_mask
    )


def _xor_columns(columns: Sequence[int], mask: int) -> int:
    output = 0
    for index in set_indices(mask):
        output ^= columns[index]
    return output


def verify_dual(matrix: DifferentialMatrix, dual: int) -> None:
    """Reject any contradiction certificate that fails the original packed matrix."""
    if (
        not 0 < dual < 1 << matrix.rows
        or not (dual & matrix.rhs).bit_count() % 2
        or any((dual & column).bit_count() % 2 for column in matrix.columns)
    ):
        raise ValueError("Relative-selector dual is not a full-grammar inconsistency certificate")


def _solve(matrix: DifferentialMatrix) -> tuple[int | None, int | None, tuple[int, ...]]:
    basis: dict[int, tuple[int, int]] = {}
    for index, value in enumerate(matrix.columns):
        combination = 1 << index
        while value:
            row = value.bit_length() - 1
            prior = basis.get(row)
            if prior is None:
                basis[row] = value, combination
                break
            value ^= prior[0]
            combination ^= prior[1]
    pivots = tuple(sorted(basis, reverse=True))
    residue, witness = matrix.rhs, 0
    for row in pivots:
        if residue & (1 << row):
            value, combination = basis[row]
            residue ^= value
            witness ^= combination
    if not residue:
        if _xor_columns(matrix.columns, witness) != matrix.rhs:
            raise ValueError("Relative-selector witness failed exact full-matrix replay")
        return witness, None, pivots
    dual = residue & -residue
    # Transpose and reverse the actual sequence of row-coordinate operations.
    for row in reversed(pivots):
        if (dual & basis[row][0]).bit_count() % 2:
            dual ^= 1 << row
    verify_dual(matrix, dual)
    return None, dual, pivots


def _polynomial(matrix: DifferentialMatrix, witness: int) -> BooleanQuadratic:
    constant, linear = 0, 0
    products = []
    for index in set_indices(witness):
        feature = matrix.features[index]
        if not feature:
            constant = 1
        elif len(feature) == 1:
            linear |= 1 << feature[0]
        else:
            products.append((feature[0], feature[1]))
    return BooleanQuadratic(len(matrix.controls) + 1, constant, linear, tuple(products))


def _verify_parities(
    cut: RelativeCut, wires: tuple[int, ...], compiled: CompiledQuadratic, events: tuple[GateEvent, ...]
) -> None:
    target = wires[compiled.target]
    state = list(cut.planes)
    ones = (1 << len(cut.states)) - 1
    source = tuple(state[wire] for wire in wires)
    cursor = 0
    for left, right, a, b in compiled.factors:
        prep = (
            *(GateEvent("CX", (wires[index], wires[left])) for index in set_indices(b)),
            *(GateEvent("CX", (wires[index], wires[right])) for index in set_indices(a)),
        )
        coupled = GateEvent("CCX", (wires[left], wires[right], target))
        count = len(prep)
        if events[cursor : cursor + 2 * count + 1] != (*prep, coupled, *reversed(prep)):
            raise ValueError("Selector tape differs from the priced parity plan at a live read")
        state = replay(prep, state, ones)
        if state[wires[left]] != source[left] ^ _xor_columns(source, b) or state[wires[right]] != source[
            right
        ] ^ _xor_columns(source, a):
            raise ValueError("Selector parity was not prepared from the live target-free controls")
        state = replay((coupled, *reversed(prep)), state, ones)
        if state[wires[left]] != source[left] or state[wires[right]] != source[right]:
            raise ValueError("Selector did not restore its borrowed parity pivots after their read")
        cursor += 2 * count + 1
    tail = ()
    if compiled.polynomial.constant:
        tail = (GateEvent("X", (target,)),)
    tail += tuple(GateEvent("CX", (wires[index], target)) for index in set_indices(compiled.corrected_linear))
    if events[cursor:] != tail:
        raise ValueError("Selector affine correction differs from its priced target-free plan")


def verify_component(
    cut: RelativeCut, matrix: DifferentialMatrix, witness: int, events: tuple[GateEvent, ...]
) -> dict[str, object]:
    """Independently replay exact static values and reverse cleanup on every physical row."""
    if (
        matrix.controls != _control_order(cut, matrix.target)
        or matrix.rows != cut.pairs
        or matrix.rhs != cut.difference(cut.planes[matrix.target]) ^ cut.pair_mask
    ):
        raise ValueError("Relative selector matrix no longer binds the current physical cut")
    if not 0 <= witness < 1 << len(matrix.features):
        raise ValueError("Relative selector witness exceeds the complete feature order")
    polynomial = _polynomial(matrix, witness)
    controls = tuple(cut.planes[wire] for wire in matrix.controls)
    all_states = (1 << len(cut.states)) - 1
    truth = all_states if polynomial.constant else 0
    truth ^= _xor_columns(controls, polynomial.linear)
    for left, right in polynomial.products:
        truth ^= controls[left] & controls[right]
    if cut.difference(truth) != matrix.rhs:
        raise ValueError("Selector polynomial does not have the registered full physical differential")
    owned = set(matrix.controls) | {matrix.target}
    for event in events:
        if (
            _ARITY.get(event.operation) != len(event.wires)
            or not set(event.wires) <= owned
            or len(set(event.wires)) != len(event.wires)
            or matrix.target in event.wires[:-1]
        ):
            raise ValueError("Selector tape violates static target-excluded operation ownership")
    expected = list(cut.planes)
    expected[matrix.target] ^= truth
    initial = list(cut.planes)
    forward = replay(events, initial, all_states)
    if forward != expected or cut.difference(forward[matrix.target]) != cut.pair_mask:
        raise ValueError("Relative selector failed exact full-support forward replay or scratch preservation")
    if replay(tuple(reversed(events)), forward, all_states) != initial:
        raise ValueError("Relative selector failed exact full-support inverse replay")
    return {
        "physical_addresses": cut.pairs,
        "forward_endpoint_cases": len(cut.states),
        "inverse_endpoint_cases": len(cut.states),
        "relative_baseline_hex": hex(forward[matrix.target] & cut.pair_mask),
        "relative_baseline_is_nonconstant": forward[matrix.target] & cut.pair_mask not in (0, cut.pair_mask),
        "address_raw_child_controls_and_scratch_restored": True,
        "target_excluded_from_all_gate_controls": True,
        "literal_unitary_inverse": True,
        "phase_scope": "exact portable phase-free permutation over the verified physical endpoint span",
    }


@dataclass(frozen=True)
class SelectorResult:
    """One exact algebraic result and its optional verified component tape."""

    report: Mapping[str, object]
    events: tuple[GateEvent, ...] | None = None

    def record(self) -> dict[str, object]:
        return dict(self.report)


def solve_target(cut: RelativeCut, target: int) -> SelectorResult:
    matrix = differential_matrix(cut, target)
    witness, dual, pivots = _solve(matrix)
    report: dict[str, object] = {
        "schema": "angle-relative-selector-target-v1",
        "target": target,
        "cut_points_sha256": cut.points_sha256,
        "control_order": matrix.controls,
        "feature_order": _GRAMMAR,
        "feature_count": len(matrix.features),
        "matrix_sha256": matrix.sha256,
        "rhs": hex(matrix.rhs),
        "rank": len(pivots),
        "pivot_rows": pivots,
        "matrix_rows": matrix.rows,
        "witness_coefficients": hex(witness) if witness is not None else None,
        "dual_rows": hex(dual) if dual is not None else None,
        "dual_verified": dual is not None,
        "allocated_width": WRITER_WIDTH,
        "complete_body_cost": None,
        "native_verified": False,
        "phase_proved": False,
        "complete_family_verified": False,
    }
    if witness is None:
        return SelectorResult({**report, "status": "no_solution_in_grammar"})

    compiled = compile_correction(_polynomial(matrix, witness), len(matrix.controls))
    verify_factorization(compiled)
    tape = GateTape()
    wires = matrix.controls + (target,)
    compiled.emit(tape, wires)
    events = tuple(tape.events)
    proof = verify_component(cut, matrix, witness, events)
    _verify_parities(cut, wires, compiled, events)
    counts = gate_counts(events)
    if (counts.get("X", 0), counts.get("CX", 0), counts.get("CCX", 0)) != compiled.gate_counts:
        raise ValueError("Selector physical tape did not match its exact charged factor schedule")
    return SelectorResult(
        {
            **report,
            "status": "verified_component",
            "body_counts": counts,
            "portable_component_cost": counts["charged"],
            "gate_events": len(events),
            "peak_work": 0,
            "maximum_wire_touched": max((wire for event in events for wire in event.wires), default=None),
            "phase_proved": True,
            "proof": {**proof, "prepared_factor_reads_and_repayments": len(compiled.factors)},
            "quadratic": compiled.record(compact=True),
        },
        events,
    )
