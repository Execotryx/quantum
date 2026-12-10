"""Compile canonical Boolean quadratic corrections with restored parity wires."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property

from qcompile.io import identity

from .endpoint_frames import FrameBuilder, set_indices

COMPILER = "restored-polar-pivots-v1"


@dataclass(frozen=True)
class BooleanQuadratic:
    """Canonical XOR of a constant, linear mask, and sorted square-free pairs."""

    width: int
    constant: int
    linear: int
    products: tuple[tuple[int, int], ...]

    def __post_init__(self) -> None:
        if (
            type(self.width) is not int
            or self.width < 0
            or type(self.constant) is not int
            or self.constant not in (0, 1)
            or type(self.linear) is not int
            or not 0 <= self.linear < 1 << self.width
        ):
            raise ValueError("Invalid Boolean quadratic dimension, constant or linear mask")
        previous = (-1, -1)
        for pair in self.products:
            left, right = pair
            if (
                type(left) is not int
                or type(right) is not int
                or not 0 <= left < right < self.width
                or previous >= pair
            ):
                raise ValueError("Quadratic pairs must be unique, sorted and square-free within the domain")
            previous = pair

    @cached_property
    def used_mask(self) -> int:
        mask = self.linear
        for left, right in self.products:
            mask |= (1 << left) | (1 << right)
        return mask

    def evaluate(self, state: int) -> int:
        if not 0 <= state < 1 << self.width:
            raise ValueError("Boolean state is outside the polynomial domain")
        value = (self.constant ^ (state & self.linear).bit_count()) & 1
        for left, right in self.products:
            value ^= (state >> left) & (state >> right) & 1
        return value

    def polar_rows(self) -> list[int]:
        rows = [0] * self.width
        for left, right in self.products:
            rows[left] |= 1 << right
            rows[right] |= 1 << left
        return rows


@dataclass(frozen=True)
class CompiledQuadratic:
    """One unconditional correction schedule and its exact gate accounting."""

    polynomial: BooleanQuadratic
    target: int
    factors: tuple[tuple[int, int, int, int], ...]
    corrected_linear: int

    @property
    def charge(self) -> int:
        return len(self.factors)

    @property
    def polar_rank(self) -> int:
        return 2 * self.charge

    @cached_property
    def gate_counts(self) -> tuple[int, int, int]:
        cx = 2 * sum(a.bit_count() + b.bit_count() for _, _, a, b in self.factors)
        return self.polynomial.constant, cx + self.corrected_linear.bit_count(), self.charge

    @cached_property
    def gates(self) -> tuple[tuple[int, ...], ...]:
        gates: list[tuple[int, ...]] = []
        for left, right, a, b in self.factors:
            prep = [(bit, left) for bit in set_indices(b)] + [(bit, right) for bit in set_indices(a)]
            gates.extend(prep)
            gates.append((left, right, self.target))
            gates.extend(reversed(prep))
        if self.polynomial.constant:
            gates.append((self.target,))
        gates.extend((source, self.target) for source in set_indices(self.corrected_linear))
        return tuple(gates)

    def record(self, *, compact: bool = False) -> dict:
        """Retain the logical coordinate order and restored-ancilla contract."""
        x, cx, ccx = self.gate_counts
        record = {
            "compiler": COMPILER,
            "model": "unconditional_phase_free_restored_controls",
            "width": self.polynomial.width,
            "target": self.target,
            "constant": self.polynomial.constant,
            "linear": hex(self.polynomial.linear),
            "expanded_ccx": len(self.polynomial.products),
            "polar_rank": self.polar_rank,
            "ccx": ccx,
            "cx": cx,
            "x": x,
            "scratch": 0,
            "corrected_linear": hex(self.corrected_linear),
        }
        if compact:
            # The search's canonical polynomial and target specify the original correction.
            # Each pivot factor encodes both ordered parity preparations and their reverse.
            record.update(
                {
                    "schedule_encoding": "ordered-pivot-parities-v1",
                    "factors": tuple((left, right, hex(a), hex(b)) for left, right, a, b in self.factors),
                }
            )
            return {**record, "schedule_sha256": identity(record)}
        return {**record, "products": self.polynomial.products, "factors": self.factors, "gates": self.gates}

    def apply(self, state: int) -> int:
        return state ^ (self.polynomial.evaluate(state) << self.target)

    def emit[W](self, builder: FrameBuilder[W], wires: Sequence[W], *, inverse: bool = False) -> None:
        if len(wires) != self.polynomial.width or any(wire in wires[:i] for i, wire in enumerate(wires)):
            raise ValueError("Quadratic emission requires one distinct physical wire per coordinate")
        for gate in reversed(self.gates) if inverse else self.gates:
            if len(gate) == 1:
                builder.x(wires[gate[0]])
            elif len(gate) == 2:
                builder.cx(wires[gate[0]], wires[gate[1]])
            else:
                builder.ccx(wires[gate[0]], wires[gate[1]], wires[gate[2]])


def compile_correction(polynomial: BooleanQuadratic, target: int) -> CompiledQuadratic:
    """Complete one Boolean square at a time and undo both prepared parities."""
    if type(target) is not int or not 0 <= target < polynomial.width or polynomial.used_mask & (1 << target):
        raise ValueError("Quadratic correction target must be an in-domain non-control")

    residual = polynomial.polar_rows()
    linear = polynomial.linear
    factors = []
    for left in range(polynomial.width):
        if not residual[left]:
            continue
        right_bit = residual[left] & -residual[left]
        right = right_bit.bit_length() - 1
        left_bit = 1 << left
        a = residual[left] ^ right_bit
        b = residual[right] ^ left_bit
        factors.append((left, right, a, b))
        # xi*xj + xi*A + xj*B = (xi+B)*(xj+A) + A*B in the Boolean ring.
        linear ^= a & b  # x*x is x rather than an independent quadratic monomial.
        pivots = left_bit | right_bit
        for wire in set_indices(a | b):
            wire_bit = 1 << wire
            if a & wire_bit:
                residual[wire] ^= b
            if b & wire_bit:
                residual[wire] ^= a
            residual[wire] &= ~pivots
        residual[left] = residual[right] = 0
    return CompiledQuadratic(polynomial, target, tuple(factors), linear)
