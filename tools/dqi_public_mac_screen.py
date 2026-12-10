"""Bound direct field multiply-accumulate replacements in exact native DQI stages."""

import argparse
from collections import Counter
from pathlib import Path
from typing import BinaryIO

from qcompile.io import read_json, sha256, write_json
from tools.dqi_public_return_screen import PROFILE

FIELD_WIDTH = 12
REPLACEMENT_GATES = 42
DIAGONAL = frozenset({b"Z", b"CZ", b"CCZ", b"NEG"})


class SuffixSpan:
    """Keep a basis for every suffix of a stream of binary vectors."""

    def __init__(self) -> None:
        self.pivots: dict[int, tuple[int, int]] = {}

    def add(self, vector: int, index: int) -> None:
        while vector:
            pivot = vector.bit_length()
            previous = self.pivots.get(pivot)
            if previous is None:
                self.pivots[pivot] = vector, index
                return
            old_vector, old_index = previous
            if index > old_index:
                self.pivots[pivot] = vector, index
                index = old_index
            vector ^= old_vector

    def rank_boundary(self, limit: int) -> int:
        if len(self.pivots) <= limit:
            return 0
        return sorted(index for _, index in self.pivots.values())[-limit - 1] + 1

    def orthogonality_boundary(self, vector: int) -> int:
        return max((index + 1 for row, index in self.pivots.values() if (row & vector).bit_count() & 1),
                   default=0)

    def discard_before(self, index: int) -> None:
        expired = [pivot for pivot, (_, age) in self.pivots.items() if age < index]
        for pivot in expired:
            del self.pivots[pivot]


class Accumulations:
    """Price disjoint rank-one windows that could be direct field accumulations."""

    def __init__(self, field_width: int, replacement_gates: int) -> None:
        self.field_width = field_width
        self.replacement_gates = replacement_gates
        self.controls = SuffixSpan()
        self.directions = SuffixSpan()
        self.best = [0]
        self.start = 0
        self.longest = 0

    def add(self, left: int, right: int, direction: int) -> None:
        index = len(self.best) - 1
        start = max(self.start, self.directions.orthogonality_boundary(left),
                    self.directions.orthogonality_boundary(right), self.controls.orthogonality_boundary(direction))
        self.controls.add(left, index)
        self.controls.add(right, index)
        self.directions.add(direction, index)
        start = max(start, self.controls.rank_boundary(2 * self.field_width),
                    self.directions.rank_boundary(self.field_width))
        if start > self.start:
            self.controls.discard_before(start)
            self.directions.discard_before(start)
            self.start = start
        length = index + 1 - self.start
        self.longest = max(self.longest, length)
        # A new term adds at most one to the best saving, so the earliest feasible start is optimal.
        self.best.append(max(self.best[-1], self.best[self.start] + length - self.replacement_gates))


def screen(stream: BinaryIO, stop: int, width: int, *, transparent_phase: bool) -> dict:
    """Transport value-gate controls and directions within each fenced region."""
    identity = tuple(1 << wire for wire in range(width))
    rows = list(identity)
    inverse = list(identity)
    census: Counter[str] = Counter()
    windows: Counter[int] = Counter()
    run = Accumulations(FIELD_WIDTH, REPLACEMENT_GATES)

    def finish() -> None:
        nonlocal run
        length = len(run.best) - 1
        if length:
            windows[run.longest] += 1
            census["unrestricted_gate_savings_ceiling"] += max(0, length - REPLACEMENT_GATES)
            census["direct_mac_gate_savings_ceiling"] += run.best[-1]
            run = Accumulations(FIELD_WIDTH, REPLACEMENT_GATES)
            rows[:] = inverse[:] = identity

    position = stream.tell()
    while position < stop:
        line = stream.readline()
        if not line:
            raise ValueError("Native stage ends early")
        position += len(line)
        census["instructions"] += 1
        op, _, operands = line.rstrip().partition(b" ")
        if transparent_phase and op in DIAGONAL:
            census["transparent_diagonal"] += 1
        elif op == b"CCX" and b" if " not in operands:
            left, right, target = (int(wire[1:]) for wire in operands.split())
            run.add(rows[left], rows[right], inverse[target])
            census["screened_ccx"] += 1
        elif op in (b"X", b"CX", b"SWAP") and b" if " not in operands:
            if len(run.best) > 1 and op != b"X":
                left, right = (int(wire[1:]) for wire in operands.split())
                if op == b"CX":
                    rows[right] ^= rows[left]
                    inverse[left] ^= inverse[right]
                else:
                    rows[left], rows[right] = rows[right], rows[left]
                    inverse[left], inverse[right] = inverse[right], inverse[left]
        else:
            if op == b"CCX":
                census["inline_guarded_ccx"] += 1
            finish()
    finish()
    if position != stop:
        raise ValueError("Measured boundary is not line-aligned")
    return {**census, "unrestricted_gate_savings_ceiling": census["unrestricted_gate_savings_ceiling"],
            "direct_mac_gate_savings_ceiling": census["direct_mac_gate_savings_ceiling"],
            "maximal_window_histogram": dict(sorted(windows.items()))}


def run(asset: Path, profile: Path, output: Path) -> None:
    if sha256(profile) != PROFILE:
        raise ValueError("Unexpected v227 profile")
    receipt = read_json(profile)
    digest = sha256(asset)
    if digest != receipt["native_kmx_sha256"]:
        raise ValueError("Native export differs from the profiled member")
    landmarks = receipt["landmarks"]
    stages = receipt["batches"][0]["stages"]
    starts = [row["native_byte_offset"] for row in landmarks]
    results = []
    with asset.open("rb") as stream:
        for begin, end, stage in zip(starts, starts[1:] + [asset.stat().st_size], stages[1:], strict=True):
            results_for_stage = {}
            for name, relaxed in (("strict", False), ("ignore_diagonal_phase", True)):
                stream.seek(begin)
                result = screen(stream, end, receipt["qubits"], transparent_phase=relaxed)
                if result["instructions"] != stage["instructions"]:
                    raise ValueError("Screen did not cover the complete stage")
                results_for_stage[name] = result
            results.append({"stage": stage["stage"], **results_for_stage})
            print(f"Screened {stage['stage']}", flush=True)
    write_json(output, {"profile_sha256": PROFILE, "native_kmx_sha256": digest,
                        "driver_sha256": sha256(Path(__file__)), "field_width": FIELD_WIDTH,
                        "replacement_gates": REPLACEMENT_GATES, "stages": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("asset", "profile", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
