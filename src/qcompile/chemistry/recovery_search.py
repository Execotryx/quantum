"""Bound and replay the deterministic search of canonical recovery classes."""

import json
import zlib
from base64 import b64decode, b64encode
from collections import deque
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from itertools import islice, zip_longest
from time import monotonic_ns
from typing import Any

from qcompile.io import canonical_json, identity

from .endpoint_frames import column_relations, set_indices
from .endpoint_recovery import RelationSpace, WordRecovery, recovery
from .recovery_quotient import AffineReduction, FramedRecovery

POLICY = "quotient-spread-pairs-v2"
COMPACT_POLICY = "quotient-interleaved-factored-v3"
POLICIES = (POLICY, COMPACT_POLICY)
HISTORICAL_POLICY = "short-singletons-then-gray-prefix-v1"
MAX_CCX = 12
COMPACT_ENCODING = "canonical-json-deflate-base64-v1"
MAX_DECODED_ATTEMPT = 128 << 10


@dataclass(frozen=True)
class SearchLimits:
    combos: int
    seconds: int
    ledger_bytes: int
    witnesses: int = 4

    def __post_init__(self) -> None:
        if any(type(value) is not int or value < 1 for value in asdict(self).values()):
            raise ValueError("Recovery limits must be positive integers")


def _spread_indices(size: int, count: int) -> Iterator[int]:
    """Visit endpoints and dyadic midpoints of the evenly sampled coordinates."""
    yield 0
    if count == 1:
        return
    yield size - 1
    pending = deque([(0, count - 1)])
    while pending:
        low, high = pending.popleft()
        mid = (low + high) // 2
        if low < mid:
            yield mid * (size - 1) // (count - 1)
            pending.extend(((low, mid), (mid, high)))


def _spread_masks(size: int, maximum: int, singletons: int) -> Iterator[int]:
    singles = (1 << index for index in _spread_indices(size, singletons))
    pairs = (
        (1 << first) | (1 << (first + gap))
        for gap in range(1, size)
        for first in _spread_indices(size - gap, min(size - gap, max(1, maximum - singletons)))
    )
    for pair, single in zip_longest(pairs, singles):
        for value in (pair, single):
            if value is not None:
                yield value


def combination_masks(size: int, maximum: int, *, policy: str = POLICY) -> Iterator[int]:
    """Exhaust small spaces; otherwise spread pairs across the entire ordered basis."""
    if size < 0 or maximum < 1 or policy not in POLICIES:
        raise ValueError("Invalid enumeration dimensions")
    if (1 << size) - 1 <= maximum:
        for index in range(1, 1 << size):
            yield index ^ (index >> 1)
        return
    seen = set()
    singletons = min(size, max(1, maximum // 2))
    leading = (
        _spread_masks(size, maximum, singletons)
        if policy == COMPACT_POLICY
        else _original_leading_masks(size, maximum, singletons)
    )
    for value in leading:
        seen.add(value)
        yield value
    for index in range(1, 1 << size):
        value = index ^ (index >> 1)
        if value not in seen:
            yield value


def _original_leading_masks(size: int, maximum: int, singletons: int) -> Iterator[int]:
    for position in range(singletons):
        yield 1 << (position * (size - 1) // max(1, singletons - 1))
    for gap in range(1, size):
        available = size - gap
        span = min(available, max(1, maximum - singletons))
        for index in range(span):
            first = index * (available - 1) // max(1, span - 1)
            yield (1 << first) | (1 << (first + gap))


def decode_compact_attempt(payload: str) -> dict:
    """Read an individual portable compressed attempt from a v3 slot ledger."""
    decoder = zlib.decompressobj()
    encoded = b64decode(payload, validate=True)
    raw = decoder.decompress(encoded, MAX_DECODED_ATTEMPT + 1)
    if len(raw) > MAX_DECODED_ATTEMPT or not decoder.eof or decoder.unused_data:
        raise ValueError("Compact attempt exceeds the row envelope or has trailing input")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("Compact attempt must be a JSON object")
    return result


def _xor(mask: int, values: Sequence[int]) -> int:
    result = 0
    for index in set_indices(mask):
        result ^= values[index]
    return result


@dataclass(frozen=True)
class QuotientBasis:
    ambient: tuple[int, ...]
    images: tuple[int, ...]
    order: tuple[int, ...]
    reduced_basis: tuple[int, ...]

    @classmethod
    def build(cls, space: RelationSpace, reduction: AffineReduction) -> "QuotientBasis":
        images = tuple(reduction.reduce(relation) for relation in space.basis)
        order = tuple(
            sorted(
                range(len(images)),
                key=lambda index: (
                    not images[index],
                    images[index].bit_count(),
                    space.basis[index].bit_count(),
                    space.basis[index],
                ),
            )
        )
        ambient = tuple(space.basis[index] for index in order)
        ordered_images = tuple(images[index] for index in order)
        _, relations = column_relations(ordered_images)
        dependent = {mask.bit_length() - 1 for mask in relations}
        return cls(
            ambient,
            ordered_images,
            order,
            tuple(column for index, column in enumerate(ordered_images) if index not in dependent),
        )

    def record(self, space: RelationSpace, reduction: AffineReduction) -> dict[str, Any]:
        return {
            "ambient_monomial_order": "constant, lanes in increasing bit order, lexicographic pairs",
            "ambient_pairs": space.pairs,
            "retained_pairs": reduction.reduced_pairs,
            "ordered_indices": self.order,
            "affine_basis": tuple(map(hex, space.affine_basis)),
            "sample_basis": tuple(map(hex, space.sample_basis)),
            "sample_dependent_columns": tuple(mask.bit_length() - 1 for mask in space.sample_basis),
            "residual_refinement_basis": tuple(map(hex, space.refinement_basis)),
            "residual_dependent_columns": tuple(mask.bit_length() - 1 for mask in space.refinement_basis),
            "ambient_basis": tuple(map(hex, space.basis)),
            "canonical_images_in_search_order": tuple(map(hex, self.images)),
            "reduced_basis": tuple(map(hex, self.reduced_basis)),
            "rank_after_restriction": len(self.reduced_basis),
            "affine_reduction": reduction.record(),
        }


class _AttemptLog:
    def __init__(self, basis: QuotientBasis, reduction: AffineReduction, limits: SearchLimits, policy: str):
        self.basis = basis
        self.reduction = reduction
        self.limits = limits
        self.compact = policy == COMPACT_POLICY
        self.rows: list[dict | str] = []
        self.counts: dict[str, int] = {
            "zero": 0,
            "duplicate": 0,
            "no_global_word_recovery": 0,
            "over_charge": 0,
            "admitted": 0,
        }
        self.canonical_seen: set[int] = set()
        self.witnesses: list[WordRecovery] = []
        self.recorded_bytes = 0
        self.combination_positions = 0

    def evaluate(self, combination: int) -> tuple[dict, int, WordRecovery | None]:
        reduced = _xor(combination, self.basis.images)
        row: dict[str, Any] = {
            "combination": hex(combination),
            "ambient": hex(_xor(combination, self.basis.ambient)),
            "canonical": hex(reduced),
        }
        if not reduced or reduced in self.canonical_seen:
            row["disposition"] = "zero" if not reduced else "duplicate"
            return row, reduced, None
        reduction = self.reduction
        witness = (
            recovery(
                reduced,
                reduction.address_bits,
                len(reduction.retained) - reduction.address_bits,
                reduction.reduced_pairs,
                reduction.address_equations,
            )
            if len(reduction.retained) > reduction.address_bits
            else None
        )
        if witness is None:
            row["disposition"] = "no_global_word_recovery"
        else:
            mapping = FramedRecovery(reduction, witness)
            row["disposition"] = "admitted" if mapping.charge <= MAX_CCX else "over_charge"
            row["witness"] = {
                "reduced_direction": hex(witness.direction),
                "ambient_tangent_direction": hex(reduction.lift_direction(witness.direction)),
                "physical_target": mapping.target,
                "polynomial": hex(reduced),
                "correction": witness.compiled.record(compact=self.compact),
                "direction_recode_cx": witness.direction.bit_count() - 1,
                "frame": reduction.frame_charges,
                "total_ccx": mapping.charge,
            }
        return row, reduced, witness

    def encode(self, row: dict) -> dict | str:
        if not self.compact:
            return row
        raw = json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        if len(raw) > MAX_DECODED_ATTEMPT:
            raise ValueError("Compact attempt exceeds the fixed complete-row envelope")
        return b64encode(zlib.compress(raw, 1)).decode("ascii")

    def add(
        self, combination: int, result: tuple[dict, int, WordRecovery | None], encoded: dict | str
    ) -> bool:
        row, reduced, witness = result
        price = len(canonical_json(encoded))
        if self.recorded_bytes + price > self.limits.ledger_bytes:
            return False
        self.recorded_bytes += price
        self.rows.append(encoded)
        if combination.bit_count() > 1:
            self.combination_positions |= combination
        self.counts[row["disposition"]] += 1
        if reduced:
            self.canonical_seen.add(reduced)
        if witness is not None and row["disposition"] == "admitted":
            self.witnesses.append(witness)
            self.witnesses.sort(key=lambda proof: proof.rank_key)
            del self.witnesses[self.limits.witnesses :]
        return True

    def summary(self, reason: str, elapsed_ns: int) -> dict:
        return {
            **({"attempt_encoding": COMPACT_ENCODING} if self.compact else {}),
            "stop_reason": reason,
            "elapsed_ns": elapsed_ns,
            "recorded_attempt_bytes": self.recorded_bytes,
            "attempted": len(self.rows),
            "dispositions": self.counts.copy(),
            "distinct_nonzero_classes": len(self.canonical_seen),
            "combination_basis_positions": tuple(set_indices(self.combination_positions)),
            "outcome": (
                "budget_limited" if reason != "exhausted" else ("completed" if self.witnesses else "rejected")
            ),
        }


def search(
    basis: QuotientBasis,
    reduction: AffineReduction,
    limits: SearchLimits,
    *,
    started: int | None = None,
    policy: str = POLICY,
) -> tuple[dict, tuple[WordRecovery, ...]]:
    if started is None:
        started = monotonic_ns()
    log = _AttemptLog(basis, reduction, limits, policy)
    reason = "exhausted"
    masks = combination_masks(len(basis.ambient), limits.combos, policy=policy)
    for combination in islice(masks, limits.combos + 1):
        if len(log.rows) == limits.combos:
            reason = "combination_limit"
            break
        if monotonic_ns() - started >= limits.seconds * 1_000_000_000:
            reason = "time_limit"
            break
        attempt = log.evaluate(combination)
        if not log.add(combination, attempt, log.encode(attempt[0])):
            reason = "recording_limit"
            break
    return {**log.summary(reason, monotonic_ns() - started), "attempts": log.rows}, tuple(log.witnesses)


def replay(
    basis: QuotientBasis,
    reduction: AffineReduction,
    limits: SearchLimits,
    record: dict,
    *,
    policy: str = POLICY,
) -> tuple[WordRecovery, ...]:
    """Independently replay masks, transitions, emitted prices and the claimed stop."""
    log = _AttemptLog(basis, reduction, limits, policy)
    masks = combination_masks(len(basis.ambient), limits.combos, policy=policy)
    rows = record["attempts"]
    if not isinstance(rows, list) or len(rows) > limits.combos:
        raise ValueError("Invalid attempted ledger size")
    for row in rows:
        choice = next(masks, None)
        if choice is None:
            raise ValueError("Attempt follows an exhausted enumeration")
        observed = log.evaluate(choice)
        expected = log.encode(observed[0])
        if (row != expected if isinstance(row, str) else identity(row) != identity(expected)) or not log.add(
            choice, observed, expected
        ):
            raise ValueError("Attempted mask, class, disposition, or emitted schedule differs from replay")
    following = next(masks, None)
    reason = record["stop_reason"]
    elapsed = record["elapsed_ns"]
    if type(elapsed) is not int or elapsed < 0:
        raise ValueError("Invalid elapsed search time")
    if following is None:
        expected = "exhausted"
    elif len(log.rows) == limits.combos:
        expected = "combination_limit"
    elif reason == "time_limit" and elapsed >= limits.seconds * 1_000_000_000:
        expected = "time_limit"
    else:
        next_entry = log.evaluate(following)[0]
        if log.recorded_bytes + len(canonical_json(log.encode(next_entry))) <= limits.ledger_bytes:
            raise ValueError("Claimed stop leaves an admissible unrecorded attempt")
        expected = "recording_limit"
    if identity(record) != identity({**log.summary(expected, elapsed), "attempts": log.rows}):
        raise ValueError("Attempt counts, resource stop or completeness claim differs from replay")
    return tuple(log.witnesses)
