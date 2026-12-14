"""Normalize the rank-466 orbit representatives and solve their full polar systems."""

import argparse
import time
from itertools import combinations, permutations, product
from pathlib import Path

from dqi_bounded_synthesis import SPEC, comparison, inputs, registration, templates
from dqi_history_depth import runtime
from dqi_obstruction_audit import EVIDENCE, FieldTest, span
from dqi_orbit41 import CANONICAL, FIELD, PINS, SECONDS, affine, map_pair, pair_cuts, solve, system
from dqi_patch_product import check, native, original, transfer

from qcompile.io import read_json, sha256, write_json

SURVEY = EVIDENCE / "endpoints/pair-screen.json"
SURVEY_SHA = "3ea5c272f304c05d506b217e211e3c74fe8ec170c075228dd95b13b91d8ad9aa"
QUEUE = [[99, 299], [99, 328], [299, 328]]
MATRIX = (1508, 1067, 914, 1508)
type PartialTerms = list[tuple[int, int, int] | None]


def bracket(u, v):
    return FIELD.mul(u & 4095, v >> 12) ^ FIELD.mul(u >> 12, v & 4095)


def anchors(matrix, g, h):
    """Fix the first basis to (1,0),(0,g) and invert its pairing with the second."""
    a, b, c, d = matrix
    first = (1, g << 12)
    second = (FIELD.div(c, g) | a << 12, FIELD.div(d, g) | b << 12)
    if bracket(*second) != h or tuple(bracket(u, v) for u in first for v in second) != matrix:
        raise ValueError("inconsistent normalized endpoints")
    return {9: first, 35: second}


def normalized_pair(cut):
    if cut["indices"] != [9, 35] or cut["valid"] != [[4056, 3657]]:
        raise ValueError("unexpected determinant pair")
    g, h = cut["valid"][0]
    space = span(cut["null_basis"]) | {0}
    if len(space) != 16:
        raise ValueError("unexpected bracket dimension")
    possible = {
        (a, b, c, d)
        for a, b, c, d in product(space, repeat=4)
        if FIELD.mul(a, d) ^ FIELD.mul(b, c) == FIELD.mul(g, h)
    }

    def mix(x, y):
        return permutations((x, y, x ^ y), 2)

    orbit = set()
    a, b, c, d = MATRIX
    for (r, t), (s, u) in zip(mix(a, c), mix(b, d), strict=True):
        for top, bottom in zip(mix(r, s), mix(t, u), strict=True):
            orbit.add((*top, *bottom))
    if len(orbit) != 36 or orbit != possible:
        raise ValueError("normalization does not cover every bracket matrix")
    return anchors(MATRIX, g, h)


def endpoint_space(f, active, pins, i):
    rows = []
    for j, pair in pins.items():
        for x in sorted(active[i] & active[j]):
            for u in pair:
                lo = f.dual[FIELD.mul(u >> 12, f.inv[x])]
                hi = f.dual[FIELD.mul(u & 4095, f.inv[x])]
                rows.append((lo | hi << 12) << 1)
    return affine(rows, 24)[1:]


def prepare(f, labels):
    active, words = system(f, labels)
    tight = sorted(set().union(*active))
    if len(words[0]) != 27 or f.joint(labels, tight) != (True, 466):
        raise ValueError("unexpected rank")
    (cut,) = pair_cuts(f, active, words)
    pins = normalized_pair(cut)
    fixed: PartialTerms = [None] * len(labels)
    for i, (u, v) in pins.items():
        fixed[i] = (map_pair(u, f.dual), map_pair(v, f.dual), labels[i])
    spaces = {i: endpoint_space(f, active, pins, i) for i in range(len(labels)) if i not in pins}
    target = min(spaces, key=lambda i: len(spaces[i]))
    domain = sorted(span(spaces[target]))
    attainable = sorted({bracket(a, b) for a, b in combinations(domain, 2)})
    base, *delta = words[target]
    required = sorted(base ^ v for v in (span(delta) | {0}))
    mask = next(
        (
            m
            for m in range(1, 4096)
            if all((m & v).bit_count() % 2 == 0 for v in attainable)
            and all((m & v).bit_count() % 2 for v in required)
        ),
        None,
    )
    evidence: dict = dict(
        labels=labels,
        tight=tight,
        free_bits=len(delta),
        cut=cut,
        matrix=MATRIX,
        pinned={str(i): p for i, p in pins.items()},
        target=target,
        endpoint_basis=spaces[target],
        attainable=attainable,
        required=required,
        separator=mask,
    )
    # Expose the affine projection to Z3. Never inject the computed conflict or separator.
    projection = dict(indices=[target, 9], valid=[[g, bracket(*pins[9])] for g in required])
    return evidence, dict(
        labels=labels,
        active=active,
        words=words,
        cuts=[cut, projection],
        fixed=fixed,
        domains={target: domain},
    )


def physical(km, cases, control, terms, cost):
    check(terms, control, cost)
    return {
        str(sites): native(km, transfer(terms, CANONICAL, frame), original(modes), cost)
        for sites, (modes, frame) in cases.items()
    }


def run(backend, output):
    data = inputs()
    reg = registration(backend, data)
    if sha256(SURVEY) != SURVEY_SHA or read_json(SURVEY)["survivors"][-3:] != [[466, *xy] for xy in QUEUE]:
        raise ValueError("pair survey changed")
    path = EVIDENCE / "alternate-frames.json"
    if sha256(path) != PINS["alternate-frames"]:
        raise ValueError("control changed")
    for name in (
        "dqi_normalized41.py",
        "dqi_orbit41.py",
        "dqi_obstruction_audit.py",
        "dqi_bounded_synthesis.py",
    ):
        reg["tools"][name] = sha256(Path(__file__).with_name(name))
    output.mkdir(parents=True, exist_ok=False)
    policy = {k: reg[k] for k in ("tools", "backend", "versions", "seed", "worker_count", "registry")}
    write_json(
        output / "registration.json",
        dict(
            **policy,
            queue=QUEUE,
            survey=SURVEY_SHA,
            design=sha256(SPEC / "normalized41.md"),
            control=sha256(path),
            seconds_per_solve=SECONDS,
        ),
    )
    f = FieldTest()
    _, km, _, _ = runtime(backend)
    cases = templates(data)
    alt = read_json(path)
    control = transfer(original(alt["terms"]), alt["frame"], CANONICAL)
    labels = [t[2] for t in control]
    active, words = system(f, labels)
    # Recover one withheld product, including its ordering-dependent linear correction.
    fixed: PartialTerms = list(control)
    fixed[1] = None
    u, v, _ = control[1]
    domain = sorted(map_pair(a, f.reverse) for a in (u, v, u ^ v))
    positive = solve(f, labels, active, words, pair_cuts(f, active, words), fixed, domains={1: domain})
    if positive["status"] != "sat":
        raise ValueError("control recovery failed")
    positive["native"] = physical(km, cases, control, positive["terms"], 42)
    write_json(output / "control.json", positive)
    print("Both native controls passed", flush=True)
    for x, y in QUEUE:
        start = time.monotonic()
        evidence, args = prepare(f, f.orbit + [x, y])
        result = solve(f, **args)
        evidence["solver"] = result
        evidence["total_seconds"] = time.monotonic() - start
        if result["status"] == "sat":
            if evidence["separator"] is not None:
                raise ValueError("model contradicts separator")
            evidence["native"] = physical(km, cases, control, result["terms"], 41)
        write_json(output / f"{x}-{y}.json", evidence)
        print(x, y, result["status"], result["seconds"], flush=True)
    write_json(
        output / "comparison.json", [r for r in comparison(data["budget"]) if r["removed"] in (0, 3495)]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    cli = parser.parse_args()
    run(cli.backend, cli.output)
