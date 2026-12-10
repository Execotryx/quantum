"""Exact degree-two identities on paired ANGLE endpoint states."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import combinations
from time import monotonic

from .endpoint_frames import FrameBuilder, FrameWires, column_relations, set_indices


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
    affine_rank, _ = column_relations(iter(((1 << rows) - 1, *planes)))
    sampled = tuple(sum((plane >> row & 1) << index for index, row in enumerate(sample)) for plane in planes)
    columns = ((1 << rows) - 1, *planes, *(planes[left] & planes[right] for left, right in pairs))
    reduced = ((1 << len(sample)) - 1, *sampled, *(sampled[left] & sampled[right] for left, right in pairs))
    _, initial = column_relations(iter(reduced))
    _, exact = column_relations(_xor(mask, columns) for mask in initial)
    basis = tuple(_xor(mask, initial) for mask in exact)
    if any(_xor(mask, columns) for mask in basis):
        raise ValueError("Refined relation escaped the complete endpoint support")
    return RelationSpace(pairs, affine_rank, len(initial), basis)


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
        width = self.address_bits + self.word_bits
        if (
            self.address_bits < 0
            or self.word_bits < 1
            or not 0 < self.direction < (1 << width)
            or self.direction & ((1 << self.address_bits) - 1)
            or self.constant not in (0, 1)
            or not 0 <= self.linear < 1 << width
            or any(not 0 <= left < right < width for left, right in self.products)
            or len(set(self.products)) != len(self.products)
        ):
            raise ValueError("Invalid word-only recovery polynomial")
        derivative = self.linear & self.direction
        slope = 0
        constant = derivative.bit_count() & 1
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
    def charge(self) -> int:
        return sum(self.target not in pair for pair in self.products)

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        state = address | (word << self.address_bits)
        target = 1 << self.target
        if not inverse and state & target:
            state ^= self.direction ^ target
        live = state & ~target
        value = self.constant ^ ((live & self.linear).bit_count() & 1)
        for left, right in self.products:
            value ^= (live >> left) & (live >> right) & 1
        state ^= value << self.target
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
        if self.constant:
            builder.x(physical[pivot])
        for bit in set_indices(self.linear & ~(1 << pivot)):
            builder.cx(physical[bit], physical[pivot])
        for left, right in self.products:
            if pivot not in (left, right):
                builder.ccx(physical[left], physical[right], physical[pivot])
        if inverse:
            for other in targets:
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
    linear = (mask >> 1) & ((1 << width) - 1)
    products = tuple(pairs[index] for index in set_indices(mask >> (1 + width)))
    if not products:
        return None  # The affine frame already handles these relations.
    polar = [0] * width
    for left, right in products:
        polar[left] ^= 1 << right
        polar[right] ^= 1 << left
    # A direction already detected by any affine identity needs no nonlinear loan.
    for index, relation in enumerate(affine, start=width):
        for wire in set_indices(relation >> 1):
            polar[wire] |= 1 << index
    _, radical = column_relations(iter(polar[address_bits:]))
    witnesses = []
    for candidate in radical:
        direction = candidate << address_bits
        derivative = (linear & direction).bit_count() + sum(
            (direction >> left) & (direction >> right) & 1 for left, right in products
        )
        if derivative & 1:
            witnesses.append(WordRecovery(address_bits, word_bits, direction, mask & 1, linear, products))
    return min(
        witnesses, key=lambda item: (item.charge, item.direction.bit_count(), item.target), default=None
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
            found.sort(key=lambda result: (result.charge, result.direction.bit_count(), result.target))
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
