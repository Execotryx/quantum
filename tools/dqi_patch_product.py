"""Exact single-layer Boolean products and reversible dirty-accumulator tests."""

import tempfile
from itertools import combinations
from pathlib import Path

import numpy as np
from dqi_product_frame import convert, inverse

from qcompile.io import sha256

PAIRS = tuple(combinations(range(24), 2))


def bits(x):
    while x:
        yield (x & -x).bit_length() - 1
        x &= x - 1


def original(modes):
    return [(x, y << 12, z) for x, y, z in zip(*modes, strict=True)]


def coefficients(terms):
    """Return the 276 quadratic and 24 linear output masks. All gates fix zero."""
    quad = {pair: 0 for pair in PAIRS}
    linear = [0] * 24
    for a, b, z in terms:
        if not (0 < a < 1 << 24 and 0 < b < 1 << 24 and a != b and 0 < z < 4096):
            raise ValueError("Invalid product")
        for i in bits(a):
            for j in bits(b):
                if i == j:
                    linear[i] ^= z
                else:
                    quad[min(i, j), max(i, j)] ^= z
    return list(quad.values()), linear


def check(terms, control, cost):
    if len(terms) != cost:
        raise ValueError("Unexpected product count")
    quad, linear = coefficients(terms)
    expected, base = coefficients(control)
    if quad != expected:
        raise ValueError("Quadratic coefficient mismatch")
    return [a ^ b for a, b in zip(linear, base, strict=True)]


def transfer(terms, source, target):
    """Pull back input forms and push output directions through a common field."""

    def columns(start, end, name):
        return [convert(end[name], v) for v in inverse(start[name])]

    left = columns(target, source, "left")
    right = columns(target, source, "right")
    out = columns(source, target, "output")
    inputs = left + [v << 12 for v in right]

    def pull(mask):
        return sum(((v & mask).bit_count() & 1) << j for j, v in enumerate(inputs))

    return [(pull(a), pull(b), convert(out, z)) for a, b, z in terms]


def lower(terms, correction):
    """Expose independent input parities and a single dirty output direction."""
    lines = []
    for a, b, z in terms:
        p = next(bits(a))
        frame = [f"CX q{i} q{p}" for i in bits(a) if i != p]
        # Express the second parity after the first pivot has been overwritten.
        if b >> p & 1:
            b ^= a ^ (1 << p)
        q = next(bits(b & ~(1 << p)))
        frame.extend(f"CX q{i} q{q}" for i in bits(b) if i != q)
        r = next(bits(z))
        frame.extend(f"CX q{24 + r} q{24 + i}" for i in bits(z) if i != r)
        lines.extend(frame)
        lines.append(f"CCX q{p} q{q} q{24 + r}")
        lines.extend(reversed(frame))
    for i, z in enumerate(correction):
        lines.extend(f"CX q{i} q{24 + j}" for j in bits(z))
    return "\n".join(lines) + "\n"


def native(km, terms, control, cost):
    correction = check(terms, control, cost)
    program = lower(terms, correction)
    with tempfile.TemporaryDirectory() as tmp:
        kmx = Path(tmp) / "gate.kmx"
        kmx.write_text(program, encoding="ascii")
        kmb = kmx.with_suffix(".kmb")
        km.Circuit.from_file(kmx, format="kmx").to_file(kmb, format="kmb")
        circuit = km.Circuit.from_file(kmb, format="kmb")
        digest = sha256(kmb)
        if circuit.num_qubits != 36 or circuit.operation_statistics().num_toffoli_like != cost:
            raise ValueError("Physical product resources changed")
        rng = np.random.default_rng(36071)
        operands = [(1 << i) | (1 << (12 + j)) for i in range(12) for j in range(12)]
        operands.extend(map(int, rng.integers(0, 1 << 24, size=112)))
        words = np.array([v | int(rng.integers(1, 4096)) << 24 for v in operands])
        result = words.copy()
        for i, v in enumerate(operands):
            for a, b, z in control:
                if (a & v).bit_count() & (b & v).bit_count() & 1:
                    result[i] ^= z << 24
        wires = km.array([km.q(i) for i in range(36)])
        positions = np.arange(36)[:, None]
        sim = km.Simulator(batch_size=256, seed=36071)
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(wires, ((words >> positions) & 1).astype(bool))
        for expected in (result, words):
            sim.do(circuit)
            if sim.read_phase_flipped_across_shots().any() or not np.array_equal(
                sim.read_across_shots(wires), (expected >> positions) & 1
            ):
                raise ValueError("Wrong value, phase or restoration")
    return dict(
        kmb=digest,
        ccx=cost,
        cx=sum(line.startswith("CX ") for line in program.splitlines()),
        qubits=36,
        basis=144,
        extra=112,
        restored=True,
        phase_clean=True,
        correction=correction,
    )
