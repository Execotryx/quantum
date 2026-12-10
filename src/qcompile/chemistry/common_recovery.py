"""One address-preserving endpoint map for simultaneous physical word leases."""

from collections.abc import Sequence
from dataclasses import asdict, dataclass

from qcompile.io import identity

from .endpoint_frames import AffineFrame, FrameBuilder, FrameWires
from .quadratic_compiler import CompiledQuadratic, compile_correction


@dataclass(frozen=True)
class CoordinateOrder:
    """Physical wire IDs indexed in the order used by a packed symbolic state."""

    physical: tuple[int, ...]

    def __post_init__(self) -> None:
        if not self.physical or len(self.physical) != len(set(self.physical)) or min(self.physical) < 0:
            raise ValueError("Invalid coordinate manifest")

    def project(self, state: int) -> int:
        if type(state) is not int or state < 0:
            raise ValueError("Physical state must be a nonnegative integer")
        return sum((state >> wire & 1) << index for index, wire in enumerate(self.physical))

    def restore(self, encoded: int, state: int = 0) -> int:
        if type(encoded) is not int or not 0 <= encoded < 1 << len(self.physical) or state < 0:
            raise ValueError("Encoded coordinate state is outside the manifest")
        for index, wire in enumerate(self.physical):
            state ^= ((state >> wire ^ encoded >> index) & 1) << wire
        return state

    def transport(self, encoded: int, destination: "CoordinateOrder", *, retained: int | None = None) -> int:
        if retained is None and not set(destination.physical) <= set(self.physical):
            raise ValueError("Transport requires explicit retained physical coordinates")
        return destination.project(self.restore(encoded, 0 if retained is None else retained))


RAW_SELECTION = tuple(range(12))
RAW_CHILD = 7
FOLDED_SELECTION = (*RAW_SELECTION[:7], *RAW_SELECTION[8:])
B128_WORDS = tuple(range(12, 117))
RAW_ROUTED = CoordinateOrder((*RAW_SELECTION, *B128_WORDS))
FOLDED = CoordinateOrder((*FOLDED_SELECTION, *B128_WORDS))
SAVED_SHEAR = CoordinateOrder((*B128_WORDS, *FOLDED_SELECTION))
SHEAR_SPLIT = (FOLDED_SELECTION[:5], FOLDED_SELECTION[5:])
WRITER_SPLIT = (FOLDED_SELECTION[:6], FOLDED_SELECTION[6:])


def verify_folded_aliases(states: Sequence[tuple[int, int]]) -> dict[int, int]:
    """Require equal words when only the physically retained raw-child bit differs."""
    folded: dict[int, int] = {}
    for raw, word in states:
        if not 0 <= raw < 1 << 12 or not 0 <= word < 1 << 105:
            raise ValueError("Raw routed address or word is outside the B128 manifest")
        address = (raw & 127) | ((raw >> 8) << 7)
        if folded.setdefault(address, word) != word:
            raise ValueError(f"Unequal folded endpoint aliases at address {address}")
    return folded


class JointProjectionError(ValueError):
    def __init__(self, address: int, first: int, second: int) -> None:
        super().__init__(f"Joint recovery collision at address {address}, words {first:#x} and {second:#x}")
        self.address, self.first, self.second = address, first, second


def require_injective_projection(support: Sequence[tuple[int, int]], omitted: tuple[int, ...]) -> None:
    mask = sum(1 << bit for bit in omitted)
    seen: dict[tuple[int, int], int] = {}
    for address, word in support:
        key = (address, word & ~mask)
        previous = seen.setdefault(key, word)
        if previous != word:
            raise JointProjectionError(address, previous, word)


@dataclass(frozen=True)
class RecoveryLease:
    wire: int
    map_sha256: str
    zero_proof_sha256: str
    start: int
    end: int
    protected_observers: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if self.wire == RAW_CHILD or self.wire < 0 or not 0 <= self.start < self.end:
            raise ValueError("Invalid physical recovery lease")
        if tuple(sorted(set(self.protected_observers))) != self.protected_observers:
            raise ValueError("Lease observers must be unique and ordered")
        if any(self.start <= item < self.end for item in self.protected_observers):
            raise ValueError("Lease interval overlaps a protected observer")


def verify_inverse_entry(
    leases: Sequence[RecoveryLease], *, map_sha256: str, zero_proof_sha256: str, dirty: set[int]
) -> None:
    by_wire: dict[int, list[RecoveryLease]] = {}
    for lease in leases:
        if (lease.map_sha256, lease.zero_proof_sha256) != (map_sha256, zero_proof_sha256):
            raise ValueError("Stale recovery map or lease proof")
        if lease.wire in dirty:
            raise ValueError(f"Recovery lease q{lease.wire} is dirty before inverse entry")
        by_wire.setdefault(lease.wire, []).append(lease)
    for group in by_wire.values():
        ordered = sorted(group, key=lambda lease: lease.start)
        if any(old.end > new.start for old, new in zip(ordered, ordered[1:])):
            raise ValueError("Physical recovery leases overlap")


@dataclass(frozen=True)
class CommonRecovery:
    """One affine frame followed by corrections using common retained coordinates."""

    frame: AffineFrame
    corrections: tuple[CompiledQuadratic, ...]

    def __post_init__(self) -> None:
        address_bits = self.frame.address_bits
        width = address_bits + len(self.frame.word_rows)
        targets = tuple(item.target for item in self.corrections)
        clean = tuple(address_bits + index for index in self.frame.clean_indices)
        if len(set(targets)) != len(targets) or any(
            t < address_bits or t >= width or t in clean for t in targets
        ):
            raise ValueError("Recovery targets must be distinct live word coordinates in one frame")
        omitted = sum(1 << target for target in (*targets, *clean))
        if any(
            item.polynomial.width != width or item.polynomial.used_mask & omitted for item in self.corrections
        ):
            raise ValueError("Common corrections may only depend on the same retained coordinates")
        if any(compile_correction(item.polynomial, item.target) != item for item in self.corrections):
            raise ValueError("Common recovery schedule differs from the canonical emitted corrections")

    @property
    def omitted(self) -> tuple[int, ...]:
        return tuple(
            sorted(
                (
                    *self.frame.clean_indices,
                    *(item.target - self.frame.address_bits for item in self.corrections),
                )
            )
        )

    @property
    def map_sha256(self) -> str:
        return identity(
            {"frame": asdict(self.frame), "corrections": [asdict(item) for item in self.corrections]}
        )

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        if not inverse:
            word = self.frame.apply(address, word)
        shift = self.frame.address_bits
        state = address | (word << shift)
        for item in reversed(self.corrections) if inverse else self.corrections:
            state ^= item.polynomial.evaluate(state) << item.target
        word = state >> shift
        return self.frame.apply(address, word, inverse=True) if inverse else word

    def emit[W](self, builder: FrameBuilder[W], wires: FrameWires[W], *, inverse: bool = False) -> None:
        if not inverse:
            self.frame.emit(builder, wires)
        for item in reversed(self.corrections) if inverse else self.corrections:
            item.emit(builder, wires.addresses + wires.words, inverse=inverse)
        if inverse:
            self.frame.emit(builder, wires, inverse=True)

    def qualify(self, support: Sequence[tuple[int, int]]) -> str:
        if not support:
            raise ValueError("A recovery lease requires explicit endpoint support")
        framed = [(address, self.frame.apply(address, word)) for address, word in support]
        require_injective_projection(framed, self.omitted)
        mask = sum(1 << bit for bit in self.omitted)
        recoded = [(address, self.apply(address, word)) for address, word in support]
        for (address, original), (_, word) in zip(support, recoded, strict=True):
            if word & mask or self.apply(address, word, inverse=True) != original:
                raise ValueError("Common recovery did not clear and restore all leased targets")
        return identity({"map_sha256": self.map_sha256, "input": support, "recoded": recoded})

    def leases(
        self, support: Sequence[tuple[int, int]], wires: FrameWires[int], start: int, end: int
    ) -> tuple[RecoveryLease, ...]:
        self.frame.leases(wires)  # Validate the external map even if the frame has no affine leases.
        proof = self.qualify(support)
        return tuple(
            RecoveryLease(wires.words[index], self.map_sha256, proof, start, end) for index in self.omitted
        )
