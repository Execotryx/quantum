"""Recover the two native product coordinate systems and test no-scratch reversible lowering."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from dqi_history_depth import runtime
from dqi_triple_replay import EVIDENCE

from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json

CONSTRAINTS = EVIDENCE.parent / "dqi-product-audit-20261212/constraints.json"


def product(terms, a, b):
    value = 0
    for x, y, z in terms:
        if (x & a).bit_count() & (y & b).bit_count() & 1:
            value ^= z
    return value


def convert(columns, x):
    result = 0
    while x:
        result ^= columns[(x & -x).bit_length() - 1]
        x &= x - 1
    return result


def inverse(columns):
    table = {convert(columns, i): i for i in range(4096)}
    if len(table) != 4096:
        raise ValueError("Singular input frame")
    return [table[1 << i] for i in range(12)]


def coordinates(terms):
    """Normalize the isotope at (1,1), then embed the pinned primitive element."""
    left = inverse([product(terms, 1 << i, 1) for i in range(12)])
    right = inverse([product(terms, 1, 1 << i) for i in range(12)])
    unit = product(terms, 1, 1)

    def mul(x, y):
        return product(terms, convert(left, x), convert(right, y))

    field = GF4096()
    for g in range(1, 4096):
        powers = [unit]
        for _ in range(12):
            powers.append(mul(powers[-1], g))
        if convert(powers, field.modulus):
            continue
        out = powers[:12]
        inverse(out)
        a = [convert(left, x) for x in out]
        b = [convert(right, x) for x in out]
        for i in range(12):
            for j in range(12):
                if product(terms, a[i], b[j]) != convert(out, field.mul(1 << i, 1 << j)):
                    raise ValueError("Wrong field tensor")
        return a, b, out
    raise ValueError("No field embedding")


def lower(terms):
    """Realize |x,y,z> -> |x,y,z + M(x,y)> with one CCX per term."""
    lines = []
    for triple in terms:
        frame, pivots = [], []
        for bank, form in enumerate(triple):
            if not 0 < form < 4096:
                raise ValueError("Invalid term")
            wires = [12 * bank + j for j in range(12) if form >> j & 1]
            pivots.append(wires[0])
            for other in wires[1:]:
                a, b = (wires[0], other) if bank == 2 else (other, wires[0])
                frame.append(f"CX q{a} q{b}\n")
        lines.extend(frame)
        lines.append("CCX " + " ".join(f"q{x}" for x in pivots) + "\n")
        lines.extend(reversed(frame))
    return "".join(lines)


def audit(backend: Path, output: Path):
    if sha256(backend) != read_json(EVIDENCE / "registration.json")["backend"]:
        raise ValueError("Unexpected backend")
    _, km, _, _ = runtime(backend)
    field = GF4096()
    rows = read_json(CONSTRAINTS)
    results = []
    for calls in (1308, 2187):
        group = {r["mode"]: r["terms"] for r in rows if r["calls"] == calls}
        terms = list(zip(group[0], group[1], group[2], strict=True))
        left, right, out = coordinates(terms)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "product.kmx"
            path.write_text(lower(terms), encoding="ascii")
            kmb = path.with_suffix(".kmb")
            km.Circuit.from_file(path, format="kmx").to_file(kmb, format="kmb")
            circuit = km.Circuit.from_file(kmb, format="kmb")
            if circuit.num_qubits != 36 or circuit.operation_statistics().num_toffoli_like != 42:
                raise ValueError("Lowering cost changed")
            rng = np.random.default_rng(36071)
            cases = [(1 << i, 1 << j) for i in range(12) for j in range(12)]
            cases.extend((int(x), int(y)) for x, y in rng.integers(0, 4096, size=(112, 2)))
            words = np.array(
                [
                    convert(left, a) | (convert(right, b) << 12) | (int(rng.integers(4096)) << 24)
                    for a, b in cases
                ]
            )
            expected = words ^ np.array([convert(out, field.mul(a, b)) << 24 for a, b in cases])
            all_wires = km.array([km.q(j) for j in range(36)])
            bits = np.arange(36)[:, None]
            sim = km.Simulator(batch_size=256, seed=36071)
            sim.use_same_registers_as(circuit)
            sim.write_across_shots(all_wires, ((words >> bits) & 1).astype(bool))
            for goal in (expected, words):
                sim.do(circuit)
                if sim.read_phase_flipped_across_shots().any() or not np.array_equal(
                    sim.read_across_shots(all_wires), (goal >> bits) & 1
                ):
                    raise ValueError("Native product, inverse or phase failed")
            results.append(
                {
                    "sites": calls,
                    "terms": len(terms),
                    "left": left,
                    "right": right,
                    "output": out,
                    "kmb": sha256(kmb),
                    "basis_pairs": 144,
                    "extra_pairs": 112,
                    "qubits": 36,
                }
            )
    write_json(output, {"templates": sha256(CONSTRAINTS), "backend": sha256(backend), "controls": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    audit(**vars(parser.parse_args()))
