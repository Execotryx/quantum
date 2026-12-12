"""Reprice restoration and disjoint arithmetic substitutions at both 33.6 boundaries."""

import argparse
import math
from fractions import Fraction
from pathlib import Path

from dqi_history_depth import runtime
from dqi_triple_compare import ROLES, compare
from dqi_triple_replay import EVIDENCE

from qcompile.io import read_json, sha256, write_json
from qcompile.portfolio import cost_product_ceiling


def net_saving(sites: set, deleted: set, shortened: set, overhead: int) -> int:
    if deleted & shortened or not (deleted | shortened) <= sites:
        raise ValueError("Overlapping or unknown product sites")
    if type(overhead) is not int or overhead < 0:
        raise ValueError("Invalid overhead")
    return 42 * len(deleted) + len(shortened) - overhead


def gate_limit(baseline, prices, width, penalty):
    if type(width) is not int or width <= 0 or penalty < 1:
        raise ValueError("Invalid width or penalty")
    cap = cost_product_ceiling(baseline, 1) / Fraction(168, 5) ** 3
    return cap / Fraction(prices["invsqrt"]) / Fraction(prices["dfthcsos"]) / width**2 / Fraction(penalty)


def evaluate(backend: Path, root: Path) -> None:
    compare(EVIDENCE)
    if sha256(backend) != read_json(EVIDENCE / "registration.json")["backend"]:
        raise ValueError("Unexpected backend")
    _, _, api, _ = runtime(backend)
    build = read_json(root / "build.json")
    trial = read_json(root / "trial.json")
    if trial["circuit"] != build["candidate"] or trial["width"] != build["width"] or not trial["zero_errors"]:
        raise ValueError("Incomplete or changed reference")
    panels = [r for r in trial["rows"] if r["test"] == "matched"]
    if [(r["seed"], r["shots"]) for r in panels] != [(36071, 4096), (36073, 4096)]:
        raise ValueError("Incomplete panels")
    baseline = read_json(EVIDENCE.parent / "aggregate34-20261126/public-cloud-registration.json")
    records = []
    for role in ROLES:
        raw = read_json(EVIDENCE / f"{role}-verification.json")["official_results"]
        dqi = raw["raw_verifier_results"]["dqi"]
        if dqi["verified_shots"] != 102400 or dqi["log2_delta"] != -128:
            raise ValueError("Unexpected DQI pricing contract")
        for k in range(4):
            rep = api.repetition_overhead(api.clopper_pearson_upper_bound(k, 102400, log2_delta=-128))
            for width in (899, 900, 901, 902, 904, trial["width"]):
                cap = gate_limit(baseline["baseline_costs"], raw["costs"], width, rep)
                row = {
                    "role": role,
                    "errors": k,
                    "width": width,
                    "gate_ceiling": float(cap),
                    "net_required_from_q900": math.ceil(Fraction(dqi["toffoli_count"]) - cap),
                }
                if width == trial["width"]:
                    mean = max(Fraction(r["charged"], r["shots"]) for r in panels)
                    row.update(
                        {
                            "trial_excess": math.ceil(mean - cap),
                            "trial_projection": 33.6 * float(cap / mean) ** (1 / 3),
                        }
                    )
                records.append(row)
    write_json(
        root / "prices.json",
        {
            "scope": "conditional projections, fixed companions",
            "build": sha256(root / "build.json"),
            "rows": records,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("root", type=Path)
    evaluate(**vars(parser.parse_args()))
