"""Lower a sign witness onto recycled carry wires with measured cleanup."""

import argparse
from heapq import heappop, heappush
from itertools import count
from pathlib import Path

from invsqrt_q36_carry_loan import KEY, SCRATCH, run
from v259_control import LOCK
from v259_recovery import evaluate

from qcompile.io import read_json, sha256, write_json


def schedule(graph):
    """Minimum compute count with free measured uncompute and direct output toggles."""
    goals = graph[-1][0] >> 9
    parents = []
    for i, (a, b) in enumerate(graph[:-1]):
        if a <= 0 or b <= 0 or a == b or (a | b) & 1 or (a | b) >> (9 + i):
            raise ValueError("Invalid factor")
        parents.append((a | b) >> 9)
    if goals >> len(parents):
        raise ValueError("Missing operand")
    serial = count()
    todo: list[tuple[int, int, int, int, tuple[tuple[str, int], ...]]] = [(0, next(serial), 0, goals, ())]
    seen = set()
    while todo:
        price, _, live, debt, path = heappop(todo)
        if (live, debt) in seen:
            continue
        seen.add((live, debt))
        if not (live or debt):
            return path
        for i, required in enumerate(parents):
            if required & ~live:
                continue
            bit = 1 << i
            if live & bit:
                heappush(todo, (price, next(serial), live ^ bit, debt, (*path, ("erase", i))))
            else:
                if debt & bit:
                    heappush(todo, (price + 1, next(serial), live, debt ^ bit, (*path, ("output", i))))
                if live.bit_count() < len(SCRATCH):
                    heappush(
                        todo, (price + 1, next(serial), live | bit, debt & ~bit, (*path, ("compute", i)))
                    )
    raise ValueError("No live schedule")


def lower(out, graph):
    wires = dict(enumerate(KEY, 1))
    free: list[int] = list(SCRATCH)
    debt = graph[-1][0]
    if debt & 1:
        out.emit("X q35")
    for i, w in wires.items():
        if debt >> i & 1:
            out.emit(f"CX q{w} q35")
    for action, i in schedule(graph):
        a, b = graph[i]
        if not a & ~b:
            a, b = b, a
        x = ((a & ~b) & -(a & ~b)).bit_length() - 1
        y = (b & -b).bit_length() - 1
        frame = [
            f"CX q{wires[k]} q{wires[p]}"
            for mask, p in ((a, x), (b, y))
            for k in range(1, mask.bit_length())
            if k != p and mask >> k & 1
        ]
        controls = f"q{wires[x]} q{wires[y]}"
        out.emit(*frame)
        if action == "erase":
            wire = wires.pop(i + 9)
            bit = out.measure(wire)
            out.emit(f"CZ {controls} if b{bit}")
            free.append(wire)
        elif action == "output":
            out.emit(f"CCX {controls} q35")
            debt ^= 1 << (i + 9)
        else:
            wire = wires[i + 9] = free.pop()
            out.emit(f"CCX {controls} q{wire}")
            if debt >> (i + 9) & 1:
                out.emit(f"CX q{wire} q35")
                debt ^= 1 << (i + 9)
        out.emit(*reversed(frame))
    if debt >> 9 or len(free) != 3:
        raise ValueError("Outstanding sign or workspace")


def anf(graph):
    table = [evaluate(graph, k) for k in range(256)]
    for bit in range(8):
        for k in range(256):
            if k >> bit & 1:
                table[k] ^= table[k ^ (1 << bit)]
    return [k for k, value in enumerate(table) if value]


def build(backend: Path, audit: Path, work: Path):
    recovery = read_json(work / "recovery.json")
    reg = sha256(work / "registration.json")
    path = audit / "sign-bound.json"
    if recovery["registration"] != reg or sha256(path) != read_json(LOCK)["audit"][path.name]:
        raise ValueError("Changed sign evidence")
    data = read_json(path)
    domain = int(data["domain"], 16)
    sign = int(data["sign"], 16)
    results = []
    for row in recovery["results"]:
        if row["status"] != "sat":
            continue
        graph = row["graph"]
        if any(evaluate(graph, k) != (sign >> k & 1) for k in range(256) if domain >> k & 1):
            raise ValueError("Invalid sign")
        target = work / f"q36-{row['products']}"
        try:
            schedule(graph)
        except ValueError as exc:
            results.append(dict(products=row["products"], reason=str(exc)))
            continue
        for side in ("a", "b"):
            run(
                backend,
                audit / "q36.kmx",
                target / side,
                custom=(anf(graph), lambda out, g=graph: lower(out, g)),
            )
        receipt = read_json(target / "a/build.json")
        if receipt != read_json(target / "b/build.json") or any(
            sha256(target / side / "invsqrt.kmb") != receipt["candidate"] for side in ("a", "b")
        ):
            raise ValueError("Different Q36 builds")
        results.append(dict(products=row["products"], receipt=receipt))
    write_json(
        work / "lowering.json",
        dict(registration=reg, recovery=sha256(work / "recovery.json"), results=results),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("backend", "audit", "work"):
        parser.add_argument(key, type=Path)
    build(**vars(parser.parse_args()))
