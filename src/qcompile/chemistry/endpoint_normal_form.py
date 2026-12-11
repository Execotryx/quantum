"""Reversible ANGLE endpoint-coordinate shears and a static vector residual.

This project-specific search uses the repository's restored-polar-pivot
quadratic compiler. It uses ordinary X, CX and CCX only; Craig Gidney's
temporary logical AND and Cody Jones's Toffoli lineage remain associated
with the inherited ANGLE boundary wrappers.
"""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import cached_property
from itertools import combinations
from time import monotonic
from typing import TypeAlias, cast

from qcompile.io import identity

from .common_recovery import FOLDED_SELECTION
from .endpoint_cache import writer_endpoints
from .endpoint_composition import GateEvent, GateTape, gate_counts, replay
from .endpoint_frames import column_relations, set_indices
from .quadratic_compiler import BooleanQuadratic, CompiledQuadratic, compile_correction
from .writer_composition import EXTERNAL, WRITER_WIDTH, PreparedSlot

STATIC_RECIPES = ("lexicographic", "sparse_difference")
_BEAM_WIDTH = 8
_TARGET_TRIALS = 4
_ATTEMPTS = 256
_PROPOSAL_SECONDS = 100
_NEUTRAL_STEPS = 2
_KERNEL_MOVES = 32
_INTERNAL_NODES = 65_536
_EVENT_LIMIT = 250_000
_PRODUCT_MOVES = 24
STATIC_POLICY = {
    "beam_width": _BEAM_WIDTH,
    "target_trials_per_cut": _TARGET_TRIALS,
    "candidate_attempts": _ATTEMPTS,
    "proposal_seconds": _PROPOSAL_SECONDS,
    "rank_neutral_steps": _NEUTRAL_STEPS,
    "kernel_moves_per_candidate": _KERNEL_MOVES,
    "product_kernel_moves": _PRODUCT_MOVES,
    "internal_nodes": _INTERNAL_NODES,
    "emitted_event_limit": _EVENT_LIMIT,
    "basis": "free row XOR elimination in registered word-wire order",
    "pivot_orders": {
        "lexicographic": "increasing physical word index",
        "sparse_difference": "increasing Hamming weight of the live paired discrepancy, then wire",
    },
    "features": "all affine and square-free quadratic features on address and active word controls, excluding target",
    "coset_order": "product overlap with first solution, then sparse affine moves",
    "residual": "relative selector X or full-support vector address ANF with zero off-support extension",
}

_UNITARY_OPS = {"X": 1, "CX": 2, "CCX": 3}

Attempt: TypeAlias = Callable[[dict[str, object]], None]


@dataclass(frozen=True)
class EndpointCut:
    """Current physical truth planes on the ordered before and after rows."""

    addresses: tuple[int, ...]
    selection: tuple[int, ...]
    words: tuple[int, ...]
    work: tuple[int, ...]
    planes: tuple[int, ...]

    def __post_init__(self) -> None:
        wires = self.selection + self.words + self.work
        if (
            not self.addresses
            or not self.words
            or len(set(self.addresses)) != len(self.addresses)
            or any(not 0 <= address < 1 << len(self.selection) for address in self.addresses)
            or len(set(wires)) != len(wires)
            or any(not 0 <= wire < len(self.planes) for wire in wires)
            or any(not 0 <= plane <= self.ones for plane in self.planes)
            or any(self.planes[wire] for wire in self.work)
        ):
            raise ValueError("Invalid endpoint cut, wire ownership, or nonzero clean work")
        for index, wire in enumerate(self.selection):
            low = sum(((address >> index) & 1) << row for row, address in enumerate(self.addresses))
            if self.planes[wire] != (low | (low << self.rows)):
                raise ValueError("Current physical address plane does not bind the registered care set")

    @property
    def rows(self) -> int:
        return len(self.addresses)

    @cached_property
    def ones(self) -> int:
        return (1 << (2 * self.rows)) - 1

    @cached_property
    def row_mask(self) -> int:
        return (1 << self.rows) - 1

    def difference(self, wire: int) -> int:
        plane = self.planes[wire]
        return (plane ^ (plane >> self.rows)) & self.row_mask

    @cached_property
    def rank(self) -> int:
        return column_relations(self.difference(wire) for wire in self.words)[0]

    @cached_property
    def cut_sha256(self) -> str:
        return identity(
            {
                "addresses": self.addresses,
                "roles": (self.selection, self.words, self.work),
                "planes": tuple(hex(plane) for plane in self.planes),
            }
        )

    @cached_property
    def selector(self) -> int | None:
        unstable = tuple(wire for wire in self.words if self.difference(wire))
        if len(unstable) == 1 and self.difference(unstable[0]) == self.row_mask:
            return unstable[0]
        return None

    @cached_property
    def quotient_rank(self) -> int:
        """Necessary scalar work for the residual, modulo current input wire values."""
        span = [self.ones, *self.planes]
        incoming, _ = column_relations(span)
        output_differences = (
            difference | (difference << self.rows)
            for difference in (self.difference(wire) for wire in self.words)
        )
        required, _ = column_relations((*span, *output_differences))
        return required - incoming

    def stable_control(self, wire: int, *, require_clean: bool = False) -> int:
        if wire not in self.words or self.difference(wire):
            raise ValueError("Wire is not a stable word control at this cut")
        plane = self.planes[wire]
        if require_clean and plane:
            raise ValueError("A stable dirty control does not prove a clean lease")
        return plane

    def replay(self, events: tuple[GateEvent, ...]) -> "EndpointCut":
        owned = set(self.selection + self.words + self.work)
        if any(
            _UNITARY_OPS.get(event.operation) != len(event.wires)
            or len(set(event.wires)) != len(event.wires)
            or not set(event.wires) <= owned
            for event in events
        ):
            raise ValueError("The inverse requires a unitary tape within the cut's wire ownership")
        planes = tuple(replay(events, list(self.planes), self.ones))
        restored = tuple(replay(tuple(reversed(events)), list(planes), self.ones))
        if restored != self.planes:
            raise ValueError("The actual inverse failed on the registered endpoint cut")
        return EndpointCut(self.addresses, self.selection, self.words, self.work, planes)


def _column_xor(mask: int, columns: Sequence[int]) -> int:
    value = 0
    for index in set_indices(mask):
        value ^= columns[index]
    return value


class _Basis:
    def __init__(self) -> None:
        self.pivots: dict[int, tuple[int, int]] = {}

    def reduce(self, value: int, provenance: int = 0) -> tuple[int, int]:
        while value:
            entry = self.pivots.get(value.bit_length() - 1)
            if entry is None:
                break
            row, relation = entry
            value ^= row
            provenance ^= relation
        return value, provenance

    def insert(self, value: int, provenance: int) -> int | None:
        reduced, relation = self.reduce(value, provenance)
        if not reduced:
            return relation
        self.pivots[reduced.bit_length() - 1] = (reduced, relation)
        return None


def _wire_order(cut: EndpointCut, recipe: str) -> tuple[int, ...]:
    if recipe == "lexicographic":
        return tuple(sorted(cut.words))
    return tuple(sorted(cut.words, key=lambda wire: (cut.difference(wire).bit_count(), wire)))


def _free_basis(cut: EndpointCut, recipe: str) -> tuple[EndpointCut, tuple[GateEvent, ...]]:
    basis = _Basis()
    tape = GateTape()
    order = _wire_order(cut, recipe)
    for target, wire in enumerate(order):
        if (relation := basis.insert(cut.difference(wire), 1 << target)) is not None:
            for control in set_indices(relation ^ (1 << target)):
                tape.cx(order[control], wire)
    events = tuple(tape.events)
    reduced = cut.replay(events) if events else cut
    if sum(bool(reduced.difference(wire)) for wire in reduced.words) != cut.rank:
        raise ValueError("Free output row operations did not isolate the independent differences")
    return reduced, events


def verify_factorization(compiled: CompiledQuadratic) -> None:
    """Reconstruct ANF from the actual parity products, including Boolean diagonals."""
    polar = [0] * compiled.polynomial.width
    linear = compiled.corrected_linear
    for left, right, a, b in compiled.factors:
        left_form, right_form = (1 << left) | b, (1 << right) | a
        linear ^= left_form & right_form
        for bit in set_indices(left_form):
            polar[bit] ^= right_form
        for bit in set_indices(right_form):
            polar[bit] ^= left_form
    if polar != compiled.polynomial.polar_rows() or linear != compiled.polynomial.linear:
        raise ValueError("Parity products have the wrong polar rows or Boolean diagonal correction")


@dataclass(frozen=True)
class Shear:
    cut_sha256: str
    controls_and_target: tuple[int, ...]
    compiled: CompiledQuadratic

    @property
    def target(self) -> int:
        return self.controls_and_target[self.compiled.target]

    def apply(self, cut: EndpointCut) -> tuple[EndpointCut, tuple[GateEvent, ...]]:
        if self.cut_sha256 != cut.cut_sha256:
            raise ValueError("Shear fit is stale for the current endpoint cut")
        if (
            len(self.controls_and_target) != self.compiled.polynomial.width
            or len(set(self.controls_and_target)) != len(self.controls_and_target)
            or not set(self.controls_and_target) <= set(cut.selection + cut.words)
            or self.target not in cut.words
            or self.compiled.polynomial.used_mask & (1 << self.compiled.target)
        ):
            raise ValueError("Shear target and controls must have distinct owned roles")
        verify_factorization(self.compiled)
        tape = GateTape()
        self.compiled.emit(tape, self.controls_and_target)
        events = tuple(tape.events)
        local = tuple(cut.planes[wire] for wire in self.controls_and_target)
        polynomial = self.compiled.polynomial
        truth = cut.ones if polynomial.constant else 0
        truth ^= _column_xor(polynomial.linear, local)
        for left, right in polynomial.products:
            truth ^= local[left] & local[right]
        expected = list(cut.planes)
        expected[self.target] ^= truth
        transformed = cut.replay(events)
        if transformed.planes != tuple(expected) or transformed.difference(self.target):
            raise ValueError(
                "Exact shear replay failed restored controls or the verified endpoint discrepancy"
            )
        return transformed, events


def _polynomial(width: int, features: Sequence[tuple[int, ...]], mask: int) -> BooleanQuadratic:
    constant, linear = 0, 0
    products = []
    for index in set_indices(mask):
        variables = features[index]
        if not variables:
            constant ^= 1
        elif len(variables) == 1:
            linear ^= 1 << variables[0]
        else:
            products.append((variables[0], variables[1]))
    return BooleanQuadratic(width, constant, linear, tuple(products))


def _paired_system(cut: EndpointCut, target: int) -> tuple[Shear | None, dict[str, object]]:
    wires = cut.selection + cut.words
    target_index = wires.index(target)
    eligible = tuple(index for index in range(len(wires)) if index != target_index)
    features = ((), *((wire,) for wire in eligible), *combinations(eligible, 2))
    planes = tuple(cut.planes[wire] for wire in wires)
    basis = _Basis()
    kernel = []
    feature_columns = []
    for index, feature in enumerate(features):
        column = cut.ones
        for variable in feature:
            column &= planes[variable]
        feature_columns.append(column)
        difference = (column ^ (column >> cut.rows)) & cut.row_mask
        if (relation := basis.insert(difference, 1 << index)) is not None:
            kernel.append(relation)
    goal = cut.difference(target)
    remainder, representative = basis.reduce(goal)
    metadata: dict[str, object] = {
        "target": target,
        "target_difference_nonzero": bool(goal),
        "feature_columns": len(features),
        "feature_rank": len(basis.pivots),
        "nullity": len(kernel),
        "kernel_moves": 0,
        "complete_target_free_system": True,
    }
    if remainder:
        return None, {**metadata, "disposition": "inconsistent"}

    def compile_mask(mask: int) -> CompiledQuadratic:
        return compile_correction(_polynomial(len(wires), features, mask), target_index)

    def price(item: CompiledQuadratic) -> tuple[int, int, int]:
        x, cx, ccx = item.gate_counts
        return ccx, cx + x, len(item.polynomial.products)

    best: tuple[int, CompiledQuadratic] | None = None
    moves = 0
    linear_features = (1 << (len(eligible) + 1)) - 1
    if goal:
        best = representative, compile_mask(representative)
        metadata["first_solution_charge"] = best[1].charge
        product_support = representative & ~linear_features
        nonlinear = sorted(
            (relation for relation in kernel if relation & ~linear_features),
            key=lambda value: (-(value & product_support).bit_count(), value.bit_count(), value),
        )
        selected = nonlinear[:_PRODUCT_MOVES]
        affine = sorted(
            (relation for relation in kernel if not relation & ~linear_features),
            key=lambda value: (value.bit_count(), value),
        )
        selected.extend(affine[: _KERNEL_MOVES - len(selected)])
        for relation in selected:
            moves += 1
            mask = best[0] ^ relation
            candidate = compile_mask(mask)
            if (price(candidate), mask) < (price(best[1]), best[0]):
                best = mask, candidate
    else:
        # A rank-neutral step is useful only when the common function is new
        # on the joined endpoint support, rather than a free rebasing of old data.
        joint_span = _Basis()
        for plane in (cut.ones, *planes):
            joint_span.insert(plane, 0)
        nonlinear = tuple(relation for relation in kernel if relation & ~linear_features)
        for relation in sorted(nonlinear, key=lambda value: (value.bit_count(), value))[:_KERNEL_MOVES]:
            moves += 1
            truth = _column_xor(relation, feature_columns)
            remainder, _ = joint_span.reduce(truth)
            if not remainder:
                continue
            candidate = compile_mask(relation)
            if best is None or (price(candidate), relation) < (price(best[1]), best[0]):
                best = relation, candidate

    metadata["kernel_moves"] = moves
    if best is None:
        return None, {**metadata, "disposition": "no_novel_enabling_function"}
    mask, compiled = best
    truth = _column_xor(mask, feature_columns)
    if ((truth ^ (truth >> cut.rows)) & cut.row_mask) != goal:
        raise ValueError("Selected coset member does not solve all paired rows")
    verify_factorization(compiled)
    return Shear(cut.cut_sha256, wires, compiled), {
        **metadata,
        "disposition": "fit",
        "charge": compiled.charge,
        "polynomial": compiled.record(compact=True),
        "controls_and_target": wires,
    }


@dataclass(frozen=True)
class VectorResidual:
    """Address-only vector XOR in the Boolean monomial basis, or a relative-label X."""

    terms: tuple[tuple[int, int], ...]
    selector: int | None

    @classmethod
    def at_cut(cls, cut: EndpointCut) -> "VectorResidual":
        if cut.selector is not None:
            return cls((), cut.selector)
        values = [0] * (1 << len(cut.selection))
        for coordinate, wire in enumerate(cut.words):
            output = 1 << coordinate
            for row in set_indices(cut.difference(wire)):
                values[cut.addresses[row]] |= output
        # Exact vector-valued Möbius transform, with a registered zero extension.
        for coordinate in range(len(cut.selection)):
            step = 1 << coordinate
            for block in range(0, len(values), step * 2):
                for lower in range(block, block + step):
                    values[lower + step] ^= values[lower]
        return cls(tuple((mask, value) for mask, value in enumerate(values) if value), None)

    @cached_property
    def charge(self) -> int:
        return sum(max(0, 2 * mask.bit_count() - 3) for mask, _ in self.terms)

    @cached_property
    def event_count(self) -> int:
        if self.selector is not None:
            return 1
        return sum(
            max(1, 2 * mask.bit_count() - 3) + 2 * (value.bit_count() - 1) for mask, value in self.terms
        )

    @cached_property
    def peak_work(self) -> int:
        return max((max(0, mask.bit_count() - 2) for mask, _ in self.terms), default=0)

    def record(self) -> dict[str, object]:
        return {
            "method": "relative_selector_x" if self.selector is not None else "address_vector_anf",
            "selector": self.selector,
            "terms": len(self.terms),
            "term_sha256": identity(self.terms),
            "charge": self.charge,
            "event_count": self.event_count,
            "peak_work": self.peak_work,
            "uses_old_fanout_walk": False,
        }

    def emit(self, cut: EndpointCut) -> tuple[GateEvent, ...]:
        if self != VectorResidual.at_cut(cut):
            raise ValueError("Vector residual does not bind the actual live care-set cut")
        if self.peak_work > len(cut.work):
            raise ValueError("Residual exceeds the proved clean interior allocation")
        tape = GateTape()
        if self.selector is not None:
            tape.x(self.selector)
        else:
            for mask, vector in self.terms:
                target, *other = (cut.words[index] for index in set_indices(vector))
                for wire in other:
                    tape.cx(target, wire)
                controls = tuple(cut.selection[index] for index in set_indices(mask))
                _emit_monomial(tape, controls, target, cut.work)
                for wire in reversed(other):
                    tape.cx(target, wire)
        events = tuple(tape.events)
        if len(events) != self.event_count or sum(event.charge for event in events) != self.charge:
            raise ValueError("Residual gate ledger differs from its proved arithmetic price")
        swapped = cut.replay(events)
        if swapped.planes != _swapped_planes(cut):
            raise ValueError("Residual did not exchange both current endpoint alternatives")
        return events


def _emit_monomial(tape: GateTape, controls: tuple[int, ...], target: int, work: tuple[int, ...]) -> None:
    if not controls:
        tape.x(target)
    elif len(controls) == 1:
        tape.cx(controls[0], target)
    elif len(controls) == 2:
        tape.ccx(controls[0], controls[1], target)
    else:
        ladder = [GateEvent("CCX", (*controls[:2], work[0]))]
        ladder.extend(
            GateEvent("CCX", (work[index], control, work[index + 1]))
            for index, control in enumerate(controls[2:-1])
        )
        tape.events.extend(ladder)
        tape.ccx(work[len(controls) - 3], controls[-1], target)
        tape.events.extend(reversed(ladder))


def _swapped_planes(cut: EndpointCut) -> tuple[int, ...]:
    return tuple((plane >> cut.rows) | ((plane & cut.row_mask) << cut.rows) for plane in cut.planes)


@dataclass(frozen=True)
class StaticSchedule:
    """Fixed encoder, complete middle operation, and its actual literal decoder."""

    cut: EndpointCut
    encoder: tuple[GateEvent, ...]
    residual: VectorResidual

    def __post_init__(self) -> None:
        if any(_UNITARY_OPS.get(event.operation) != len(event.wires) for event in self.encoder):
            raise ValueError("A literal decoder requires a unitary encoder")
        if self.residual.selector is not None and self.residual.selector != self.cut.selector:
            raise ValueError("Canonical budget requires the actual relative-label selector")

    @cached_property
    def encoder_charge(self) -> int:
        return sum(event.charge for event in self.encoder)

    @property
    def complete_body_charge(self) -> int:
        return 2 * self.encoder_charge + self.residual.charge

    @property
    def event_count(self) -> int:
        return 2 * len(self.encoder) + self.residual.event_count

    @property
    def minimum_for_this_prefix(self) -> int:
        return 2 * self.encoder_charge + self.cut.quotient_rank

    def record(self) -> dict[str, object]:
        return {
            "cut_sha256": self.cut.cut_sha256,
            "difference_rank": self.cut.rank,
            "current_input_span_delta_quotient_rank": self.cut.quotient_rank,
            "lower_bound_premises": (
                "current care-set span; disjoint unitary encoder, static scalar residual, literal inverse"
            ),
            "minimum_for_this_prefix": self.minimum_for_this_prefix,
            "encoder_charge": self.encoder_charge,
            "decoder_charge": self.encoder_charge,
            "literal_unitary_inverse": True,
            "residual": self.residual.record(),
            "planned_body_charge": self.complete_body_charge,
            "planned_event_count": self.event_count,
            "canonical_decoder_ceiling_applicable": self.residual.selector is not None,
        }

    def emit(self, original: EndpointCut) -> tuple[GateEvent, ...]:
        if original.replay(self.encoder) != self.cut:
            raise ValueError("Encoder does not reach the live cut used by the residual")
        middle = self.residual.emit(self.cut)
        events = (*self.encoder, *middle, *reversed(self.encoder))
        if original.replay(events).planes != _swapped_planes(original):
            raise ValueError("The complete writer did not exchange the original endpoints")
        return events


@dataclass(frozen=True)
class _Node:
    schedule: StaticSchedule
    neutral_steps: int

    def rank_key(self) -> tuple[int, int, int, str]:
        schedule = self.schedule
        return (
            schedule.cut.rank,
            schedule.complete_body_charge,
            schedule.encoder_charge,
            schedule.cut.cut_sha256,
        )


@dataclass(frozen=True)
class NormalFormResult:
    writer_events: tuple[GateEvent, ...] | None
    receipt: dict[str, object]

    def record(self) -> dict[str, object]:
        return self.receipt


def _targets(node: _Node, recipe: str) -> Iterable[int]:
    cut = node.schedule.cut
    order = _wire_order(cut, recipe)
    stable = [wire for wire in order if not cut.difference(wire)]
    changing = [wire for wire in order if cut.difference(wire)]
    enable = node.neutral_steps < _NEUTRAL_STEPS and bool(changing) and bool(stable)
    count = _TARGET_TRIALS - int(enable)
    yield from changing[:count]
    if enable:
        yield stable[0]


def _evaluate_schedule(
    original: EndpointCut,
    schedule: StaticSchedule,
    allowance: Fraction | None,
    decoder_ceiling: Fraction | None,
) -> tuple[str, tuple[GateEvent, ...] | None]:
    if schedule.residual.peak_work > len(original.work):
        return "workspace_limit", None
    if schedule.residual.selector is not None and decoder_ceiling is not None:
        if schedule.encoder_charge > decoder_ceiling:
            return "canonical_decoder_ceiling", None
    if allowance is not None:
        if schedule.minimum_for_this_prefix > allowance:
            return "fixed_prefix_rank_bound", None
        if schedule.complete_body_charge > allowance:
            return "registered_residual_price", None
    if schedule.event_count > _EVENT_LIMIT:
        return "emission_event_limit", None
    events = schedule.emit(original)
    if sum(event.charge for event in events) != schedule.complete_body_charge:
        raise ValueError("Actual complete tape differs from the planned disjoint cost")
    return "complete_writer", events


def search_normal_form(
    prepared: PreparedSlot,
    *,
    work: Sequence[int],
    allowance: Fraction | int | None,
    recipe: str,
    on_attempt: Attempt | None = None,
    decoder_ceiling: Fraction | int | None = None,
    deadline: float | None = None,
) -> NormalFormResult:
    """Run a bounded static pilot under the caller's proved writer-body allowance.

    Every started target/cut trial retains one outcome, even an interrupted
    trial. One extra basis record prices the proposal's source cut. A
    proposal clock stops starting trials while the runner's shared clock
    owns hard interruption. The returned tape is only portable evidence.
    """
    if recipe not in STATIC_RECIPES:
        raise ValueError("Unregistered endpoint normal-form recipe")
    if any(
        value is not None and (isinstance(value, float) or value < 0)
        for value in (allowance, decoder_ceiling)
    ):
        raise ValueError("Writer allowances require exact nonnegative values")
    available = {*range(EXTERNAL, WRITER_WIDTH), *(lease.wire for lease in prepared.leases)}
    if len(work) > 21 or len(work) != len(set(work)) or not set(work) <= available:
        raise ValueError("Static search exceeds the registered clean writer allocation")
    local_deadline = monotonic() + _PROPOSAL_SECONDS
    end = local_deadline if deadline is None else min(deadline, local_deadline)
    limit = Fraction(allowance) if allowance is not None else None
    canonical_limit = Fraction(decoder_ceiling) if decoder_ceiling is not None else None
    entry, exit_, _ = writer_endpoints(prepared, WRITER_WIDTH)
    original = EndpointCut(prepared.slot.folded, FOLDED_SELECTION, prepared.active, tuple(work), entry)
    if _swapped_planes(original) != exit_:
        raise ValueError("Prepared slot changed the relative paired endpoint contract")
    base, basis_events = _free_basis(original, recipe)
    initial = StaticSchedule(base, basis_events, VectorResidual.at_cut(base))
    best = initial
    least_rank = base.rank
    attempts, nodes = 0, 1
    outcome_counts: dict[str, int] = {}
    if monotonic() >= end:
        initial_reason, events = "proposal_time_limit", None
    else:
        initial_reason, events = _evaluate_schedule(original, initial, limit, canonical_limit)
    if on_attempt is not None:
        on_attempt({"kind": "basis", "recipe": recipe, "disposition": initial_reason, **initial.record()})

    def result(
        reason: str,
        selected: StaticSchedule | None = None,
        tape: tuple[GateEvent, ...] | None = None,
    ) -> NormalFormResult:
        return NormalFormResult(
            tape,
            {
                "recipe": recipe,
                "scope": "registered target-free quadratic shears plus exact static vector ANF residual",
                "stop_reason": reason,
                "input_cut_sha256": original.cut_sha256,
                "input_difference_rank": original.rank,
                "minimum_observed_difference_rank": least_rank,
                "legal_folded_addresses": original.rows,
                "encoded_coincident_rows": original.rows
                - _column_union(original.difference(wire) for wire in original.words).bit_count(),
                "input_no_old_fanout_inventory_claim": "new address-vector ANF or relative selector X",
                "body_allowance": str(limit) if limit is not None else None,
                "canonical_decoder_ceiling": str(canonical_limit) if canonical_limit is not None else None,
                "attempts": attempts,
                "internal_nodes": nodes,
                "outcome_counts": outcome_counts,
                "initial_schedule": initial.record(),
                "lowest_observed_plan": best.record(),
                "selected": selected.record() if selected is not None else None,
                "emitted_counts": gate_counts(tape) if tape is not None else None,
                "full_physical_member_verified": False,
            },
        )

    if events is not None:
        return result("first_complete_writer", initial, events)
    if initial_reason == "proposal_time_limit":
        return result(initial_reason)
    beam = [_Node(initial, 0)]
    visited = {(base.cut_sha256, 0): (initial.encoder_charge, len(initial.encoder))}
    while beam:
        next_beam = []
        for node in beam:
            parent = node.schedule
            cut = parent.cut
            # A future residual can differ, but incurred encoder/decoder gates
            # cannot be erased by this registered extension grammar.
            if limit is not None and 2 * parent.encoder_charge > limit:
                continue
            for target in _targets(node, recipe):
                if attempts >= _ATTEMPTS:
                    return result("candidate_attempt_limit")
                if nodes + _KERNEL_MOVES + 1 > _INTERNAL_NODES:
                    return result("internal_node_limit")
                if monotonic() >= end:
                    return result("proposal_time_limit")
                attempts += 1
                nodes += 1
                row: dict[str, object] = {
                    "kind": "target_trial",
                    "recipe": recipe,
                    "ordinal": attempts,
                    "parent_cut_sha256": cut.cut_sha256,
                    "parent_rank": cut.rank,
                    "target": target,
                    "disposition": "interrupted",
                }
                try:
                    shear, fit = _paired_system(cut, target)
                    nodes += cast(int, fit["kernel_moves"])
                    row.update(fit)
                    if shear is None:
                        continue
                    transformed, gates = shear.apply(cut)
                    reduced, affine = _free_basis(transformed, recipe)
                    if reduced.rank > cut.rank:
                        raise ValueError("A solved target-free shear increased the changed-output rank")
                    least_rank = min(least_rank, reduced.rank)
                    neutral_steps = node.neutral_steps + 1 if reduced.rank == cut.rank else 0
                    child = StaticSchedule(
                        reduced, (*parent.encoder, *gates, *affine), VectorResidual.at_cut(reduced)
                    )
                    row.update(child.record())
                    row["rank_neutral_steps"] = neutral_steps
                    if child.complete_body_charge < best.complete_body_charge:
                        best = child
                    footprint = (child.encoder_charge, len(child.encoder))
                    key = (reduced.cut_sha256, neutral_steps)
                    if key in visited and visited[key] <= footprint:
                        row["disposition"] = "duplicate_cut"
                        continue
                    visited[key] = footprint
                    if neutral_steps > _NEUTRAL_STEPS:
                        row["disposition"] = "rank_neutral_limit"
                        continue
                    reason, events = _evaluate_schedule(original, child, limit, canonical_limit)
                    row["disposition"] = reason
                    if events is not None:
                        return result("first_complete_writer", child, events)
                    if limit is None or 2 * child.encoder_charge <= limit:
                        next_beam.append(_Node(child, neutral_steps))
                finally:
                    disposition = str(row["disposition"])
                    outcome_counts[disposition] = outcome_counts.get(disposition, 0) + 1
                    if on_attempt is not None:
                        on_attempt(row)
        beam = sorted(next_beam, key=_Node.rank_key)[:_BEAM_WIDTH]
    return result("registered_beam_exhausted")


def _column_union(columns: Iterable[int]) -> int:
    value = 0
    for column in columns:
        value |= column
    return value
