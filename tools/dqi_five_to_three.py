"""Replay the frozen five-to-three queue and test reversible fixed points."""

import argparse
import csv
import hashlib
from collections import Counter
from functools import cache
from itertools import combinations
from pathlib import Path

from qcompile.io import read_json, sha256, write_json

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/score338-20261213"
INPUTS = ROOT / "openspec/changes/screen-dqi-five-to-three/inputs.json"
LEDGER = EVIDENCE / "five-to-three-challenge.tsv"
HEADER_HASH = "2a68fc1137f495c61cc258efede577e5108f4d74cabbcf211300db8ed0c07a35"
LEDGER_HASH = "e592ef893194372fb66cb965fc27c4983f4f16b85dda03bf6d6b18249e332b38"
DATA_HASH = "3eb1bd3397ab22ec4de007f2974ca41187e1947c012edd25872a55a1bc8c334c"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def partition(row):
    if row["any_depth"] == "excluded":
        return "prior"
    if row["depth3"] == "excluded":
        return "deeper"
    missing = int(row["missing"]).bit_count()
    if missing > 1:
        return "multiple"
    if missing == 0:
        return "observed"
    return "terminal" if row["middle"] == "1" else "ambiguous"


def register():
    require(sha256(INPUTS) == HEADER_HASH and sha256(LEDGER) == LEDGER_HASH, "Changed parent ledger")
    plan = read_json(INPUTS)
    for name, digest in plan["sha256"].items():
        require(sha256(ROOT / name) == digest, f"Changed input {name}")
    queue = []
    groups = Counter()
    with LEDGER.open(encoding="ascii") as file:
        for i, row in enumerate(csv.DictReader(file, delimiter="\t")):
            require(int(row["id"]) == i, "Order drift")
            queue.append(bytes(map(int, (row["omit"] + "," + row["triple"]).split(","))))
            groups[partition(row)] += 1
    require(hashlib.sha256(b"".join(queue)).hexdigest() == plan["queue_sha256"], "Queue drift")
    require(
        groups == dict(prior=6018, deeper=19122, multiple=100, observed=43, terminal=3486, ambiguous=607),
        "Partition changed",
    )
    return queue, groups, plan


def span(rows):
    pivots = {}
    for x in rows:
        while x and x.bit_length() in pivots:
            x ^= pivots[x.bit_length()]
        if x:
            pivots[x.bit_length()] = x
    result = [0]
    for x in pivots.values():
        result += [v ^ x for v in result]
    return tuple(sorted(result))


def image(forms):
    """Control values on one 12-bit input axis. The other operand is zero."""
    return span(sum(((v >> i) & 1) << j for j, v in enumerate(forms)) for i in range(12))


@cache
def obstruction(values: tuple[int, ...]) -> tuple[bool, bool]:
    """Find a private gate in the fixed span, also with one extra arbitrary gate."""

    def weight(x):
        return (x & (x >> 1) & 0b010101).bit_count()

    zeros = [x for x in values if weight(x) == 0]
    private = {x for x in values if weight(x) == 1}
    if private.isdisjoint(span(zeros)):
        return False, False
    # A control in the row space is a parity on these six coordinates.
    # An independent control projects its zero hyperplane onto the whole image.
    for mask in range(1, 64):
        fixed = span(x for x in zeros if not (mask & x).bit_count() % 2)
        if private.isdisjoint(fixed):
            return True, False
    return True, True


def dictionary(calls):
    rows = read_json(EVIDENCE / "alternatives.json")["layers"][str(calls)]["pairs"]
    pairs = [(a, c) for _, _, a, b, c, d in rows if a == b and c == d]
    require(len(pairs) == len({tuple(sorted(x)) for x in pairs}) == 54, "Unexpected XOR dictionary")
    return pairs


def generate(work: Path):
    queue, groups, plan = register()
    originals = read_json(ROOT / "docs/evidence/dqi-product-audit-20261212/constraints.json")
    pairs = dictionary(2187)
    controls = [queue.index(bytes(row["omit"] + row["triple"])) for row in plan["calibration"]]
    lines = [originals[0]["terms"] + originals[2]["terms"], *pairs, controls, *queue]
    data = "".join(" ".join(map(str, row)) + "\n" for row in lines).encode("ascii")
    require(hashlib.sha256(data).hexdigest() == DATA_HASH, "Rust input changed")
    work.mkdir(parents=True, exist_ok=False)
    (work / "data").write_bytes(data)
    write_json(
        work / "registration.json",
        dict(
            queue=plan["queue_sha256"],
            ledger=LEDGER_HASH,
            data=DATA_HASH,
            groups=dict(groups),
            calibration=controls,
            source=sha256(Path(__file__)),
        ),
    )


def screen():
    queue, groups, _ = register()
    reference = [tuple(sorted(p)) for p in dictionary(2187)]
    # Invertible operand transport from the verified pilot.
    columns = [2396, 1960, 1233, 3170, 2656, 1456, 992, 624, 112, 144, 2304, 1792]
    require(len(span(columns)) == 4096, "Singular transfer")

    def pull(v):
        return sum(((v & c).bit_count() & 1) << j for j, c in enumerate(columns))

    results = {}
    for calls in (2187, 1308):
        pairs = dictionary(calls)
        mapped = [tuple(sorted(map(pull, p))) for p in pairs] if calls == 1308 else reference
        require(sorted(mapped) == sorted(reference), "Layout mismatch")
        order = [mapped.index(p) for p in reference]

        def inspect(q):
            return obstruction(image([u for j in q for u in pairs[j]]))

        status = {q: inspect(q) for q in combinations(range(54), 3)}
        counts = Counter(status[tuple(sorted(order[j] for j in row[5:]))] for row in queue)
        results[str(calls)] = dict(
            dictionary_triples=len(status),
            excluded_direct=sum(v[0] for v in status.values()),
            excluded_with_extra=sum(v[1] for v in status.values()),
            registered_direct=sum(n for (a, _), n in counts.items() if a),
            registered_with_extra=sum(n for (_, b), n in counts.items() if b),
        )
    return dict(
        scope="fixed normalized axis seeds, reversible CCX and affine, all workspace restored",
        representatives=len(queue),
        groups=dict(groups),
        layouts=results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    generate(args.work)
    write_json(args.work / "physical.json", screen())
