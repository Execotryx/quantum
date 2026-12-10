"""Exact centered ANGLE tensors, shared dyads, and algebraic completion recipes."""

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from functools import cached_property
from itertools import combinations, islice, product
from typing import Literal

from qcompile.io import identity

from .block_bilinear import HIGH_ROWS, LOW_ROWS, coefficient_planes
from .endpoint_frames import column_relations, set_indices
from .writer_bounds import COMPLETE_BANKS
from .writer_tensor_bounds import TensorInputs, partition

type Slices = tuple[tuple[int, ...], ...]
type Recipe = Literal["independent_slices", "coalesced_slices", "canonical_triples"]

PAIR_LIMIT = 32
DIRECTION_LIMIT = 16
PERTURBATION_LIMIT = 64
PROBE_SECONDS = 60
ZERO_SLICE = (0,) * (LOW_ROWS - 1)
ZERO_SLICES = (ZERO_SLICE,) * HIGH_ROWS


@dataclass(frozen=True)
class GlobalTerm:
    """Bit m-1 selects low monomial m; bit h selects high bank h."""

    low_form: int
    high_truth: int
    output_direction: int

    def __post_init__(self) -> None:
        if (
            type(self.low_form) is not int
            or type(self.high_truth) is not int
            or type(self.output_direction) is not int
            or not 0 < self.low_form < 1 << (LOW_ROWS - 1)
            or not 0 < self.high_truth < 1 << HIGH_ROWS
            or self.high_truth & 1
            or self.output_direction < 1
        ):
            raise ValueError("Invalid centered global mixed term")

    @property
    def low_masks(self) -> tuple[int, ...]:
        return tuple(index + 1 for index in set_indices(self.low_form))


def _check_slices(slices: Slices, output_limit: int) -> None:
    if (
        len(slices) != HIGH_ROWS
        or slices[0] != ZERO_SLICE
        or any(len(row) != LOW_ROWS - 1 for row in slices)
        or any(type(word) is not int or not 0 <= word < output_limit for row in slices for word in row)
    ):
        raise ValueError("Invalid mixed tensor slice inventory or nonzero center bank")


@dataclass(frozen=True)
class GlobalTensor:
    source: TensorInputs
    pure_high: tuple[int, ...]
    pure_low: tuple[int, ...]
    slices: Slices

    def __post_init__(self) -> None:
        self.source.matrix_words("zero_extension")
        limit = 1 << len(self.source.outputs)
        if (
            len(self.pure_high) != HIGH_ROWS
            or len(self.pure_low) != LOW_ROWS - 1
            or any(
                type(word) is not int or not 0 <= word < limit for word in (*self.pure_high, *self.pure_low)
            )
        ):
            raise ValueError("Invalid pure-high or pure-low component")
        _check_slices(self.slices, limit)

    @classmethod
    def from_input(cls, source: TensorInputs) -> "GlobalTensor":
        words = source.matrix_words("zero_extension")
        planes = coefficient_planes(dict(enumerate(words)))
        pure_low = tuple(row[0] for row in planes[1:])
        slices = tuple(tuple(row[high] ^ row[0] for row in planes[1:]) for high in range(HIGH_ROWS))
        tensor = cls(source, planes[0], pure_low, slices)
        if reconstruct_words(tensor) != words:
            raise ValueError("Centered ANGLE tensor does not reconstruct the source")
        return tensor

    def record(self) -> dict:
        return {
            "schema": "angle-global-anf-tensor-v1",
            "extension": "zero_outside_folded_support",
            "source": asdict(self.source),
            "pure_high": self.pure_high,
            "pure_low": self.pure_low,
            "centered_slices": self.slices,
        }

    @cached_property
    def sha256(self) -> str:
        return identity(self.record())

    @cached_property
    def active_low_masks(self) -> tuple[int, ...]:
        return tuple(
            i + 1 for i, pure in enumerate(self.pure_low) if pure or any(row[i] for row in self.slices)
        )


def reconstruct_words(
    tensor: GlobalTensor, *, slices: Slices | None = None, terms: Sequence[GlobalTerm] = ()
) -> tuple[int, ...]:
    """Add pure components, residual and separated terms, then evaluate all words."""
    residual = tensor.slices if slices is None else slices
    output_limit = 1 << len(tensor.source.outputs)
    _check_slices(residual, output_limit)
    coefficients = [
        [tensor.pure_high[bank], *(pure ^ word for pure, word in zip(tensor.pure_low, row, strict=True))]
        for bank, row in enumerate(residual)
    ]
    for term in terms:
        if term.output_direction >= output_limit:
            raise ValueError("Global term does not fit physical output order")
        for bank in set_indices(term.high_truth):
            for mask in term.low_masks:
                coefficients[bank][mask] ^= term.output_direction
    values = []
    for bank in coefficients:
        for low in range(LOW_ROWS):
            word = 0
            subset = low
            while True:
                word ^= bank[subset]
                if subset == 0:
                    break
                subset = (subset - 1) & low
            values.append(word)
    return tuple(values)


def _combine(rows: Sequence[int], coordinates: int) -> int:
    if not 0 <= coordinates < 1 << len(rows):
        raise ValueError("Coordinates lie outside the supplied basis")
    result = 0
    for position in set_indices(coordinates):
        result ^= rows[position]
    return result


@dataclass(frozen=True)
class _Echelon:
    pivots: dict[int, tuple[int, int]]
    kernel: tuple[int, ...]

    @classmethod
    def build(cls, rows: Sequence[int]) -> "_Echelon":
        pivots: dict[int, tuple[int, int]] = {}
        kernel = []
        for i, value in enumerate(rows):
            coordinates = 1 << i
            while value:
                lead = value.bit_length() - 1
                if lead not in pivots:
                    pivots[lead] = (value, coordinates)
                    break
                row, prior = pivots[lead]
                value ^= row
                coordinates ^= prior
            else:
                kernel.append(coordinates)
        return cls(pivots, tuple(kernel))

    def solve(self, value: int) -> int | None:
        coordinates = 0
        while value:
            lead = value.bit_length() - 1
            if lead not in self.pivots:
                return None
            row, prior = self.pivots[lead]
            value ^= row
            coordinates ^= prior
        return coordinates

    def ordered_basis(self) -> tuple[int, ...]:
        return tuple(self.pivots[pivot][0] for pivot in sorted(self.pivots))


def _intersection(left: tuple[int, ...], right: tuple[int, ...]) -> tuple[int, ...]:
    _, relations = column_relations(left + right)
    mask = (1 << len(left)) - 1
    return _Echelon.build(tuple(_combine(left, vector & mask) for vector in relations)).ordered_basis()


def _columns(rows: Sequence[int], width: int) -> tuple[int, ...]:
    result = [0] * width
    for index, value in enumerate(rows):
        for bit in set_indices(value):
            result[bit] |= 1 << index
    return tuple(result)


@dataclass(frozen=True)
class SliceEvidence:
    row_coordinates: int
    column_coordinates: int


@dataclass(frozen=True)
class SharedDyad:
    tensor_sha256: str
    banks: tuple[int, int]
    term: GlobalTerm
    slice_evidence: tuple[SliceEvidence, SliceEvidence]

    def record(self) -> dict:
        return {
            "schema": "angle-global-shared-dyad-v1",
            **asdict(self),
            "low_masks": self.term.low_masks,
        }


def crossed_blocks(tensor: GlobalTensor, term: GlobalTerm) -> dict[str, tuple[int, ...]]:
    support = set(term.low_masks)
    if not support <= set(tensor.active_low_masks):
        raise ValueError("Global low form reaches outside the frozen natural-mask inventory")
    return {
        f"{capacity}-{order}": tuple(
            i
            for i, block in enumerate(partition(tensor.active_low_masks, capacity, order))
            if not support.isdisjoint(block)
        )
        for capacity, order in product((7, 8), ("mask", "degree"))
    }


def verify_shared_dyad(tensor: GlobalTensor, witness: SharedDyad) -> Slices:
    """Verify membership, solution invariance, direct rank drops and exact full table."""
    width = len(tensor.source.outputs)
    a, b = witness.banks
    term = witness.term
    if (
        witness.tensor_sha256 != tensor.sha256
        or not 1 <= a < b < COMPLETE_BANKS
        or term.high_truth != (1 << a) | (1 << b)
        or not 0 < term.output_direction < 1 << width
    ):
        raise ValueError("Shared dyad does not bind the centered tensor and selected legal banks")
    residual = list(tensor.slices)
    for bank, evidence in zip(witness.banks, witness.slice_evidence, strict=True):
        rows = tensor.slices[bank]
        columns = _columns(rows, width)
        if (
            _combine(rows, evidence.row_coordinates) != term.output_direction
            or _combine(columns, evidence.column_coordinates) != term.low_form
            or (term.low_form & evidence.row_coordinates).bit_count() % 2 != 1
        ):
            raise ValueError("Shared dyad failed row/column membership or its scalar condition")
        _, kernel = column_relations(rows)
        if any((term.low_form & relation).bit_count() % 2 for relation in kernel):
            raise ValueError("Scalar condition is not invariant over alternate row witnesses")
        changed = tuple(
            row ^ (term.output_direction if term.low_form >> i & 1 else 0) for i, row in enumerate(rows)
        )
        before, _ = column_relations(columns)
        after, _ = column_relations(_columns(changed, width))
        if before != after + 1:
            raise ValueError("Shared dyad did not directly reduce slice rank by one")
        residual[bank] = changed
    result = tuple(residual)
    if reconstruct_words(tensor, slices=result, terms=(term,)) != tensor.source.words:
        raise ValueError("Shared dyad and pure components do not reconstruct every source word")
    return result


@dataclass(frozen=True)
class ProbeResult:
    witness: SharedDyad | None
    pairs_examined: int
    directions_examined: int
    attempts: int
    disposition: str


def _probe_pairs() -> tuple[tuple[int, int], ...]:
    legal = combinations(range(1, COMPLETE_BANKS), 2)
    return tuple(islice((pair for pair in legal if (pair[0] ^ pair[1]).bit_count() == 1), PAIR_LIMIT))


def probe_shared_dyad(
    tensor: GlobalTensor,
    *,
    record_attempt: Callable[[dict], None],
    begin_attempt: Callable[[dict], None] | None = None,
) -> ProbeResult:
    """Try the registered neighbor pairs and deterministic kernel spokes, stopping at first witness."""
    pairs_examined = directions_examined = attempts = 0
    width = len(tensor.source.outputs)
    for a, b in _probe_pairs():
        pairs_examined += 1
        left, right = tensor.slices[a], tensor.slices[b]
        left_cols, right_cols = _columns(left, width), _columns(right, width)
        left_rows_solve, right_rows_solve = _Echelon.build(left), _Echelon.build(right)
        left_cols_solve, right_cols_solve = _Echelon.build(left_cols), _Echelon.build(right_cols)
        low_basis = _intersection(left_cols, right_cols)
        high_truth = (1 << a) | (1 << b)
        for direction in _intersection(left, right)[:DIRECTION_LIMIT]:
            directions_examined += 1
            wa, wb = left_rows_solve.solve(direction), right_rows_solve.solve(direction)
            if wa is None or wb is None:
                raise ValueError("Row intersection failed its own membership check")
            equations = tuple(
                ((wa & low).bit_count() % 2) | (((wb & low).bit_count() % 2) << 1) for low in low_basis
            )
            solve = _Echelon.build(equations)
            coordinates = solve.solve(3)
            detail = {
                "banks": (a, b),
                "pairs_examined": pairs_examined,
                "directions_examined": directions_examined,
                "output_direction": hex(direction),
            }
            if coordinates is None:
                attempts += 1
                observation = {**detail, "attempt": attempts}
                if begin_attempt is not None:
                    begin_attempt(observation)
                record_attempt({**observation, "outcome": "inconsistent_scalar_conditions"})
                continue
            seen = set()
            for tweak_index, tweak in enumerate((0, *solve.kernel)[:PERTURBATION_LIMIT]):
                attempts += 1
                observation = {**detail, "attempt": attempts, "perturbation": tweak_index}
                if begin_attempt is not None:
                    begin_attempt(observation)
                low = _combine(low_basis, coordinates ^ tweak)
                observation["low_form"] = hex(low)
                if low in seen:
                    record_attempt({**observation, "outcome": "duplicate_low_form"})
                    continue
                seen.add(low)
                term = GlobalTerm(low, high_truth, direction)
                if any(len(blocks) < 2 for blocks in crossed_blocks(tensor, term).values()):
                    record_attempt({**observation, "outcome": "does_not_cross_all_frozen_partitions"})
                    continue
                ca, cb = left_cols_solve.solve(low), right_cols_solve.solve(low)
                if ca is None or cb is None:
                    raise ValueError("Column intersection failed its own membership check")
                witness = SharedDyad(
                    tensor.sha256, (a, b), term, (SliceEvidence(wa, ca), SliceEvidence(wb, cb))
                )
                try:
                    verify_shared_dyad(tensor, witness)
                except ValueError as error:
                    record_attempt({**observation, "outcome": "invalid_witness", "reason": str(error)})
                    continue
                record_attempt({**observation, "outcome": "first_verified_witness"})
                return ProbeResult(
                    witness, pairs_examined, directions_examined, attempts, "first_verified_witness"
                )
    return ProbeResult(None, pairs_examined, directions_examined, attempts, "heuristic_probe_exhausted")


@dataclass(frozen=True)
class Completion:
    recipe: Recipe
    tensor_sha256: str
    residual_sha256: str
    terms: tuple[GlobalTerm, ...]

    @property
    def mixed_terms(self) -> int:
        return len(self.terms)

    def record(self) -> dict:
        return {
            "schema": "angle-global-algebraic-completion-v1",
            **asdict(self),
            "mixed_terms": self.mixed_terms,
        }

    @cached_property
    def sha256(self) -> str:
        return identity(self.record())


def _slice_terms(rows: tuple[int, ...], high: int) -> tuple[GlobalTerm, ...]:
    directions = _Echelon.build(rows).ordered_basis()
    solve = _Echelon.build(directions)
    low_forms = [0] * len(directions)
    for i, row in enumerate(rows):
        coordinate = solve.solve(row)
        if coordinate is None:
            raise ValueError("Slice factorization lost a source row")
        for basis in set_indices(coordinate):
            low_forms[basis] |= 1 << i
    return tuple(
        GlobalTerm(low, high, direction) for low, direction in zip(low_forms, directions, strict=True)
    )


def complete_tensor(tensor: GlobalTensor, recipe: Recipe, witness: SharedDyad | None = None) -> Completion:
    """Materialize and check algebraic terms; never emit the residual circuit."""
    if recipe not in {"independent_slices", "coalesced_slices", "canonical_triples"}:
        raise ValueError("Unknown global completion recipe")
    residual = tensor.slices if witness is None else verify_shared_dyad(tensor, witness)
    entries = [(rows, 1 << bank) for bank, rows in enumerate(residual) if rows != ZERO_SLICE]
    if recipe != "independent_slices":
        exact_classes: dict[tuple[int, ...], int] = {}
        for rows, high in entries:
            exact_classes[rows] = exact_classes.get(rows, 0) | high
        entries = list(exact_classes.items())
    terms = [term for rows, high in entries for term in _slice_terms(rows, high)]
    if witness is not None:
        terms.insert(0, witness.term)
    if recipe == "canonical_triples":
        factors: dict[tuple[int, int], int] = {}
        for term in terms:
            key = (term.low_form, term.output_direction)
            factors[key] = factors.get(key, 0) ^ term.high_truth
        terms = [
            GlobalTerm(low, high, direction) for (low, direction), high in sorted(factors.items()) if high
        ]
    completion = Completion(recipe, tensor.sha256, identity(residual), tuple(terms))
    if reconstruct_words(tensor, slices=ZERO_SLICES, terms=completion.terms) != tensor.source.words:
        raise ValueError("Completion and pure components did not reconstruct all source words")
    return completion
