"""Reconstruct the Q900 scan polynomial independently using maximum-weight controls."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from dqi_root_invariants import identify

from qcompile.dqi.decoder import _add, _divide, _multiply
from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json


def binary_map(raw, expected):
    """Solve the word basis on calibration pairs and require a bijection."""
    pivots = {}
    for a, b in zip(raw.tolist(), expected.tolist(), strict=True):
        while a:
            i = a.bit_length() - 1
            if i not in pivots:
                pivots[i] = a, b
                break
            x, y = pivots[i]
            a ^= x
            b ^= y
        if not a and b:
            raise ValueError("Inconsistent calibration")
    if len(pivots) != 12:
        raise ValueError("Rank deficient calibration")
    table = np.zeros(4096, dtype=np.uint16)
    for i in range(12):
        n = 1 << i
        a, b = pivots[i]
        table[n : 2 * n] = table[:n] ^ table[a ^ n] ^ b
    if not np.bincount(table, minlength=4096).all():
        raise ValueError("Singular coordinate system")
    return table


def locator(points, field):
    result = [1]
    for point in points:
        result = _multiply(result, [int(point), 1], field)
    return result


def degree_gcd(a, b, field):
    while b != [0]:
        a, b = b, _divide(a, b, field)[1]
    return len(a) - 1


def interpolate(nodes, values, field, mul):
    """Interpolate all lanes with fixed leading coefficient one."""
    product = locator(nodes, field)
    result = np.tile(np.array(product, dtype=np.uint16), (values.shape[1], 1))
    for node, row in zip(nodes, values, strict=True):
        basis, _ = _divide(product, [int(node), 1], field)
        scale = field.inv(field.evaluate(basis, int(node)))
        result[:, :-1] ^= mul[mul[row, scale][:, None], np.array(basis)]
    return result


def discrepancy_roots(polynomial, true, padding, field):
    difference = _add(polynomial, _multiply(true, padding, field))
    if difference == [0]:
        return []
    derivative = [v if i % 2 else 0 for i, v in enumerate(difference) if i]
    return [v for v in range(4096) if field.evaluate(difference, v) == field.evaluate(derivative, v) == 0]


def analyze(support, raw, positions):
    field = GF4096()
    exp = np.array(field.exp, dtype=np.uint16)
    log = np.array(field.log, dtype=np.int16)
    mul = exp[(log[:, None] + log) % 4095]
    mul[0] = mul[:, 0] = 0
    anchors = np.flatnonzero(support[:, 8:1536].sum(0) == 35) + 8
    nodes = exp[positions]
    # Weight 35 fixes the entire monic polynomial without any padding assumption.
    targets = np.ones((len(nodes), len(anchors)), dtype=np.uint16)
    for j, k in enumerate(anchors):
        for point in exp[support[:, k]]:
            targets[:, j] = mul[targets[:, j], nodes ^ point]
    decoded = np.empty_like(raw)
    for j, row in enumerate(raw):
        decoded[j] = binary_map(row[anchors], targets[j])[row]
    polynomials = interpolate(nodes[:35], decoded[:35], field, mul)
    values = np.ones((4095, support.shape[1]), dtype=np.uint16)
    for coefficients in polynomials[:, -2::-1].T:
        values = mul[values, exp[:, None]] ^ coefficients
    if not np.array_equal(values[positions], decoded):
        raise ValueError("Polynomial mismatch on raw word")
    cases = []
    counts = {}
    repeated_lanes = []
    double_roots = {}
    for j, polynomial in enumerate(polynomials.tolist()):
        true = locator(exp[support[:, j]], field)
        quotient, remainder = _divide(polynomial, true, field)
        derivative = [v if k % 2 else 0 for k, v in enumerate(polynomial) if k]
        repeated = degree_gcd(polynomial, derivative, field)
        if repeated:
            repeated_lanes.append(j)
        if remainder != [0] and len(true) in (31, 34):
            padding = [0, 1911, 319, 318, 0, 1] if len(true) == 31 else [3633, 1, 1]
            double_roots[j] = discrepancy_roots(polynomial, true, padding, field)
        if j < 2048 and len(true) == 31 and remainder == [0]:
            key = str(quotient)
            counts[key] = counts.get(key, 0) + 1
        if j < 8 or (j < 2048 and (repeated or remainder != [0])):
            cases.append(
                {
                    "lane": j,
                    "polynomial": polynomial,
                    "weight": len(true) - 1,
                    "common_degree": degree_gcd(polynomial, true, field),
                    "derivative_gcd_degree": repeated,
                    "padding": quotient if remainder == [0] else None,
                }
            )
    return {
        "weight35_calibration": anchors.tolist(),
        "weight30_padding": counts,
        "observations": cases,
        "derivative_gcd_nonconstant": repeated_lanes,
        "double_roots_of_difference": double_roots,
        "mismatching_root_sets": np.flatnonzero(((values == 0) != support).any(0)).tolist(),
        "words_checked": int(raw.size),
        "polynomials_sha256": hashlib.sha256(polynomials.astype("<u2").tobytes()).hexdigest(),
    }


def run(source: Path, output: Path):
    receipt = source / "roots.json"
    record = read_json(receipt)["probe"]
    with np.load(source / "words.npz") as data:
        support = data["supports"]
        probes = np.unpackbits(data["probes"], axis=2, bitorder="little")
    if probes.shape != (4024, 12, 2304) or support.shape != (4095, 2304):
        raise ValueError("Incomplete diagnostic panel")
    hits = np.asarray(~probes.any(1))
    positions, cases = identify(hits[:, :2048], support[:, :2048])
    if (
        record["positions"] != positions
        or record["cases"] != cases
        or record["hits_sha256"] != hashlib.sha256(hits.tobytes()).hexdigest()
        or record["support_sha256"] != hashlib.sha256(support.tobytes()).hexdigest()
    ):
        raise ValueError("Changed root evidence")
    raw = (1 << np.arange(12, dtype=np.uint16)) @ probes
    result = analyze(support, raw, positions)
    result["raw_word_sha256"] = hashlib.sha256(raw.astype("<u2").tobytes()).hexdigest()
    summary = {}
    for j in range(4):
        for k, name in enumerate(("scale", "change_value", "move", "shift")):
            lanes = set(range(2048 + 64 * j + k, 2048 + 64 * (j + 1), 4))
            summary[f"{2 * j}-{name}"] = {
                "value_failures": len(lanes.intersection(record["value_failures"])),
                "wrong_roots": len(lanes.intersection(result["mismatching_root_sets"])),
                "repeated": len(lanes.intersection(result["derivative_gcd_nonconstant"])),
            }
    result["perturbations"] = summary
    write_json(output, {"root_receipt": sha256(receipt), **result})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
