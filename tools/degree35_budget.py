"""Verify the development freeze and calculate score-35 component allowances."""

import argparse
import json
from fractions import Fraction
from hashlib import sha256 as hash_bytes
from math import prod
from pathlib import Path, PurePosixPath

from qcompile.io import read_json, sha256
from qcompile.portfolio import AT_LEAST_35, clears_target, cost_product_ceiling, is_digest
from qcompile.reference.scoring import aggregate, cp_upper, repetition

ROOT = Path(__file__).resolve().parents[1]
TASKS = ("invsqrt", "dfthcsos", "dqi")
FREEZE = ROOT / "docs/evidence/aggregate36-20261126/degree35-plan-freeze.json"
OPTIMIZATION_FREEZE = FREEZE.with_name("degree35-optimization-freeze-v1.json")
OPTIMIZATION_SHA256 = "f70195a24a85fde47d5a6635533497e4a7db2fdc144b7db9a3582d0425379836"
OPTIMIZATION_BASE = "7028d879d9bc9f54e94b101e364f2b1030f6f4be"
DEFAULT_MARGIN = Fraction(1, 20)


def unique_object(items: list[tuple[str, object]]) -> dict:
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON key")
    return result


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


def verify_optimization_freeze(root: Path, path: Path, expected_sha256: str = OPTIMIZATION_SHA256) -> dict:
    raw = path.read_bytes()
    record = json.loads(raw, object_pairs_hook=unique_object)
    if hash_bytes(raw).hexdigest() != expected_sha256:
        raise ValueError("Optimization registration differs from its trusted digest")
    if (set(record) != {"format", "parent_commit", "controls_registration", "selected_controls", "inputs"}
            or record["format"] != "degree35-optimization-freeze-v1" or record["parent_commit"] != OPTIMIZATION_BASE
            or set(record["selected_controls"]) != set(TASKS)):
        raise ValueError("Unexpected optimization registration")
    root = root.resolve()
    pins = record["inputs"]
    if record["controls_registration"] not in pins:
        raise ValueError("Baseline registration is missing from the trusted inventory")
    for name, digest in pins.items():
        relative = PurePosixPath(name)
        if (relative.as_posix() != name or relative.is_absolute() or not relative.parts
                or ".." in relative.parts or "\\" in name or ":" in name or not is_digest(digest)
                or not (root / name).resolve().is_relative_to(root)):
            raise ValueError(f"Invalid pinned input: {name}")
        if not (root / name).is_file():
            raise ValueError(f"Missing pinned input: {name}")
    baselines = verify_freeze(root, {**record, "format": AT_LEAST_35})
    if any(type(value) not in (float, int) for value in baselines.values()):
        raise ValueError("Expected numeric baseline costs")
    cost_product_ceiling(baselines, 35)
    return {"baseline_costs": baselines, "selected_controls": record["selected_controls"],
            "registration_sha256": expected_sha256}


def allowance(baselines: dict, supplied: dict[str, Fraction], *, width: int | None = None,
              failures: int = 0, shots: int = 102400, margin: Fraction = DEFAULT_MARGIN) -> dict:
    if not set(supplied) <= set(TASKS) or len(supplied) not in (2, 3) or any(v <= 0 for v in supplied.values()):
        raise ValueError("Supply two or three positive component costs")
    if not isinstance(margin, Fraction) or not 0 <= margin < 1:
        raise ValueError("Development margin must be a fraction in [0, 1)")
    if type(shots) is not int or type(failures) is not int or shots < 1 or not 0 <= failures <= shots:
        raise ValueError("Expected positive DQI shots and an integer failure count within that total")
    if width is None and (failures or shots != 102400):
        raise ValueError("DQI shot and failure pricing needs a declared width")
    cap = cost_product_ceiling(baselines, 35)
    development = cap * (1 - margin)
    missing = set(TASKS) - set(supplied)
    product = prod(supplied.values(), start=Fraction(1))
    result: dict = {"kind": "development_budget", "exact_cost_product_ceiling": str(cap),
                    "development_margin": str(margin), "exact_development_cost_product_ceiling": str(development)}
    if missing:
        task = missing.pop()
        limit = cap / product
        development_limit = development / product
        result.update(component=task, exact_component_ceiling=str(limit), component_ceiling=float(limit),
                      exact_development_component_ceiling=str(development_limit),
                      development_component_ceiling=float(development_limit))
        if width is not None:
            if task != "dqi" or type(width) is not int or width < 1:
                raise ValueError("Width-based allowance requires missing DQI and positive width")
            factor = repetition(cp_upper(failures, shots))
            denominator = width**2 * factor
            result.update(dqi_width=width, failures=failures, shots=shots, repetition=factor,
                          mean_gate_ceiling=float(limit) / denominator,
                          development_mean_gate_ceiling=float(development_limit) / denominator)
    else:
        if width is not None:
            raise ValueError("Width is used when deriving a DQI allowance")
        score = aggregate(baselines, {k: float(v) for k, v in supplied.items()})
        result.update(projected_score=score, clears_35=clears_target(score, 35, baselines, supplied, inclusive=True),
                      clears_development_margin=product <= development, exact_fractional_headroom=str(1-product/cap),
                      component_ceilings={task: {"release": str(cap * cost / product),
                                                  "development": str(development * cost / product)}
                                          for task, cost in supplied.items()})
    result["costs"] = {name: str(value) for name, value in supplied.items()}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for component in TASKS:
        parser.add_argument(f"--{component}", type=Fraction)
    parser.add_argument("--width", type=int)
    parser.add_argument("--failures", type=int, default=0)
    parser.add_argument("--shots", type=int, default=102400)
    parser.add_argument("--margin", type=Fraction, default=DEFAULT_MARGIN)
    parser.add_argument("--registration", choices=("historical", "optimization-v1"), default="historical")
    args = parser.parse_args()
    costs = {name: getattr(args, name) for name in TASKS if getattr(args, name) is not None}
    registration = (verify_optimization_freeze(ROOT, OPTIMIZATION_FREEZE) if args.registration == "optimization-v1"
                    else {"baseline_costs": verify_freeze(ROOT, read_json(FREEZE))})
    baselines = registration.pop("baseline_costs")
    report = allowance(baselines, costs, width=args.width, failures=args.failures, shots=args.shots, margin=args.margin)
    print(json.dumps({**report, **registration, "component_cost_evidence": "user_supplied_development"},
                     indent=2, sort_keys=True))
