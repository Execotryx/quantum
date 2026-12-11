"""Fit and independently replay canonical ANGLE selector and payload shears."""

import gzip
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cached_property, lru_cache
from itertools import combinations, permutations
from pathlib import Path

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, gate_counts, replay
from qcompile.chemistry.endpoint_frames import AffineFrame, column_relations, set_indices
from qcompile.chemistry.endpoint_normal_form import verify_factorization
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, CompiledQuadratic, compile_correction
from qcompile.chemistry.relative_selector import DifferentialMatrix, RelativeCut, physical_cut, verify_dual
from qcompile.chemistry.writer_composition import Encoding, PreparedSlot, prepare_slot
from qcompile.io import identity
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_successor_contract import canonical_prefix_admitted, static_body, tape_rows
from tools.chem_b128_pad_address import PADDED_ROWS, addresses
from tools.degree35_budget import pinned_inputs, trusted_registration

HISTORICAL = Path("docs/evidence/angle-relative-selector-20261211")
HISTORICAL_MANIFEST = "d0c8926fb8cfcf02589066ebf67afbc85759967bd30d331ac2a5a6321d7aded8"
HISTORICAL_SOURCE = "3eb5ddc01450d9abb0c683a1f2ffe5ea6798c87f"
HISTORICAL_EVIDENCE = "3937d19cace2694b15ea8e8f8ff9ca8817378f1e"
HISTORICAL_REGISTRATION = "60871d41cb6a73c20e5833cfb0409574e3b1b4b794fed97080bb49f6d0990850"
REVIEW = Path(
    "docs/evidence/angle-successor-plan-review-20261212/"
    "quantum-angle-completion-branch-findings-2026-12-12.json"
)
REVIEW_SHA = "e42e7d775fd341e45b41ecb79e8e9a3c5a5a5590288b421ca056e0f3b562231d"
SELECTOR = 22
SEED = 20_261_212
TARGETS = (22, 23, 24, 25)
FEATURE_ORDER = "constant, then control-order singles, then lexicographic control-index pairs"
type Retain = Callable[[str, dict], None]


class SelectorResourceLimit(RuntimeError):
    """The registered matrix, candidate or tape scope is exhausted."""


def _discard(_path: str, _row: dict) -> None:
    pass


def _xor(columns: Sequence[int], mask: int) -> int:
    result = 0
    for index in set_indices(mask):
        result ^= columns[index]
    return result


@lru_cache(maxsize=4)
def _features(count: int) -> tuple[tuple[int, ...], ...]:
    return ((), *((wire,) for wire in range(count)), *combinations(range(count), 2))


@dataclass(frozen=True)
class PackedCut:
    """An immutable updated cut that retains the original physical row identities."""

    reference: RelativeCut
    planes: tuple[int, ...]

    @cached_property
    def sha256(self) -> str:
        return identity(
            {
                "physical_to_folded": self.reference.physical_to_folded,
                "paired_state_planes_lsb_hex": tuple(hex(value) for value in self.planes),
            }
        )

    @cached_property
    def ones(self) -> int:
        return (1 << (2 * self.reference.pairs)) - 1

    def differences(self, value: int) -> int:
        return self.reference.difference(value)

    def wire_difference(self, wire: int) -> int:
        return self.differences(self.planes[wire])

    @cached_property
    def rank(self) -> int:
        columns = (self.reference.pair_mask, *(self.differences(plane) for plane in self.planes))
        return column_relations(columns)[0] - 1

    @cached_property
    def atlas(self) -> tuple[tuple[tuple[int, ...], int], ...]:
        wires = FOLDED_SELECTION + self.reference.targets
        columns: list[tuple[tuple[int, ...], int]] = [((), 0)]
        columns.extend(((wire,), self.wire_difference(wire)) for wire in wires)
        columns.extend(
            ((left, right), self.differences(self.planes[left] & self.planes[right]))
            for left, right in combinations(wires, 2)
        )
        return tuple(columns)


@dataclass(frozen=True)
class GoalSystem:
    matrix: DifferentialMatrix
    desired_difference: int
    support_sha256: str

    @cached_property
    def sha256(self) -> str:
        return identity(
            {
                "schema": "angle-selector-payload-goal-matrix-v2",
                "desired_difference": self.desired_difference,
                "packed_matrix_sha256": self.matrix.sha256,
                "support_sha256": self.support_sha256,
            }
        )

    def record(self) -> dict:
        return {
            "schema": "angle-selector-payload-goal-matrix-v2",
            "target": self.matrix.target,
            "control_order": self.matrix.controls,
            "feature_order": FEATURE_ORDER,
            "feature_count": len(self.matrix.features),
            "physical_pairs": self.matrix.rows,
            "desired_difference": self.desired_difference,
            "input_support_sha256": self.support_sha256,
            "rhs": hex(self.matrix.rhs),
            "matrix_sha256": self.sha256,
            "packed_matrix_sha256": self.matrix.sha256,
        }


def goal_system(cut: PackedCut, target: int, desired_difference: int) -> GoalSystem:
    """Filter the ordered atlas without changing target-excluded feature order."""
    if (
        target not in cut.reference.targets
        or type(desired_difference) is not int
        or desired_difference not in (0, 1)
    ):
        raise ValueError("Invalid ANGLE goal or net shear target")
    controls = FOLDED_SELECTION + tuple(wire for wire in cut.reference.targets if wire != target)
    columns = tuple(column for feature, column in cut.atlas if target not in feature)
    features = _features(len(controls))
    if len(columns) != len(features):
        raise ValueError("The target-filtered atlas does not contain the complete grammar")
    rhs = cut.wire_difference(target) ^ (cut.reference.pair_mask if desired_difference else 0)
    return GoalSystem(
        DifferentialMatrix(controls, features, columns, target, cut.reference.pairs, rhs),
        desired_difference,
        cut.sha256,
    )


@dataclass(frozen=True)
class Elimination:
    particular: int | None
    dual: int | None
    pivots: tuple[int, ...]
    kernels: tuple[int, ...]
    directions: tuple[tuple[int, str], ...]

    def record(self) -> dict:
        return {
            "status": "consistent" if self.particular is not None else "inconsistent",
            "rank": len(self.pivots),
            "pivot_rows_high_to_low": self.pivots,
            "particular_coefficients": hex(self.particular) if self.particular is not None else None,
            "dual_rows": hex(self.dual) if self.dual is not None else None,
            "dual_verified": self.dual is not None,
            "kernel_vectors": tuple(hex(value) for value in self.kernels),
            "considered_free_columns": self.directions,
        }


def eliminate(system: GoalSystem, *, variants: bool) -> Elimination:
    matrix = system.matrix
    basis: dict[int, tuple[int, int]] = {}
    representations = {0: 0}
    projections: set[int] = set()
    kernels: list[int] = []
    directions: list[tuple[int, str]] = []
    quadratic_start = 1 + len(matrix.controls)
    for index, original in enumerate(matrix.columns):
        unit = 1 << index
        representation = representations.get(original)
        if representation is None:
            column, combination = original, unit
            while column:
                row = column.bit_length() - 1
                prior = basis.get(row)
                if prior is None:
                    basis[row] = column, combination
                    representations[original] = unit
                    break
                column ^= prior[0]
                combination ^= prior[1]
            else:
                representations[original] = representation = unit ^ combination
        if representation is not None and variants and len(kernels) < 2:
            kernel = unit ^ representation
            projected = kernel >> quadratic_start
            if not projected:
                directions.append((index, "affine_only"))
            elif projected in projections:
                directions.append((index, "dependent_quadratic_projection"))
            else:
                if _xor(matrix.columns, kernel):
                    raise ValueError("Computed payload kernel vector failed full-matrix substitution")
                directions.append((index, "selected_quadratic_projection"))
                kernels.append(kernel)
                projections.add(projected)
    pivots = tuple(sorted(basis, reverse=True))
    residue, particular = matrix.rhs, 0
    for row in pivots:
        if residue & (1 << row):
            column, combination = basis[row]
            residue ^= column
            particular ^= combination
    if residue:
        dual = residue & -residue
        for row in reversed(pivots):
            if (dual & basis[row][0]).bit_count() & 1:
                dual ^= 1 << row
        verify_dual(matrix, dual)
        return Elimination(None, dual, pivots, tuple(kernels), tuple(directions))
    if _xor(matrix.columns, particular) != matrix.rhs:
        raise ValueError("Computed payload particular failed full-matrix substitution")
    return Elimination(particular, None, pivots, tuple(kernels), tuple(directions))


def _polynomial(system: GoalSystem, coefficients: int) -> BooleanQuadratic:
    constant, linear = 0, 0
    pairs = []
    for index in set_indices(coefficients):
        feature = system.matrix.features[index]
        if not feature:
            constant = 1
        elif len(feature) == 1:
            linear |= 1 << feature[0]
        else:
            pairs.append((feature[0], feature[1]))
    return BooleanQuadratic(len(system.matrix.controls) + 1, constant, linear, tuple(pairs))


def _verify_blocks(
    cut: PackedCut, wires: tuple[int, ...], compiled: CompiledQuadratic, events: tuple[GateEvent, ...]
) -> None:
    source = tuple(cut.planes[wire] for wire in wires)
    state, cursor = list(cut.planes), 0
    target = wires[compiled.target]
    for left, right, a, b in compiled.factors:
        prep = (
            *(GateEvent("CX", (wires[index], wires[left])) for index in set_indices(b)),
            *(GateEvent("CX", (wires[index], wires[right])) for index in set_indices(a)),
        )
        coupling = GateEvent("CCX", (wires[left], wires[right], target))
        end = cursor + 2 * len(prep) + 1
        if events[cursor:end] != (*prep, coupling, *reversed(prep)):
            raise ValueError("Selector parity cleanup differs from its literal preparation inverse")
        for wire in (left, right):
            if state[wires[wire]] != source[wire]:
                raise ValueError("Selector parity pivots were overwritten before preparation")
        prepared = replay(prep, state, cut.ones)
        if prepared[wires[left]] != source[left] ^ _xor(source, b) or prepared[wires[right]] != source[
            right
        ] ^ _xor(source, a):
            raise ValueError("Selector paid factor has a stale control value at its use")
        state = replay((coupling, *reversed(prep)), prepared, cut.ones)
        if state[wires[left]] != source[left] or state[wires[right]] != source[right]:
            raise ValueError("Selector parity pivots did not restore after their paid use")
        cursor = end
    affine = (
        *((GateEvent("X", (target,)),) if compiled.polynomial.constant else ()),
        *(GateEvent("CX", (wires[index], target)) for index in set_indices(compiled.corrected_linear)),
    )
    if events[cursor:] != affine:
        raise ValueError("Selector affine correction is outside the checked static factor plan")


@dataclass(frozen=True)
class Component:
    system: GoalSystem
    coefficients: int
    events: tuple[GateEvent, ...]
    cut: PackedCut
    parity_blocks: int
    protected_before: tuple[int, ...]

    @cached_property
    def counts(self) -> dict[str, int]:
        return gate_counts(self.events)

    @cached_property
    def tape_sha256(self) -> str:
        return identity(tape_rows(self.events))

    def record(self) -> dict:
        return {
            "schema": "angle-selector-payload-component-proof-v2",
            "target": self.system.matrix.target,
            "desired_difference": self.system.desired_difference,
            "matrix_sha256": self.system.sha256,
            "input_support_sha256": self.system.support_sha256,
            "output_support_sha256": self.cut.sha256,
            "coefficients": hex(self.coefficients),
            "gate_counts": self.counts,
            "events": len(self.events),
            "ordered_tape_sha256": self.tape_sha256,
            "restored_parity_blocks": self.parity_blocks,
            "protected_before": self.protected_before,
            "forward_cases": 2 * self.cut.reference.pairs,
            "inverse_cases": 2 * self.cut.reference.pairs,
            "peak_work": 0,
            "raw_child_untouched": True,
            "portable_phase_free": True,
        }


def realize(cut: PackedCut, system: GoalSystem, coefficients: int, protected: tuple[int, ...]) -> Component:
    matrix, target = system.matrix, system.matrix.target
    if system.support_sha256 != cut.sha256:
        raise ValueError("Stale selector equation does not bind the actual current support")
    if target in protected or set(protected) - set(cut.reference.targets):
        raise ValueError("Selector shear would target a protected or unowned wire")
    one = cut.reference.pair_mask
    if any(cut.wire_difference(wire) != (one if wire == SELECTOR else 0) for wire in protected):
        raise ValueError("A protected selector or payload invariant changed at a component boundary")
    if not 0 <= coefficients < 1 << len(matrix.features) or _xor(matrix.columns, coefficients) != matrix.rhs:
        raise ValueError("Selector coefficients do not solve the full registered differential")
    polynomial = _polynomial(system, coefficients)
    compiled = compile_correction(polynomial, len(matrix.controls))
    verify_factorization(compiled)
    tape = GateTape()
    wires = matrix.controls + (target,)
    compiled.emit(tape, wires)
    events = static_body(tape_rows(tape.events))
    if any(target in gate.wires[:-1] for gate in events):
        raise ValueError("A physical selector gate uses the net target as a control")
    _verify_blocks(cut, wires, compiled, events)
    controls = tuple(cut.planes[wire] for wire in matrix.controls)
    truth = (cut.ones if polynomial.constant else 0) ^ _xor(controls, polynomial.linear)
    for left, right in polynomial.products:
        truth ^= controls[left] & controls[right]
    expected = list(cut.planes)
    expected[target] ^= truth
    actual = replay(events, list(cut.planes), cut.ones)
    want = one if system.desired_difference else 0
    if actual != expected or cut.differences(actual[target]) != want:
        raise ValueError("Realized selector failed its exact goal or restored-control replay")
    if tuple(replay(tuple(reversed(events)), actual, cut.ones)) != cut.planes:
        raise ValueError("Realized selector failed full physical inverse replay")
    component = Component(
        system,
        coefficients,
        events,
        PackedCut(cut.reference, tuple(actual)),
        len(compiled.factors),
        protected,
    )
    if tuple(component.counts.get(name, 0) for name in ("X", "CX", "CCX")) != compiled.gate_counts:
        raise ValueError("Selector portable ledger differs from its checked parity block pricing")
    return component


def _archived(root: Path) -> tuple[Path, dict]:
    path = root / HISTORICAL
    manifest = trusted_registration(path / "manifest.json", HISTORICAL_MANIFEST)
    pinned_inputs(path, {name: row["sha256"] for name, row in manifest.items()})
    record = trusted_registration(path / "registration.json", HISTORICAL_REGISTRATION)
    if record["execution_source_sha"] != HISTORICAL_SOURCE:
        raise ValueError("Archived selector source identity changed")
    return path, manifest


def _read_tape(path: Path) -> tuple[GateEvent, ...]:
    return static_body(json.loads(gzip.decompress(path.read_bytes())))


@dataclass(frozen=True)
class SelectorPin:
    points_sha256: str
    legacy_matrix_sha256: str
    coefficients: int
    events: tuple[GateEvent, ...]
    archived_tape_sha256: str

    def record(self) -> dict:
        return {
            "execution_source_sha": HISTORICAL_SOURCE,
            "evidence_commit_sha": HISTORICAL_EVIDENCE,
            "registration_sha256": HISTORICAL_REGISTRATION,
            "manifest_sha256": HISTORICAL_MANIFEST,
            "points_sha256": self.points_sha256,
            "legacy_matrix_sha256": self.legacy_matrix_sha256,
            "coefficients": hex(self.coefficients),
            "archive_tape_sha256": self.archived_tape_sha256,
            "ordered_tape_sha256": identity(tape_rows(self.events)),
        }


def historical_selector(root: Path) -> SelectorPin:
    path, manifest = _archived(root)
    key = "targets/22"
    result = trusted_registration(path / key / "result.json", manifest[f"{key}/result.json"]["sha256"])
    tape_key = f"{key}/component-tape.json.gz"
    events = _read_tape(path / tape_key)
    if gate_counts(events) != {"CX": 2112, "CCX": 13, "charged": 13}:
        raise ValueError("Archived q22 selector no longer reproduces the pinned circuit cost")
    return SelectorPin(
        result["cut_points_sha256"],
        result["matrix_sha256"],
        int(result["witness_coefficients"], 16),
        events,
        manifest[tape_key]["sha256"],
    )


def verify_historical_controls(root: Path) -> dict:
    """Replay the twelve stale compositions and all four selector-only counterexamples."""
    path, _ = _archived(root)
    points = json.loads(gzip.decompress((path / "physical-cut.json.gz").read_bytes()))
    planes = [int(value, 16) for value in points["paired_state_planes_lsb_hex"]]
    pairs = points["physical_addresses"]
    ones = (1 << (2 * pairs)) - 1
    low = (1 << pairs) - 1
    expected = [(plane >> pairs) | ((plane & low) << pairs) for plane in planes]
    minimum = trusted_registration(root / REVIEW, REVIEW_SHA)["selector"]["new_review_diagnostics"]
    tapes = {target: _read_tape(path / f"targets/{target}/component-tape.json.gz") for target in TARGETS}
    forward = {wire: replay(tape, planes, ones) for wire, tape in tapes.items()}
    stale = []
    lone = {}
    for first, second in permutations(TARGETS, 2):
        label = replay(tapes[second], forward[first], ones)[second]
        failures = ((label ^ (label >> pairs)) & low) ^ low
        if not failures:
            raise ValueError("A retained stale selector counterexample disappeared")
        stale.append(
            {
                "first": first,
                "second": second,
                "first_failing_raw_address": (failures & -failures).bit_length() - 1,
                "second_selector_failed_pairs": failures.bit_count(),
            }
        )
    for target, tape in tapes.items():
        flipped = replay((GateEvent("X", (target,)),), forward[target], ones)
        actual = replay(tuple(reversed(tape)), flipped, ones)
        differing = 0
        for left, right in zip(expected, actual, strict=True):
            differing |= left ^ right
        lone[target] = differing.bit_count()
    if stale != minimum["stale_ordered_compositions"] or set(lone.values()) != {2 * pairs}:
        raise ValueError("Frozen historical stale-composition or selector-only regression changed")
    return {"stale_ordered_compositions": stale, "selector_only_failed_endpoint_rows": lone}


def synthetic_slot() -> PreparedSlot:
    """Plant 94 active shears with B128 routing geometry and a nonconstant selector."""
    parent, local = addresses(compact_header=True)
    physical = tuple(map(int, parent * PADDED_ROWS + local))
    folded = tuple(sorted(set(physical)))
    before = tuple(((address >> 1) & 1) << 10 for address in folded)
    all_payload = ((1 << 94) - 1) << 11
    after = tuple(
        word ^ (1 << 10) ^ (all_payload if address & 1 else 0)
        for address, word in zip(folded, before, strict=True)
    )
    width = len(B128_WORDS)
    frame = AffineFrame(
        tuple(1 << wire for wire in range(width)),
        (0,) * width,
        (0,) * width,
        len(FOLDED_SELECTION),
        tuple(range(10)),
    )
    return prepare_slot(PairedSlot(folded, physical, before, after), Encoding(frame))


@dataclass(frozen=True)
class _State:
    cut: PackedCut
    tape: tuple[GateEvent, ...]
    protected: tuple[int, ...]
    order: tuple[tuple[int, str, str], ...]
    paid: int
    cx: int

    @classmethod
    def advance(cls, prior: "_State", component: Component) -> "_State":
        cut = component.cut
        protected = tuple(
            wire for wire in cut.reference.targets if wire == SELECTOR or not cut.wire_difference(wire)
        )
        step = (component.system.matrix.target, hex(component.coefficients), component.tape_sha256)
        return cls(
            cut,
            prior.tape + component.events,
            protected,
            prior.order + (step,),
            prior.paid + component.counts["charged"],
            prior.cx + component.counts.get("CX", 0),
        )

    def key(self) -> tuple:
        return self.paid, 0, self.cx, self.order

    def record(self) -> dict:
        return {
            "cut_sha256": self.cut.sha256,
            "protected": self.protected,
            "order": self.order,
            "paid_prefix_ccx": self.paid,
            "prefix_cx": self.cx,
            "current_rank": self.cut.rank,
        }


@dataclass(frozen=True)
class PayloadSearch:
    physical_cut: RelativeCut
    encoder: tuple[GateEvent, ...] | None
    result: dict

    def record(self) -> dict:
        return dict(self.result)

    def body(self) -> tuple[GateEvent, ...]:
        if self.encoder is None:
            raise ValueError("An incomplete selector payload has no complete body")
        return (*self.encoder, GateEvent("X", (SELECTOR,)), *reversed(self.encoder))


class _Search:
    def __init__(self, policy: dict, ceiling: int, retain: Retain) -> None:
        self.policy, self.ceiling, self.retain = policy, ceiling, retain
        self.policy_id = identity(policy)
        self.systems = self.polynomials = 0
        self.inconsistent = self.budget_pruned = self.event_pruned = self.duplicates = 0

    def fit(self, cut: PackedCut, target: int, goal: int) -> tuple[GoalSystem, Elimination, str]:
        if self.systems >= self.policy["max_total_matrices_per_member"]:
            raise SelectorResourceLimit("registered_matrix_system_limit")
        self.systems += 1
        prefix = f"systems/{self.systems:04d}"
        self.retain(
            f"{prefix}/request.json",
            {"target": target, "desired_difference": goal, "input_support_sha256": cut.sha256},
        )
        system = goal_system(cut, target, goal)
        if len(system.matrix.features) != self.policy["features_per_matrix"]:
            raise ValueError("Selector full-feature inventory differs from its registration")
        solved = eliminate(system, variants=goal == 0)
        self.inconsistent += int(solved.particular is None)
        self.retain(f"{prefix}/elimination.json", {**system.record(), **solved.record()})
        return system, solved, prefix

    def lower(
        self,
        state: _State,
        system: GoalSystem,
        coefficients: int,
        prefix: str,
        variant: int,
        *,
        pin: SelectorPin | None = None,
    ) -> tuple[_State, Component] | None:
        if self.polynomials >= self.policy["max_polynomial_candidates_per_member"]:
            raise SelectorResourceLimit("registered_polynomial_candidate_limit")
        self.polynomials += 1
        stem = f"{prefix}/candidate-{variant}"
        self.retain(
            f"{stem}-request.json", {"coefficients": hex(coefficients), "candidate": self.polynomials}
        )
        component = realize(state.cut, system, coefficients, state.protected)
        if pin and (
            state.cut.sha256 != pin.points_sha256
            or system.matrix.sha256 != pin.legacy_matrix_sha256
            or component.coefficients != pin.coefficients
            or component.events != pin.events
            or component.counts["charged"] != 13
        ):
            raise ValueError("q22 initialization differs from the verified particular selector and tape")
        advanced = _State.advance(state, component)
        prefix_admitted = canonical_prefix_admitted(
            advanced.paid, advanced.cut.rank, self.ceiling, restored=True, append_only=True
        )
        tape_admitted = 2 * len(advanced.tape) + 1 <= self.policy["complete_body_event_cap"]
        self.retain(
            f"{stem}.json",
            {
                **component.record(),
                **advanced.record(),
                "prefix_admitted": prefix_admitted,
                "complete_body_event_cap_admitted": tape_admitted,
            },
        )
        if not prefix_admitted:
            self.budget_pruned += 1
        if not tape_admitted:
            self.event_pruned += 1
        return (advanced, component) if prefix_admitted and tape_admitted else None

    def candidates(self, beam: tuple[_State, ...]) -> tuple[tuple[_State, Component], ...]:
        candidates: dict[tuple, tuple[_State, Component]] = {}
        for state in beam:
            targets = tuple(
                wire for wire in sorted(state.cut.reference.targets) if wire not in state.protected
            )
            for target in targets[: self.policy["target_window"]]:
                system, solved, prefix = self.fit(state.cut, target, 0)
                if solved.particular is None:
                    continue
                masks = (solved.particular, *(solved.particular ^ direction for direction in solved.kernels))
                for variant, coefficients in enumerate(masks):
                    proposal = self.lower(state, system, coefficients, prefix, variant)
                    if proposal is None:
                        continue
                    advanced, _ = proposal
                    key = (advanced.cut.sha256, advanced.tape, advanced.protected, self.policy_id)
                    prior = candidates.get(key)
                    if prior is not None:
                        self.duplicates += 1
                    if prior is None or advanced.key() < prior[0].key():
                        candidates[key] = proposal
        return tuple(
            sorted(candidates.values(), key=lambda candidate: candidate[0].key())[: self.policy["beam_width"]]
        )

    def record(self, status: str, state: _State, depth: int) -> PayloadSearch:
        complete = status == "complete_encoder"
        cut = state.cut
        baseline = cut.planes[SELECTOR] & cut.reference.pair_mask
        return PayloadSearch(
            cut.reference,
            state.tape if complete else None,
            {
                "status": status,
                "depth": depth,
                "remaining_rank": cut.rank,
                "prefix_cost": state.paid,
                "encoder_cost": state.paid if complete else None,
                "complete_body_cost": None,
                "encoder_events": len(state.tape) if complete else None,
                "matrix_systems": self.systems,
                "polynomial_candidates": self.polynomials,
                "inconsistent_systems": self.inconsistent,
                "prefix_budget_pruned": self.budget_pruned,
                "event_pruned": self.event_pruned,
                "deduplicated_exact_states": self.duplicates,
                "current_support_sha256": cut.sha256,
                "endpoint_cases": 2 * cut.reference.pairs,
                "relative_baseline_is_nonconstant": baseline not in (0, cut.reference.pair_mask),
                "encoder_ceiling": self.ceiling,
                "selector": SELECTOR,
                "scope": "registered append-only target-excluded selector/payload search",
            },
        )


def _search(
    cut: RelativeCut, policy: dict, ceiling: int, pin: SelectorPin | None, retain: Retain
) -> PayloadSearch:
    search = _Search(policy, ceiling, retain)
    initial = _State(PackedCut(cut, cut.planes), (), (), (), 0, 0)
    system, solved, prefix = search.fit(initial.cut, SELECTOR, 1)
    if solved.particular is None:
        return search.record("selector_inconsistent", initial, 0)
    first = search.lower(initial, system, solved.particular, prefix, 0, pin=pin)
    if first is None:
        status = "resource_censored" if search.event_pruned else "prefix_budget_exhausted"
        return search.record(status, initial, 0)
    state, component = first
    retain(
        "accepted/layer-000/state-0.json",
        {
            **state.record(),
            "component": component.record(),
            "gates": tape_rows(component.events),
            "historical_pin": pin.record() if pin is not None else None,
            "zero_target_certificates": tuple(wire for wire in state.protected if wire != SELECTOR),
        },
    )
    beam = (state,)
    for depth in range(policy["max_payload_layers"] + 1):
        if len(beam[0].protected) == len(cut.targets):
            return search.record("complete_encoder", beam[0], depth)
        if depth == policy["max_payload_layers"]:
            return search.record("resource_censored", beam[0], depth)
        prior_budget, prior_events = search.budget_pruned, search.event_pruned
        narrowed = search.candidates(beam)
        if not narrowed:
            status = "registered_search_exhausted"
            if search.budget_pruned > prior_budget:
                status = "prefix_budget_exhausted"
            if search.event_pruned > prior_events:
                status = "resource_censored"
            return search.record(status, beam[0], depth)
        for index, (candidate, proposal) in enumerate(narrowed):
            retain(
                f"accepted/layer-{depth + 1:03d}/state-{index}.json",
                {
                    **candidate.record(),
                    "component": proposal.record(),
                    "gates": tape_rows(proposal.events),
                },
            )
        beam = tuple(candidate for candidate, _ in narrowed)
    raise AssertionError("Selector search exceeded its registered loop")


def search_payload(
    prepared: PreparedSlot,
    policy: dict,
    *,
    encoder_ceiling: int,
    selector_pin: SelectorPin | None = None,
    retain: Retain | None = None,
) -> PayloadSearch:
    cut = physical_cut(prepared)
    selector = policy["selector"]
    if (
        type(encoder_ceiling) is not int
        or encoder_ceiling < 0
        or cut.targets != tuple(range(SELECTOR, 117))
        or cut.pairs != policy["physical_contract"]["physical_addresses"]
        or len(set(cut.physical_to_folded)) != policy["physical_contract"]["legal_folded_addresses"]
        or selector["selector_wire"] != SELECTOR
        or selector["seed"] != SEED
        or selector["cross_component_ccx_rewriting_allowed"] is not False
    ):
        raise ValueError("Unregistered selector support, gate policy or budget")
    return _search(cut, selector, encoder_ceiling, selector_pin, retain or _discard)


def verify_body(prepared: PreparedSlot, encoder: Sequence[GateEvent], rows: Sequence[Sequence]) -> dict:
    """Reopen the body and prove the canonical cut and full physical endpoint exchange."""
    initial = physical_cut(prepared)
    cut = PackedCut(initial, initial.planes)
    encoded = static_body(tape_rows(encoder))
    body = static_body(rows)
    if body != (*encoded, GateEvent("X", (SELECTOR,)), *reversed(encoded)):
        raise ValueError("Saved canonical body is missing its literal encoder/decoder inverse")
    canonical = replay(encoded, list(cut.planes), cut.ones)
    if any(
        cut.differences(value) != (initial.pair_mask if wire == SELECTOR else 0)
        for wire, value in enumerate(canonical)
    ) or any(canonical[wire] for wire in initial.work):
        raise ValueError("Saved encoder did not reach a sole selector and invariant payload")
    if any(canonical[wire] != cut.planes[wire] for wire in range(B128_WORDS[0])):
        raise ValueError("Saved encoder changed the protected address at its canonical boundary")
    expected = [
        (plane >> initial.pairs) | ((plane & initial.pair_mask) << initial.pairs) for plane in cut.planes
    ]
    observed = replay(body, list(cut.planes), cut.ones)
    if observed != expected or tuple(replay(tuple(reversed(body)), observed, cut.ones)) != cut.planes:
        raise ValueError("Saved canonical body failed exact physical endpoint exchange and its reversal")
    encoder_cost, body_cost = gate_counts(encoded)["charged"], gate_counts(body)["charged"]
    if body_cost != 2 * encoder_cost:
        raise ValueError("Saved canonical body did not pay twice its exact literal encoder")
    baseline = canonical[SELECTOR] & initial.pair_mask
    return {
        "schema": "angle-selector-canonical-body-proof-v2",
        "encoder_cost": encoder_cost,
        "complete_body_cost": body_cost,
        "endpoint_cases": 2 * initial.pairs,
        "inverse_endpoint_cases": 2 * initial.pairs,
        "allocated_width": len(cut.planes),
        "portable_boolean_verified": True,
        "coherent_phase_proved": True,
        "native_verified": False,
        "complete_family_verified": False,
        "relative_baseline_is_nonconstant": baseline not in (0, initial.pair_mask),
        "ordered_body_sha256": identity(tape_rows(body)),
        "canonical_cut_sha256": PackedCut(initial, tuple(canonical)).sha256,
    }
