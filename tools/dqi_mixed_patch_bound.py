"""Necessary product counts for complete triplets of the two v2 field templates.

A product may mix the two input banks. Only one nonlinear layer is allowed.
The accompanying research note gives the rank and inverse-pairing arguments.
"""

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from qcompile.io import read_json, sha256, write_json

SOURCE = Path(__file__).resolve().parents[1] / "docs/evidence/dqi-product-audit-20261212/constraints.json"
PIN = "61e4df33cb9b7e40bc6666c5852b2f359745dc49b91ea9984acdbc5759fe2375"


def basis(rows):
    pivots = {}
    for word in rows:
        while word and word.bit_length() in pivots:
            word ^= pivots[word.bit_length()]
        if word:
            pivots[word.bit_length()] = word
    return pivots


def coordinates(rows):
    pivots = basis(rows)
    result = []
    for word in rows:
        coord = 0
        for j, i in enumerate(sorted(pivots, reverse=True)):
            if word >> (i - 1) & 1:
                word ^= pivots[i]
                coord |= 1 << j
        assert word == 0
        result.append(coord)
    return result, len(pivots)


def inverse4(matrix):
    rows = [v | (16 << i) for i, v in enumerate(matrix)]
    for i in range(4):
        j = next(j for j in range(i, 4) if rows[j] >> i & 1)
        rows[i], rows[j] = rows[j], rows[i]
        for j in range(4):
            if j != i and rows[j] >> i & 1:
                rows[j] ^= rows[i]
    assert [v & 15 for v in rows] == [1, 2, 4, 8]
    return sum((v >> 4) << (4 * i) for i, v in enumerate(rows))


def slices(terms, mask):
    (a, n), (b, m), (c, k) = [
        coordinates([v for j, v in enumerate(mode) if mask >> (j // 3) & 1]) for mode in terms
    ]
    assert n == m
    matrices = np.zeros((1 << k, n), dtype=np.uint16)
    selectors = np.arange(1 << k)
    for x, y, z in zip(a, b, c, strict=True):
        toggle = np.where(np.bitwise_count(selectors & z) & 1, y, 0).astype(np.uint16)
        for i in range(n):
            if x >> i & 1:
                matrices[:, i] ^= toggle
    return matrices


def check_triangle(terms, mask):
    tables = slices(terms, mask)
    assert tables.shape == (16, 4)
    inverse = {i: inverse4(list(map(int, tables[i]))) for i in range(1, 16)}
    for heavy, column in combinations_with_activation():
        rows = [v for i, v in inverse.items() if i != heavy and (i & column).bit_count() % 2]
        assert len(rows) == 7
        # No linear functional on these seven inverse matrices is constantly one.
        assert len(basis(rows)) < len(basis(v | 65536 for v in rows))


def combinations_with_activation():
    for heavy in range(1, 16):
        for column in range(1, 16):
            if (heavy & column).bit_count() & 1:
                yield heavy, column


def rank_profile(matrices):
    # Packed row elimination across all scalar output projections in parallel.
    work = matrices.copy()
    for i in range(work.shape[1]):
        for j in range(i + 1, work.shape[1]):
            a, b = work[:, i], work[:, j]
            swap = np.where(b > a, a ^ b, 0).astype(np.uint16)
            a ^= swap
            b ^= swap
        pivot = work[:, i, None]
        rest = work[:, i + 1 :]
        rest[:] = np.minimum(rest, rest ^ pivot)
    return np.count_nonzero(work, axis=1)


def walsh(values):
    result = values.astype(np.int64)
    width = 1
    while width < len(values):
        blocks = result.reshape(-1, 2 * width)
        old = blocks[:, :width].copy()
        blocks[:, :width] += blocks[:, width:]
        blocks[:, width:] = old - blocks[:, width:]
        width *= 2
    return result


def column_candidates(w, limit):
    # Restrict to projections annihilating one output column or a pair.
    # A neighbour can repeat, up to its own single-column multiplicity cap.
    z = walsh(w)
    size = len(w)
    multiplicity = limit - (2 * (z[0] + z) + size - 1) // size
    multiplicity[0] = 0
    live = np.flatnonzero(multiplicity > 0)
    while len(live):
        keep = []
        for i in live:
            common = z[0] + z[i] + z[live] + z[live ^ i]
            eligible = (common * 2 <= (limit - 2) * size) | (live == i)
            if multiplicity[live[eligible]].sum() >= limit:
                keep.append(i)
        if len(keep) == len(live):
            break
        live = np.array(keep, dtype=np.int64)
    return live


def split_outputs(terms, mask, live, triangles):
    # Only pure output directions survive, so the component minima add.
    groups = [j for j in range(14) if mask >> j & 1]
    labels, _ = coordinates([v for j, v in enumerate(terms[2]) if mask >> (j // 3) & 1])

    def span(part):
        space = {0}
        for i, v in enumerate(labels):
            if part >> groups[i // 3] & 1:
                space |= {x ^ v for x in space}
        return space - {0}

    if len(groups) == 6:
        parts = [t for t in triangles if t & mask == t and (mask ^ t) in triangles]
    else:
        parts = [1 << i for i in groups]
    for part in parts:
        first, second = span(part), span(mask ^ part)
        if first.isdisjoint(second) and set(live) <= first | second:
            return part
    return None


def exclude_patch(terms, mask, triangles, matrices, w, limit):
    live = column_candidates(w, limit)
    if not len(live):
        return None
    assert w.tolist() == [len(basis(map(int, m))) for m in matrices]
    split = split_outputs(terms, mask, live, triangles)
    info = dict(mask=mask, columns=len(live))
    if split is not None:
        return dict(**info, split=split)
    hits = (np.bitwise_count(np.arange(len(w))[:, None] & live) & 1).astype(np.int64)
    # Floating point finds weights. Only the checked integer inequality is used.
    fit = linprog(np.ones(len(live)), A_ub=-hits, b_ub=-w, method="highs")
    assert fit.success
    weights = np.rint(-fit.ineqlin.marginals * 10**7).astype(np.int64)
    assert 0 <= weights.min() and weights.max() <= 10**7
    demand = int(weights @ w)
    supply = int(max(weights @ hits))
    assert demand > limit * supply
    return dict(**info, demand=demand, capacity=supply)


def screen(terms):
    for mode in terms:
        assert len(mode) == 42
        assert all(a ^ b == c and a and b and c for a, b, c in zip(mode[::3], mode[1::3], mode[2::3]))
    # Each active three-term group contributes exactly two independent factors per side.
    active = np.array(
        [
            sum(
                1 << i for i in range(14) if any((x & v).bit_count() & 1 for v in terms[2][3 * i : 3 * i + 2])
            )
            for x in range(4096)
        ]
    )
    widths = {}
    for n in range(8):
        for subset in combinations(range(14), n):
            mask = sum(1 << i for i in subset)
            widths[mask] = tuple(len(basis(v for i in subset for v in t[3 * i : 3 * i + 2])) for t in terms)
    deficit = np.zeros(1 << 14, dtype=np.int64)
    for mask, (left, right, _) in widths.items():
        deficit[mask] = min(2 * mask.bit_count(), 4 * mask.bit_count() - left - right)
    triangles = []
    stats = {}
    details = []
    for mask, dims in widths.items():
        n = mask.bit_count()
        if not n:
            continue
        tally = stats.setdefault(str(n), Counter())
        threshold = 2048 * (2 if n >= 6 else 1)
        if deficit[active & mask].sum() < threshold:
            tally["rank_sum"] += 1
            continue
        embedded = [t for t in triangles if mask & t == t]
        if n == 3:
            check_triangle(terms, mask)
            triangles.append(mask)
            tally["inverse"] += 1
        elif n <= 5 and embedded:
            assert len(embedded) == 1 and dims == (2 * n - 2,) * 3
            tally["direct_sum"] += 1
        elif n == 5:
            assert dims == (8, 8, 10)
            assert all(widths[mask ^ (1 << i)] == (8, 8, 8) for i in range(14) if mask >> i & 1)
            tally["spread"] += 1
        elif n in (6, 7):
            limit = 3 * n - 2
            matrices = slices(terms, mask)
            profile = rank_profile(matrices)
            if profile.sum() * 2 > limit * len(profile):
                tally["exact_rank_sum"] += 1
                continue
            proof = exclude_patch(terms, mask, triangles, matrices, profile, limit)
            if proof is None:
                tally["empty_core"] += 1
            else:
                tally["split" if "split" in proof else "dual"] += 1
                details.append(proof)
        else:
            raise ValueError("Unresolved patch")
    assert len(triangles) == 3 and sum(sum(row.values()) for row in stats.values()) == 9907
    return dict(counts=stats, triangles=triangles, details=details)


if __name__ == "__main__":
    if not __debug__ or sha256(SOURCE) != PIN:
        raise ValueError("Require enabled assertions and the original templates")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = read_json(SOURCE)
    checks = {}
    for calls in (1308, 2187):
        modes = {row["mode"]: row["terms"] for row in rows if row["calls"] == calls}
        checks[str(calls)] = screen([modes[i] for i in range(3)])
    write_json(args.output, dict(templates=PIN, driver=sha256(Path(__file__)), checks=checks))
