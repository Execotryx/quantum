"""Optional-selector ANGLE cuts and archived physical input reconstruction."""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import cached_property
from hashlib import sha256 as hash_bytes
from pathlib import Path
from zipfile import ZipFile

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.completion_factorial import wrapper_record
from qcompile.chemistry.endpoint_composition import GateEvent, replay
from qcompile.chemistry.endpoint_frames import set_indices
from qcompile.chemistry.quadratic_compiler import compile_correction
from qcompile.chemistry.relative_selector import RelativeCut, physical_cut
from qcompile.chemistry.writer_composition import WRITER_WIDTH, PreparedSlot
from qcompile.io import identity, sha256
from tools.chem_angle_endpoint_budget_intake import _physical_entry, prepared_lanes
from tools.chem_angle_low_cost_affine_v3 import _IDENTITY_FRAME, _difference_basis, _hex_tuple, _wire_mask
from tools.chem_angle_low_cost_contract_v3 import POLICY_SHA256, load_v3_policy
from tools.chem_angle_low_cost_evidence_v3 import reopen_prefix
from tools.chem_angle_selector_successor import SELECTOR, PackedCut, _polynomial, goal_system
from tools.chem_angle_successor_contract import _wrapped, static_body, tape_rows
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import ROOT
from tools.degree35_budget import pinned_inputs

CUT_SCHEMA = "angle-selector-late-cut-v4"


@dataclass(frozen=True)
class LateCut:
    """Full paired bitplanes with an optional live selector and tracked affine frame."""

    reference: RelativeCut
    planes: tuple[int, ...]
    mutable: tuple[int, ...]
    selector: int | None = None
    frame: tuple[int, ...] = _IDENTITY_FRAME
    _charge: Callable[[], None] | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        targets = set(self.reference.targets)
        if (
            self.mutable != tuple(sorted(set(self.mutable)))
            or not set(self.mutable) <= targets
            or (
                self.selector is not None
                and (
                    type(self.selector) is not int
                    or self.selector not in targets
                    or self.selector in self.mutable
                )
            )
            or len(self.planes) != WRITER_WIDTH
            or any(type(plane) is not int or not 0 <= plane <= self.ones for plane in self.planes)
        ):
            raise ValueError("Invalid v4 physical planes or selector ownership")
        if any(
            plane != self.reference.planes[wire]
            for wire, plane in enumerate(self.planes)
            if wire not in targets
        ) or any(
            self.wire_difference(wire) != (self.pair_mask if wire == self.selector else 0)
            for wire in self.protected
        ):
            raise ValueError("V4 cut lost a protected value, a clean work wire, or the selector discrepancy")
        support = 0
        for wire in self.reference.targets:
            support |= self.wire_difference(wire)
        if support != self.pair_mask:
            raise ValueError("V4 cut contains coincident physical endpoints")
        payload_mask = _wire_mask(self.reference.targets)
        if len(self.frame) != WRITER_WIDTH or any(
            type(row) is not int
            or row <= 0
            or (row & ~payload_mask if wire in targets else row != _IDENTITY_FRAME[wire])
            for wire, row in enumerate(self.frame)
        ):
            raise ValueError("V4 affine frame crosses payload ownership")

    @classmethod
    def from_reference(cls, reference: RelativeCut) -> "LateCut":
        return cls(reference, reference.planes, tuple(sorted(reference.targets)))

    @classmethod
    def from_record(
        cls, reference: RelativeCut, record: Mapping[str, object], *, count: Callable[[], None] | None = None
    ) -> "LateCut":
        """Reopen exact saved geometry against a separately reconstructed reference."""
        try:
            mutable, selector = record["mutable"], record["selector"]
            if not isinstance(mutable, (list, tuple)) or any(type(wire) is not int for wire in mutable):
                raise ValueError("V4 record lacks canonical mutable wires")
            if selector is not None and type(selector) is not int:
                raise ValueError("V4 record has an invalid optional selector")
            cut = cls(
                reference,
                _hex_tuple(record["planes"]),
                tuple(mutable),
                selector,
                _hex_tuple(record["affine_frame"]),
                count,
            )
        except (KeyError, TypeError) as exc:
            raise ValueError("Malformed v4 cut record") from exc
        if count is not None:
            count()
        if _difference_basis(tuple(enumerate(cut.frame)))[0] != WRITER_WIDTH:
            raise ValueError("V4 saved affine frame is singular")
        if identity(record) != identity(cut.record()):
            raise ValueError("V4 cut planes, aliases, row order, or recorded proof changed")
        return cut

    def tracked(self, charge: Callable[[], None]) -> "LateCut":
        return replace(self, _charge=charge)

    @property
    def pairs(self) -> int:
        return self.reference.pairs

    @property
    def pair_mask(self) -> int:
        return self.reference.pair_mask

    @cached_property
    def ones(self) -> int:
        return (1 << (2 * self.pairs)) - 1

    @cached_property
    def controls(self) -> tuple[int, ...]:
        return FOLDED_SELECTION + self.reference.targets

    @cached_property
    def protected(self) -> tuple[int, ...]:
        return tuple(wire for wire in self.reference.targets if wire not in self.mutable)

    def difference(self, column: int) -> int:
        return self.reference.difference(column)

    def quotient(self, difference: int) -> int:
        if type(difference) is not int or not 0 <= difference <= self.pair_mask:
            raise ValueError("V4 discrepancy exceeds the actual pair rows")
        return difference ^ (self.pair_mask if difference & 1 else 0)

    def wire_difference(self, wire: int) -> int:
        return self.difference(self.planes[wire])

    @cached_property
    def columns(self) -> tuple[int, ...]:
        return tuple(self.quotient(self.wire_difference(wire)) for wire in self.mutable)

    @cached_property
    def _basis(self) -> tuple[int, tuple[tuple[int, int], ...]]:
        if self._charge is not None:
            self._charge()
        return _difference_basis(tuple(zip(self.mutable, self.columns, strict=True)))

    @property
    def rank(self) -> int:
        return self._basis[0]

    @cached_property
    def raw_rank(self) -> int:
        if self._charge is not None:
            self._charge()
        return _difference_basis(
            tuple((wire, self.wire_difference(wire)) for wire in self.reference.targets)
        )[0]

    @cached_property
    def support_sha256(self) -> str:
        return PackedCut(self.reference, self.planes).sha256

    @cached_property
    def frame_sha256(self) -> str:
        return identity(tuple(hex(row) for row in self.frame))

    def record(self) -> dict:
        return {
            "schema": CUT_SCHEMA,
            "reference_sha256": self.reference.points_sha256,
            "physical_to_folded": self.reference.physical_to_folded,
            "controls": self.controls,
            "mutable": self.mutable,
            "protected_payload": self.protected,
            "work": self.reference.work,
            "raw_child": RAW_CHILD,
            "selector": self.selector,
            "planes": tuple(hex(plane) for plane in self.planes),
            "affine_frame": tuple(hex(row) for row in self.frame),
            "support_sha256": self.support_sha256,
            "frame_sha256": self.frame_sha256,
            "quotient_anchor_row": 0,
            "quotient_columns": tuple(hex(column) for column in self.columns),
            "rank": self.rank,
        }

    def advance(self, events: Sequence[GateEvent]) -> "LateCut":
        """Replay a static body slice and preserve full protected control planes."""
        if not events:
            return self
        tape = static_body(tape_rows(events))
        allowed = set(self.controls)
        if any(wire not in allowed for event in tape for wire in event.wires):
            raise ValueError("V4 body uses an unowned wire or raw child")
        observed = tuple(replay(tape, list(self.planes), self.ones))
        if any(observed[wire] != self.planes[wire] for wire in (*FOLDED_SELECTION, *self.protected)):
            raise ValueError("V4 body failed to restore its protected controls")
        return replace(self, planes=observed)


def close_cut(cut: LateCut) -> tuple[LateCut, tuple[GateEvent, ...]]:
    """Expose quotient-null pivots and promote the first constant-one parity."""
    rank, relations = cut._basis
    if not relations:
        return cut, ()
    events: list[GateEvent] = []
    frame = list(cut.frame)
    selector = cut.selector
    exposed: set[int] = set()
    for target, parity in relations:
        full = 0
        for wire in set_indices(parity):
            full ^= cut.wire_difference(wire)
            if wire != target:
                events.append(GateEvent("CX", (wire, target)))
        if full not in (0, cut.pair_mask):
            raise ValueError("V4 quotient-null pivot did not lift on every physical pair")
        if full:
            if selector is None:
                selector = target
            else:
                events.append(GateEvent("CX", (selector, target)))
        exposed.add(target)
    tape = tuple(events)
    advanced = cut.advance(tape)
    for event in tape:
        control, target = event.wires
        frame[target] ^= frame[control]
    closed = replace(
        advanced,
        mutable=tuple(wire for wire in cut.mutable if wire not in exposed),
        selector=selector,
        frame=tuple(frame),
    )
    if closed.rank != rank or closed.rank != len(closed.mutable):
        raise ValueError("V4 affine materialization changed the quotient rank")
    if closed.rank == 0 and closed.selector is None:
        raise ValueError("The canonical v4 encoder lacks a live selector")
    return closed, tape


@dataclass(frozen=True)
class SlotInputs:
    """One original slot with two independently verified starting frames."""

    prepared: PreparedSlot
    raw_cut: LateCut
    raw_events: tuple[GateEvent, ...]
    q22_cut: LateCut
    q22_events: tuple[GateEvent, ...]
    bank: tuple[int, ...]
    wrapper_sha256: str
    prefix_file_sha256: str


def _factor_bank(
    raw_cut: LateCut, record: dict, events: tuple[GateEvent, ...], limit: int
) -> tuple[int, ...]:
    """Trace actual control forms and cross-check the 13 ordered compiler factors."""
    reference = raw_cut.reference
    system = goal_system(PackedCut(reference, reference.planes), SELECTOR, 1)
    if identity(system.record()) != identity(record["matrix"]):
        raise ValueError("V4 factor bank matrix does not bind the reconstructed raw support")
    polynomial = _polynomial(system, int(record["component"]["coefficients"], 16))
    compiled = compile_correction(polynomial, len(system.matrix.controls))
    ordered = raw_cut.controls
    positions = {wire: index for index, wire in enumerate(ordered)}
    selector = 1 << positions[SELECTOR]
    basis = {wire: 1 << index for wire, index in positions.items() if wire != SELECTOR}
    forms = dict(basis)
    measured: list[tuple[int, int]] = []
    full_constant = 1 << len(ordered)
    for event in events:
        if any(wire not in positions for wire in event.wires) or SELECTOR in event.wires[:-1]:
            raise ValueError("V4 factor bank observed unowned controls or a selector control")
        *controls, target = event.wires
        if event.operation == "CCX":
            if target != SELECTOR:
                raise ValueError("Saved q22 nonlinear target changed")
            left, right = controls
            measured.append((forms[left], forms[right]))
        elif target != SELECTOR:
            if event.operation == "CX":
                forms[target] ^= forms[controls[0]]
            else:
                forms[target] ^= full_constant
    if forms != basis or len(measured) != 13:
        raise ValueError("V4 q22 factor trace lost restoration or exact factor count")
    local_basis = tuple(1 << positions[wire] for wire in system.matrix.controls)

    def to_full(mask: int) -> int:
        return sum(local_basis[wire] for wire in set_indices(mask))

    expected = tuple(
        (to_full((1 << left) | b), to_full((1 << right) | a)) for left, right, a, b in compiled.factors
    )
    if expected != tuple(measured):
        raise ValueError("V4 replayed product parities differ from the pinned quadratic compiler")
    bank: dict[int, None] = {}
    for p, q in measured:
        for parity in (p, q, p ^ q, p ^ selector, q ^ selector, p ^ q ^ selector):
            if parity:
                bank.setdefault(parity, None)
    bank.setdefault(selector, None)
    if RAW_CHILD in positions or len(bank) > limit:
        raise ValueError("V4 dense bank exceeds its registered physical dictionary")
    return tuple(bank)


def load_inputs(fixtures: Path, archive: Path, policy: dict, root: Path = ROOT) -> tuple[SlotInputs, ...]:
    """Independently recover current raw inputs and both original matched cut identities."""
    if sha256(archive) != policy["control_archive_sha256"]:
        raise ValueError("V4 archived control changed")
    if policy["prior_numeric_policy_sha256"] != POLICY_SHA256:
        raise ValueError("V4 prior policy pin differs from the verified v3 policy")
    prior_policy = load_v3_policy(root)
    expected_physical = policy["physical"]
    economic = policy["economics"]
    allowance = Fraction(int(economic["allowance_numerator"]), int(economic["allowance_denominator"]))
    with ZipFile(archive) as zipped:
        manifest_bytes = zipped.read("manifest.json")
        final = json.loads(zipped.read("final.json"))
        manifest = json.loads(manifest_bytes)
        if (
            final["status"] != "completed"
            or hash_bytes(manifest_bytes).hexdigest() != final["manifest_sha256"]
            or final["policy_sha256"] != POLICY_SHA256
        ):
            raise ValueError("V4 requires the completed, independently verified v3 control")

        def checked(name: str) -> tuple[dict, str]:
            raw = zipped.read(name)
            digest = hash_bytes(raw).hexdigest()
            if manifest.get(name) != {"bytes": len(raw), "sha256": digest}:
                raise ValueError(f"Archived v3 inventory changed: {name}")
            return json.loads(raw), digest

        decision, digest = checked("independent_verification/result.json")
        if (
            digest != policy["control_independent_decision_sha256"]
            or decision["status"] != "complete_no_witness"
            or decision["admitted"] is not False
        ):
            raise ValueError("V4 v3 independent decision no longer verifies")
        registration, reg_digest = checked("registration.json")
        if reg_digest != final["registration_sha256"] or registration["policy_sha256"] != POLICY_SHA256:
            raise ValueError("V4 archived v3 registration identity changed")
        premises, _ = checked("intake_controls/physical-premises.json")
        if premises["exact_allowance"] != str(allowance):
            raise ValueError("V4 changed the held exact family allowance")
        collection, _ = checked("family_prefix_collection/result.json")
        if collection["status"] != "prefix_collection_complete":
            raise ValueError("V4 matched control lacks the archived v3 family prefix stage")
        pinned_inputs(fixtures, {path: row["sha256"] for path, row in premises["fixture_bindings"].items()})
        prepared_slots = prepared_lanes(fixtures, root=root)["original"]
        slots = tuple(expected_physical["original_slots"])
        if slots != tuple(range(len(prepared_slots))) or len(economic["raw_rank_floors"]) != len(slots):
            raise ValueError("V4 must have all five original members in their registered order")

        result = []
        for slot in slots:
            prepared = prepared_slots[slot]
            bound = premises["lanes"]["original"][slot]
            prepared.check_binding(bound["binding"])
            wrapper = wrapper_record(prepared, route_b128)
            wrapper_charge, wrapper_sha = wrapper["charge"], wrapper["ordered_stage_sha256"]
            if not isinstance(wrapper_charge, int) or not isinstance(wrapper_sha, str):
                raise ValueError(f"V4 wrapper record has malformed cost or identity: {slot}")
            reference = physical_cut(prepared)
            entry, _, aliases = _physical_entry(_wrapped(prepared, ()))
            if (
                wrapper != bound["wrapper"]
                or wrapper_charge * len(expected_physical["visits"]) != economic["wrapper_family_ccx"]
                or entry != reference.planes
                or aliases != bound["q7_alias_classes"]
                or identity(reference.plane_hex) != bound["entry_columns_sha256"]
                or reference.pairs != expected_physical["physical_pairs"]
                or len(reference.states) != expected_physical["endpoint_states"]
                or len(reference.work) != expected_physical["work_bits"]
                or WRITER_WIDTH != expected_physical["allocated_width"]
                or RAW_CHILD != expected_physical["excluded_raw_child"]
                or SELECTOR != expected_physical["control_selector"]
            ):
                raise ValueError(
                    f"V4 independently reconstructed wrapper or raw physical support differs: {slot}"
                )
            raw = LateCut.from_reference(reference)
            if (
                raw.rank != economic["raw_rank_floors"][slot]
                or raw.rank != raw.raw_rank
                or len(raw.controls) != expected_physical["allowed_parity_coordinates"]
            ):
                raise ValueError(f"V4 actual raw pre-q22 ranks or parity ownership differ: {slot}")
            raw_closed, raw_events = close_cut(raw)
            prefix, prefix_digest = checked(f"family_prefix_collection/slot-{slot}.json")
            proof, _ = checked(f"family_prefix_independent_verification/proof-{slot}.json")
            if collection["collected"][slot] != {
                "file_sha256": prefix_digest,
                "slot": slot,
                "status": "collected",
            }:
                raise ValueError(f"V4 archived v3 prefix does not own its original slot: {slot}")
            reopened, tape, replayed_proof = reopen_prefix(
                prepared, prior_policy, registration["source"], prefix, recompute=False
            )
            if proof != {**replayed_proof, "prefix_file_sha256": prefix_digest} or proof["ccx"] != 13:
                raise ValueError(f"V4 archived q22 prefix failed independent proof reconciliation: {slot}")
            control = LateCut(reference, reopened.planes, reopened.mutable, SELECTOR, reopened.frame)
            bank = _factor_bank(raw, prefix, tape[: prefix["q22_event_count"]], policy["search"]["bank_cap"])
            result.append(
                SlotInputs(
                    prepared,
                    raw_closed,
                    raw_events,
                    control,
                    tape,
                    bank,
                    wrapper_sha,
                    prefix_digest,
                )
            )
        return tuple(result)
