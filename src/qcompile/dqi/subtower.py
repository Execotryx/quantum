"""GF(4096) inverse through a GF(64)/GF(8) subtower.

Product-only registers are erased with measurement-conditioned Clifford repair.
All coordinates are internal to this implementation; inputs and outputs use the
pinned 0x1053 polynomial basis.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache
from typing import Any

from .bilinear import erase_product_tensor
from .field import GF4096
from .tower import BilinearTerm, _cubic_products, _product_xor, _xor_map, linear, tower


@dataclass(frozen=True)
class Subtower:
    to_subtower: tuple[int, ...]
    square8: tuple[int, ...]
    square_norm8: tuple[int, ...]
    inverse8_linear: tuple[int, ...]
    inverse8_quadratic: tuple[tuple[int, int, int], ...]
    product8: tuple[BilinearTerm, ...]
    low_output: tuple[int, ...]
    high_output: tuple[int, ...]


@cache
def subtower() -> Subtower:
    field = GF4096()
    outer = tower()
    basis64 = outer.basis[:6]
    sub64 = {linear(basis64, i): i for i in range(64)}
    generator = field.exp[585]
    basis8 = (1, generator, field.mul(generator, generator))
    sub8 = {linear(basis8, i): i for i in range(8)}
    z = next(v for v in sub64 if v not in sub8 and field.exp[(field.log[v] * 8) % 4095] ^ v == 1)
    norm = field.mul(z, z ^ 1)
    if norm not in sub8:
        raise ValueError("subtower norm outside GF(8)")
    basis = basis8 + tuple(field.mul(z, value) for value in basis8)
    coordinates = {linear(basis, i): i for i in range(64)}
    if len(coordinates) != 64:
        raise ValueError("dependent GF(64) subtower basis")
    to_subtower = tuple(coordinates[value] for value in basis64)
    square8 = tuple(sub8[field.mul(v, v)] for v in basis8)
    square_norm8 = tuple(sub8[field.mul(norm, field.mul(v, v))] for v in basis8)
    powers8 = [1]
    for _ in range(4):
        powers8.append(field.mul(powers8[-1], generator))
    product8 = tuple(
        (mask, mask, sub8[linear(powers8, polynomial)]) for mask, polynomial in _cubic_products()
    )

    def inv8(value: int) -> int:
        external = linear(basis8, value)
        return sub8[field.inv(external)] if external else 0

    inverse_linear = tuple(inv8(1 << i) for i in range(3))
    quadratic = tuple(
        (i, j, inv8((1 << i) | (1 << j)) ^ inverse_linear[i] ^ inverse_linear[j])
        for i in range(3)
        for j in range(i + 1, 3)
    )
    for value in range(8):
        result = linear(inverse_linear, value)
        for i, j, word in quadratic:
            if value >> i & value >> j & 1:
                result ^= word
        if result != inv8(value):
            raise ValueError("GF(8) inverse is not the expected quadratic map")
    return Subtower(
        to_subtower,
        square8,
        square_norm8,
        inverse_linear,
        quadratic,
        product8,
        tuple(sub64[value] for value in basis8),
        tuple(sub64[field.mul(z, value)] for value in basis8),
    )


@cache
def _product_tensor(terms: tuple[BilinearTerm, ...], width: int) -> tuple[tuple[int, ...], ...]:
    def basis_product(i: int, j: int) -> int:
        word = 0
        for left, right, output in terms:
            if left >> i & right >> j & 1:
                word ^= output
        return word

    return tuple(tuple(basis_product(i, j) for j in range(width)) for i in range(width))


def erase_bilinear(
    builder: Any, left: Any, right: Any, product: Any, terms: tuple[BilinearTerm, ...]
) -> None:
    """Erase a fresh bilinear product, repairing each measured X-basis phase."""
    if len(left) != len(right):
        raise ValueError("bilinear operand widths differ")
    erase_product_tensor(builder, left, right, product, _product_tensor(terms, len(left)))


def inverse8_xor(builder: Any, source: Any, target: Any, maps: Subtower) -> None:
    """XOR the quadratic three-bit inverse, including 0 -> 0."""
    _xor_map(builder, source, target, maps.inverse8_linear)
    scratch = builder.alloc_qubits(1)[0]
    for i, j, word in maps.inverse8_quadratic:
        if not word:
            continue
        builder.init_and(source[i], source[j], scratch)
        for bit, output in enumerate(target):
            if word >> bit & 1:
                builder.cx(scratch, output)
        builder.del_and(source[i], source[j], scratch)
    builder.free(scratch)


@contextmanager
def _inverse64_factors(
    builder: Any, source: Any, maps: Subtower, *, borrow_source: bool
) -> Iterator[tuple[Any, Any, Any]]:
    """Keep the conjugate and inverse norm live for products in the subfield."""
    ab = source if borrow_source else builder.alloc_qubits(6)
    a, b = ab[:3], ab[3:]
    norm = builder.alloc_qubits(3)
    inv = builder.alloc_qubits(3)
    if borrow_source:
        _change_basis(builder, ab, maps.to_subtower, undo=False)
    else:
        _xor_map(builder, source, ab, maps.to_subtower)
    _xor_map(builder, a, norm, maps.square8)
    _xor_map(builder, b, norm, maps.square_norm8)
    _product_xor(builder, a, b, norm, maps.product8)
    inverse8_xor(builder, norm, inv, maps)
    _xor_map(builder, b, a, (1, 2, 4))
    yield a, b, inv
    _xor_map(builder, b, a, (1, 2, 4))
    _xor_map(builder, norm, inv, maps.inverse8_linear)
    # What remains in inv is quadratic in the three norm bits. The only
    # nonzero entries are off-diagonal, so the operands can share a register.
    quadratic = tuple((1 << i, 1 << j, word) for i, j, word in maps.inverse8_quadratic)
    erase_bilinear(builder, norm, norm, inv, quadratic)
    _xor_map(builder, a, norm, maps.square8)
    _xor_map(builder, b, norm, maps.square_norm8)
    erase_bilinear(builder, a, b, norm, maps.product8)
    if borrow_source:
        _change_basis(builder, ab, maps.to_subtower, undo=True)
    else:
        _xor_map(builder, source, ab, maps.to_subtower)
    builder.free(inv)
    builder.free(norm)
    if not borrow_source:
        builder.free(ab)


def inverse64_xor(
    builder: Any, source: Any, target: Any, maps: Subtower, *, borrow_source: bool = False
) -> None:
    """XOR the GF(64) inverse in the original six-bit tower coordinates."""
    with _inverse64_factors(builder, source, maps, borrow_source=borrow_source) as (a, b, inv):
        for factor, columns in ((a, maps.low_output), (b, maps.high_output)):
            terms = tuple((x, y, linear(columns, word)) for x, y, word in maps.product8)
            _product_xor(builder, factor, inv, target, terms)


@contextmanager
def _reciprocal64(builder: Any, source: Any, maps: Subtower, *, borrow_source: bool) -> Iterator[Any]:
    """Prepare and erase a clean GF(64) reciprocal using its two live factors."""
    inverse = builder.alloc_qubits(6)
    with _inverse64_factors(builder, source, maps, borrow_source=borrow_source) as (a, b, inv):
        _product_xor(builder, a, inv, inverse[:3], maps.product8)
        _product_xor(builder, b, inv, inverse[3:], maps.product8)
        _change_basis(builder, inverse, maps.to_subtower, undo=True)
        yield inverse
        _change_basis(builder, inverse, maps.to_subtower, undo=False)
        erase_bilinear(builder, a, inv, inverse[:3], maps.product8)
        erase_bilinear(builder, b, inv, inverse[3:], maps.product8)
    builder.free(inverse)


@cache
def _basis_elimination(columns: tuple[int, ...]) -> tuple[tuple[int, int, bool], ...]:
    """Reversible row operations reducing the coordinate map to identity."""
    rows = [sum((column >> i & 1) << j for j, column in enumerate(columns)) for i in range(len(columns))]
    gates = []
    for i in range(len(rows)):
        pivot = next(j for j in range(i, len(rows)) if rows[j] >> i & 1)
        if pivot != i:
            rows[i], rows[pivot] = rows[pivot], rows[i]
            gates.append((i, pivot, True))
        for j, row in enumerate(rows):
            if j != i and row >> i & 1:
                rows[j] ^= rows[i]
                gates.append((i, j, False))
    return tuple(gates)


def _change_basis(builder: Any, words: Any, columns: tuple[int, ...], *, undo: bool) -> None:
    gates = _basis_elimination(columns)
    for i, j, exchange in gates if undo else reversed(gates):
        if exchange:
            builder.swap(words[i], words[j])
        else:
            builder.cx(words[i], words[j])


@contextmanager
def _inverse_factors(
    builder: Any, source: Any, *, borrow_source: bool, compact_inner: bool
) -> Iterator[tuple[Any, Any, Any]]:
    """Hold both conjugate coordinates and the reciprocal norm until repayment."""
    field = GF4096()
    outer = tower()
    maps = subtower()
    low_basis = outer.basis[:6]
    square = tuple(linear(outer.coordinates, field.mul(v, v)) for v in low_basis)
    square_norm = tuple(
        linear(outer.coordinates, field.mul(outer.quadratic_norm, field.mul(v, v))) for v in low_basis
    )
    ab = source if borrow_source else builder.alloc_qubits(12)
    a, b = ab[:6], ab[6:]
    norm = builder.alloc_qubits(6)
    if borrow_source:
        _change_basis(builder, ab, outer.coordinates, undo=False)
    else:
        _xor_map(builder, source, ab, outer.coordinates)
    _xor_map(builder, a, norm, square)
    _xor_map(builder, b, norm, square_norm)
    _product_xor(builder, a, b, norm, outer.subfield_terms)
    with _reciprocal64(builder, norm, maps, borrow_source=compact_inner) as inv:
        _xor_map(builder, b, a, tuple(1 << i for i in range(6)))
        yield a, b, inv
        _xor_map(builder, b, a, tuple(1 << i for i in range(6)))
    _xor_map(builder, a, norm, square)
    _xor_map(builder, b, norm, square_norm)
    erase_bilinear(builder, a, b, norm, outer.subfield_terms)
    if borrow_source:
        _change_basis(builder, ab, outer.coordinates, undo=True)
    else:
        _xor_map(builder, source, ab, outer.coordinates)
    builder.free(norm)
    if not borrow_source:
        builder.free(ab)


def inverse_xor(
    builder: Any, source: Any, target: Any, *, borrow_source: bool = False, compact_inner: bool = False
) -> None:
    """XOR the GF(4096) inverse on disjoint registers, with clean scratch."""
    if len(source) != 12 or len(target) != 12:
        raise ValueError("subtower inversion requires two 12-bit registers")
    outer = tower()
    with _inverse_factors(builder, source, borrow_source=borrow_source, compact_inner=compact_inner) as (
        a,
        b,
        inv,
    ):
        for factor, columns in ((a, outer.basis[:6]), (b, outer.basis[6:])):
            terms = tuple((x, y, linear(columns, word)) for x, y, word in outer.subfield_terms)
            _product_xor(builder, factor, inv, target, terms)


@contextmanager
def temporary_reciprocal(builder: Any, source: Any, target: Any) -> Iterator[None]:
    """Lend inverse(source) in a clean target. Only target is readable inside."""
    if len(source) != 12 or len(target) != 12:
        raise ValueError("Expected two GF(4096) words")
    outer = tower()
    with _inverse_factors(builder, source, borrow_source=True, compact_inner=True) as (a, b, inv):
        _product_xor(builder, a, inv, target[:6], outer.subfield_terms)
        _product_xor(builder, b, inv, target[6:], outer.subfield_terms)
        _change_basis(builder, target, outer.coordinates, undo=True)
        yield
        _change_basis(builder, target, outer.coordinates, undo=False)
        erase_bilinear(builder, a, inv, target[:6], outer.subfield_terms)
        erase_bilinear(builder, b, inv, target[6:], outer.subfield_terms)
