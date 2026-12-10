"""Stable endpoint cache schedules using Craig Gidney's temporary logical AND."""

import time
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from qcompile.io import identity

from .common_recovery import B128_WORDS, FOLDED_SELECTION
from .endpoint_composition import GateEvent, GateTape, bitplanes
from .endpoint_frames import column_relations, set_indices
from .writer_composition import PreparedSlot

CACHE_CAPACITIES = (0, 1, 2, 4, 8)
RAW_LIMIT = 4096
SINGLE_PRODUCT_LIMIT = 3072
ORIENTATION_FORMS = 32
ORIENTATION_ATTEMPTS = 256
OPCODE_ARITY = {"X": 1, "CX": 2, "CCX": 3, "INIT_AND": 3, "DEL_AND": 3}

type Terms = tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class Predicate:
    terms: Terms
    truth: int

    def __post_init__(self) -> None:
        if (
            self.truth < 0
            or len(set(self.terms)) != len(self.terms)
            or any(
                len(term) > 2 or len(set(term)) != len(term) or any(wire < 0 for wire in term)
                for term in self.terms
            )
        ):
            raise ValueError("Invalid endpoint predicate representation")

    @property
    def charge(self) -> int:
        products = sum(len(term) == 2 for term in self.terms)
        return 1 if self.measured_product else 2 * products

    @property
    def measured_product(self) -> bool:
        return len(self.terms) == 1 and len(self.terms[0]) == 2

    def record(self) -> dict:
        return {"terms": self.terms, "truth_sha256": identity(hex(self.truth)), "total_charge": self.charge}


@dataclass(frozen=True)
class PredicateSearch:
    predicates: tuple[Predicate, ...]
    attempted: dict[str, int]
    rejected: dict[str, int]


def writer_endpoints(prepared: PreparedSlot, width: int) -> tuple[tuple[int, ...], tuple[int, ...], int]:
    slot = prepared.slot
    raw_words = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    addresses = {
        address: sum((address >> bit & 1) << wire for bit, wire in enumerate(FOLDED_SELECTION))
        for address in slot.folded
    }

    def endpoint(address: int, endpoint_index: int) -> int:
        raw = raw_words[address][endpoint_index]
        encoded = prepared.encoding.apply(address, raw)
        return addresses[address] | sum(1 << B128_WORDS[bit] for bit in set_indices(encoded))

    start = tuple(endpoint(address, visit) for visit in (0, 1) for address in slot.folded)
    stop = tuple(endpoint(address, 1 - visit) for visit in (0, 1) for address in slot.folded)
    return tuple(bitplanes(start, width)), tuple(bitplanes(stop, width)), (1 << len(start)) - 1


def _function(terms: Terms, state: Sequence[int], ones: int) -> int:
    total = 0
    for term in terms:
        part = ones
        for wire in term:
            part &= state[wire]
        total ^= part
    return total


def stable_predicates(
    entry: Sequence[int],
    exit: Sequence[int],
    ones: int,
    selection: tuple[int, ...],
    active: tuple[int, ...],
    *,
    deadline: float,
) -> PredicateSearch:
    """Try a fixed affine/literal-product grammar on the ordered endpoint support."""
    truth: dict[int, Predicate] = {}
    representatives: dict[int, tuple[int, int]] = {}
    alternatives: list[Terms] = []
    attempted: dict[str, int] = {"affine": 0, "one_product": 0, "two_product": 0}
    rejected: dict[str, int] = {"unstable": 0, "trivial": 0, "duplicate": 0}

    def try_terms(terms: Terms, kind: str) -> int:
        if time.monotonic() > deadline:
            raise TimeoutError("endpoint predicate-extraction subcap")
        attempted[kind] += 1
        start = _function(terms, entry, ones)
        discrepancy = start ^ _function(terms, exit, ones)
        if discrepancy:
            rejected["unstable"] += 1
        elif start in (0, ones):
            rejected["trivial"] += 1
        else:
            candidate = Predicate(terms, start)
            existing = truth.get(start)
            if existing is not None:
                rejected["duplicate"] += 1
            if existing is None or (candidate.charge, candidate.terms) < (existing.charge, existing.terms):
                truth[start] = candidate
        return discrepancy

    _, basis = column_relations(entry[wire] ^ exit[wire] for wire in active)
    for wire in selection:
        try_terms(((wire,),), "affine")
    for mask in basis:
        try_terms(tuple((active[index],) for index in set_indices(mask)), "affine")

    for left, right in combinations((*selection, *active), 2):
        if attempted["one_product"] >= SINGLE_PRODUCT_LIMIT:
            break
        product = (min(left, right), max(left, right))
        discrepancy = try_terms((product,), "one_product")
        if discrepancy:
            prior = representatives.setdefault(discrepancy, product)
            if prior != product:
                alternatives.append(tuple(sorted((prior, product))))
    for terms in alternatives:
        if sum(attempted.values()) >= RAW_LIMIT:
            break
        try_terms(terms, "two_product")

    stable = sorted(truth.values(), key=lambda row: (identity(hex(row.truth)), row.charge, row.terms))
    return PredicateSearch(tuple(stable), attempted, rejected)


@dataclass(frozen=True)
class ProductInterval:
    creation: int
    repayment: int
    initial_factors: tuple[int, ...]
    final_factors: tuple[int, ...]
    truth: int


@dataclass(frozen=True)
class Trace:
    final: tuple[int, ...]
    matching_products: tuple[ProductInterval, ...]
    checked_repayments: int
    peak_products: int


def check_trace(events: Sequence[GateEvent], entry: Sequence[int], ones: int) -> Trace:
    """Replay ordered support and prove the known-product phase coefficient at each erasure."""
    state = list(entry)
    open_products: dict[int, tuple[int, tuple[int, ...], int]] = {}
    matching = []
    repayments = peak = 0
    for index, event in enumerate(events):
        wires = event.wires
        if (
            OPCODE_ARITY.get(event.operation) != len(wires)
            or len(set(wires)) != len(wires)
            or not all(0 <= wire < len(state) for wire in wires)
        ):
            raise ValueError(f"Unverified or aliased endpoint operation at {index}")
        factors, target = wires[:-1], wires[-1]
        update = ones
        for wire in factors:
            update &= state[wire]
        if event.operation == "INIT_AND":
            if state[target] or target in open_products:
                raise ValueError(f"Dirty product creation at {index}")
            open_products[target] = (index, factors, update)
            peak = max(peak, len(open_products))
        if event.operation == "DEL_AND":
            origin = open_products.pop(target, None)
            if origin is None or state[target] != update:
                raise ValueError(f"Invalid phase repayment operands at {index}")
            creation, initial_factors, initial = origin
            if initial == update:
                matching.append(ProductInterval(creation, index, initial_factors, factors, initial))
            repayments += 1
        state[target] ^= update
    if open_products:
        raise ValueError("An endpoint product still has a pending repayment at its public boundary")
    return Trace(tuple(state), tuple(matching), repayments, peak)


def _toggle(tape: GateTape, predicate: Predicate, target: int, *, inverse: bool) -> None:
    if predicate.measured_product:
        left, right = predicate.terms[0]
        (tape.del_and if inverse else tape.init_and)(left, right, target)
        return
    terms = reversed(predicate.terms) if inverse else iter(predicate.terms)
    for term in terms:
        if not term:
            tape.x(target)
        elif len(term) == 1:
            tape.cx(term[0], target)
        else:
            tape.ccx(term[0], term[1], target)


@dataclass(frozen=True)
class CachedWriter:
    events: tuple[GateEvent, ...]
    lifetimes: tuple[dict, ...]
    charge_saved: int
    replaced_products: int
    cache_charge: int
    checked_repayments: int
    peak_clean_work: int


def lower_stable_cache(
    events: tuple[GateEvent, ...],
    entry: Sequence[int],
    ones: int,
    allowed_work: tuple[int, ...],
    predicates: Sequence[Predicate],
    capacity: int,
) -> CachedWriter:
    """Keep profitable proved truth values on spare scratch for one complete writer."""
    if (
        capacity not in CACHE_CAPACITIES
        or len(set(allowed_work)) != len(allowed_work)
        or any(not 0 <= wire < len(entry) for wire in allowed_work)
    ):
        raise ValueError("Invalid endpoint cache recipe capacity or scratch ownership")
    trace = check_trace(events, entry, ones)
    touched = {wire for event in events for wire in event.wires}
    spare = tuple(wire for wire in allowed_work if wire not in touched)
    if len(spare) < capacity or any(entry[wire] or trace.final[wire] for wire in spare):
        raise ValueError("Endpoint cache does not have enough proved idle clean wires")
    by_truth: dict[int, list[ProductInterval]] = {}
    for interval in trace.matching_products:
        by_truth.setdefault(interval.truth, []).append(interval)

    # Each retained truth owns its exact original INIT_AND/DEL_AND pairs.
    ranked = []
    seen = set()
    for predicate in predicates:
        if predicate.truth in seen:
            raise ValueError("Endpoint compiler received duplicated predicate ownership")
        seen.add(predicate.truth)
        intervals = by_truth.get(predicate.truth, [])
        gain = len(intervals) - predicate.charge
        if gain > 0:
            ranked.append((-gain, identity(hex(predicate.truth)), predicate, intervals))
    ranked.sort(key=lambda row: row[:2])
    selected = ranked[:capacity]

    tape = GateTape()
    replacements = {}
    lifetimes = []
    for wire, (_, _, predicate, intervals) in zip(spare[:capacity], selected):
        if (
            any(operand in spare for term in predicate.terms for operand in term)
            or _function(predicate.terms, entry, ones) != predicate.truth
            or _function(predicate.terms, trace.final, ones) != predicate.truth
        ):
            raise ValueError("Cache preparation and repayment do not own the same endpoint truth")
        start = len(tape.events)
        _toggle(tape, predicate, wire, inverse=False)
        lifetimes.append(
            {
                "wire": wire,
                "owner": "slot_writer",
                "predicate": predicate.record(),
                "prepare": [start, len(tape.events)],
                "consumers": [],
                "substituted_intervals": [
                    {
                        "creation": interval.creation,
                        "repayment": interval.repayment,
                        "initial_factors": interval.initial_factors,
                        "final_factors": interval.final_factors,
                    }
                    for interval in intervals
                ],
            }
        )
        for interval in intervals:
            replacements[interval.creation] = replacements[interval.repayment] = (wire, lifetimes[-1])

    for index, event in enumerate(events):
        replacement = replacements.get(index)
        if replacement is None:
            tape.events.append(event)
            continue
        wire, ledger = replacement
        ledger["consumers"].append(len(tape.events))
        tape.cx(wire, event.wires[-1])

    for ledger, (_, _, predicate, _) in zip(reversed(lifetimes), reversed(selected), strict=True):
        start = len(tape.events)
        _toggle(tape, predicate, ledger["wire"], inverse=True)
        ledger["repay"] = [start, len(tape.events)]
        ledger["last_consumer"] = ledger["consumers"][-1]

    checked = check_trace(tape.events, entry, ones)
    if checked.final != trace.final:
        raise ValueError("Cached schedule changes a promised endpoint or fails public cleanup")
    gain = sum(event.charge for event in events) - sum(event.charge for event in tape.events)
    if gain != -sum(item[0] for item in selected):
        raise ValueError("Cache accounting does not match the emitted event ledger")
    return CachedWriter(
        tuple(tape.events),
        tuple(lifetimes),
        gain,
        len(replacements) // 2,
        sum(item[2].charge for item in selected),
        checked.checked_repayments,
        checked.peak_products + sum(not item[2].measured_product for item in selected),
    )


def _solve_truth(columns: Sequence[int], target: int) -> int | None:
    pivots: dict[int, tuple[int, int]] = {}
    for index, value in enumerate(columns):
        dependency = 1 << index
        while value:
            rank = value.bit_length() - 1
            previous = pivots.get(rank)
            if previous is None:
                pivots[rank] = (value, dependency)
                break
            value ^= previous[0]
            dependency ^= previous[1]
    answer = 0
    while target:
        previous = pivots.get(target.bit_length() - 1)
        if previous is None:
            return None
        target ^= previous[0]
        answer ^= previous[1]
    return answer


def orientation_screen(
    entry: Sequence[int],
    exit: Sequence[int],
    ones: int,
    selection: tuple[int, ...],
    active: tuple[int, ...],
) -> dict:
    """Derive a coherent orientation only in the registered affine and quadratic grammar."""
    count = ones.bit_length() // 2
    half = (1 << count) - 1
    if not count or ones != (1 << (2 * count)) - 1 or len(entry) != len(exit):
        raise ValueError("Orientation requires two full ordered visits")
    for wire in (*selection, *active):
        value = entry[wire]
        swapped = (value >> count) | ((value & half) << count)
        if swapped != exit[wire]:
            raise ValueError("Orientation endpoint alternatives disagree between visits")
    outputs = [entry[wire] ^ exit[wire] for wire in active]
    nonzero = 0
    for difference in outputs:
        nonzero |= difference
    terms: list[tuple[int, ...]] = [(wire,) for wire in active]
    mask = _solve_truth(outputs, nonzero)
    attempts = forms = 0
    method = "affine"
    if mask is None:
        method = "affine_plus_fixed_quadratic"
        seen = set(outputs)
        for pair in combinations((*selection, *active), 2):
            if attempts >= ORIENTATION_ATTEMPTS or forms >= ORIENTATION_FORMS:
                break
            if all(wire in selection for wire in pair):
                continue
            attempts += 1
            column = _function((pair,), entry, ones) ^ _function((pair,), exit, ones)
            if not column or column in seen:
                continue
            seen.add(column)
            terms.append(tuple(sorted(pair)))
            outputs.append(column)
            forms += 1
        mask = _solve_truth(outputs, nonzero)
    result = {
        "grammar": method,
        "affine_witness": method == "affine",
        "quadratic_attempts": attempts,
        "quadratic_forms": forms,
        "outcome": "no_orientation_witness" if mask is None else "unpriced_orientation_witness",
        "orientation_proved": mask is not None,
    }
    if mask is not None:
        form = tuple(terms[index] for index in set_indices(mask))
        value = _function(form, entry, ones)
        if value ^ _function(form, exit, ones) != nonzero:
            raise ValueError("Orientation form fails a paired endpoint")
        # The first visit is B. Its truth is the address-only offset; equal
        # endpoints are assigned orientation zero on either visit.
        result.update(
            terms=form,
            offset_before=hex(value & half),
            noncoincidence=hex(nonzero & half),
        )
    return result


def require_erasure_phase(known_words: Sequence[int], repaired_coefficients: Sequence[int]) -> None:
    """Cancel every measurement's phase, including relative signs across a spectator."""
    if not known_words or any(
        word < 0 or coefficient != word
        for word, coefficient in zip(known_words, repaired_coefficients, strict=True)
    ):
        raise ValueError("Measurement repair leaves an input- or outcome-dependent phase")
