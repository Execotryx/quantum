"""Complete the tied rank and check exclusions with direct determinant enumeration."""

import argparse
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path

from dqi_triples41 import (
    CANONICAL,
    DRIVER,
    EVIDENCE,
    FIELD,
    SECONDS,
    SPEC,
    FieldTest,
    assignments,
    basis,
    bounded,
    bracket,
    endpoint_space,
    inputs,
    original,
    physical,
    registration,
    runtime,
    select,
    span,
    system,
    templates,
    transfer,
)

from qcompile.io import read_json, sha256, write_json

SOURCE = EVIDENCE / "triples"
SCREEN = "e7446c8c5b45eda5d453121905d53c588cada32bcaa4e7334f6c2d4c28dbdf5a"


def tied(screen):
    queue = select(screen["records"])
    if queue != screen["queue"] or len(queue) != 3:
        raise ValueError("incorrect primary queue")
    return [
        r["case"]
        for r in screen["records"]
        if r["passed"] and r["case"][0] == queue[-1][0] and r["case"] not in queue
    ]


def ties(backend, output, screen):
    data = inputs()
    reg = registration(backend, data)
    prior = read_json(SOURCE / "registration.json")
    paths = [SOURCE / "screen.json", SOURCE / "registration.json", SOURCE / "controls.json"]
    if (
        reg["versions"] != prior["versions"]
        or reg["backend"] != prior["backend"]
        or any(sha256(DRIVER.with_name(name)) != digest for name, digest in prior["tools"].items())
    ):
        raise ValueError("environment or driver drift")
    plan = SPEC / "triples48-ties.md"
    output.mkdir(parents=True, exist_ok=False)
    write_json(
        output / "tie-registration.json",
        dict(
            queue=tied(screen),
            seconds_per_search=SECONDS,
            driver=sha256(Path(__file__)),
            design=sha256(plan),
            inputs={p.name: sha256(p) for p in paths},
        ),
    )
    _, km, _, _ = runtime(backend)
    alt = read_json(EVIDENCE / "alternate-frames.json")
    control = transfer(original(alt["terms"]), alt["frame"], CANONICAL)
    for case in tied(screen):
        result = bounded(case)
        if result["solver"]["status"] == "sat":
            result["native"] = physical(km, templates(data), control, result["solver"]["terms"], 41)
        write_json(output / f"{case[1]}-{case[2]}.json", result)
        print(result, flush=True)


def orbit_size(pins):
    # Directly change the two endpoint bases, independently of the matrix generator.
    p, q = pins.values()

    def bases(pair):
        u, v = pair
        return permutations((u, v, u ^ v), 2)

    return {tuple(bracket(u, v) for u in a for v in b) for a, b in product(bases(p), bases(q))}


def count_matrices(f, active, words, i, j):
    masks = [f.dual[f.inv[x]] for x in active[i] & active[j]]
    space = [v for v in range(4096) if all((m & v).bit_count() % 2 == 0 for m in masks)]
    hist = Counter(FIELD.mul(a, b) for a, b in product(space, repeat=2))
    base, *delta = [a | (b << 12) for a, b in zip(words[i], words[j], strict=True)]
    total = 0
    for d in span(delta) | {0}:
        v = base ^ d
        det = FIELD.mul(v & 4095, v >> 12)
        total += sum(n * hist[t ^ det] for t, n in hist.items())
    return total


def required(words, pins, k):
    # Direct membership in the original joint projection, without conditioning the free bits.
    indices = [*pins, k]

    def pack(values):
        return sum(v << (12 * i) for i, v in enumerate(values))

    base, *deltas = [pack(column) for column in zip(*(words[i] for i in indices), strict=True)]
    pivots = basis(deltas)
    prefix = pack([bracket(*p) for p in pins.values()])
    offset, *rest = words[k]
    for d in span(rest) | {0}:
        g = d ^ offset
        v = base ^ prefix ^ (g << (12 * len(pins)))
        while v and v.bit_length() in pivots:
            v ^= pivots[v.bit_length()]
        if not v:
            yield g


def direct(f, active, words, pins, k):
    # Evaluate each constraint on all 24 unit vectors. Verify rank and containment.
    space = endpoint_space(f, active, pins, k)
    rows = []
    for i, pair in pins.items():
        for x in active[i] & active[k]:
            for u in pair:
                rows.append(
                    sum(((f.dual[bracket(u, 1 << j)] & f.inv[x]).bit_count() % 2) << j for j in range(24))
                )
    if len(basis(rows)) + len(basis(space)) != 24 or any(
        (v & r).bit_count() % 2 for v in space for r in rows
    ):
        raise ValueError("incomplete endpoint space")
    possible = set(required(words, pins, k))
    for a, b in combinations(sorted(span(space)), 2):
        if b < (a ^ b) and bracket(a, b) in possible:
            yield a, b


def audit(f, case, pair, targets):
    _, x, y = case
    active, words = system(f, f.orbit + [x, y])
    expected = count_matrices(f, active, words, *pair)
    i, j = pair
    base, *delta = [a | (b << 12) for a, b in zip(words[i], words[j], strict=True)]
    allowed = {base ^ v for v in span(delta) | {0}}
    seen = set()
    counts = Counter()

    def visit(pins):
        counts[str(len(pins))] += 1
        if targets:
            # Any one failing third term suffices for this assignment.
            for k in targets:
                if next(direct(f, active, words, pins, k), None) is None:
                    return
            raise ValueError("missing third-term contradiction")
        if len(pins) > 3:
            raise ValueError("four compatible products found")
        k = min(
            (i for i in range(41) if i not in pins), key=lambda i: len(endpoint_space(f, active, pins, i))
        )
        for p in direct(f, active, words, pins, k):
            visit({**pins, k: p})

    for pins, _ in assignments(f, active, words, pair):
        determinants = tuple(bracket(*v) for v in pins.values())
        if determinants[0] | (determinants[1] << 12) not in allowed or any(
            (f.dual[bracket(a, b)] & f.inv[t]).bit_count() % 2
            for a, b in product(*pins.values())
            for t in active[i] & active[j]
        ):
            raise ValueError("invalid anchor")
        matrices = {(determinants, m) for m in orbit_size(pins)}
        if seen & matrices:
            raise ValueError("duplicate matrix")
        seen.update(matrices)
        visit(pins)
    if len(seen) != expected:
        raise ValueError("missing matrix")
    return dict(case=case, pair=pair, matrices=expected, visits=counts)


def run(backend, output):
    if sha256(SOURCE / "screen.json") != SCREEN:
        raise ValueError("different survey")
    screen = read_json(SOURCE / "screen.json")
    ties(backend, output, screen)
    f = FieldTest()
    checks = []
    for case in screen["queue"] + tied(screen):
        path = (SOURCE if case in screen["queue"] else output) / f"{case[1]}-{case[2]}.json"
        record = read_json(path)
        if record["solver"]["status"] == "unsat":
            check = audit(f, case, record["pair"], [])
            if check["visits"] != record["visits"]:
                raise ValueError("search replay differs")
            checks.append(check)
            print(check, flush=True)
    for r in screen["records"]:
        if r["passed"]:
            continue
        failed = r["tested"][-1]
        order = sorted(failed["failed"], key=failed["failed"].get, reverse=True)
        check = audit(f, r["case"], failed["pair"], list(map(int, order)))
        if check["visits"]["2"] != sum(failed["failed"].values()):
            raise ValueError("screen replay differs")
        checks.append(check)
        print(check, flush=True)
    write_json(output / "audit.json", dict(checks=checks, driver=sha256(Path(__file__)), screen=SCREEN))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.backend, args.output)
