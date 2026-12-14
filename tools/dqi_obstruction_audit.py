"""Replay the four-block ranks and joint field consistency tests from the DQI study."""

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path

from dqi_bounded_synthesis import inputs
from dqi_mixed_patch_bound import basis, check_triangle
from dqi_patch_solver import Patch, restrict
from dqi_product_frame import convert, coordinates, inverse

from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/score338-20261213"


def span(rows):
    result = [0]
    for v in basis(rows).values():
        result += [x ^ v for x in result]
    return set(result) - {0}


def blocks(modes, mask, triangles):
    tri = [t for t in triangles if mask & t == t]
    assert len(tri) == 2 and tri[0] & tri[1] == 0
    groups = tri + [1 << i for i in range(14) if (mask ^ sum(tri)) >> i & 1]
    assert len(groups) == 4
    for t in tri:
        check_triangle(modes, t)
    p = Patch(modes, mask)
    assert p.n == 12 and len(p.outputs) == 10
    order = [i for i in range(14) if mask >> i & 1]

    def spaces(values):
        return [span([x for i, x in enumerate(values) if g >> order[i // 3] & 1]) for g in groups]

    a, c = spaces(p.factors), spaces(p.labels)
    dims = (4, 4, 2, 2)
    for banks in (a, c):
        for n in (1, 2, 3):
            for indexes in combinations(range(4), n):
                assert len(basis(v for j in indexes for v in banks[j])) == sum(dims[j] for j in indexes)
    for x, r in enumerate(p.rank):
        assert sum(d for d, g in zip(dims, c, strict=True) if any((x & v).bit_count() & 1 for v in g)) == r
    return p, a, c


def screen_all(p, a, c, labels):
    from dqi_patch_solver import activity

    tight = [int(x) for x in p.selectors[1:][activity(p.selectors[1:], labels).sum(axis=1) == p.rank[1:]]]
    counts = Counter()
    for label in sorted(set(labels)):
        owner = next((j for j, group in enumerate(c) if label in group), -1)
        indices = [x for x in tight if (x & label).bit_count() & 1]
        space = [1 << i for i in range(p.n)]
        for i in indices:
            space = restrict(space, p.factor(i)[0])
        passed, _ = gauss((p.pairing(i, space) << 1 | 1 for i in indices))
        name = "other" if owner < 0 else "triangle" if owner < 2 else "single"
        aligned = owner >= 0 and span(space) == a[owner]
        counts[f"{name}/{len(space)}/{'own' if aligned else 'different'}/{'pass' if passed else 'fail'}"] += 1
    return counts


def geometry():
    data = inputs()
    tri = read_json(EVIDENCE / "triplets.json")["checks"]
    study = read_json(EVIDENCE / "inverse-cuts.json")
    totals = {str(i): Counter() for i in (22, 23, 24)}
    cases = []
    for calls in (1308, 2187):
        modes = [
            row["terms"]
            for row in sorted(data["constraints"], key=lambda x: x["mode"])
            if row["calls"] == calls
        ]
        masks = data["challenge"]["models"][str(calls)]["eight_group_check"]["unresolved_36_labels"]
        for mask in masks:
            p, a, c = blocks(modes, mask, tri[str(calls)]["triangles"])
            totals["24"].update(screen_all(p, a, c, p.labels))
            for r in study["cases"]:
                if (r["job"]["sites"], r["job"]["mask"]) != (calls, mask):
                    continue
                for attempt in r["attempts"]:
                    labels = attempt["labels"]
                    if len(labels) == 22:
                        assert [sum(v in s for v in labels) for s in c] == [8, 8, 3, 3]
                    coords = [1 << i for i in range(p.n)]
                    for x in p.verify_conflict(labels, attempt):
                        coords = restrict(coords, p.factor(x)[0])
                    assert any(attempt["label"] in c[j] and span(coords) == a[j] for j in (0, 1))
                    totals[str(len(labels))].update(screen_all(p, a, c, labels))
            cases.append([calls, mask])
    return dict(masks=cases, all_labels=totals)


def gauss(rows):
    pivots = {}
    for row in rows:
        while row > 1 and row.bit_length() in pivots:
            row ^= pivots[row.bit_length()]
        if row == 1:
            return False, len(pivots)
        if row:
            pivots[row.bit_length()] = row
    return True, len(pivots)


def trace(field, x):
    total = 0
    for _ in range(12):
        total ^= x
        x = field.mul(x, x)
    return total


class FieldTest:
    def __init__(self):
        f = GF4096()
        self.orbit = f.exp[::105]
        tr = sum(trace(f, 1 << i) << i for i in range(12))
        self.dual = [
            sum(((tr & f.mul(1 << i, v)).bit_count() & 1) << i for i in range(12)) for v in range(4096)
        ]
        self.reverse = {x: i for i, x in enumerate(self.dual)}
        assert len(self.reverse) == 4096
        self.inv = {self.dual[x]: f.inv(x) for x in range(1, 4096)}

    def joint(self, labels, tight):
        def equations():
            for i, v in enumerate(labels):
                for x in tight:
                    if (v & x).bit_count() & 1:
                        yield (self.dual[self.inv[x]] << (12 * i + 1)) | 1
            for k in range(12):
                row = sum(((v >> k) & 1) << (12 * i + 1) for i, v in enumerate(labels))
                rhs = self.reverse[1 << k]
                for j in range(12):
                    yield row << j | ((rhs >> j) & 1)

        return gauss(equations())

    def inspect(self, labels):
        weights = [sum((v & x).bit_count() & 1 for v in labels) for x in range(1, 4096)]
        tight = [i + 1 for i, w in enumerate(weights) if w == 12]
        individual = all(
            gauss(self.inv[x] * 2 + 1 for x in tight if (v & x).bit_count() & 1)[0] for v in labels
        )
        joint, rank = self.joint(labels, tight)
        return dict(
            minimum=min(weights),
            tight=len(tight),
            individual=individual,
            joint=joint,
            rank_if_consistent=rank if joint else None,
            labels=labels,
        )

    def orbit_screen(self) -> dict:
        field = GF4096()
        weights = {x: sum((v & x).bit_count() & 1 for v in self.orbit) for x in range(1, 4096)}
        assert set(weights.values()) == {12, 16, 20, 24}
        tight = [x for x, w in weights.items() if w == 12]
        assert len(tight) == 156
        hits = [sum(((x & v).bit_count() & 1) << i for i, x in enumerate(tight)) for v in range(4096)]

        def consistent(mask):
            pivots = {}
            while mask:
                i = (mask & -mask).bit_length() - 1
                mask &= mask - 1
                row = self.inv[tight[i]] * 2 + 1
                while row > 1 and row.bit_length() in pivots:
                    row ^= pivots[row.bit_length()]
                if row == 1:
                    return False
                if row:
                    pivots[row.bit_length()] = row
            return True

        full = (1 << len(tight)) - 1
        counts = Counter()
        best = {}
        for x in field.exp[:105]:
            if all(consistent(hits[v] & ~hits[x]) for v in self.orbit):
                counts["single_pass"] += 1
            for y in range(1, 4096):
                mask = full & ~(hits[x] | hits[y])
                if not all(consistent(mask & hits[v]) for v in self.orbit):
                    continue
                counts["pairs_individual"] += 1
                good, rank = self.joint(
                    self.orbit + [x, y], [v for i, v in enumerate(tight) if mask >> i & 1]
                )
                if good:
                    counts["pairs_joint"] += 1
                    if rank > best.get("rank", 0):
                        best = dict(rank=rank, x=x, y=y)
        # The orbit is transitive, so remove 1 and allow any two additions.
        # Every old weight-12 selector hitting 1 needs at least one new hit.
        # Higher weights remain above 12 even after removal.
        for x in range(2, 4096):
            missing = hits[1] & ~hits[x]
            for y in range(x, 4096):
                if missing & ~hits[y]:
                    continue
                counts["swap_rank_pass"] += 1
                mask = (full & ~(hits[x] | hits[y])) | (hits[1] & (hits[x] ^ hits[y]))
                if all(consistent(mask & hits[v]) for v in self.orbit[1:] + [x, y]):
                    counts["swap_pass"] += 1
        assert not counts["single_pass"] and not counts["swap_pass"]
        return dict(
            single_trials=105,
            single_pass=0,
            swap_trials=4094 * 4095 // 2,
            swap_pass=0,
            ordered_pair_trials=105 * 4095,
            **counts,
            best=best,
        )


def run(output):
    data = read_json(EVIDENCE / "alternate-frames.json")
    assert coordinates(list(zip(*data["terms"], strict=True))) == tuple(
        data["frame"][k] for k in ("left", "right", "output")
    )
    f = FieldTest()
    inv = inverse(data["frame"]["output"])
    control = f.inspect([convert(inv, v) for v in data["terms"][2]])
    assert control["joint"] and control["individual"]
    trials = {name: f.inspect(case["canonical"]) for name, case in data["trials"].items()}
    family = f.orbit_screen()
    best = f.inspect(f.orbit + [family["best"]["x"], family["best"]["y"]])
    nominee = read_json(EVIDENCE / "orbit41.json")
    assert nominee["canonical"] == best["labels"]
    patch = Patch(data["terms"], 16383)
    for case in [*data["trials"].values(), nominee]:
        assert case["canonical"] == [convert(inv, convert(patch.outputs, y)) for y in case["labels"]]
        assert case["screen"] == patch.screen(case["labels"], proof=True)
    paths = ["triplets", "inverse-cuts", "alternate-frames", "orbit41"]
    write_json(
        output,
        dict(
            driver=sha256(Path(__file__)),
            inputs={k: sha256(EVIDENCE / (k + ".json")) for k in paths},
            geometry=geometry(),
            control=control,
            trials=trials,
            orbit=family,
            best=best,
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    if not __debug__:
        raise ValueError("Enable assertions for this research replay")
    run(parser.parse_args().output)
