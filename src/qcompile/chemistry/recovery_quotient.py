"""Canonical clean-coordinate reduction for quadratic endpoint identities."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations
from math import comb

from .endpoint_frames import AffineFrame, FrameBuilder, FrameWires, column_relations, set_indices
from .endpoint_recovery import WordRecovery


def _xor_columns(mask: int, columns: Sequence[int]) -> int:
    value = 0
    for column in set_indices(mask):
        value ^= columns[column]
    return value


def ideal_dimension(width: int, rank: int) -> int:
    """Conditional size of the degree-two part of an independent affine ideal."""
    if not 0 <= rank <= width:
        raise ValueError("Invalid affine ideal dimensions")
    remaining = width - rank
    return rank + comb(width, 2) - comb(remaining, 2)


@dataclass(frozen=True)
class AffineReduction:
    """One invertible word chart, followed by restriction of proved-zero words."""

    frame: AffineFrame
    clean_equations: tuple[int, ...]
    address_equations: tuple[int, ...]

    @classmethod
    def from_support(
        cls,
        support: Sequence[tuple[int, int]],
        address_bits: int,
        word_bits: int,
        affine: Sequence[int],
        *,
        required_clean: int | None = None,
    ) -> "AffineReduction":
        if not support or address_bits < 0 or word_bits < 1:
            raise ValueError("An affine reduction needs nonempty support and a declared word domain")
        shift = address_bits + 1
        width = address_bits + word_bits
        if any(not 0 < equation < 1 << (width + 1) for equation in affine):
            raise ValueError("Invalid affine equation")
        _, dependent = column_relations(affine)
        if dependent:
            raise ValueError("Affine equations must be independent")
        if any(
            not 0 <= address < 1 << address_bits or not 0 <= word < 1 << word_bits
            for address, word in support
        ):
            raise ValueError("Support lies outside the declared affine domain")

        live = tuple(1 | address << 1 | word << shift for address, word in support)
        if any((row & equation).bit_count() & 1 for equation in affine for row in live):
            raise ValueError("An affine equation does not vanish over complete support")

        pivots: dict[int, int] = {}
        address_equations = []

        def append(equation: int) -> bool:
            while equation >> shift:
                pivot = equation.bit_length() - 1
                if pivot not in pivots:
                    pivots[pivot] = equation
                    return True
                equation ^= pivots[pivot]
            if equation:
                address_equations.append(equation)
            return False

        clean = tuple(equation for equation in affine if append(equation))
        if required_clean is not None and required_clean != len(clean):
            raise ValueError("Word coefficient rank does not support the claimed clean coordinates")
        constraints = tuple(address_equations)
        complement = tuple(1 << (shift + bit) for bit in range(word_bits))
        # A complement dependent on the word block needs no new word row.
        rows = [*clean, *(equation for equation in complement if append(equation))]
        mask = (1 << address_bits) - 1
        frame = AffineFrame(
            tuple(row >> shift for row in rows),
            tuple(row >> 1 & mask for row in rows),
            tuple(row & 1 for row in rows),
            address_bits,
            tuple(range(len(clean))),
        )
        return cls(frame, clean, constraints)

    @property
    def address_bits(self) -> int:
        return self.frame.address_bits

    @property
    def word_bits(self) -> int:
        return len(self.frame.word_rows)

    @cached_property
    def retained(self) -> tuple[int, ...]:
        clean = set(self.frame.clean_indices)
        return tuple(range(self.address_bits)) + tuple(
            self.address_bits + bit for bit in range(self.word_bits) if bit not in clean
        )

    @cached_property
    def clean_mask(self) -> int:
        return sum(1 << bit for bit in self.frame.clean_indices)

    def project(self, address: int, word: int) -> int:
        framed = self.frame.apply(address, word)
        if framed & self.clean_mask:
            raise ValueError("An endpoint is not clean in the frozen affine frame")
        return sum(
            (framed >> (bit - self.address_bits) & 1) << index
            for index, bit in enumerate(self.retained[self.address_bits :])
        )

    def framed_word(self, reduced_word: int) -> int:
        if not 0 <= reduced_word < 1 << (len(self.retained) - self.address_bits):
            raise ValueError("Word lies outside the reduced affine chart")
        return sum(
            (reduced_word >> index & 1) << (bit - self.address_bits)
            for index, bit in enumerate(self.retained[self.address_bits :])
        )

    def lift_direction(self, direction: int) -> int:
        if direction & ((1 << self.address_bits) - 1):
            raise ValueError("An affine recovery direction cannot change address")
        framed = self.framed_word(direction >> self.address_bits)
        return (
            self.frame.apply(0, framed, inverse=True) ^ self.frame.apply(0, 0, inverse=True)
        ) << self.address_bits

    @cached_property
    def inverse_forms(self) -> tuple[int, ...]:
        """Original coordinates as affine masks on the retained frame variables."""
        bias = self.frame.apply(0, 0, inverse=True) << self.address_bits
        forms = [bias >> bit & 1 for bit in range(self.address_bits + self.word_bits)]
        for index, framed_bit in enumerate(self.retained):
            address = 1 << framed_bit if framed_bit < self.address_bits else 0
            word = (1 << framed_bit) >> self.address_bits
            original = address | (self.frame.apply(address, word, inverse=True) << self.address_bits)
            for bit in set_indices(original ^ bias):
                forms[bit] |= 1 << (index + 1)
        return tuple(forms)

    @cached_property
    def reduced_pairs(self) -> tuple[tuple[int, int], ...]:
        return tuple(combinations(range(len(self.retained)), 2))

    @cached_property
    def monomial_transport(self) -> tuple[int, ...]:
        width = len(self.retained)
        pair_terms = {pair: 1 << (width + 1 + index) for index, pair in enumerate(self.reduced_pairs)}
        forms = tuple(tuple(set_indices(form)) for form in self.inverse_forms)

        def product(left: int, right: int) -> int:
            value = 0
            for first in forms[left]:
                for second in forms[right]:
                    low, high = min(first, second), max(first, second)
                    value ^= (1 << high) if low in (0, high) else pair_terms[low - 1, high - 1]
            return value

        return (
            1,
            *self.inverse_forms,
            *(product(left, right) for left, right in combinations(range(len(forms)), 2)),
        )

    def reduce(self, polynomial: int) -> int:
        if not 0 <= polynomial < 1 << len(self.monomial_transport):
            raise ValueError("Polynomial lies outside the reviewed monomial order")
        return _xor_columns(polynomial, self.monomial_transport)

    def record(self) -> dict:
        return {
            "address_bits": self.address_bits,
            "word_bits": self.word_bits,
            "word_rank": len(self.clean_equations),
            "retained": self.retained,
            "clean_indices": self.frame.clean_indices,
            "clean_equations": tuple(map(hex, self.clean_equations)),
            "address_equations": tuple(map(hex, self.address_equations)),
            "word_rows": tuple(map(hex, self.frame.word_rows)),
            "address_rows": tuple(map(hex, self.frame.address_rows)),
            "constants": self.frame.constants,
            "inverse_forms_restricted_to_retained": tuple(map(hex, self.inverse_forms)),
            "conditional_ideal_dimension": ideal_dimension(
                self.address_bits + self.word_bits, len(self.clean_equations)
            ),
        }

    @cached_property
    def frame_charges(self) -> dict[str, int]:
        """Count the gates passed to the existing unconditional frame emitter."""
        counts = {"x": 0, "cx": 0, "ccx": 0}

        class Counter:
            def x(self, target: int) -> None:
                counts["x"] += 1

            def cx(self, control: int, target: int) -> None:
                counts["cx"] += 1

            def ccx(self, left: int, right: int, target: int) -> None:
                counts["ccx"] += 1

        boundary = self.address_bits
        self.frame.emit(
            Counter(), FrameWires(tuple(range(boundary)), tuple(range(boundary, boundary + self.word_bits)))
        )
        return counts


@dataclass(frozen=True)
class FramedRecovery:
    """Compose the same address-preserving frame and retained recovery physically."""

    reduction: AffineReduction
    recovery: WordRecovery

    def __post_init__(self) -> None:
        if self.recovery.address_bits != self.reduction.address_bits or self.recovery.polynomial.width != len(
            self.reduction.retained
        ):
            raise ValueError("Recovery does not belong to the reduced affine chart")

    @property
    def target(self) -> int:
        return self.reduction.retained[self.recovery.target]

    @property
    def charge(self) -> int:
        return self.recovery.charge  # The unconditionally emitted affine frame uses only X/CX.

    def emit[W](self, builder: FrameBuilder[W], wires: FrameWires[W], *, inverse: bool = False) -> None:
        if (
            len(wires.addresses) != self.reduction.address_bits
            or len(wires.words) != self.reduction.word_bits
        ):
            raise ValueError("Physical wires differ from the frozen affine frame")
        reduced = FrameWires(
            wires.addresses,
            tuple(
                wires.words[bit - self.reduction.address_bits]
                for bit in self.reduction.retained[self.reduction.address_bits :]
            ),
        )
        if not inverse:
            self.reduction.frame.emit(builder, wires)
        self.recovery.emit(builder, reduced, inverse=inverse)
        if inverse:
            self.reduction.frame.emit(builder, wires, inverse=True)

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        if not 0 <= word < 1 << self.reduction.word_bits:
            raise ValueError("Word lies outside the affine frame")
        if inverse and word & self.reduction.clean_mask:
            raise ValueError("Existing affine leases must be clean at inverse entry")
        reduced = (
            self.reduction.project(address, word)
            if not inverse
            else sum(
                (word >> (bit - self.reduction.address_bits) & 1) << index
                for index, bit in enumerate(self.reduction.retained[self.reduction.address_bits :])
            )
        )
        recoded = self.recovery.apply(address, reduced, inverse=inverse)
        framed = self.reduction.framed_word(recoded)
        return self.reduction.frame.apply(address, framed, inverse=True) if inverse else framed
