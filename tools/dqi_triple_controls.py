"""Measure how much of a DQI intermediate is forced by retained middle-layer controls."""

import argparse
from itertools import islice
from pathlib import Path
from typing import BinaryIO

from dqi_triple_fusion import WIDTH, WINDOWS, parse

from qcompile.io import read_json, sha256, write_json

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/dqi-joint-20261212"
PANEL_BYTES = 192
STAGE_HASH = "262ee99535b384ae472b72624ba810033f16a84c094279c2d511e1c8a638ba15"


def extend(rows: dict[int, int], values: list[int]) -> int:
    """Add GF(2) rows to an echelon basis and return the dimension gained."""
    size = len(rows)
    for value in values:
        while value:
            k = value.bit_length()
            if k not in rows:
                rows[k] = value
                break
            value ^= rows[k]
    return len(rows) - size


def snapshot(file: BinaryIO, offset: int) -> list[int]:
    file.seek(offset * WIDTH * PANEL_BYTES)
    data = file.read(WIDTH * PANEL_BYTES)
    if len(data) != WIDTH * PANEL_BYTES:
        raise ValueError("Short snapshot")
    return [int.from_bytes(data[j:j+PANEL_BYTES], "little") for j in range(0, len(data), PANEL_BYTES)]


def measure(lines: list[bytes], initial: list[int], final: list[int], calls: int) -> dict:
    # A triple with n, n+1, n+2 field products. Each has 42 CCX operations.
    n = calls // 3 - 1
    q = initial.copy()
    measured, lhs, rhs = [], [], []
    terms = 0
    for line in lines:
        controls, t, _ = parse(line)
        if not controls:
            measured.append(q[t])
            q[t] = 0
        elif len(controls) == 1:
            q[t] ^= q[controls[0]]
        else:
            a, b = (q[k] for k in controls)
            if n * 42 <= terms < (2 * n + 1) * 42:
                lhs.append(a)
                rhs.append(b)
            q[t] ^= a & b
            terms += 1
    if q != final or terms != 42 * calls or len(measured) != 124:
        raise ValueError("Unexpected panel or circuit boundary")
    rows: dict[int, int] = {}
    extend(rows, [(1 << (16 * PANEL_BYTES)) - 1, *initial])
    endpoints = extend(rows, final + measured)
    left = extend(rows, lhs)
    # A discarded original product can relax this many independent control
    # directions at most, even when the replacement uses entirely new bases.
    # Reduce modulo the fixed inputs and endpoints once. Preserve linearity
    # by eliminating every pivot, even below a non-pivot bit.
    pivots = sorted(rows.items(), reverse=True)
    groups = []
    for i in range(0, len(rhs), 42):
        basis: dict[int, int] = {}
        extend(basis, rhs[i:i+42])
        group = []
        for x in basis.values():
            for k, v in pivots:
                if (x >> (k-1)) & 1:
                    x ^= v
            group.append(x)
        groups.append(group)
    ranks = [extend({}, group) for group in groups]
    right = extend({}, [x for group in groups for x in group])
    omit = [extend({}, [x for j, group in enumerate(groups) if j != i for x in group])
            for i in range(len(groups))]
    return {"products": calls, "endpoint_gain": endpoints, "left_gain": left, "right_gain": right,
            "max_right_per_call": max(ranks), "minimum_after_one_omission": min(omit),
            "floor_if_controls_retained": (endpoints+left+right+11)//12}


def audit(staged: Path, output: Path) -> None:
    main, extra = staged / "snapshots.bin", staged / "additional.bin"
    if (sha256(staged / "stage-03.kmx") != STAGE_HASH
            or sha256(main) != read_json(EVIDENCE / "replay.json")["sha256"]
            or sha256(extra) != read_json(EVIDENCE / "additional.json")["sha256"]):
        raise ValueError("Snapshots differ from registered native replay")
    layers = read_json(EVIDENCE / "pairs.json")["layers"]
    ids = [i for i, row in enumerate(layers) if row[0] == 0 and 9880388 <= row[1] <= 10639611]
    if len(ids) != 29:
        raise ValueError("Unrecognized growth sequence")
    results = []
    with main.open("rb") as a, extra.open("rb") as b, (staged / "stage-03.kmx").open("rb") as src:
        def joined(j: int, end: int) -> list[int]:
            low = snapshot(a, 2 * ids[j] + end)
            high = snapshot(b, 2 * j + end)
            return [x | (y << (8 * PANEL_BYTES)) for x, y in zip(low, high, strict=True)]

        pos = 0
        for index, (start, stop, calls) in enumerate(WINDOWS):
            j = 2 + index * 3
            if layers[ids[j]][1] != start or layers[ids[j + 2]][2] != stop:
                raise ValueError("Unregistered cut")
            for _ in islice(src, start - pos - 1):
                pass
            lines = list(islice(src, stop - start + 1))
            result = measure(lines, joined(j, 0), joined(j + 2, 1), calls)
            results.append({"first": start, "last": stop, **result})
            pos = stop
    write_json(output, {"stage": sha256(staged / "stage-03.kmx"), "shots": 3072, "windows": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staged", type=Path)
    parser.add_argument("output", type=Path)
    audit(**vars(parser.parse_args()))
