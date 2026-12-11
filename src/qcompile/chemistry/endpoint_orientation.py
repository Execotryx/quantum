"""Verify absolute endpoint labels and Craig Gidney/Cody Jones temporary-AND repays."""

import gzip
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from qcompile.io import sha256

from .common_recovery import B128_WORDS, FOLDED_SELECTION, RAW_CHILD
from .endpoint_cache import check_trace
from .endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts
from .endpoint_frames import set_indices
from .quadratic_compiler import BooleanQuadratic, CompiledQuadratic, compile_correction
from .writer_composition import PreparedSlot

WIDTH = 128
FLAG = 127
OR_HELPERS = (12, 13, 14)
OR_WIRES = tuple(range(22, 27))
ACTIVE = tuple(range(22, 117))
FACTOR_FILE = "investigator-factor-certificates.json.gz"
FACTOR_SHA256 = "35f3db8f74313e0d7990f843c8aa24718ffedd46fe590fee56632e60fc68cfbc"
FOLDED_ROWS = 1228
PHYSICAL_ROWS = 2380


@dataclass(frozen=True)
class OrientationProgram:
    recipe: str
    flag: int
    controls: tuple[int, ...]
    helpers: tuple[int, ...]
    events: tuple[GateEvent, ...]

    @property
    def clear_events(self) -> tuple[GateEvent, ...]:
        """Clear the old orientation after the words exchange and flip g."""
        return (GateEvent("X", (self.flag,)), *self.events)

    def record(self) -> dict:
        counts = gate_counts(self.events)
        return {
            "recipe": self.recipe,
            "flag": self.flag,
            "controls": self.controls,
            "helpers": self.helpers,
            "events": tuple((event.operation, event.wires) for event in self.events),
            "per_compute": counts,
            "per_compute_and_clear": 2 * counts["charged"],
            "guarantee_scope": "absolute_orientation_only",
        }


def _check_owner(flag: int, controls: Sequence[int], helpers: Sequence[int], retained: Sequence[int]) -> None:
    owned = (flag, *helpers)
    all_wires = (*owned, *controls)
    if len(set(all_wires)) != len(all_wires) or any(
        type(wire) is not int or not 0 <= wire < WIDTH for wire in all_wires
    ):
        raise ValueError("Orientation flag, helper and control wires must be distinct physical wires")
    if set(owned) & set(retained):
        raise ValueError("Orientation flag or helper overlaps a retained writer owner")


def or5_orientation(
    controls: tuple[int, ...] = OR_WIRES,
    *,
    flag: int = FLAG,
    helpers: tuple[int, ...] = OR_HELPERS,
    measured: bool = False,
    retained: Sequence[int] = (),
) -> OrientationProgram:
    """Toggle the flag by OR5; repay helpers before restoring the complemented controls."""
    if len(controls) != 5 or len(helpers) != 3:
        raise ValueError("OR5 requires five controls and three clean helpers")
    _check_owner(flag, controls, helpers, retained)
    left, right, third, fourth, fifth = controls
    a, b, c = helpers
    products = ((left, right, a), (a, third, b), (b, fourth, c))
    tape = GateTape()
    tape.x(controls)
    tape.x(flag)
    create = tape.init_and if measured else tape.ccx
    repay = tape.del_and if measured else tape.ccx
    for product in products:
        create(*product)
    tape.ccx(c, fifth, flag)
    for product in reversed(products):
        repay(*product)
    tape.x(controls)
    return OrientationProgram(
        "or5_temporary_and" if measured else "or5_unitary", flag, controls, helpers, tuple(tape.events)
    )


def verify_factorization(compiled: CompiledQuadratic) -> None:
    """Independently multiply the pivot parities in the Boolean ring."""
    polynomial = compiled.polynomial
    linear = compiled.corrected_linear
    polar = [0] * polynomial.width
    for left_index, right_index, a, b in compiled.factors:
        if (
            not 0 <= left_index < right_index < polynomial.width
            or not 0 <= a < 1 << polynomial.width
            or not 0 <= b < 1 << polynomial.width
            or (a | b) & ((1 << left_index) | (1 << right_index))
        ):
            raise ValueError("Invalid quadratic parity anchors or coordinate mask")
        left, right = (1 << left_index) | b, (1 << right_index) | a
        if (left | right) & (1 << compiled.target):
            raise ValueError("The classifier uses its flag as a factor")
        linear ^= left & right
        for i in set_indices(left):
            polar[i] ^= right & ~(1 << i)
        for i in set_indices(right):
            polar[i] ^= left & ~(1 << i)
    if linear != polynomial.linear or polar != polynomial.polar_rows():
        raise ValueError("Factorization does not reconstruct the quadratic and Boolean diagonal")


def quadratic_orientation(
    coefficient_mask: int,
    controls: tuple[int, ...],
    *,
    flag: int = FLAG,
    retained: Sequence[int] = (),
) -> tuple[OrientationProgram, CompiledQuadratic]:
    """Compile the constant, linear mask and lexicographic packed product coefficients."""
    _check_owner(flag, controls, (), retained)
    width = len(controls)
    pairs = tuple(combinations(range(width), 2))
    if not 0 <= coefficient_mask < 1 << (1 + width + len(pairs)):
        raise ValueError("Invalid packed orientation polynomial")
    linear = coefficient_mask >> 1 & ((1 << width) - 1)
    products = tuple(pairs[index] for index in set_indices(coefficient_mask >> (1 + width)))
    polynomial = BooleanQuadratic(width + 1, coefficient_mask & 1, linear, products)
    compiled = compile_correction(polynomial, width)
    verify_factorization(compiled)
    tape = GateTape()
    compiled.emit(tape, (*controls, flag))
    return (
        OrientationProgram("absolute_quadratic", flag, controls, (), tuple(tape.events)),
        compiled,
    )


def wrap_orientation_exchange(
    program: OrientationProgram, exchange: Sequence[GateEvent]
) -> tuple[GateEvent, ...]:
    """Compose the label with a separately verified flag-preserving endpoint exchange."""
    owned = {program.flag, *program.helpers}
    if any(not gate.wires or gate.wires[-1] in owned for gate in exchange):
        raise ValueError("Endpoint exchange writes an owned orientation wire before flag cleanup")
    return (*program.events, *exchange, *program.clear_events)


def verify_or5(program: OrientationProgram) -> dict:
    """Check all word/old-flag assignments and the zero phase coefficient for every helper outcome."""
    states = tuple(
        sum((word >> index & 1) << wire for index, wire in enumerate(program.controls))
        | (old << program.flag)
        for old in (0, 1)
        for word in range(32)
    )
    ones = (1 << len(states)) - 1
    trace = check_trace(program.events, bitplanes(states, WIDTH), ones)
    expected = bitplanes(
        tuple(state ^ (int(i % 32 != 0) << program.flag) for i, state in enumerate(states)), WIDTH
    )
    if trace.final != tuple(expected) or any(
        pair.initial_factors != pair.final_factors for pair in trace.matching_products
    ):
        raise ValueError("OR5 does not preserve words and repay the same live factors")
    repays = trace.checked_repayments
    expected_repayments, expected_charge = {"or5_unitary": (0, 7), "or5_temporary_and": (3, 4)}[
        program.recipe
    ]
    if (
        repays != len(trace.matching_products)
        or repays != expected_repayments
        or gate_counts(program.events)["charged"] != expected_charge
    ):
        raise ValueError("OR5 does not have the certified helper-erasure phase identity")
    return {
        "boolean_cases": len(states),
        "helper_erasure_outcome_cases": len(states) * (1 << repays) if repays else 0,
        "helper_phase_coefficients_zero": True,
        "uniform_branch_magnitude_power_of_sqrt_half": repays,
    }


def _promised_pairs(prepared: PreparedSlot) -> dict[int, tuple[int, int]]:
    slot = prepared.slot
    pairs = {}
    for address, before, after in zip(slot.folded, slot.before, slot.after, strict=True):
        if prepared.encoding.apply(address, 0):
            raise ValueError("The registered zero address-affine offset premise changed")
        b, a = prepared.encoding.apply(address, before), prepared.encoding.apply(address, after)
        if b == a:
            raise ValueError("An absolute orientation cannot distinguish coincident endpoint rows")
        pairs[address] = b << B128_WORDS[0], a << B128_WORDS[0]
    return pairs


def _verify_encoded_pairs(
    program: OrientationProgram, prepared: PreparedSlot, pairs: Mapping[int, tuple[int, int]]
) -> dict:
    slot = prepared.slot
    folded = tuple(
        (
            address,
            sum((address >> bit & 1) << wire for bit, wire in enumerate(FOLDED_SELECTION)),
        )
        for address in slot.folded
    )
    routed = dict(folded)
    physical = tuple(
        (address, routed[address] | (raw & (1 << RAW_CHILD)))
        for raw, address in enumerate(slot.physical_to_folded)
    )
    report: dict[str, int | bool] = {}
    for name, addresses in (("folded", folded), ("physical", physical)):
        rows = len(addresses)
        endpoint_mask = (1 << rows) - 1
        one_flag_block = 2 * rows
        support = bitplanes(
            tuple(
                pairs[address][endpoint] | selection
                for endpoint in (0, 1)
                for address, selection in addresses
            ),
            WIDTH,
        )
        # Duplicate the B,A block for both incoming flags. The A rows toggle the flag.
        cases = 2 * one_flag_block
        ones = (1 << cases) - 1
        entry = [plane | (plane << one_flag_block) for plane in support]
        entry[program.flag] = ones ^ (ones >> one_flag_block)
        labelled = entry.copy()
        labelled[program.flag] ^= (endpoint_mask << rows) | (endpoint_mask << (one_flag_block + rows))
        trace = check_trace(program.events, entry, ones)
        if trace.final != tuple(labelled):
            raise ValueError(f"{program.recipe} failed g(B)=0/g(A)=1 or modified an owned {name} wire")
        if check_trace(program.events, labelled, ones).final != tuple(entry):
            raise ValueError(f"{program.recipe} cannot clear its own flag on {name} support")
        # Swap the endpoint blocks to check the required data contract of a residual lowering.
        swapped = [(plane >> rows) | ((plane & endpoint_mask) << rows) for plane in support]
        exchanged = [plane | (plane << one_flag_block) for plane in swapped]
        cleared = exchanged.copy()
        cleared[program.flag] = entry[program.flag]
        exchanged[program.flag] = labelled[program.flag]
        if check_trace(program.clear_events, exchanged, ones).final != tuple(cleared):
            raise ValueError(f"{program.recipe} failed post-exchange flag cleanup on {name} support")
        report[f"{name}_cases"] = cases
    return {**report, "coincident_rows": 0, "clear_after_promised_exchange": True}


def _archived_quadratic(certificate: dict, compiled: CompiledQuadratic) -> OrientationProgram:
    """Verify the archived factorization and reconstruct its distinct gate schedule."""
    factors = []
    for row in certificate["products"]:
        left = ACTIVE.index(row["left_anchor_physical"])
        right = ACTIVE.index(row["right_anchor_physical"])
        a = int(row["right"], 16) ^ (1 << right)
        b = int(row["left"], 16) ^ (1 << left)
        factors.append((left, right, a, b))
    archived = CompiledQuadratic(
        compiled.polynomial, compiled.target, tuple(factors), int(certificate["linear_mask"], 16)
    )
    verify_factorization(archived)
    events = tuple(GateEvent(operation, tuple(wires)) for operation, wires in certificate["gates"])
    counts = gate_counts(events)
    circuit_wires = {*ACTIVE, FLAG}
    if (
        certificate["flag"] != FLAG
        or certificate["extra_clean_helpers"] != 0
        or certificate["constant"] != compiled.polynomial.constant
        or certificate["exact_ANF_identity"] is not True
        or certificate["CCX_per_compute"] != compiled.charge
        or certificate["CCX_compute_and_clear"] != 2 * compiled.charge
        or archived.charge != compiled.charge
        or counts.get("CCX", 0) != archived.charge
        or not set(counts) <= {"X", "CX", "CCX", "charged"}
        or any(not set(event.wires) <= circuit_wires for event in events)
        or any(FLAG in event.wires[:-1] for event in events)
    ):
        raise ValueError("The archived classifier tape differs from its certified scope or cost")
    return OrientationProgram("archived_absolute_quadratic", FLAG, ACTIVE, (), events)


def verify_orientations(
    prepared_lanes: Mapping[str, Sequence[PreparedSlot]], witness_path: Path, expected_sha256: str
) -> dict:
    """Rebuild the reviewed orientation data and verify the actual frozen encoded endpoints."""
    if sha256(witness_path) != expected_sha256:
        raise ValueError("Absolute classifier witness bytes changed")
    factor_path = witness_path.with_name(FACTOR_FILE)
    if sha256(factor_path) != FACTOR_SHA256:
        raise ValueError("Archived absolute classifier factorization bytes changed")
    with gzip.open(factor_path, "rt", encoding="utf-8") as file:
        certificates = json.load(file)
    if certificates["source_sha256"] != expected_sha256:
        raise ValueError("Classifier factors do not bind the frozen witness")
    rows = json.loads(witness_path.read_bytes())["results"]
    witnesses = {(row["lane"], row["slot"]): row for row in rows}
    factors = certificates["absolute_quadratic_certificates"]
    factor_by_slot = {(row["lane"], row["slot"]): row for row in factors}
    expected = {(lane, slot) for lane in ("original", "completed") for slot in range(5)}
    if (
        set(witnesses) != expected
        or set(factor_by_slot) != expected
        or len(rows) != len(expected)
        or len(factors) != len(expected)
        or set(prepared_lanes) != {"original", "completed"}
    ):
        raise ValueError("Expected one orientation witness for each registered lane/member")

    or_certificate = certificates["OR5"]
    if (
        tuple(or_certificate["controls"]) != OR_WIRES
        or tuple(or_certificate["helpers"]) != OR_HELPERS
        or or_certificate["flag"] != FLAG
    ):
        raise ValueError("Archived OR5 absolute wire ownership changed")
    circuits, verification = [], []
    for lane, slots in prepared_lanes.items():
        if len(slots) != 5:
            raise ValueError("Orientation witness replay requires every family member")
        for index, slot in enumerate(slots):
            if slot.active != ACTIVE:
                raise ValueError("Absolute classifier coordinate order changed")
            pairs = _promised_pairs(slot)
            witness = witnesses[lane, index]
            if (
                len(pairs) != FOLDED_ROWS
                or len(slot.slot.physical_to_folded) != PHYSICAL_ROWS
                or witness["folded_rows"] != FOLDED_ROWS
                or witness["physical_rows"] != PHYSICAL_ROWS
                or witness["unequal_rows"] != FOLDED_ROWS
                or witness["encoded_zero_offsets_nonzero"] != 0
                or witness["coincident_rows"] != 0
            ):
                raise ValueError("Absolute classifier lacks the complete asymmetric endpoint support")
            quadratic, compiled = quadratic_orientation(
                int(witness["absolute_quadratic_coefficient_mask"], 16), slot.active
            )
            if (
                witness["absolute_quadratic_classifier_feasible"] is not True
                or compiled.charge != witness["absolute_quadratic_factored_products"]
                or compiled.polar_rank != witness["absolute_quadratic_polar_rank"]
                or len(compiled.polynomial.products) != witness["absolute_quadratic_expanded_products"]
            ):
                raise ValueError("The rebuilt quadratic does not match the reviewed coefficients and price")

            archived = _archived_quadratic(factor_by_slot[lane, index], compiled)
            archived_replay = _verify_encoded_pairs(archived, slot, pairs)
            programs = [
                (quadratic, {"polar_factor_verified": True, "archived_factor_and_tape": archived_replay})
            ]
            if index == 0:
                if set(witness["OR_physical_wires"]) != set(OR_WIRES) or any(b for b, _ in pairs.values()):
                    raise ValueError("OR5 requires the reviewed five coordinates and encoded-zero B")
                for measured in (False, True):
                    program = or5_orientation(measured=measured)
                    gates_key = "measured_gates" if measured else "coherent_gates"
                    if program.events != tuple(
                        GateEvent(op, tuple(wires)) for op, wires in or_certificate[gates_key]
                    ):
                        raise ValueError("Rebuilt OR5 tape differs from the archived physical recipe")
                    programs.append((program, verify_or5(program)))
            for program, extra in programs:
                circuits.append({"lane": lane, "slot": index, **program.record()})
                verification.append(
                    {
                        "lane": lane,
                        "slot": index,
                        "recipe": program.recipe,
                        "source_binding": slot.binding(),
                        **_verify_encoded_pairs(program, slot, pairs),
                        **extra,
                    }
                )
    return {
        "witness_sha256": expected_sha256,
        "factor_certificate_sha256": FACTOR_SHA256,
        "flag": FLAG,
        "old_cache": {"wire": FLAG, "must_drop_or_reprice": True, "lost_saving_per_slot_zero_visit": 2},
        "verification": verification,
        "circuits": tuple(circuits),
    }
