"""Check the three-term conflict by field enumeration without solving for normalized endpoints."""

import argparse
from collections import Counter
from itertools import combinations, product
from pathlib import Path

from dqi_history_depth import runtime

from qcompile.io import read_json, sha256, write_json


def replay(field, lists):
    mul = field.mul

    def inverse(a):
        v = a
        for _ in range(10):
            v = mul(mul(v, v), a)
        return mul(v, v)

    def trace(a):
        value = 0
        for _ in range(12):
            value ^= a
            a = mul(a, a)
        return value

    tr = [trace(a) for a in range(4096)]

    def selectors(labels):
        return {s for s in range(1, 4096) if sum(tr[mul(s, v)] for v in labels) == 12}

    tight = selectors(lists[0])
    if len(tight) != 30 or any(
        selectors(labels) != tight or labels[:39] != lists[0][:39] for labels in lists
    ):
        raise ValueError("different tight system")
    t, p, q = [{inverse(s) for s in tight if tr[mul(s, lists[0][i])]} for i in (1, 9, 35)]

    def values(rows, bit):
        return {a for a in range(4096) if all(tr[mul(a, x)] == bit for x in rows)}

    desired = values(t, 1)
    left, right = values(p, 1), values(q, 1)
    cross = values(p & q, 0)
    first, second = values(t & p, 0), values(t & q, 0)
    if len(cross) != 16 or len(first) != 256 or len(second) != 64:
        raise ValueError("unexpected cross-bracket domain")
    counts = Counter()
    all_values = set()
    table = {c: {x: mul(c, x) for x in first} for c in cross}
    for g, h in product(sorted(left), sorted(right)):
        # Write a candidate endpoint by its two brackets (x,y) against plane 9.
        # The brackets against plane 35 then follow from the determinant identity.
        inv = inverse(g)
        allowed = {mul(g, v) for v in second}
        for a, b, c, d in product(cross, repeat=4):
            if mul(a, d) ^ mul(b, c) != mul(g, h):
                continue
            counts[str(g)] += 1
            endpoints = [
                (x, y)
                for x in first
                for y in first
                if (x or y) and table[c][x] ^ table[a][y] in allowed and table[d][x] ^ table[b][y] in allowed
            ]
            determinants = {mul(inv, mul(x, v) ^ mul(y, u)) for (x, y), (u, v) in combinations(endpoints, 2)}
            if len(endpoints) != 15 or len(determinants) != 35 or determinants & desired:
                raise ValueError("three-term exclusion failed")
            all_values.update(determinants)
    if sum(counts.values()) != 36:
        raise ValueError("incomplete matrix replay")
    return dict(
        tight=len(tight),
        required=[sorted(v) for v in (desired, left, right)],
        matrices_by_g9={str(g): counts[str(g)] for g in left},
        attainable=sorted(all_values),
        shared_counts=[len(t & p), len(t & q), len(p & q)],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    directory = args.directory
    reg = read_json(directory / "registration.json")
    if sha256(args.backend) != reg["backend"]:
        raise ValueError("different backend")
    paths = [directory / f"{x}-{y}.json" for x, y in reg["queue"]]
    _, _, _, native_field = runtime(args.backend)
    result = replay(native_field, [read_json(p)["labels"] for p in paths])
    write_json(
        directory / "replay.json",
        dict(
            driver=sha256(Path(__file__)),
            backend=reg["backend"],
            inputs={p.name: sha256(p) for p in paths},
            result=result,
        ),
    )
