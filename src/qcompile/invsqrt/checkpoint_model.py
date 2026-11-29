"""Exact phase at the pinned line-5856 divider cut for the saved weighted-word lane."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .fixed import Format


ROOT_WIRES = (22, *range(15, 22))
SCALE_WIRES = (23, 24, 34, 35)
REMAINDER_WIRES = tuple(range(2, 15))
WORD_WIRES = (28, 27, 26, 25, *range(15))
COEFFICIENT_FORMAT = Format(width=44, fractional=40, signed=True)
Unsigned = NDArray[np.uint64]


def read_word(states: Unsigned, wires: tuple[int, ...]) -> NDArray[np.int64]:
    result = np.zeros(len(states), dtype=np.int64)
    for bit, wire in enumerate(wires):
        result |= ((states >> np.uint64(wire)) & 1).astype(np.int64) << bit
    return result


@dataclass(frozen=True)
class WeightedWordCheckpoint:
    coefficients: tuple[tuple[int, int, int], ...]
    remainder_bits: int

    def __post_init__(self) -> None:
        if len(self.coefficients) != 256 or any(len(row) != 3 for row in self.coefficients):
            raise ValueError("Expected 256 constant, linear, quadratic rows")
        if type(self.remainder_bits) is not int or not 1 <= self.remainder_bits <= len(REMAINDER_WIRES):
            raise ValueError("Invalid checkpoint remainder width")
        for row in self.coefficients:
            for raw in row:
                if type(raw) is not int:
                    raise ValueError("Checkpoint coefficients must be integer words")
                COEFFICIENT_FORMAT.encode(COEFFICIENT_FORMAT.decode(raw))

    def phase64(self, states: Unsigned) -> Unsigned:
        root = read_word(states, ROOT_WIRES) ^ 1
        exponent = read_word(states, SCALE_WIRES)
        if np.any(exponent > 10):
            raise ValueError("Unexpected divider exponent")
        remainder = read_word(states, REMAINDER_WIRES) >> (13 - self.remainder_bits)
        weighted_word = (read_word(states, WORD_WIRES) ^ 1) - 1
        constant, slope, curvature = np.asarray(self.coefficients, dtype=np.int64)[root].T
        # The stored model rounds halves toward positive infinity at these three products.
        half = 1 << (self.remainder_bits - 1)
        curvature = (curvature * remainder + half) >> self.remainder_bits
        quadratic = (curvature * remainder + half) >> self.remainder_bits
        linear = (slope * weighted_word + (1 << 18)) >> 19
        return (constant + linear + quadratic).astype(np.uint64) << (14 + exponent).astype(np.uint64)
