"""Extract native XOR/AND networks and factor the joint output and measurement equations."""

import argparse
import hashlib
from collections import defaultdict
from itertools import islice
from pathlib import Path

from dqi_triple_controls import EVIDENCE, PANEL_BYTES, STAGE_HASH, snapshot
from dqi_triple_fusion import WIDTH, WINDOWS, parse

from qcompile.io import read_json, sha256, write_json


def indices(x):
    while x:
        yield (x & -x).bit_length() - 1
        x &= x - 1


def evaluate(row, values):
    result = 0
    for i in indices(row):
        result ^= values[i]
    return result


def factor(pairs):
    """Minimum AND realization of one quadratic Boolean polynomial, including its linear part."""
    # Polarize each product. Deleting the two pivot coordinates by
    # symplectic elimination preserves the residual alternating form.
    rows = defaultdict(int)
    linear = 0
    for a, b in pairs:
        linear ^= a & b
        for i in indices(a):
            rows[i] ^= b
        for i in indices(b):
            rows[i] ^= a
    products = []
    for k in sorted(rows):
        a = rows[k]
        if not a:
            continue
        b = rows[(a & -a).bit_length() - 1]
        products.append((a, b))
        linear ^= a & b
        for i in indices(a):
            rows[i] ^= b
        for i in indices(b):
            rows[i] ^= a
    if any(rows.values()):
        raise ValueError("Incomplete elimination")
    return linear, products


def network(lines):
    q = [1 << i for i in range(WIDTH)]
    terms, events = [], []
    for raw in lines:
        controls, t, _ = parse(raw)
        if not controls:
            events.append((raw, q[t]))
            q[t] = 0
        elif len(controls) == 1:
            q[t] ^= q[controls[0]]
        else:
            a, b = controls
            terms.append((q[a], q[b]))
            q[t] ^= 1 << (WIDTH + len(terms) - 1)
    return terms, events, q


def lift(terms, values, calls):
    """Eliminate every first-layer dependency from the middle product operands.

    Distribute l * (b + sum(x_i y_i)) as l*b + sum((l*x_i)*y_i).
    Factor the inner quadratic first, use free XORs, and intern ANDs over
    all layers. Reuse a multiplication even if its affine readers differ.
    """
    first = (calls // 3 - 1) * 42
    stop = 2 * first + 42
    ids = {}
    pool = values[:WIDTH]
    replacements = [1 << i for i in range(WIDTH)]
    direct = (1 << WIDTH) - 1
    changed = set()
    total_rank = 0

    def atom(a, b):
        if not a or not b:
            return 0
        if a == b:
            return a
        key = (min(a, b), max(a, b))
        if key not in ids:
            ids[key] = 1 << len(pool)
            pool.append(evaluate(a, pool) & evaluate(b, pool))
        return ids[key]

    cache = {}
    for j, (a, b) in enumerate(terms):
        if first <= j < stop and (a | b) >> WIDTH:
            if a >> WIDTH:
                a, b = b, a
            if a >> WIDTH or b >> (WIDTH + first):
                raise ValueError("Unexpected operand nesting")
            changed.add((j - first) // 42)
            key = b >> WIDTH
            if key not in cache:
                bank = [terms[i] for i in indices(key)]
                if any((x | y) >> WIDTH for x, y in bank):
                    raise ValueError("Unexpected first-layer dependency")
                cache[key] = factor(bank)
            linear, products = cache[key]
            total_rank += len(products)
            out = atom(a, (b & direct) ^ linear)
            for x, y in products:
                out ^= atom(atom(a, x), y)
        else:
            out = atom(evaluate(a, replacements), evaluate(b, replacements))
        if evaluate(out, pool) != values[WIDTH + j]:
            raise ValueError("Lifted AND differs from native replay")
        replacements.append(out)
    # Mark from both endpoints and the transcript in the caller.
    return ids, replacements, pool, len(changed), total_rank


def prune(ids, replacements, pool, outputs, targets):
    needed = 0
    for x, y in zip(outputs, targets, strict=True):
        rewritten = evaluate(x, replacements)
        if evaluate(rewritten, pool) != y:
            raise ValueError("Lifted endpoints differ")
        needed |= rewritten
    for (a, b), tag in reversed(ids.items()):
        if tag & needed:
            needed |= a | b
    return (needed >> WIDTH).bit_count()


def joint(lines, initial, final, calls):
    terms, events, q = network(lines)
    if len(terms) != 42 * calls or len(events) != 124 or sum(s.startswith(b"HMR ") for s, _ in events) != 48:
        raise ValueError("Unexpected triple")
    values = initial.copy()
    depths = [0] * WIDTH
    for a, b in terms:
        values.append(evaluate(a, values) & evaluate(b, values))
        depths.append(1 + max(depths[i] for i in indices(a | b)))
    outputs = q + [x for _, x in events]
    targets = [evaluate(x, values) for x in outputs]
    if targets[:WIDTH] != final or any(
        y for (s, _), y in zip(events, targets[WIDTH:], strict=True) if s.startswith(b"R ")
    ):
        raise ValueError("Native boundary replay mismatch")

    ids, substitutions, pool, changed, rank = lift(terms, values, calls)
    lifted = prune(ids, substitutions, pool, outputs, targets)
    # Simultaneous roots. Group by the exact destination vector across all
    # endpoints and remaining nonlinear readers, with no intermediate register pin.
    directions = [0] * len(terms)
    equations = outputs + [x for pair in terms for x in pair]
    for j, row in enumerate(equations):
        for i in indices(row >> WIDTH):
            directions[i] |= 1 << j
    groups = defaultdict(list)
    for direction, pair in zip(directions, terms, strict=True):
        if direction:
            groups[direction].append(pair)
    # Recover all reset/endpoint values and every downstream operand from
    # the synthesized equations. A free XOR network relaxes physical width.
    actual = [evaluate(x & ((1 << WIDTH) - 1), initial) for x in equations]
    after = mixed = 0
    for direction, bank in groups.items():
        linear, reduced = factor(bank)
        after += len(reduced)
        mixed += len(bank) > 1
        value = evaluate(linear, values)
        for a, b in reduced:
            value ^= evaluate(a, values) & evaluate(b, values)
        for j in indices(direction):
            actual[j] ^= value
    if actual != targets + [evaluate(x, values) for pair in terms for x in pair]:
        raise ValueError("Changed joint outputs or nonlinear readers")
    h = hashlib.sha256()
    for j, row in enumerate(equations):
        h.update(row.to_bytes((WIDTH + len(terms) + 7) // 8, "little"))
        if WIDTH <= j < len(outputs):
            h.update(events[j - WIDTH][0])
    return {
        "products": calls,
        "changed_middle_groups": changed,
        "lifted": lifted,
        "lifted_inner_products": rank,
        "before": len(terms),
        "after": after,
        "max_and_depth": max(depths),
        "output_groups": len(groups),
        "shared_groups": mixed,
        "map": h.hexdigest(),
        "largest_group": max(map(len, groups.values())),
        "ordered_hmr": 48,
        "ordinary_resets": 76,
    }


def audit(staged: Path, output: Path):
    main, extra = staged / "snapshots.bin", staged / "additional.bin"
    stage = staged / "stage-03.kmx"
    if (
        sha256(stage) != STAGE_HASH
        or sha256(main) != read_json(EVIDENCE / "replay.json")["sha256"]
        or sha256(extra) != read_json(EVIDENCE / "additional.json")["sha256"]
    ):
        raise ValueError("Unregistered native inputs")
    layers = read_json(EVIDENCE / "pairs.json")["layers"]
    selected = [i for i, row in enumerate(layers) if row[0] == 0 and 9880388 <= row[1] <= 10639611]
    if len(selected) != 29:
        raise ValueError("Growth sequence changed")
    results = []
    with main.open("rb") as a, extra.open("rb") as b, stage.open("rb") as source:

        def joined(j, end):
            p = snapshot(a, 2 * selected[j] + end)
            q = snapshot(b, 2 * j + end)
            return [x | (y << (8 * PANEL_BYTES)) for x, y in zip(p, q, strict=True)]

        pos = 0
        for i, (start, stop, calls) in enumerate(WINDOWS):
            j = 2 + 3 * i
            for _ in islice(source, start - pos - 1):
                pass
            row = joint(islice(source, stop - start + 1), joined(j, 0), joined(j + 2, 1), calls)
            results.append(row)
            print(calls, row["after"], row["lifted"], flush=True)
            pos = stop
    pilot = min(results[-1]["after"], results[-1]["lifted"])
    write_json(
        output,
        {
            "scope": "free XOR, equal directions or coefficient-first middle substitution",
            "native_shots": 3072,
            "stage": STAGE_HASH,
            "windows": results,
            "at_most_85": pilot <= 85 * 42,
            "at_most_82": pilot <= 82 * 42,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staged", type=Path)
    parser.add_argument("output", type=Path)
    audit(**vars(parser.parse_args()))
