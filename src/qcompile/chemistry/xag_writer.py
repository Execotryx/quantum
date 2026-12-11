"""Joint exact address-only XAG, adapting the oracle model of Meuli, Soeken,
Campbell, Roetteler and De Micheli (2019), and the flattened XAG representation
of Meuli, Soeken and De Micheli (2022). This implementation uses no upstream code.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from typing import Self

from qcompile.io import identity

from .endpoint_frames import set_indices

GRAPH_LIMIT = 262_144
SCHEMA = "angle-completion-address-only-xag-v1"
REWRITE = "distribute-root-controls-over-shared-lower-monomials-v1"


class GraphLimitError(RuntimeError):
    """The construction exceeded its finite graph-node limit."""


def _xor(bits: int, values: Sequence[int]) -> int:
    value = 0
    for index in set_indices(bits):
        value ^= values[index]
    return value


def _variables(input_count: int) -> list[int]:
    size = 1 << input_count
    return [
        (1 << size) - 1,
        *(sum(1 << data for data in range(size) if data >> bit & 1) for bit in range(input_count)),
    ]


def _reachable(first_and: int, ands: Sequence[tuple[int, int]], outputs: Sequence[int]) -> int:
    required = 0
    for form in outputs:
        required |= form
    for i in reversed(range(len(ands))):
        if required >> (first_and + i) & 1:
            left, right = ands[i]
            required |= left | right
    return required


@dataclass(frozen=True)
class Xag:
    """An XOR form is a bitset over constant 1, inputs, and prior ANDs.

    Bit zero represents constant 1, bits 1..n represent address inputs, and
    bits n+1.. represent AND nodes in topological order. XOR cancellation
    and complements are exact in this representation.
    """

    input_count: int
    ands: tuple[tuple[int, int], ...]
    outputs: tuple[int, ...]

    def __post_init__(self) -> None:
        if type(self.input_count) is not int or not 1 <= self.input_count <= 11 or not self.outputs:
            raise ValueError("Invalid address-only XAG dimensions")
        if len(self.ands) > GRAPH_LIMIT:
            raise GraphLimitError("XAG exceeds its finite AND node limit")
        previous: set[tuple[int, int]] = set()
        limit = 1 << self.first_and
        for pair in self.ands:
            left, right = pair
            if (
                type(left) is not int
                or type(right) is not int
                or not 1 < left < right < limit
                or left ^ right == 1
                or pair in previous
            ):
                raise ValueError("Cyclic, unknown, or noncanonical XAG operand")
            previous.add(pair)
            limit <<= 1
        if any(type(form) is not int or not 0 <= form < limit for form in self.outputs):
            raise ValueError("Unknown XAG output coordinate")
        if (_reachable(self.first_and, self.ands, self.outputs) >> self.first_and).bit_count() != len(
            self.ands
        ):
            raise ValueError("Canonical XAG includes an unused AND node")

    @property
    def first_and(self) -> int:
        return self.input_count + 1

    def truth(self) -> tuple[int, ...]:
        values = _variables(self.input_count)
        for left, right in self.ands:
            values.append(_xor(left, values) & _xor(right, values))
        outputs = tuple(_xor(form, values) for form in self.outputs)
        return tuple(
            sum((plane >> address & 1) << index for index, plane in enumerate(outputs))
            for address in range(1 << self.input_count)
        )

    def verify(self, words: Sequence[int]) -> None:
        if self.truth() != tuple(words):
            raise ValueError("XAG does not reproduce the full frozen truth table")

    def descriptor(self, *, graph_limit: int = GRAPH_LIMIT) -> dict:
        xor_nodes: set[int] = set()
        depth = [0] * self.first_and
        fanout = [0] * len(self.ands)

        def form_depth(form: int) -> int:
            prefix = 0
            level = 0
            for bit in set_indices(form & ~1):
                if bit >= self.first_and:
                    fanout[bit - self.first_and] += 1
                if not prefix:
                    level = depth[bit]
                    prefix = 1 << bit
                    continue
                prefix |= 1 << bit
                xor_nodes.add(prefix)
                if len(xor_nodes) + len(self.ands) > graph_limit:
                    raise GraphLimitError("XAG exceeded the combined AND/XOR node cap")
                level = max(level, depth[bit]) + 1
            return level

        for left, right in self.ands:
            depth.append(max(form_depth(left), form_depth(right)) + 1)
        levels = [form_depth(form) for form in self.outputs]
        if len(xor_nodes) + len(self.ands) > graph_limit:
            raise GraphLimitError("XAG exceeded the combined AND/XOR node cap")
        return {
            "unique_and_nodes": len(self.ands),
            "unique_xor_nodes": len(xor_nodes),
            "graph_depth": max(levels),
            "and_fanout": fanout,
            "nonzero_outputs": sum(bool(form) for form in self.outputs),
        }

    def record(self, table_sha256: str) -> dict:
        structure = {
            "schema": SCHEMA,
            "input_count": self.input_count,
            "and_operands": [[hex(left), hex(right)] for left, right in self.ands],
            "output_xor_forms": [hex(form) for form in self.outputs],
        }
        return {**structure, "graph_sha256": identity(structure), "table_sha256": table_sha256}

    @classmethod
    def from_record(cls, record: dict, words: Sequence[int], *, table_sha256: str | None = None) -> Self:
        table_digest = table_sha256 if table_sha256 is not None else identity(tuple(words))
        if record.get("schema") != SCHEMA or record.get("table_sha256") != table_digest:
            raise ValueError("XAG schema or frozen table identity differs")
        graph = cls(
            record["input_count"],
            tuple((int(left, 16), int(right, 16)) for left, right in record["and_operands"]),
            tuple(int(form, 16) for form in record["output_xor_forms"]),
        )
        if graph.record(table_digest) != record:
            raise ValueError("XAG interchange is not canonical or its hash differs")
        graph.descriptor()
        graph.verify(words)
        return graph


class _Builder:
    def __init__(self, input_count: int, graph_limit: int) -> None:
        if type(graph_limit) is not int or not 1 <= graph_limit <= GRAPH_LIMIT:
            raise ValueError("Invalid registered XAG graph limit")
        self.first_and = input_count + 1
        self.graph_limit = graph_limit
        self.ands: list[tuple[int, int]] = []
        self.known: dict[tuple[int, int], int] = {}

    def and_form(self, left: int, right: int) -> int:
        if left <= 1 or right <= 1:
            return right if left == 1 else left if right == 1 else 0
        if left == right:
            return left
        if left ^ right == 1:
            return 0
        pair = min(left, right), max(left, right)
        if pair not in self.known:
            if len(self.ands) >= self.graph_limit:
                raise GraphLimitError("XAG construction exceeded its AND allocation limit")
            self.known[pair] = 1 << (self.first_and + len(self.ands))
            self.ands.append(pair)
        return self.known[pair]

    def prune(self, outputs: tuple[int, ...]) -> Xag:
        required = _reachable(self.first_and, self.ands, outputs)
        compact = _Builder(self.first_and - 1, self.graph_limit)
        replacements = [1 << i for i in range(self.first_and)]
        for i, (left, right) in enumerate(self.ands):
            kept = required >> (self.first_and + i) & 1
            replacements.append(
                compact.and_form(_xor(left, replacements), _xor(right, replacements)) if kept else 0
            )
        graph = Xag(
            self.first_and - 1, tuple(compact.ands), tuple(_xor(form, replacements) for form in outputs)
        )
        graph.descriptor(graph_limit=self.graph_limit)
        return graph


def anf_transform(words: Sequence[int]) -> tuple[int, ...]:
    """Subset transform over GF(2), which is its own inverse."""
    length = len(words)
    if not length or length & (length - 1):
        raise ValueError("A Boolean table needs a power-of-two address domain")
    coefficients = list(words)
    for bit in range(length.bit_length() - 1):
        stride = 1 << bit
        for start in range(0, length, 2 * stride):
            for lower in range(start, start + stride):
                coefficients[lower + stride] ^= coefficients[lower]
    return tuple(coefficients)


@dataclass(frozen=True)
class CompletionGraphs:
    """The declared formula and its common root-distribution rewrite."""

    initial: Xag
    canonical: Xag
    factoring: str

    @property
    def rewrite(self) -> str:
        return REWRITE


def _cofactor_graph(
    width: int,
    output_count: int,
    arms: tuple[tuple[int, tuple[int, ...]], ...],
    *,
    distribute: bool,
    graph_limit: int,
) -> Xag:
    builder = _Builder(width, graph_limit)
    outputs = [0] * output_count

    @cache
    def monomial(mask: int) -> int:
        if not mask:
            return 1
        highest = mask.bit_length() - 1
        return builder.and_form(monomial(mask ^ (1 << highest)), 1 << (highest + 1))

    for guard, coefficients in arms:
        forms = [0] * output_count
        for mask, word in enumerate(coefficients):
            if word:
                product = monomial(mask)
                if distribute:
                    product = builder.and_form(guard, product)
                for index in set_indices(word):
                    forms[index] ^= product
        for index, form in enumerate(forms):
            outputs[index] ^= form if distribute else builder.and_form(guard, form)
    monomial.cache_clear()
    return builder.prune(tuple(outputs))


def compile_completion_xag(
    words: Sequence[int], output_count: int, factoring: str, *, graph_limit: int = GRAPH_LIMIT
) -> CompletionGraphs:
    """Build and verify two exact XAGs with one shared lower-cofactor policy.

    The initial Shannon graph contains the separate !h/L and h/H products.
    Positive Davio uses unguarded L and a product of h with the L^H cofactor.
    The same distributivity rewrite applies to either graph. It retains arm
    guards on the shared lower monomials so physical root operations remain
    visible, rather than normalizing both treatments to the function alone.
    """
    width = len(words).bit_length() - 1
    if (
        not 1 <= width <= 11
        or len(words) != 1 << width
        or not 1 <= output_count <= 95
        or any(type(word) is not int or not 0 <= word < 1 << output_count for word in words)
    ):
        raise ValueError("Invalid folded source table or output inventory")
    low = anf_transform(words[: len(words) // 2])
    high = anf_transform(words[len(words) // 2 :])
    high_bit = 1 << width
    if factoring == "shannon":
        arms = ((high_bit ^ 1, low), (high_bit, high))
    elif factoring == "positive-davio":
        arms = ((1, low), (high_bit, tuple(a ^ b for a, b in zip(low, high, strict=True))))
    else:
        raise ValueError("Unregistered root factoring")
    graphs = CompletionGraphs(
        _cofactor_graph(width, output_count, arms, distribute=False, graph_limit=graph_limit),
        _cofactor_graph(width, output_count, arms, distribute=True, graph_limit=graph_limit),
        factoring,
    )
    graphs.initial.verify(words)
    graphs.canonical.verify(words)
    return graphs
