"""DQI zero-mask replay with one independently toggled history per active measurement."""

import argparse
import hashlib
from pathlib import Path

from dqi_executed_stages import ASSEMBLY
from dqi_triple_replay import EVIDENCE

from qcompile.io import read_json, write_json


class MatchedCalls:
    """Compare the paired operand multisets using 2040 lanes to establish order."""

    def __init__(self):
        self.matches = read_json(EVIDENCE.parent / "dqi-joint-20261212/pairs.json")["matches"]
        self.lookup = {
            (stage, row[int(stage == 13)]): i for i, row in enumerate(self.matches) for stage in (3, 13)
        }
        self.forward = {}
        self.changed = []
        self.bank = []
        self.remaining = self.visits = self.index = 0

    def record(self, stage: int, line: int, a: int, b: int) -> None:
        index = self.lookup.get((stage, line))
        if index is not None:
            if self.remaining:
                raise ValueError("Overlapping multiplication")
            self.index = index
            self.remaining = self.matches[index][2]
            self.bank = []
        if not self.remaining:
            return
        mask = (1 << 2048) - 1
        a, b = a & mask, b & mask
        if a >> 8 == b >> 8:
            raise ValueError("Ambiguous control order")
        self.bank.append((a, b) if a < b else (b, a))
        self.remaining -= 1
        if self.remaining:
            return
        ordered = sorted(self.bank, key=lambda p: (p[0] >> 8, p[1] >> 8))
        if len({(x >> 8, y >> 8) for x, y in ordered}) != len(ordered):
            raise ValueError("Ambiguous pair order")
        if stage == 3:
            self.forward[self.index] = ordered
            return
        self.visits += 1
        ctrl = prod = 0
        for (x, y), (u, v) in zip(self.forward[self.index], ordered, strict=True):
            ctrl |= (x ^ u) | (y ^ v)
            prod |= (x & y) ^ (u & v)
        if (ctrl >> 8).bit_count() > 1:
            raise ValueError("Ambiguous ordering on reference lanes")
        if ctrl:
            self.changed.append([*self.matches[self.index][:3], ctrl, prod])

    def summary(self, q, before):
        if self.visits != len(self.matches) or self.remaining:
            raise ValueError("Incomplete matched calls")
        changing = 255
        for row in self.changed:
            changing |= row[3]
        for x, y in zip(q, before, strict=True):
            changing |= (x ^ y) & ((1 << 2048) - 1)
        return {
            "assembly": ASSEMBLY,
            "calls": self.visits,
            "ordering_lanes": 2040,
            "lanes": [
                {
                    "lane": j,
                    "changed_qubits": sum(((x ^ y) >> j) & 1 for x, y in zip(q, before)),
                    "first_control": next((r[:3] for r in self.changed if (r[3] >> j) & 1), None),
                    "first_product": next((r[:3] for r in self.changed if (r[4] >> j) & 1), None),
                    "changed_calls": sum((r[3] >> j) & 1 for r in self.changed),
                }
                for j in range(2048)
                if changing >> j & 1
            ],
        }


def trace(staged: Path, entry: Path, output: Path, lane: int | None) -> None:
    initial = read_json(entry)
    if len(initial["q"]) != 900 or initial["b"] or (lane is not None and not 0 <= lane < 8):
        raise ValueError("Expected eight lanes and a zero classical frame")
    # Negative integers extend the default column to all future histories.
    q = initial["q"] if lane is None else [-((x >> lane) & 1) for x in initial["q"]]
    pairs = MatchedCalls() if lane is None else None
    before = q.copy()
    bits = [0] * 700000
    phase = 0
    events = []
    stack = [-1]
    digest = hashlib.sha256()
    stages = []
    for stage in range(15):
        path = staged / f"stage-{stage:02}.kmx"
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                digest.update(block)
        if stage < 3:
            continue
        with path.open("rb") as f:
            for line, raw in enumerate(f, 1):
                guard = stack[-1]
                if raw.startswith(b"CX ") and b" if " not in raw:
                    if guard:
                        a, b = raw[4:].split(b" q")
                        q[int(b)] ^= q[int(a)] & guard
                    continue
                tokens = raw.split()
                op = tokens[0]
                if len(tokens) >= 3 and tokens[-2] == b"if":
                    guard &= bits[int(tokens[-1][1:])]
                    del tokens[-2:]
                if op == b"PUSH_CONDITION":
                    stack.append(guard)
                    continue
                if op == b"POP_CONDITION":
                    stack.pop()
                    continue
                if not guard:
                    continue
                args = [int(x[1:]) for x in tokens[1:]]
                if op == b"BIT_INVERT":
                    bits[args[0]] ^= guard
                elif op == b"BIT_STORE0":
                    bits[args[0]] &= ~guard
                elif op == b"BIT_STORE1":
                    bits[args[0]] |= guard
                elif op in (b"NEG", b"Z", b"CZ", b"CCZ"):
                    for wire in args:
                        guard &= q[wire]
                    phase ^= guard
                elif op == b"HMR":
                    t, bit = args
                    mark = 0
                    if lane is not None and guard < 0:
                        mark = 1 << len(events)
                        events.append((stage, line, t, bit, int(q[t] < 0)))
                    phase ^= q[t] & mark
                    bits[bit] = (bits[bit] & ~guard) ^ mark
                    q[t] &= ~guard
                elif op == b"R":
                    if q[args[0]] & guard:
                        raise ValueError(f"Nonzero reset at {stage}:{line}")
                elif op == b"SWAP":
                    a, b = args
                    diff = (q[a] ^ q[b]) & guard
                    q[a] ^= diff
                    q[b] ^= diff
                elif op in (b"X", b"CX", b"CCX"):
                    if pairs and op == b"CCX" and stage in (3, 13):
                        pairs.record(stage, line, q[args[0]], q[args[1]])
                    for wire in args[:-1]:
                        guard &= q[wire]
                    q[args[-1]] ^= guard
                else:
                    raise ValueError(raw)
        if len(stack) != 1:
            raise ValueError("Guard crosses a stage")
        stages.append(
            {
                "stage": stage,
                "outcomes": len(events),
                "varying": sum(x not in (0, -1) for x in q),
                "single_flips": max(phase, ~phase).bit_count(),
            }
        )
        print(stages[-1], flush=True)
    if digest.hexdigest() != ASSEMBLY:
        raise ValueError("Unexpected assembly")
    if pairs:
        write_json(output, pairs.summary(q, before))
        return
    changes = max(phase, ~phase)
    write_json(
        output,
        {
            "source": ASSEMBLY,
            "stages": stages,
            "lane": lane,
            "wrong_values": [i for i, x in enumerate(q) if (x ^ before[i]) < 0],
            "constant_phase": int(phase < 0),
            "sensitive_outcomes": [event for j, event in enumerate(events) if changes >> j & 1],
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("staged", "entry", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("lane", type=int, nargs="?", help="Omit for matched calls on 2048 lanes")
    trace(**vars(parser.parse_args()))
