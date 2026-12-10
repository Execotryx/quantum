"""Exact degree-two identities on paired ANGLE endpoint states."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations
from time import monotonic

from .endpoint_frames import FrameBuilder, FrameWires, column_relations, set_indices
from .quadratic_compiler import BooleanQuadratic, CompiledQuadratic, compile_correction


def _xor(mask: int, columns: Sequence[int]) -> int:
    value = 0
    for index in set_indices(mask):
        value ^= columns[index]
    return value


@dataclass(frozen=True)
class RelationSpace:
    pairs: tuple[tuple[int, int], ...]
    affine_rank: int
    sampled_nullity: int
    basis: tuple[int, ...]
    affine_basis: tuple[int, ...] = ()
    sample_basis: tuple[int, ...] = ()
    refinement_basis: tuple[int, ...] = ()


def quadratic_relations(planes: Sequence[int], rows: int, sample: Sequence[int]) -> RelationSpace:
    """Refine the entire sample nullspace with the zero kernel of its full residuals."""
    if (
        rows < 1
        or not planes
        or not sample
        or len(set(sample)) != len(sample)
        or any(not 0 <= index < rows for index in sample)
        or any(not 0 <= plane < 1 << rows for plane in planes)
    ):
        raise ValueError("Invalid Boolean support or discovery panel")
    pairs = tuple(combinations(range(len(planes)), 2))
    affine_rank, affine = column_relations(((1 << rows) - 1, *planes))
    sampled = tuple(sum((plane >> row & 1) << index for index, row in enumerate(sample)) for plane in planes)
    columns = ((1 << rows) - 1, *planes, *(planes[left] & planes[right] for left, right in pairs))
    reduced = ((1 << len(sample)) - 1, *sampled, *(sampled[left] & sampled[right] for left, right in pairs))
    _, initial = column_relations(iter(reduced))
    _, exact = column_relations(_xor(mask, columns) for mask in initial)
    basis = tuple(_xor(mask, initial) for mask in exact)
    if any(_xor(mask, columns) for mask in basis):
        raise ValueError("Refined relation escaped the complete endpoint support")
    return RelationSpace(pairs, affine_rank, len(initial), basis, tuple(affine), tuple(initial), tuple(exact))


@dataclass(frozen=True)
class WordRecovery:
    """A word-only unit derivative and its reversible shear into one clean bit."""

    address_bits: int
    word_bits: int
    direction: int
    constant: int
    linear: int
    products: tuple[tuple[int, int], ...]

    def __post_init__(self) -> None:
        if (
            type(self.address_bits) is not int
            or type(self.word_bits) is not int
            or type(self.direction) is not int
            or self.address_bits < 0
            or self.word_bits < 1
            or not 0 < self.direction < (1 << (self.address_bits + self.word_bits))
            or self.direction & ((1 << self.address_bits) - 1)
        ):
            raise ValueError("Invalid word-only recovery direction")
        _ = self.polynomial
        slope = 0
        constant = (self.linear & self.direction).bit_count() & 1
        for left, right in self.products:
            dl, dr = self.direction >> left & 1, self.direction >> right & 1
            slope ^= (dl << right) ^ (dr << left)
            constant ^= dl & dr
        if slope or constant != 1:
            raise ValueError("Recovery does not have a constant unit derivative")

    @property
    def target(self) -> int:
        return (self.direction & -self.direction).bit_length() - 1

    @property
    def word_target(self) -> int:
        return self.target - self.address_bits

    @cached_property
    def polynomial(self) -> BooleanQuadratic:
        return BooleanQuadratic(self.address_bits + self.word_bits, self.constant, self.linear, self.products)

    @cached_property
    def compiled(self) -> CompiledQuadratic:
        pivot = self.target
        correction = BooleanQuadratic(
            self.polynomial.width,
            self.constant,
            self.linear & ~(1 << pivot),
            tuple(pair for pair in self.products if pivot not in pair),
        )
        return compile_correction(correction, pivot)

    @property
    def charge(self) -> int:
        return self.compiled.charge

    @property
    def rank_key(self) -> tuple[int, int, int, int]:
        clear_cost = sum(self.compiled.gate_counts) + self.direction.bit_count() - 1
        return self.charge, clear_cost, self.target, self.direction

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        if not 0 <= address < 1 << self.address_bits or not 0 <= word < 1 << self.word_bits:
            raise ValueError("Address or word is outside the recovery domain")
        state = address | (word << self.address_bits)
        target = 1 << self.target
        if not inverse and state & target:
            state ^= self.direction ^ target
        state = self.compiled.apply(state)
        if inverse and state & target:
            state ^= self.direction ^ target
        return state >> self.address_bits

    def emit[W](self, builder: FrameBuilder[W], wires: FrameWires[W], *, inverse: bool = False) -> None:
        if len(wires.addresses) != self.address_bits or len(wires.words) != self.word_bits:
            raise ValueError("Physical wire map does not match the recovery proof")
        physical = wires.addresses + wires.words
        pivot = self.target
        targets = tuple(set_indices(self.direction ^ (1 << pivot)))
        if not inverse:
            for other in targets:
                builder.cx(physical[pivot], physical[other])
        self.compiled.emit(builder, physical, inverse=inverse)
        if inverse:
            for other in reversed(targets):
                builder.cx(physical[pivot], physical[other])


def recovery(
    mask: int,
    address_bits: int,
    word_bits: int,
    pairs: tuple[tuple[int, int], ...],
    affine: Sequence[int] = (),
) -> WordRecovery | None:
    """Solve for a radical direction with fixed address bits and unit derivative."""
    width = address_bits + word_bits
    if type(mask) is not int or not 0 <= mask < 1 << (1 + width + len(pairs)):
        raise ValueError("Recovery relation is outside the declared monomial order")
    linear = (mask >> 1) & ((1 << width) - 1)
    products = tuple(pairs[index] for index in set_indices(mask >> (1 + width)))
    return polynomial_recovery(BooleanQuadratic(width, mask & 1, linear, products), address_bits, affine)


def polynomial_recovery(
    polynomial: BooleanQuadratic, address_bits: int, affine: Sequence[int] = ()
) -> WordRecovery | None:
    width = polynomial.width
    if not 0 <= address_bits < width:
        raise ValueError("Invalid address/word partition")
    if not polynomial.products:
        return None  # The affine frame already handles these relations.
    polar = polynomial.polar_rows()
    # A direction already detected by any affine identity needs no nonlinear loan.
    for index, relation in enumerate(affine, start=width):
        if not 0 <= relation < 1 << (width + 1):
            raise ValueError("Affine equation is outside the declared domain")
        for wire in set_indices(relation >> 1):
            polar[wire] |= 1 << index
    _, radical = column_relations(iter(polar[address_bits:]))
    directions = {}
    for candidate in radical:
        direction = candidate << address_bits
        if polynomial.evaluate(direction) != polynomial.constant:
            pivot = direction & -direction
            previous = directions.get(pivot)
            if previous is None or (direction.bit_count(), direction) < (previous.bit_count(), previous):
                directions[pivot] = direction
    # Directions with the same pivot share one staged polynomial and differ only by CX recoding.
    return min(
        (
            WordRecovery(
                address_bits,
                width - address_bits,
                direction,
                polynomial.constant,
                polynomial.linear,
                polynomial.products,
            )
            for direction in directions.values()
        ),
        key=lambda item: item.rank_key,
        default=None,
    )


def screen_recovery(
    space: RelationSpace,
    address_bits: int,
    word_bits: int,
    maximum: int,
    seconds: float,
    *,
    affine: Sequence[int] = (),
    admit: Callable[[WordRecovery], bool] | None = None,
) -> tuple[int, bool, list[WordRecovery]]:
    """Try short basis relations first, then Gray-order combinations within a frozen cap."""
    if maximum < 1 or seconds <= 0:
        raise ValueError("Recovery search requires positive caps")
    stop = monotonic() + seconds
    basis = sorted(space.basis, key=lambda mask: (mask.bit_count(), mask))
    count = 0
    found = []

    def check(mask: int) -> bool:
        nonlocal count
        if count == maximum or monotonic() >= stop:
            return False
        count += 1
        result = recovery(mask, address_bits, word_bits, space.pairs, affine)
        if result is not None and (admit is None or admit(result)):
            found.append(result)
            found.sort(key=lambda result: result.rank_key)
            del found[4:]
        return True

    basis_count = min(len(basis), maximum // 2 or 1) if (1 << len(basis)) - 1 > maximum else len(basis)
    for mask in basis[:basis_count]:
        if not check(mask):
            return count, True, found
    value = previous = 0
    for step in range(1, 1 << len(basis)):
        gray = step ^ (step >> 1)
        value ^= basis[(gray ^ previous).bit_length() - 1]
        previous = gray
        already_tried = gray.bit_count() == 1 and gray.bit_length() <= basis_count
        if not already_tried and not check(value):
            return count, True, found
    return count, False, found


def projection_is_injective(states: Sequence[tuple[int, int]], omitted: int) -> bool:
    """Reject distinct endpoints that collide after deleting all proposed coordinates."""
    retained: dict[tuple[int, int], int] = {}
    for address, word in states:
        key = (address, word & ~omitted)
        if retained.setdefault(key, word) != word:
            return False
    return True
