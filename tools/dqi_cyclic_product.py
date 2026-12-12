"""Asymmetric binary field multiplication with three order-13 orbits and two free terms."""

import argparse
import itertools
from collections import Counter
from pathlib import Path

import numpy as np

from qcompile.dqi.field import GF4096
from qcompile.io import write_json


def odd_dependency(values) -> bool:
    """Test inconsistency of the binary equations L(value) = 1."""
    pivots = {}
    for value in values:
        row = (value << 1) | 1
        while row > 1:
            k = row.bit_length()
            if k not in pivots:
                pivots[k] = row
                break
            row ^= pivots[k]
        if row == 1:
            return True
    return False


def contractions(field):
    # The low bit of a field product is a non-degenerate pairing.
    weights = [sum(field.exp[j + i * 315] & 1 for i in range(13)) for j in range(315)]
    histogram = Counter()
    passed = []
    for a, b in itertools.combinations_with_replacement(range(315), 2):
        total = [weights[i] + weights[(i + a) % 315] + weights[(i + b) % 315] for i in range(315)]
        histogram[min(total)] += 1
        if min(total) < 12:
            continue
        tight = [j + k * 315 for j, w in enumerate(total) if w == 12 for k in range(13)]
        if any(
            odd_dependency(field.exp[-j % 4095] for j in tight if field.exp[(j + t) % 4095] & 1)
            for t in (0, a, b)
        ):
            continue
        passed.append((a, b))
    return {"minimum_distance": dict(sorted(histogram.items())), "inverse_survivors": len(passed)}, passed


def collision(field, slope, allowed):
    """Search exact projective collisions, retaining the target coordinate separately."""
    if not 1 <= slope <= 11:
        raise ValueError("All three actions must be nontrivial")
    powers = [1 << i for i in range(12)]
    exponents = [(x, y) for x in powers for y in powers if (x - 1 + slope * (y - 1)) % 13 == 0]
    if exponents.pop(0) != (1, 1) or len(exponents) != 10:
        raise ValueError("Unexpected orbit character")
    a, b = np.divmod(np.arange(315 * 4095, dtype=np.int32), 4095)
    exp = np.array(field.exp, dtype=np.int16)
    log = np.array(field.log, dtype=np.int16)

    def column(x, y):
        return exp[(a * x + b * y) % 4095]

    base = column(*exponents[0])
    target = column(1, 1) ^ base
    delta = np.stack([column(x, y) ^ base for x, y in exponents[1:]], axis=1)
    p = delta[np.arange(len(a)), np.argmax(delta != 0, axis=1)]
    if np.any((p == 0) & (target != 0)):
        raise ValueError("Unexpected two-orbit witness")

    def normalize(v):
        return np.where(v, 1 + (log[v] - log[p]) % 4095, 0)

    normalized = np.stack([normalize(row) for row in delta.T], axis=1)
    residual = normalize(target)
    order = np.lexsort((residual, *normalized.T))
    # Every collision class is contiguous. Enumerate all pairs when a class
    # contains distinct normalized targets. Constant columns add no rank.
    equal = np.all(normalized[order[1:]] == normalized[order[:-1]], axis=1)
    changes = np.flatnonzero(equal & (residual[order[1:]] != residual[order[:-1]]))
    found = []
    for boundary in changes:
        lo = hi = int(boundary)
        while lo and equal[lo - 1]:
            lo -= 1
        while hi < len(equal) and equal[hi]:
            hi += 1
        for i in order[lo : boundary + 1]:
            for j in order[boundary + 1 : hi + 1]:
                if residual[i] != residual[j] and tuple(sorted((int(a[i]), int(a[j])))) in allowed:
                    found.append((int(a[i]), int(b[i]), int(a[j]), int(b[j])))
    return {
        "slope": slope,
        "representatives": len(a),
        "target_changes": len(changes),
        "witnesses": sorted(set(found)),
    }


def main(output: Path):
    field = GF4096()
    stats, passed = contractions(field)
    print(stats, flush=True)
    rows = []
    for slope in range(1, 12):
        row = collision(field, slope, set(passed))
        print(slope, row["target_changes"], len(row["witnesses"]), flush=True)
        rows.append(row)
    write_json(
        output,
        {
            "scope": "three complete paired orbits of order 13 plus at most two arbitrary terms",
            "contractions": stats,
            "rows": rows,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
