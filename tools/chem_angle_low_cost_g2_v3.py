"""Exact ANGLE v3 G2 target-free synthesis over complete physical pairs."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property
from hashlib import sha256
from itertools import combinations

from qcompile.chemistry.common_recovery import RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, gate_counts, replay
from qcompile.chemistry.endpoint_frames import column_relations, set_indices
from qcompile.chemistry.endpoint_normal_form import verify_factorization
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from qcompile.io import canonical_json, identity
from tools.chem_angle_low_cost_affine_v3 import V3Cut, expose_invariant
from tools.chem_angle_successor_contract import tape_rows

SYSTEM_SCHEMA = "angle-low-cost-g2-system-v3"
PROOF_SCHEMA = "angle-low-cost-g2-component-v3"
VARIABLE_ORDER = ("R1, control order", "R2, control order", "h, control order")
type ChargeElimination = Callable[[], None]


def _charge(count: ChargeElimination | None) -> None:
    if count is not None:
        count()


def _xor(columns: Sequence[int], coefficients: int) -> int:
    value = 0
    for column in set_indices(coefficients):
        value ^= columns[column]
    return value


@dataclass(frozen=True)
class G2System:
    """Retain all formal columns over ordered complete physical pair rows."""

    cut_sha256: str
    frame_sha256: str
    target: int
    left: tuple[int, int]
    controls: tuple[int, ...]
    columns: tuple[int, ...]
    rows: int
    rhs: int

    @cached_property
    def sha256(self) -> str:
        header = {
            "schema": SYSTEM_SCHEMA,
            "support_sha256": self.cut_sha256,
            "frame_sha256": self.frame_sha256,
            "target": self.target,
            "left_literals": self.left,
            "control_order": self.controls,
            "variable_order": VARIABLE_ORDER,
            "formal_variable_count": len(self.columns),
            "physical_pairs": self.rows,
            "rhs": hex(self.rhs),
            "format": "canonical JSON header then fixed-width little-endian columns",
        }
        digest = sha256(canonical_json(header))
        width = (self.rows + 7) // 8
        for column in self.columns:
            digest.update(column.to_bytes(width, "little"))
        return digest.hexdigest()


class G2Oracle:
    """Cache full-value product differentials on one transformed support."""

    def __init__(self, cut: V3Cut) -> None:
        self.cut = cut

    @cached_property
    def _controls(self) -> dict[int, tuple[int, ...]]:
        return {
            target: tuple(wire for wire in self.cut.controls if wire != target) for target in self.cut.mutable
        }

    @cached_property
    def _differences(self) -> dict[int, int]:
        return {wire: self.cut.wire_difference(wire) for wire in self.cut.controls}

    @cached_property
    def _products(self) -> dict[tuple[int, int], int]:
        cut, wires = self.cut, self.cut.controls
        products = {}
        for index, wire in enumerate(wires):
            for other in wires[index:]:
                delta = cut.difference(cut.planes[wire] & cut.planes[other])
                products[wire, other] = delta
                products[other, wire] = delta
        return products

    def queries(self, window: int = 8) -> Iterator[tuple[int, int, int]]:
        """Interleave targets within each position of their own literal-pair list."""
        if type(window) is not int or not 1 <= window <= 8:
            raise ValueError("G2 target window must be within the registered limit of eight")
        targets = self.cut.mutable[:window]
        for first, second in combinations(range(len(self.cut.controls) - 1), 2):
            for target in targets:
                controls = self._controls[target]
                yield target, controls[first], controls[second]

    def system(self, target: int, left1: int, left2: int) -> G2System:
        controls = self._controls.get(target)
        if (
            controls is None
            or RAW_CHILD in (target, left1, left2)
            or left1 not in controls
            or left2 not in controls
            or controls.index(left1) >= controls.index(left2)
        ):
            raise ValueError(
                "G2 target and distinct ordered left literals must have registered physical roles"
            )
        columns = (
            *(self._products[left1, wire] for wire in controls),
            *(self._products[left2, wire] for wire in controls),
            *(self._differences[wire] for wire in controls),
        )
        return G2System(
            self.cut.support_sha256,
            self.cut.frame_sha256,
            target,
            (left1, left2),
            controls,
            columns,
            self.cut.pairs,
            self._differences[target],
        )


@dataclass(frozen=True)
class G2Solution:
    system_sha256: str
    particular: int | None
    dual: int | None
    pivots: tuple[int, ...]

    def record(self) -> dict:
        return {
            "schema": SYSTEM_SCHEMA,
            "system_sha256": self.system_sha256,
            "status": "consistent" if self.particular is not None else "inconsistent",
            "particular_coefficients": None if self.particular is None else hex(self.particular),
            "dual_rows": None if self.dual is None else hex(self.dual),
            "pivot_rows_high_to_low": self.pivots,
            "rank": len(self.pivots),
        }


def verify_g2_dual(system: G2System, dual: int) -> None:
    """Check inconsistency against every formal column and the full target discrepancy."""
    if (
        type(dual) is not int
        or not 0 < dual < 1 << system.rows
        or not ((system.rhs & dual).bit_count() & 1)
        or any((delta & dual).bit_count() & 1 for delta in system.columns)
    ):
        raise ValueError("G2 dual is not a full-system inconsistency certificate")


def solve_g2(system: G2System, count: ChargeElimination | None = None) -> G2Solution:
    """Use registered column order and highest row pivots, setting all free variables to zero."""
    _charge(count)
    basis: dict[int, tuple[int, int]] = {}
    for index, column in enumerate(system.columns):
        coefficients = 1 << index
        while column:
            row = column.bit_length() - 1
            entry = basis.get(row)
            if entry is None:
                basis[row] = (column, coefficients)
                break
            column ^= entry[0]
            coefficients ^= entry[1]

    pivots = tuple(sorted(basis, reverse=True))
    residue, particular = system.rhs, 0
    for row in pivots:
        if residue & (1 << row):
            column, coefficients = basis[row]
            residue ^= column
            particular ^= coefficients
    if not residue:
        if _xor(system.columns, particular) != system.rhs:
            raise ValueError("G2 particular solution failed full-system substitution")
        return G2Solution(system.sha256, particular, None, pivots)

    dual = residue & -residue
    for row in reversed(pivots):
        if (dual & basis[row][0]).bit_count() & 1:
            dual ^= 1 << row
    verify_g2_dual(system, dual)
    return G2Solution(system.sha256, None, dual, pivots)


def verify_g2_negative(
    system: G2System, saved_record: dict, count: ChargeElimination | None = None
) -> G2Solution:
    """Check the complete negative proof, including the canonical certificate identity."""
    dual = saved_record.get("dual_rows")
    if not isinstance(dual, str):
        raise ValueError("G2 saved negative proof is missing its dual")
    verify_g2_dual(system, int(dual, 16))
    result = solve_g2(system, count)
    if result.dual is None or identity(result.record()) != identity(saved_record):
        raise ValueError("G2 saved negative proof differs from the current full system")
    return result


def normalize_g2(system: G2System, particular: int) -> BooleanQuadratic:
    """Collect the two products and h over the Boolean ring with zero constant."""
    width = len(system.controls)
    if type(particular) is not int or not 0 <= particular < 1 << (3 * width):
        raise ValueError("G2 particular coefficients are outside the registered formal system")

    left1, left2 = (system.controls.index(wire) for wire in system.left)
    mask = (1 << width) - 1
    linear = particular >> (2 * width)
    products: set[tuple[int, int]] = set()
    for pivot, vector in ((left1, particular & mask), (left2, (particular >> width) & mask)):
        for index in set_indices(vector):
            if index == pivot:
                linear ^= 1 << index
            else:
                pair = (min(pivot, index), max(pivot, index))
                products.symmetric_difference_update((pair,))
    return BooleanQuadratic(width + 1, 0, linear, tuple(sorted(products)))


def _tape_anf(system: G2System, events: Sequence[GateEvent]) -> tuple[int, tuple[int, ...]]:
    """Recover the global ANF from the physical tape using symbolic control columns."""
    width = len(system.controls)
    wires = {wire: index for index, wire in enumerate(system.controls)}
    forms = [1 << index for index in range(width)]
    linear = 0
    polar = [0] * (width + 1)
    for event in events:
        if (
            event.operation not in ("CX", "CCX")
            or len(event.wires) != (2 if event.operation == "CX" else 3)
            or len(set(event.wires)) != len(event.wires)
            or RAW_CHILD in event.wires
            or any(wire not in wires for wire in event.wires[:-1])
            or (event.wires[-1] not in wires and event.wires[-1] != system.target)
        ):
            raise ValueError("G2 physical tape violates the target-free static wire contract")
        *controls, target = event.wires
        left = forms[wires[controls[0]]]
        if event.operation == "CX":
            if target == system.target:
                linear ^= left
            else:
                forms[wires[target]] ^= left
            continue
        if target != system.target:
            raise ValueError("G2 physical tape must update only the net target with a nonlinear gate")
        right = forms[wires[controls[1]]]
        linear ^= left & right
        for index in set_indices(left):
            polar[index] ^= right
        for index in set_indices(right):
            polar[index] ^= left
    if any(form != 1 << index for index, form in enumerate(forms)):
        raise ValueError("G2 physical tape failed exact parity restoration")
    return linear, tuple(polar)


@dataclass(frozen=True)
class G2Transition:
    system: G2System
    solution: G2Solution
    polynomial: BooleanQuadratic
    events: tuple[GateEvent, ...]
    cut: V3Cut
    polar_rank: int
    compiler: dict
    invariant_proof: dict
    input_rank: int
    output_rank: int

    @property
    def mutable(self) -> tuple[int, ...]:
        return self.cut.mutable

    @cached_property
    def counts(self) -> dict[str, int]:
        return gate_counts(self.events)

    def record(self) -> dict:
        return {
            "schema": PROOF_SCHEMA,
            "grammar": "G2",
            "system": self.solution.record(),
            "target": self.system.target,
            "left_literals": self.system.left,
            "control_order": self.system.controls,
            "formal_variable_count": len(self.system.columns),
            "input_support_sha256": self.system.cut_sha256,
            "input_frame_sha256": self.system.frame_sha256,
            "output_support_sha256": self.cut.support_sha256,
            "output_frame_sha256": self.cut.frame_sha256,
            "output_mutable": self.cut.mutable,
            "output_protected": self.cut.protected,
            "input_rank": self.input_rank,
            "output_rank": self.output_rank,
            "normalized_polynomial": {
                "width": self.polynomial.width,
                "constant": self.polynomial.constant,
                "linear": hex(self.polynomial.linear),
                "products": self.polynomial.products,
            },
            "independent_polar_rank": self.polar_rank,
            "compiler": self.compiler,
            "ordered_tape_sha256": identity(tape_rows(self.events)),
            "event_counts": self.counts,
            "events": len(self.events),
            "invariant_proof": self.invariant_proof,
            "forward_cases": 2 * self.system.rows,
            "inverse_cases": 2 * self.system.rows,
            "peak_work": 0,
            "raw_child_untouched": True,
            "portable_phase_free": True,
        }


def _checked_transition(
    oracle: G2Oracle,
    system: G2System,
    solution: G2Solution,
    count: ChargeElimination | None,
    saved: tuple[GateEvent, ...] | None = None,
) -> G2Transition:
    cut = oracle.cut
    if system.sha256 != oracle.system(system.target, *system.left).sha256:
        raise ValueError("G2 equation does not bind the actual current support and frame")
    particular = solution.particular
    if (
        solution.system_sha256 != system.sha256
        or solution.dual is not None
        or particular is None
        or type(particular) is not int
        or not 0 <= particular < 1 << len(system.columns)
        or _xor(system.columns, particular) != system.rhs
    ):
        raise ValueError("G2 solution failed exact full-matrix substitution on the current support")
    input_rank = cut.rank
    if input_rank != len(cut.mutable):
        raise ValueError("G2 cannot count equality on a dependent mutable target as a rank reduction")

    polynomial = normalize_g2(system, particular)
    target = system.target
    _charge(count)
    compiled = compile_correction(polynomial, len(system.controls))
    verify_factorization(compiled)
    tape = GateTape()
    compiled.emit(tape, (*system.controls, target))
    events = tuple(tape.events) if saved is None else saved
    linear, polar = _tape_anf(system, events)
    if linear != polynomial.linear or polar != tuple(polynomial.polar_rows()):
        raise ValueError("G2 saved physical tape has the wrong target-free global Boolean polynomial")
    if events != tuple(tape.events):
        raise ValueError("G2 saved physical tape differs from the registered compiler tape")

    _charge(count)
    polar_rank, _ = column_relations(polar)
    counts = gate_counts(events)
    if (
        polar_rank not in (2, 4)
        or compiled.polar_rank != polar_rank
        or counts.get("CCX", 0) * 2 != polar_rank
        or tuple(counts.get(kind, 0) for kind in ("X", "CX", "CCX")) != compiled.gate_counts
    ):
        raise ValueError("G2 polar rank and actual emitted price must agree at one or two CCX")

    values = tuple(cut.planes[wire] for wire in system.controls)
    truth = _xor(values, polynomial.linear)
    for left, right in polynomial.products:
        truth ^= values[left] & values[right]
    expected = list(cut.planes)
    expected[target] ^= truth
    moved = cut.advance(events)
    if moved.planes != tuple(expected) or moved.wire_difference(target):
        raise ValueError("G2 realized shear failed exact forward replay or full target equality")
    if tuple(replay(tuple(reversed(events)), list(moved.planes), cut.ones)) != cut.planes:
        raise ValueError("G2 realized shear did not invert over all physical endpoints")
    final, affine, invariant_proof = expose_invariant(moved, 1 << target)
    if affine or final.planes != moved.planes:
        raise ValueError("G2 full-discrepancy target unexpectedly requires affine correction")
    output_rank = final.rank
    if output_rank != input_rank - 1:
        raise ValueError("G2 target equality does not expose exactly one independent rank reduction")
    return G2Transition(
        system,
        solution,
        polynomial,
        events,
        final,
        polar_rank,
        compiled.record(compact=True),
        invariant_proof,
        input_rank,
        output_rank,
    )


def realize_g2(
    oracle: G2Oracle, system: G2System, solution: G2Solution, count: ChargeElimination | None = None
) -> G2Transition:
    """Compile and prove one canonical solution locally before retaining it."""
    return _checked_transition(oracle, system, solution, count)


def verify_g2(
    oracle: G2Oracle,
    system: G2System,
    saved_record: dict,
    saved_events: tuple[GateEvent, ...],
    count: ChargeElimination | None = None,
) -> G2Transition:
    """Reopen the saved tape and compare its full-value and global proofs."""
    solution = solve_g2(system, count)
    verified = _checked_transition(oracle, system, solution, count, saved_events)
    if identity(verified.record()) != identity(saved_record):
        raise ValueError("G2 saved proof disagrees with independent current-support verification")
    return verified


def verify_g2_plant(
    oracle: G2Oracle, transition: G2Transition, count: ChargeElimination | None = None
) -> dict:
    """Prove the two fitted product differentials are useful only jointly."""
    cut, system = oracle.cut, transition.system
    witness = transition.solution.particular
    if witness is None or system.cut_sha256 != cut.support_sha256 or transition.counts.get("CCX") != 2:
        raise ValueError("G2 capability fixture did not recover its planted two-CCX witness")
    width = len(system.controls)
    mask = (1 << width) - 1
    values = tuple(cut.planes[wire] for wire in system.controls)
    individual = tuple(
        cut.quotient(cut.difference(cut.planes[left] & _xor(values, (witness >> (index * width)) & mask)))
        for index, left in enumerate(system.left)
    )
    rank = cut.rank
    for delta in individual:
        _charge(count)
        if column_relations((*cut.columns, delta))[0] != rank + 1:
            raise ValueError("G2 planted product differential was already in the useful span")
    correction = cut.quotient(cut.difference(_xor(values, witness >> (2 * width))))
    if individual[0] ^ individual[1] ^ correction != cut.quotient(system.rhs):
        raise ValueError("G2 planted polynomial does not have its declared joint product differential")
    return {
        "individual_product_differences_outside_useful_span": True,
        "individual_product_differences": tuple(hex(value) for value in individual),
        "exact_two_ccx": True,
    }
