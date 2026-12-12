"""Independently reconstruct the sign relation from the original full-domain cut."""

import argparse
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
from invsqrt_q36_carry_loan import KEY, ROWS, SOURCE
from invsqrt_q36_predicate_screen import MAX_X, SIMULATOR, SIMULATOR_SHA, ZeroOutcomes
from v259_control import LOCK

from qcompile.io import read_json, sha256, write_json


def relation(keys, values):
    if np.any(keys < 0) or np.any(keys >= 256) or not np.isin(values, [0, 1]).all():
        raise ValueError("Invalid sign trace")
    present = np.zeros((2, 256), dtype=bool)
    present[values, keys] = True
    if np.any(present[0] & present[1]):
        raise ValueError("Conflicting signs")

    def packed(bits):
        return int.from_bytes(np.packbits(bits, bitorder="little"), "little")

    return packed(present.any(0)), packed(present[1])


def trace(audit: Path, work: Path):
    source = audit / "q36.kmx"
    bound = audit / "sign-bound.json"
    if (
        sha256(source) != SOURCE
        or sha256(SIMULATOR) != SIMULATOR_SHA
        or sha256(bound) != read_json(LOCK)["audit"][bound.name]
    ):
        raise ValueError("Source drift")
    data = read_json(bound)
    sys.path.insert(0, str(SIMULATOR.parent))
    model = import_module("kmsim")
    ops, regs = model.parse(source.read_text("ascii"))
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    sim = model.Sim(ops, regs["x"], xs=xs)
    sim.rng = ZeroOutcomes()
    sim.run(stop=next(i for i, o in enumerate(ops) if o[4] == ROWS[0][0]))
    keys = sim.value([f"q{j}" for j in KEY]).astype(int)
    values = sim.value(["q35"]).astype(int)
    domain, sign = relation(keys, values)
    if (domain, sign) != (int(data["domain"], 16), int(data["sign"], 16) & domain):
        raise ValueError("Masked sign disagreement")
    entry = int(sim.value(["q29"])[:63].sum())
    later = {}
    for line in (30592, 32579):
        small = model.Sim(ops, regs["x"], xs=xs[:63])
        small.rng = ZeroOutcomes()
        small.run(stop=next(i for i, o in enumerate(ops) if o[4] > line))
        later[str(line)] = int(small.value(["q29"]).sum())
    if entry != 30 or set(later.values()) != {63}:
        raise ValueError("Changed low input witness")
    unique, indices = np.unique(keys, return_index=True)
    write_json(
        work / "trace.json",
        dict(
            registration=sha256(work / "registration.json"),
            source=SOURCE,
            domain=hex(domain),
            sign=hex(sign),
            q29_entry_ones=entry,
            q29_later_ones=later,
            inputs=MAX_X,
            witnesses={str(k): int(xs[i]) for k, i in zip(unique, indices, strict=True)},
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("work", type=Path)
    trace(**vars(parser.parse_args()))
