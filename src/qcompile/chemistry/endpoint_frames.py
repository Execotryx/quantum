"""Derive and emit reversible affine word frames shared by both ANGLE endpoints."""

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import chain
from typing import Protocol, TypeVar

Wire = TypeVar("Wire")
InputWire = TypeVar("InputWire", contravariant=True)


class FrameBuilder(Protocol[InputWire]):
    def x(self, target: InputWire) -> None: ...
    def cx(self, control: InputWire, target: InputWire) -> None: ...
    def ccx(self, left: InputWire, right: InputWire, target: InputWire) -> None: ...


@dataclass(frozen=True)
class FrameWires[Wire]:
    """Physical wires in the little-endian order used by the affine masks."""

    addresses: tuple[Wire, ...]
    words: tuple[Wire, ...]

    def __post_init__(self) -> None:
        wires = self.addresses + self.words
        if any(wire in wires[:i] for i, wire in enumerate(wires)):
            raise ValueError("An endpoint frame cannot alias physical address or word wires")


@dataclass(frozen=True)
class CleanWordLease[Wire]:
    wire: Wire
    word_index: int
    word_mask: int
    address_mask: int
    constant: int


def set_indices(mask: int) -> Iterator[int]:
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def column_relations(columns: Iterable[int]) -> tuple[int, list[int]]:
    """Track dependencies of truth columns in their supplied order over GF(2)."""
    pivots: dict[int, tuple[int, int]] = {}
    relations = []
    for index, value in enumerate(columns):
        provenance = 1 << index
        while value:
            pivot = value.bit_length() - 1
            previous = pivots.get(pivot)
            if previous is None:
                pivots[pivot] = value, provenance
                break
            column, terms = previous
            value ^= column
            provenance ^= terms
        else:
            relations.append(provenance)
    return len(pivots), relations


@dataclass(frozen=True)
class DomainRelations:
    address_rank: int
    joint_rank: int
    relations: tuple[int, ...]


def paired_relations(
    addresses: Sequence[int],
    before: Sequence[int],
    after: Sequence[int],
    *,
    address_bits: int,
    word_bits: int,
    word_order: Sequence[int] | None = None,
) -> DomainRelations:
    """Return independent mixed relations in constant, address, word order."""
    if not addresses or len(addresses) != len(before) or len(before) != len(after):
        raise ValueError("Endpoint families must contain matching nonempty address and word sequences")
    if address_bits < 0 or word_bits < 1:
        raise ValueError("Invalid endpoint frame dimensions")
    if any(not 0 <= address < 1 << address_bits for address in addresses):
        raise ValueError("Endpoint address does not fit its frame")
    if any(not 0 <= word < 1 << word_bits for word in chain(before, after)):
        raise ValueError("Endpoint word does not fit its frame")
    values = tuple(before) + tuple(after)
    repeated_addresses = tuple(addresses) * 2
    order = tuple(range(word_bits) if word_order is None else word_order)
    if sorted(order) != list(range(word_bits)):
        raise ValueError("Invalid word column permutation")

    def truth_column(rows: Sequence[int], bit: int) -> int:
        # Byte construction avoids repeated large integer additions on a full table.
        packed = bytearray((len(rows) + 7) // 8)
        for index, row in enumerate(rows):
            packed[index >> 3] |= (row >> bit & 1) << (index & 7)
        return int.from_bytes(packed, "little")

    address = [
        (1 << len(values)) - 1,
        *(truth_column(repeated_addresses, bit) for bit in range(address_bits)),
    ]
    rank, kernel = column_relations(chain(address, (truth_column(values, bit) for bit in order)))
    address_width = address_bits + 1
    mask = (1 << address_width) - 1
    relations = tuple(
        (relation & mask)
        | sum(1 << (address_width + order[bit]) for bit in set_indices(relation >> address_width))
        for relation in kernel
        if relation >> address_width
    )
    return DomainRelations(address_width - (len(kernel) - len(relations)), rank, relations)


def _matrix_operations(word_rows: Sequence[int]) -> tuple[tuple[int, int], ...]:
    """Reduce a row matrix to identity and return the CNOTs for that reduction."""
    rows = list(word_rows)
    operations: list[tuple[int, int]] = []

    def add(source: int, target: int) -> None:
        rows[target] ^= rows[source]
        operations.append((source, target))

    for index in range(len(rows)):
        if not (rows[index] >> index & 1):
            pivot = next((other for other in range(index + 1, len(rows)) if rows[other] >> index & 1), None)
            if pivot is None:
                raise ValueError("An endpoint word transform must be invertible")
            # One addition suffices to create the pivot. No permutation is needed.
            add(pivot, index)
        for other in range(len(rows)):
            if other != index and rows[other] >> index & 1:
                add(index, other)
    return tuple(operations)


@dataclass(frozen=True)
class AffineFrame:
    """Output word rows in the form M*w XOR N*a XOR constant."""

    word_rows: tuple[int, ...]
    address_rows: tuple[int, ...]
    constants: tuple[int, ...]
    address_bits: int
    clean_indices: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        width = len(self.word_rows)
        if (
            not width
            or self.address_bits < 0
            or len(self.address_rows) != width
            or len(self.constants) != width
        ):
            raise ValueError("Inconsistent affine frame dimensions")
        if (
            any(not 0 <= row < 1 << width for row in self.word_rows)
            or any(not 0 <= row < 1 << self.address_bits for row in self.address_rows)
            or any(value not in (0, 1) for value in self.constants)
            or len(set(self.clean_indices)) != len(self.clean_indices)
            or any(not 0 <= index < width for index in self.clean_indices)
        ):
            raise ValueError("Invalid endpoint frame coefficient or clean coordinate")
        _ = self._reduction

    @cached_property
    def _reduction(self) -> tuple[tuple[int, int], ...]:
        return _matrix_operations(self.word_rows)

    def _offset(self, address: int) -> int:
        return sum(
            (((address & row).bit_count() & 1) ^ constant) << index
            for index, (row, constant) in enumerate(zip(self.address_rows, self.constants, strict=True))
        )

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        if not 0 <= address < 1 << self.address_bits or not 0 <= word < 1 << len(self.word_rows):
            raise ValueError("Address or word does not fit its frame")
        offset = self._offset(address)
        if not inverse:
            return offset ^ sum(
                ((word & row).bit_count() & 1) << index for index, row in enumerate(self.word_rows)
            )
        word ^= offset
        for source, target in self._reduction:
            word ^= (word >> source & 1) << target
        return word

    def verify_endpoints(self, addresses: Sequence[int], before: Sequence[int], after: Sequence[int]) -> None:
        if not addresses or len(addresses) != len(before) or len(before) != len(after):
            raise ValueError("Endpoint families must contain matching nonempty address and word sequences")
        cleared = sum(1 << bit for bit in self.clean_indices)
        for address, left, right in zip(addresses, before, after, strict=True):
            if (self.apply(address, left) | self.apply(address, right)) & cleared:
                raise ValueError(f"Affine word lease is not clean at paired address {address}")

    def _check_wires[W](self, wires: FrameWires[W]) -> None:
        if len(wires.addresses) != self.address_bits or len(wires.words) != len(self.word_rows):
            raise ValueError("Physical wire map does not match endpoint frame dimensions")

    def leases[W](self, wires: FrameWires[W]) -> tuple[CleanWordLease[W], ...]:
        """Name the physical coordinates zero on both verified endpoints of E."""
        self._check_wires(wires)
        return tuple(
            CleanWordLease(wires.words[i], i, self.word_rows[i], self.address_rows[i], self.constants[i])
            for i in self.clean_indices
        )

    def controlled_charge(self) -> int:
        """Controlled binary row additions become CCX. Controlled X becomes CX."""
        return len(self._reduction) + sum(row.bit_count() for row in self.address_rows)

    def emit[W](
        self,
        builder: FrameBuilder[W],
        wires: FrameWires[W],
        *,
        inverse: bool = False,
        control: W | None = None,
    ) -> None:
        """Emit E or E^-1 using phase-free gates on the supplied physical map."""
        self._check_wires(wires)
        if control is not None and control in wires.addresses + wires.words:
            raise ValueError("A controlled frame requires an independent physical flag")

        def add(source: W, target: W) -> None:
            if control is None:
                builder.cx(source, target)
            else:
                builder.ccx(control, source, target)

        def offsets() -> None:
            for target, row, constant in zip(wires.words, self.address_rows, self.constants, strict=True):
                for bit in set_indices(row):
                    add(wires.addresses[bit], target)
                if constant:
                    if control is None:
                        builder.x(target)
                    else:
                        builder.cx(control, target)

        if inverse:
            offsets()
        for source, target in self._reduction if inverse else reversed(self._reduction):
            add(wires.words[source], wires.words[target])
        if not inverse:
            offsets()


def derive_frame(
    addresses: Sequence[int],
    before: Sequence[int],
    after: Sequence[int],
    *,
    address_bits: int,
    word_bits: int,
    clear_count: int | None = None,
    word_order: Sequence[int] | None = None,
    preferred: Sequence[int] = (),
) -> AffineFrame:
    """Complete selected paired-domain relations to an invertible word matrix."""
    relation_space = paired_relations(
        addresses, before, after, address_bits=address_bits, word_bits=word_bits, word_order=word_order
    )
    limit = len(relation_space.relations) if clear_count is None else clear_count
    if not 0 <= limit <= len(relation_space.relations):
        raise ValueError("Requested clean coordinates exceed paired word nullity")
    word_shift = address_bits + 1
    pivots: dict[int, int] = {}

    def independent(row: int) -> bool:
        word = row >> word_shift
        while word:
            pivot = word.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = word
                return True
            word ^= pivots[pivot]
        return False

    selected = []
    for relation in chain(preferred, relation_space.relations):
        if len(selected) == limit:
            break
        if independent(relation):
            selected.append(relation)
    for index in range(word_bits):
        row = 1 << (word_shift + index)
        if independent(row):
            selected.append(row)
    mask = (1 << address_bits) - 1
    frame = AffineFrame(
        tuple(row >> word_shift for row in selected),
        tuple(row >> 1 & mask for row in selected),
        tuple(row & 1 for row in selected),
        address_bits,
        tuple(range(limit)),
    )
    frame.verify_endpoints(addresses, before, after)
    return frame
