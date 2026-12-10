"""Lower the selected B128 saved shear on 105 words and 11 folded address bits."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations

from qcompile.io import identity

from .endpoint_frames import FrameBuilder, set_indices

TARGET = 39
FEATURES = 100
Gates = tuple[tuple[int, ...], ...]


def _parity(coefficient: int, target: int) -> Gates:
    linear = tuple((index + 10, target) for index in set_indices(coefficient & ((1 << FEATURES) - 1)))
    return (*linear, (target,)) if coefficient >> FEATURES else linear


def _controlled_parity(coefficient: int, control: int, target: int) -> Gates:
    factors = tuple(index + 10 for index in set_indices(coefficient & ((1 << FEATURES) - 1)))
    constant = coefficient >> FEATURES
    if not factors:
        return ((control, target),) if constant else ()
    anchor, *others = factors
    prep = tuple((other, anchor) for other in others)
    if constant:
        prep = (*prep, (anchor,))
    return (*prep, (control, anchor, target), *reversed(prep))


def _pair_cover(pairs: tuple[int, ...], triples: tuple[int, ...]) -> tuple[int, ...]:
    for size in range(len(pairs) + 1):
        for choice in combinations(pairs, size):
            if all(any(pair & triple == pair for pair in choice) for triple in triples):
                return choice
    raise ValueError("Every selected high triple must contain a supported high pair")


def _high_wire(single: int) -> int:
    return 109 + single.bit_length()


@dataclass(frozen=True)
class SelectedShear:
    """The saved word-first polynomial with clean word-0/word-1 staging."""

    coefficients: tuple[tuple[int, int], ...]

    def __post_init__(self) -> None:
        masks = tuple(mask for mask, _ in self.coefficients)
        if not masks or masks != tuple(sorted(set(masks))):
            raise ValueError("Selected shear planes must be sorted and unique")
        if any(
            type(mask) is not int
            or type(parity) is not int
            or not 0 <= mask < 64
            or mask.bit_count() > 3
            or not 0 < parity < 1 << (FEATURES + 1)
            or parity >> (TARGET - 10) & 1
            for mask, parity in self.coefficients
        ):
            raise ValueError("Selected shear has an out-of-range or target-dependent coefficient")

    @cached_property
    def pair_cover(self) -> tuple[int, ...]:
        pairs = tuple(mask for mask, _ in self.coefficients if mask.bit_count() == 2)
        triples = tuple(mask for mask, _ in self.coefficients if mask.bit_count() == 3)
        return _pair_cover(pairs, triples)

    @property
    def temporaries(self) -> tuple[int, ...]:
        return (0, 1) if self.pair_cover else (0,)

    @cached_property
    def gates(self) -> Gates:
        coefficients = dict(self.coefficients)
        pair_groups: dict[int, list[int]] = {pair: [] for pair in self.pair_cover}
        single_groups: dict[int, list[int]] = {1 << bit: [] for bit in range(6)}
        for mask in coefficients:
            if mask.bit_count() == 3:
                pair_groups[next(pair for pair in pair_groups if pair & mask == pair)].append(mask)
            if mask.bit_count() == 2 and mask not in pair_groups:
                single_groups[mask & -mask].append(mask)

        result = list(_parity(coefficients.get(0, 0), TARGET))
        for single, pairs in single_groups.items():
            coefficient = coefficients.get(single, 0)
            high_wire = _high_wire(single)
            if not pairs:
                result.extend(_controlled_parity(coefficient, high_wire, TARGET))
                continue
            prep = list(_parity(coefficient, 0))
            for pair in pairs:
                prep.extend(_controlled_parity(coefficients[pair], _high_wire(pair ^ single), 0))
            result.extend((*prep, (high_wire, 0, TARGET), *reversed(prep)))
        for pair, triples in pair_groups.items():
            prep = list(_parity(coefficients[pair], 0))
            for triple in triples:
                prep.extend(_controlled_parity(coefficients[triple], _high_wire(triple ^ pair), 0))
            product = (*(110 + bit for bit in set_indices(pair)), 1)
            result.extend((*prep, product, (1, 0, TARGET), product, *reversed(prep)))
        if any(len(gate) != len(set(gate)) for gate in result):
            raise ValueError("Selected shear produced aliased gate controls")
        return tuple(result)

    @property
    def charge(self) -> int:
        return sum(len(gate) == 3 for gate in self.gates)

    @property
    def map_sha256(self) -> str:
        return identity(
            {"target": TARGET, "coefficients": self.coefficients, "temporaries": self.temporaries}
        )

    def apply(self, address: int, word: int) -> int:
        if not 0 <= address < 1 << 11 or not 0 <= word < 1 << 105:
            raise ValueError("Selected shear input is outside the saved layout")
        if word & sum(1 << bit for bit in self.temporaries):
            raise ValueError("Selected shear temporary must be clean on entry")
        low_state = (word >> 10) | ((address & 31) << 95) | (1 << FEATURES)
        high = address >> 5
        parity = 0
        for mask, coefficient in self.coefficients:
            if high & mask == mask:
                parity ^= (coefficient & low_state).bit_count() & 1
        return word ^ (parity << TARGET)

    def emit[W](self, builder: FrameBuilder[W], wires: Sequence[W], *, inverse: bool = False) -> None:
        if len(wires) != 116 or any(wire in wires[:i] for i, wire in enumerate(wires)):
            raise ValueError("Selected shear requires 116 distinct wires in saved coordinate order")
        for gate in reversed(self.gates) if inverse else self.gates:
            mapped = tuple(wires[bit] for bit in gate)
            if len(mapped) == 1:
                builder.x(mapped[0])
            elif len(mapped) == 2:
                builder.cx(mapped[0], mapped[1])
            else:
                builder.ccx(mapped[0], mapped[1], mapped[2])

    def verify_map(self, gates: Gates | None = None) -> None:
        """Prove the full map and inverse by affine replay on all 64 fixed high fibres."""
        operations = self.gates if gates is None else gates
        constant = 1 << 110

        def replay(ops: Sequence[tuple[int, ...]], initial: list[int]) -> list[int]:
            state = initial.copy()
            for *controls, target in ops:
                if len({*controls, target}) != len(controls) + 1:
                    raise ValueError("Saved shear operation aliases its controls or target")
                update = constant
                for control in controls:
                    operand = state[control]
                    if operand == 0:
                        update = 0
                        break
                    if operand == constant:
                        continue
                    if update != constant:
                        raise ValueError("Saved shear is no longer affine within a high fibre")
                    update = operand
                state[target] ^= update
            return state

        for high in range(64):
            initial = [0 if wire in self.temporaries else 1 << wire for wire in range(110)]
            initial.extend(constant if high >> bit & 1 else 0 for bit in range(6))
            expected = initial.copy()
            for mask, coefficient in self.coefficients:
                if high & mask == mask:
                    low_terms = coefficient & ((1 << FEATURES) - 1)
                    expected[TARGET] ^= (low_terms << 10) | (constant if coefficient >> FEATURES else 0)
            observed = replay(operations, initial)
            if observed != expected or replay(tuple(reversed(operations)), observed) != initial:
                raise ValueError(f"Saved shear changed its map or restoration on high fibre {high}")
