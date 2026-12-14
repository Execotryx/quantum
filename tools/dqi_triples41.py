"""Extend the two most constrained planes to each third term, then jointly synthesize."""

import argparse
import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from itertools import chain, combinations, permutations, product
from pathlib import Path

from dqi_bounded_synthesis import SPEC, comparison, inputs, registration, templates
from dqi_history_depth import runtime
from dqi_mixed_patch_bound import basis
from dqi_normalized41 import QUEUE, SURVEY, SURVEY_SHA, anchors, bracket, endpoint_space, physical
from dqi_obstruction_audit import EVIDENCE, FieldTest, span
from dqi_orbit41 import CANONICAL, FIELD, PINS, SECONDS, affine, map_pair, pair_cuts, solve, system
from dqi_patch_product import original, transfer

from qcompile.io import identity, read_json, sha256, write_json

PREVIOUS = EVIDENCE / "normalized/replay.json"
PREVIOUS_SHA = "fe69da03954431668a2f676800474b8361ff580b57fe58b66da159572fbfd64e"
DRIVER = Path(__file__).resolve()


def condition(words, index, value):
    """Restrict the shared affine parameters to one determinant, preserving correlations."""
    rows = [w[:] for w in words]
    while any(rows[index][1:]):
        pivot = next(j for j, d in enumerate(rows[index]) if j and d)
        mask = rows[index][pivot] & -rows[index][pivot]
        uses = [j for j, d in enumerate(rows[index]) if (d ^ (value if j == 0 else 0)) & mask]
        for row in rows:
            v = row[pivot]
            if v:
                for j in uses:
                    row[j] ^= v
            row.pop(pivot)
    if rows[index][0] != value:
        raise ValueError("impossible determinant")
    return rows


def projection(row):
    return sorted(row[0] ^ d for d in span(row[1:]) | {0})


def matrices(space, target):
    """Join products with the required XOR, keeping one representative per binary basis orbit."""

    def mix(x, y):
        return permutations((x, y, x ^ y), 2)

    pairs: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for a, d in product(space, repeat=2):
        pairs[FIELD.mul(a, d)].append((a, d))
    seen = set()
    for v, diagonal in pairs.items():
        for (a, d), (b, c) in product(diagonal, pairs.get(target ^ v, [])):
            if (a, b, c, d) in seen:
                continue
            for (r, t), (s, u) in zip(mix(a, c), mix(b, d), strict=True):
                for top, bottom in zip(mix(r, s), mix(t, u), strict=True):
                    seen.add((*top, *bottom))
            yield a, b, c, d


def strongest(f, active):
    ranks = {}
    for i, j in combinations(range(39), 2):
        ranks[i, j] = len(basis(f.inv[x] for x in active[i] & active[j]))
    best = max(ranks.values())
    return best, [p for p, r in ranks.items() if r == best]


def assignments(f, active, words, pair):
    i, j = pair
    null = affine([f.dual[f.inv[x]] << 1 for x in sorted(active[i] & active[j])], 12)[1:]
    space = sorted(span(null) | {0})
    for g in projection(words[i]):
        left = condition(words, i, g)
        for h in projection(left[j]):
            if not g or not h:
                raise ValueError("anchor pair needs active tight selectors")
            both = condition(left, j, h)
            for matrix in matrices(space, FIELD.mul(g, h)):
                p, q = anchors(matrix, g, h).values()
                yield {i: p, j: q}, both


def vectors(columns):
    """Stream nonzero combinations in Gray code order without materializing the space."""
    value = 0
    for k in range(1, 1 << len(columns)):
        value ^= columns[(k & -k).bit_length() - 1]
        yield value


def extensions(space, required, *, ordered):
    # With u fixed, [u,v] is linear in v. Retain its kernel for all possible partners.
    for u in vectors(space):
        pivots = {}
        kernel = []
        for v in space:
            b = bracket(u, v)
            while b and b.bit_length() in pivots:
                mask, w = pivots[b.bit_length()]
                b ^= mask
                v ^= w
            if b:
                pivots[b.bit_length()] = (b, v)
            else:
                kernel.append(v)
        for g in required:
            b, v = g, 0
            while b and b.bit_length() in pivots:
                mask, w = pivots[b.bit_length()]
                b ^= mask
                v ^= w
            if b:
                continue
            for delta in chain((0,), vectors(kernel)):
                w = v ^ delta
                if w and w != u and (not ordered or u < w < (u ^ w)):
                    yield u, w


def pending(f, active, pins):
    spaces = {i: endpoint_space(f, active, pins, i) for i in range(len(active)) if i not in pins}
    return sorted(spaces.items(), key=lambda item: len(item[1]))


def screen_pair(f, active, words, pair):
    failed = Counter()
    for pins, restricted in assignments(f, active, words, pair):
        witnesses = []
        for i, space in pending(f, active, pins):
            witness = next(extensions(space, projection(restricted[i]), ordered=False), None)
            if witness is None:
                failed[str(i)] += 1
                break
            witnesses.append([i, *witness])
        else:
            return dict(
                pair=list(pair), failed=failed, pins=list(pins.values()), witness_hash=identity(witnesses)
            )
    return dict(pair=list(pair), failed=failed)


def screen(f, case):
    rank, x, y = case
    active, words = system(f, f.orbit + [x, y])
    if 493 - len(words[0]) != rank:
        raise ValueError("rank drift")
    strength, pairs = strongest(f, active)
    tested = []
    for pair in pairs:
        result = screen_pair(f, active, words, pair)
        tested.append(result)
        if "pins" not in result:
            break
    return dict(case=case, strength=strength, pairs=len(pairs), tested=tested, passed="pins" in tested[-1])


def select(records):
    eligible = [r for r in records if r["passed"]]
    eligible.sort(key=lambda r: (-r["case"][0], -r["strength"], r["case"][1:]))
    return [r["case"] for r in eligible[:3]]


def search(case):
    f = FieldTest()
    rank, x, y = case
    labels = f.orbit + [x, y]
    active, words = system(f, labels)
    pair = strongest(f, active)[1][0]
    visits = Counter()
    blocked = Counter()
    cuts = pair_cuts(f, active, words)

    def extend(pins, restricted):
        visits[str(len(pins))] += 1
        spaces = pending(f, active, pins)
        i, space = spaces[0]
        if len(pins) >= 6 or len(space) > 12:
            fixed = [
                (map_pair(pins[j][0], f.dual), map_pair(pins[j][1], f.dual), label) if j in pins else None
                for j, label in enumerate(labels)
            ]
            result = solve(f, labels, active, restricted, cuts, fixed)
            if result["status"] != "unsat":
                return result
            blocked["polar"] += 1
            return None
        choices = extensions(space, projection(restricted[i]), ordered=True)
        found = False
        for u, v in choices:
            found = True
            result = extend({**pins, i: (u, v)}, condition(restricted, i, bracket(u, v)))
            if result is not None:
                return result
        if not found:
            blocked[str(i)] += 1
        return None

    result = None
    for pins, restricted in assignments(f, active, words, pair):
        result = extend(pins, restricted)
        if result is not None:
            break
    return dict(case=case, pair=pair, visits=visits, blocked=blocked, solver=result or dict(status="unsat"))


def bounded(case) -> dict:
    start = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, str(DRIVER), "--worker", *map(str, case)],
            timeout=SECONDS,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.TimeoutExpired:
        result: dict = dict(case=case, solver=dict(status="unknown", reason="timeout"))
    else:
        result = json.loads(proc.stdout)
    result["seconds"] = time.monotonic() - start
    return result


def roster():
    if sha256(SURVEY) != SURVEY_SHA or sha256(PREVIOUS) != PREVIOUS_SHA:
        raise ValueError("prior evidence changed")
    rows = read_json(SURVEY)["survivors"]
    if (
        len(rows) != 51
        or rows[-3:] != [[466, *xy] for xy in QUEUE]
        or len({tuple(r[1:]) for r in rows}) != 51
    ):
        raise ValueError("unexpected classes")
    return rows[:-3]


def run(backend, output):
    data = inputs()
    reg = registration(backend, data)
    cases = roster()
    alt_path = EVIDENCE / "alternate-frames.json"
    if sha256(alt_path) != PINS["alternate-frames"]:
        raise ValueError("control changed")
    for name in (
        DRIVER.name,
        "dqi_normalized41.py",
        "dqi_orbit41.py",
        "dqi_obstruction_audit.py",
        "dqi_bounded_synthesis.py",
    ):
        reg["tools"][name] = sha256(DRIVER.with_name(name))
    policy = {k: reg[k] for k in ("tools", "versions", "seed", "backend", "registry", "worker_count")}
    output.mkdir(parents=True, exist_ok=False)
    write_json(
        output / "registration.json",
        dict(
            **policy,
            design=sha256(SPEC / "triples48.md"),
            cases=cases,
            seconds_per_search=SECONDS,
            survey=SURVEY_SHA,
            previous=PREVIOUS_SHA,
            control=sha256(alt_path),
        ),
    )
    f = FieldTest()
    _, km, _, _ = runtime(backend)
    layouts = templates(data)
    alt = read_json(alt_path)
    control = transfer(original(alt["terms"]), alt["frame"], CANONICAL)
    labels = [v for _, _, v in control]
    active, words = system(f, labels)
    pos = solve(f, labels, active, words, pair_cuts(f, active, words), control)
    if pos.get("terms") != [list(t) for t in control]:
        raise ValueError("endpoint control failed")
    pos["native"] = physical(km, layouts, control, pos["terms"], 42)
    negatives = [screen(f, [466, *xy]) for xy in QUEUE]
    if pos["native"] != alt["controls"] or any(r["passed"] for r in negatives):
        raise ValueError("screen control failed")
    write_json(output / "controls.json", dict(positive=pos, negative=negatives))
    print("Controls passed", flush=True)
    records = []
    for case in cases:
        r = screen(f, case)
        records.append(r)
        print(case, r["passed"], len(r["tested"]), flush=True)
    queue = select(records)
    write_json(output / "screen.json", dict(records=records, queue=queue))
    print("Selected", queue, flush=True)
    for case in queue:
        result = bounded(case)
        if result["solver"]["status"] == "sat":
            result["native"] = physical(km, layouts, control, result["solver"]["terms"], 41)
        write_json(output / f"{case[1]}-{case[2]}.json", result)
        print(case, result["solver"]["status"], result["seconds"], flush=True)
    write_json(
        output / "comparison.json", [r for r in comparison(data["budget"]) if r["removed"] in (0, 3495)]
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        print(json.dumps(search(list(map(int, sys.argv[2:])))))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("backend", type=Path)
        parser.add_argument("output", type=Path)
        args = parser.parse_args()
        run(args.backend, args.output)
