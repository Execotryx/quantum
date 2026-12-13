"""Mixed endpoint synthesis for the two recorded 41-label field orbits."""

import argparse
import time
from importlib import import_module
from itertools import combinations
from pathlib import Path

from dqi_bounded_synthesis import SPEC, comparison, inputs, registration, templates
from dqi_history_depth import runtime
from dqi_mixed_patch_bound import basis
from dqi_obstruction_audit import EVIDENCE, FieldTest, span
from dqi_patch_product import check, native, original, transfer
from dqi_patch_solver import SEED

from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json

SECONDS = 300
FIELD = GF4096()
CANONICAL = {k: [1 << i for i in range(12)] for k in ("left", "right", "output")}
PINS = {
    "orbit41": "41e29ebdf2d80a519371a4dfcfcc42348f20e0087b00f208f07287379195db66",
    "alternate-frames": "486cfbba25d022e5fe582c531e0e1b6877a0921ed1cf51963481ce44eed770a7",
}


def affine(rows, width):
    """Eliminate packed binary rows with RHS in bit zero, then back-substitute."""
    pivots = {}
    for row in rows:
        while row > 1 and row.bit_length() - 2 in pivots:
            row ^= pivots[row.bit_length() - 2]
        if row == 1:
            raise ValueError("inconsistent determinant equations")
        if row:
            pivots[row.bit_length() - 2] = row

    def lift(word, rhs):
        for i, row in sorted(pivots.items()):
            word |= (((word << 1 | rhs) & row).bit_count() & 1) << i
        return word

    return [lift(0, 1)] + [lift(1 << i, 0) for i in range(width) if i not in pivots]


def system(f, labels):
    active = [set() for _ in labels]
    for x in range(1, 4096):
        hits = [i for i, v in enumerate(labels) if (v & x).bit_count() & 1]
        if len(hits) < 12:
            raise ValueError("rank deficit")
        if len(hits) == 12:
            for i in hits:
                active[i].add(x)
    rows = [(f.dual[f.inv[x]] << (12 * i + 1)) | 1 for i, xs in enumerate(active) for x in sorted(xs)]
    for k in range(12):
        mask = sum(((v >> k) & 1) << (12 * i + 1) for i, v in enumerate(labels))
        for j in range(12):
            rows.append((mask << j) | (f.reverse[1 << k] >> j & 1))
    columns = affine(rows, 12 * len(labels))
    words = [[w >> (12 * i) & 4095 for w in columns] for i in range(len(labels))]
    return active, words


def pair_cuts(f, active, words):
    """The 2x2 cross-bracket determinant must equal the product of the two determinants."""
    cuts = []
    for i, j in combinations(range(len(active)), 2):
        shared = sorted(active[i] & active[j])
        if len(shared) < 7:
            continue
        masks = list(basis(f.dual[f.inv[x]] for x in shared).values())
        if len(masks) < 7:
            continue
        space = affine([m << 1 for m in masks], 12)[1:]
        products = list(basis(FIELD.mul(a, b) for a in space for b in space).values())
        if len(products) == 12:
            continue
        allowed = span(products) | {0}
        # Project the entire joint affine space to two coordinates without enumerating it.
        base, *delta = [a | b << 12 for a, b in zip(words[i], words[j], strict=True)]
        pairs = sorted((v & 4095, v >> 12) for v in (base ^ d for d in span(delta) | {0}))
        valid = [[a, b] for a, b in pairs if FIELD.mul(a, b) in allowed]
        cuts.append(
            dict(
                indices=[i, j],
                shared=shared,
                null_basis=space,
                product_basis=products,
                projected=[list(p) for p in pairs],
                valid=valid,
            )
        )
    return cuts


def map_pair(word, table):
    return table[word & 4095] | table[word >> 12] << 12


def solve(f, labels, active, words, cuts, fixed=None, *, domains=None):
    """Fixed entries are binary-mask terms. Optional endpoint domains use packed trace coordinates."""
    z = import_module("z3")
    s = z.SolverFor("QF_BV")
    s.set(timeout=1000 * SECONDS, random_seed=SEED)
    free = [z.Bool(f"t{k}") for k in range(len(words[0]) - 1)]
    zero = z.BitVecVal(0, 12)

    def multiply(a, b):
        value = zero
        for k in range(12):
            value ^= z.If(b & (1 << k) != 0, a, zero)
            a = (a << 1) ^ z.If(a & 2048 != 0, FIELD.modulus & 4095, zero)
        return value

    def halves(u):
        return z.Extract(11, 0, u), z.Extract(23, 12, u)

    pairs = [(z.BitVec(f"u{i}", 24), z.BitVec(f"v{i}", 24)) for i in range(len(labels))]
    determinants = []
    for i, (u, v) in enumerate(pairs):
        base, *delta = words[i]
        g = z.BitVecVal(base, 12)
        for flag, d in zip(free, delta, strict=True):
            if d:
                g ^= z.If(flag, d, zero)
        determinants.append(g)
        a, b = halves(u)
        c, d = halves(v)
        s.add(multiply(a, d) ^ multiply(b, c) == g)
        if fixed is not None and fixed[i] is not None:
            x, y, _ = fixed[i]
            s.add(u == map_pair(x, f.reverse), v == map_pair(y, f.reverse))
        else:
            s.add(u != 0, z.ULT(u, v), z.ULT(v, u ^ v))
        if domains and i in domains:
            for endpoint in (u, v):
                s.add(z.Or(*[endpoint == value for value in domains[i]]))
    for cut in cuts:
        i, j = cut["indices"]
        s.add(z.Or(*[z.And(determinants[i] == a, determinants[j] == b) for a, b in cut["valid"]]))

    # For each tight selector, cache the linear map (a,b) -> (dual(b/s),dual(a/s)).
    # Its dot product with (c,d) is precisely Tr((ad+bc)/s).
    for x in sorted(set().union(*active)):
        indices = [i for i, xs in enumerate(active) if x in xs]
        columns = [f.dual[FIELD.mul(1 << k, f.inv[x])] for k in range(12)]
        for pos, i in enumerate(indices[:-1]):
            for u in pairs[i]:
                left, right = halves(u)
                transform = z.BitVecVal(0, 24)
                for k, col in enumerate(columns):
                    transform ^= z.Concat(
                        z.If(left & (1 << k) != 0, col, zero), z.If(right & (1 << k) != 0, col, zero)
                    )
                for j in indices[pos + 1 :]:
                    for v in pairs[j]:
                        parity = transform & v
                        for step in (16, 8, 4, 2, 1):
                            parity ^= z.LShR(parity, step)
                        s.add(parity & 1 == 0)

    # Probe the polar tensor on the trace-dual input basis, including same-bank pairs.
    for r in range(23):
        rows = [z.If(u & (1 << r) != 0, v, 0) ^ z.If(v & (1 << r) != 0, u, 0) for u, v in pairs]
        for k in range(12):
            row = z.BitVecVal(0, 24)
            for i, v in enumerate(labels):
                if v >> k & 1:
                    row ^= rows[i]
            expected = (
                sum(
                    ((FIELD.mul(f.reverse[1 << r], f.reverse[1 << j]) >> k) & 1) << (12 + j)
                    for j in range(12)
                )
                if r < 12
                else 0
            )
            s.add(z.Extract(23, r + 1, row) == expected >> (r + 1))
    start = time.monotonic()
    status = s.check()
    result: dict = dict(status=str(status), seconds=time.monotonic() - start, assertions=len(s.assertions()))
    if status == z.unknown:
        result["reason"] = s.reason_unknown()
    if status == z.sat:
        model = s.model()
        result["terms"] = [
            [map_pair(model.eval(t).as_long(), f.dual) for t in pair] + [label]
            for pair, label in zip(pairs, labels, strict=True)
        ]
        result["free"] = [int(z.is_true(model.eval(t))) for t in free]
    return result


def experiment(f, labels, fixed=None) -> dict:
    start = time.monotonic()
    active, words = system(f, labels)
    cuts = pair_cuts(f, active, words)
    tight = sorted(set().union(*active))
    rank = 12 * len(labels) - len(words[0]) + 1
    if f.joint(labels, tight) != (True, rank):
        raise ValueError("independent rank mismatch")
    result = solve(f, labels, active, words, cuts, fixed)
    return dict(
        labels=labels,
        tight=tight,
        rank=rank,
        free_bits=len(words[0]) - 1,
        affine_words=words,
        cuts=cuts,
        solver=result,
        total_seconds=time.monotonic() - start,
    )


def run(backend, output):
    data = inputs()
    reg = registration(backend, data)
    for key, digest in PINS.items():
        if sha256(EVIDENCE / f"{key}.json") != digest:
            raise ValueError("orbit input changed")
    alt = read_json(EVIDENCE / "alternate-frames.json")
    f = FieldTest()
    queue = [read_json(EVIDENCE / "orbit41.json")["canonical"], alt["trials"]["orbit"]["canonical"]]
    if queue != [f.orbit + [2048, 1430], f.orbit + [2, 373]]:
        raise ValueError("different label lists")
    for name in ("dqi_orbit41.py", "dqi_obstruction_audit.py", "dqi_bounded_synthesis.py"):
        reg["tools"][name] = sha256(Path(__file__).with_name(name))
    output.mkdir(parents=True, exist_ok=False)
    policy = {k: reg[k] for k in ("tools", "backend", "versions", "seed", "worker_count", "registry")}
    write_json(
        output / "registration.json",
        dict(
            **policy, inputs=PINS, design=sha256(SPEC / "orbit41.md"), seconds_per_solve=SECONDS, queue=queue
        ),
    )
    _, km, _, _ = runtime(backend)
    cases = templates(data)
    control = transfer(original(alt["terms"]), alt["frame"], CANONICAL)

    def physical(terms):
        check(terms, control, len(terms))
        return {
            str(sites): native(km, transfer(terms, CANONICAL, frame), original(modes), len(terms))
            for sites, (modes, frame) in cases.items()
        }

    positive = experiment(f, [v for _, _, v in control], control)
    if positive["solver"].get("terms") != [list(t) for t in control]:
        raise ValueError("known formula failed endpoint check")
    positive["native"] = physical(control)
    if positive["native"] != alt["controls"]:
        raise ValueError("serialized control drift")
    positive["original"] = {
        str(sites): native(km, original(modes), original(modes), 42) for sites, (modes, _) in cases.items()
    }
    write_json(output / "control.json", positive)
    print("Native controls passed", flush=True)
    for labels in queue:
        record = experiment(f, labels)
        if record["solver"]["status"] == "sat":
            record["native"] = physical(record["solver"]["terms"])
        write_json(output / f"orbit-{labels[-1]}.json", record)
        print(labels[-2:], record["solver"]["status"], record["total_seconds"], flush=True)
        if "native" in record:
            break
    write_json(
        output / "comparison.json", [row for row in comparison(data["budget"]) if row["removed"] in (0, 3495)]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.backend, args.output)
