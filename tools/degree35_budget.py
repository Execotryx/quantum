"""Verify the development freeze and calculate score-35 component allowances."""

import argparse
from fractions import Fraction
from math import prod
from pathlib import Path

from qcompile.io import read_json, sha256
from qcompile.portfolio import AT_LEAST_35, clears_target, cost_product_ceiling
from qcompile.reference.scoring import aggregate, cp_upper, repetition


ROOT = Path(__file__).resolve().parents[1]
TASKS = ("invsqrt", "dfthcsos", "dqi")
FREEZE = ROOT / "docs/evidence/aggregate36-20261126/degree35-plan-freeze.json"


def verify_freeze(root: Path, record: dict) -> dict:
    if record.get("format") != AT_LEAST_35 or not record.get("inputs"):
        raise ValueError("Unexpected portfolio freeze format")
    for name, expected in record["inputs"].items():
        if sha256(root / name) != expected:
            raise ValueError(f"Frozen bytes changed: {name}")
    lock = read_json(root / "contracts/sources.lock.json")["sources"]
    for item in ("vendor/backend.json", "vendor/metric/google-quantum-ai-metric.ipynb"):
        pin = next((source["sha256"] for source in lock.values() if source["path"] == item), None)
        if record["inputs"].get(item) != pin:
            raise ValueError(f"Lock and freeze disagree: {item}")
    return read_json(root / record["controls_registration"])["baseline_costs"]


def allowance(baselines: dict, supplied: dict[str, Fraction], *, width: int | None = None,
              failures: int = 0, shots: int = 102400) -> dict:
    if not set(supplied) <= set(TASKS) or len(supplied) not in (2, 3) or any(v <= 0 for v in supplied.values()):
        raise ValueError("Supply two or three positive component costs")
    cap = cost_product_ceiling(baselines, 35)
    missing = set(TASKS) - set(supplied)
    result: dict = {"kind": "development_budget", "exact_cost_product_ceiling": str(cap), "costs": supplied}
    if missing:
        task = missing.pop()
        limit = cap / prod(supplied.values())
        result.update(component=task, exact_component_ceiling=str(limit), component_ceiling=float(limit))
        if width is not None:
            if task != "dqi" or type(width) is not int or width < 1:
                raise ValueError("Width-based allowance requires missing DQI and positive width")
            factor = repetition(cp_upper(failures, shots))
            result.update(dqi_width=width, failures=failures, shots=shots, repetition=factor,
                          mean_gate_ceiling=float(limit) / (width**2 * factor))
    else:
        if width is not None:
            raise ValueError("Width is used when deriving a DQI allowance")
        score = aggregate(baselines, {k: float(v) for k, v in supplied.items()})
        result.update(projected_score=score, clears_35=clears_target(score, 35, baselines, supplied, inclusive=True))
    result["costs"] = {name: str(value) for name, value in supplied.items()}
    return result


if __name__ == "__main__":
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    for component in TASKS:
        parser.add_argument(f"--{component}", type=Fraction)
    parser.add_argument("--width", type=int)
    parser.add_argument("--failures", type=int, default=0)
    args = parser.parse_args()
    costs = {name: getattr(args, name) for name in TASKS if getattr(args, name) is not None}
    print(json.dumps(allowance(verify_freeze(ROOT, read_json(FREEZE)), costs, width=args.width,
                               failures=args.failures), indent=2, sort_keys=True))
