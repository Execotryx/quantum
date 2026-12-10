"""Exact integer screen for an interpolated checkpoint curvature term."""

from dataclasses import dataclass

import numpy as np

from .checkpoint_model import (
    REMAINDER_WIRES,
    ROOT_WIRES,
    SCALE_WIRES,
    WORD_WIRES,
    Unsigned,
    WeightedWordCheckpoint,
    read_word,
)


@dataclass(frozen=True)
class InterpolatedCurvature:
    """Replace the low-part square by its centered chord on each dyadic cell."""

    control: WeightedWordCheckpoint
    low_bits: int
    fractional: int
    round_products: bool = True
    drop_phase64_bits: int = 0
    omit_low_remainder_bits: int = 0

    def __post_init__(self) -> None:
        if self.control.remainder_bits != 10 or self.low_bits not in (5, 6, 7):
            raise ValueError("Expected a ten-bit remainder and a registered chord width")
        if self.fractional not in (28, 40):
            raise ValueError("Expected one of the registered coefficient formats")
        if not self.round_products and self.fractional != 28:
            raise ValueError("Exact dyadic products require the registered Q28 table")
        if self.drop_phase64_bits and (self.round_products or not 24 <= self.drop_phase64_bits <= 30):
            raise ValueError("The final-rounding screen expects unrounded Q28 products and a registered cut")
        if not 0 <= self.omit_low_remainder_bits <= self.low_bits:
            raise ValueError("A remainder omission must stay within the low slice")
        if self.omit_low_remainder_bits and self.round_products:
            raise ValueError("The midpoint model requires unrounded products")

    def phase64(self, states: Unsigned, *, normalized: bool = False) -> Unsigned:
        root = read_word(states, ROOT_WIRES) ^ 1
        exponent = read_word(states, SCALE_WIRES)
        if np.any(exponent > 10):
            raise ValueError("Unexpected divider exponent")
        if normalized:
            exponent = np.zeros_like(exponent)
        remainder = read_word(states, REMAINDER_WIRES) >> 3
        word = (read_word(states, WORD_WIRES) ^ 1) - 1
        chord = 1 << self.low_bits
        low = remainder & (chord - 1)
        high = remainder >> self.low_bits
        # Factor the cell size out before multiplying by the curvature coefficient.
        curvature_word = chord * high * high + (2 * high + 1) * low - chord // 8
        shift = 40 - self.fractional
        table = np.asarray(self.control.coefficients, dtype=np.int64)
        if shift:
            table = (table + (1 << (shift - 1))) >> shift
        constant, slope, curvature = table[root].T
        curvature_bits = 20 - self.low_bits
        if not self.round_products:
            # The discarded low bits span [0, mask]. Substitute their
            # midpoint at one extra bit of precision before phase scaling.
            doubled_curvature = curvature_word << 1
            if omitted := self.omit_low_remainder_bits:
                mask = (1 << omitted) - 1
                doubled_curvature += (2 * high + 1) * (mask - 2 * (low & mask))
            # With Q28 coefficients both products fit exactly in phase64 units.
            exact = (
                (constant << 26)
                + (slope * word << 7)
                + (curvature * doubled_curvature << (25 - curvature_bits))
            )
            if cut := self.drop_phase64_bits:
                exact = ((exact + (1 << (cut - 1))) >> cut) << cut
            return exact.astype(np.uint64) << exponent.astype(np.uint64)
        phase = (
            constant
            + ((slope * word + (1 << 18)) >> 19)
            + ((curvature * curvature_word + (1 << (curvature_bits - 1))) >> curvature_bits)
        )
        return phase.astype(np.uint64) << (54 - self.fractional + exponent).astype(np.uint64)
