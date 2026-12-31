"""Screen a fixed 33-rotation inverse on the all-zero measurement branch."""

import argparse
import importlib
import json
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

from qcompile.invsqrt.direct_screen import beta_one_targets
from qcompile.io import sha256
from tools.invsqrt_phase_margin import OFFSET_BOUND, fit_margin
from tools.invsqrt_q36_predicate_screen import (
    FIRST,
    MAX_X,
    PERIOD,
    SIMULATOR,
    SIMULATOR_SHA,
    collision_pairs,
    fine_sites,
    phase_with_deletions,
    replay,
)

SOURCE = "9d217480050125c04f5911977a9e11dd17333f4da2ae7135994bb5d076787193"


def analyze(assembly: Path):
    if sha256(assembly) != SOURCE or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected export or simulator")
    sys.path.insert(0, str(SIMULATOR.parent))
    km = importlib.import_module("kmsim")
    ops, registers = km.parse(assembly.read_text(encoding="ascii"))
    sites = fine_sites(ops)
    assert len(sites) == 33
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    pattern, high, low = replay(km, ops, registers["x"], xs, sites)
    target, tol = beta_one_targets(xs.view(np.int64))
    error = (high + (low >> np.uint64(63)) - target).view(np.int64)
    allowed = tol.view(np.int64)
    m = allowed - np.abs(error)
    assert int(m.min()) > 0
    # Above x=64 the allowed phase intervals are disjoint inside one
    # eighth-turn band. A colliding pair survives any angle reassignment.
    lo, hi = (target - tol)[FIRST - 1 :], (target + tol)[FIRST - 1 :]
    assert int(lo.min()) > 0 and int(hi.max()) < PERIOD and np.all(lo[:-1] > hi[1:])
    features = np.column_stack([pattern & np.uint64(1 << i) != 0 for i in range(33)])
    angles = [int(Fraction(ops[i][3]) * (1 << 127)) for i in sites]
    result = {
        "source": SOURCE,
        "inputs": MAX_X,
        "branch": "all zero HMR",
        "minimum_margin": int(m.min()),
        "offset_bound": OFFSET_BOUND,
        "intact": fit_margin(error, allowed, features, list(range(33))),
    }
    cases = []
    for bit, (count, witness) in enumerate(collision_pairs(pattern[FIRST - 1 :], len(sites))):
        item = {"index": bit, "line": ops[sites[bit]][4], "pairs": count}
        if witness is not None:
            a, b = witness
            assert int(pattern[a + FIRST - 1] ^ pattern[b + FIRST - 1]) == 1 << bit
            item["x"] = [a + FIRST, b + FIRST]
        else:
            residual = (phase_with_deletions(high, low, features, angles, [bit]) - target).view(np.int64)
            editable = [i for i in range(33) if i != bit]
            item["fit"] = fit_margin(residual, allowed, features, editable)
        cases.append(item)
    result["deletions"] = cases
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.assembly), indent=2))
