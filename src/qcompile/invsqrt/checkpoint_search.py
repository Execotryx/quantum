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

    def __post_init__(self) -> None:
        if self.control.remainder_bits != 10 or self.low_bits not in (5, 6, 7):
            raise ValueError("Expected a ten-bit remainder and a registered chord width")
        if self.fractional not in (28, 40):
            raise ValueError("Expected one of the registered coefficient formats")

    def phase64(self, states: Unsigned) -> Unsigned:
        root = read_word(states, ROOT_WIRES) ^ 1
        exponent = read_word(states, SCALE_WIRES)
        if np.any(exponent > 10):
            raise ValueError("Unexpected divider exponent")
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
        phase = (constant + ((slope * word + (1 << 18)) >> 19)
                 + ((curvature * curvature_word + (1 << (curvature_bits - 1))) >> curvature_bits))
        return phase.astype(np.uint64) << (54 - self.fractional + exponent).astype(np.uint64)
