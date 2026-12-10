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
CURRENT_FREEZE = FREEZE.with_name("degree35-optimization-freeze-v2.json")
CURRENT_SHA256 = "127bb343b9a96dd477b109c77e18b981670d29ef30b3af2732944a7abdd57bae"
CURRENT_BASE = "7d60603426691a846b7e7f8e4cf47750390e614e"
RUNTIME_LOCKED = ("vendor/backend.json", "vendor/metric/google-quantum-ai-metric.ipynb")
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


def trusted_registration(path: Path, expected_sha256: str) -> dict:
    raw = path.read_bytes()
    record = json.loads(raw, object_pairs_hook=unique_object)
    if hash_bytes(raw).hexdigest() != expected_sha256:
        raise ValueError("Optimization registration differs from its trusted digest")
    if not isinstance(record, dict):
        raise ValueError("Expected an optimization registration object")
    return record


def check_input_paths(root: Path, pins: dict) -> None:
    root = root.resolve()
    for name, digest in pins.items():
        relative = PurePosixPath(name)
        if (relative.as_posix() != name or relative.is_absolute() or not relative.parts
                or ".." in relative.parts or "\\" in name or ":" in name or not is_digest(digest)
                or not (root / name).resolve().is_relative_to(root)):
            raise ValueError(f"Invalid pinned input: {name}")


def verify_optimization_freeze(root: Path, path: Path, expected_sha256: str = OPTIMIZATION_SHA256) -> dict:
    record = trusted_registration(path, expected_sha256)
    if (set(record) != {"format", "parent_commit", "controls_registration", "selected_controls", "inputs"}
            or record["format"] != "degree35-optimization-freeze-v1" or record["parent_commit"] != OPTIMIZATION_BASE
            or set(record["selected_controls"]) != set(TASKS)):
        raise ValueError("Unexpected optimization registration")
    pins = record["inputs"]
    if record["controls_registration"] not in pins:
        raise ValueError("Baseline registration is missing from the trusted inventory")
    check_input_paths(root, pins)
    for name in pins:
        if not (root / name).is_file():
            raise ValueError(f"Missing pinned input: {name}")
    baselines = verify_freeze(root, {**record, "format": AT_LEAST_35})
    if any(type(value) not in (float, int) for value in baselines.values()):
        raise ValueError("Expected numeric baseline costs")
    cost_product_ceiling(baselines, 35)
    return {"baseline_costs": baselines, "selected_controls": record["selected_controls"],
            "registration_sha256": expected_sha256}


def pinned_inputs(root: Path, pins: dict) -> None:
    check_input_paths(root, pins)
    for name, expected in pins.items():
        if not (root / name).is_file():
            raise ValueError(f"Missing pinned input: {name}")
        if sha256(root / name) != expected:
            raise ValueError(f"Frozen bytes changed: {name}")


def receipt_cost(value: object) -> Fraction:
    if not isinstance(value, (str, float, int)) or isinstance(value, bool):
        raise ValueError("Expected a numeric receipt cost")
    try:
        result = Fraction(value)
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        raise ValueError("Expected a finite receipt cost") from exc
    if result <= 0:
        raise ValueError("Receipt cost must be positive")
    return result


def verify_current_freeze(root: Path, path: Path, expected_sha256: str = CURRENT_SHA256, *,
                          verify_runtime: bool = False) -> dict:
    record = trusted_registration(path, expected_sha256)
    if record.get("format") != "degree35-optimization-freeze-v2" or record.get("parent_commit") != CURRENT_BASE:
        raise ValueError("Unexpected current optimization registration")
    inputs = record["inputs"]
    legacy = OPTIMIZATION_FREEZE.relative_to(ROOT).as_posix()
    if inputs.get(legacy) != OPTIMIZATION_SHA256:
        raise ValueError("Previous optimization registration is missing or changed")
    mandatory = {"contracts/sources.lock.json", "contracts/contract.json", "uv.lock", "configs/release-zlib.json"}
    if not mandatory <= inputs.keys():
        raise ValueError("Current registration is missing trusted environment inputs")
    pinned_inputs(root, inputs)
    runtime = record["runtime_inputs"]
    check_input_paths(root, runtime)
    lock = read_json(root / "contracts/sources.lock.json")["sources"]
    locked_hashes = {item["path"]: item["sha256"] for item in lock.values()}
    if any(not runtime.get(item) or runtime[item] != locked_hashes.get(item) for item in RUNTIME_LOCKED):
        raise ValueError("Lock and current runtime inventory disagree")
    if verify_runtime:
        pinned_inputs(root, runtime)

    def receipt(name: str) -> dict:
        if name not in inputs:
            raise ValueError(f"Receipt is outside the trusted inventory: {name}")
        return read_json(root / name)

    control = receipt(record["controls_registration"])
    baselines = control["baseline_costs"]
    cost_product_ceiling(baselines, 35)
    observed = receipt(record["public_comparison"])
    if (observed["registration_sha256"] != inputs[record["controls_registration"]]
            or observed["archive_sha256"] != control["public_comparison"]["archive_sha256"]):
        raise ValueError("Public comparison differs from its registered archive")
    previous = receipt(record["source_archive_certificate"])
    rebuilt = receipt(record["source_archive_rebuild"])
    if (previous["status"] != "verified_above_20" or previous["metric_sha256"] != runtime[RUNTIME_LOCKED[1]]
            or set(previous["verifications"]) != {"metric", "confirmation"}
            or previous["archive_sha256"] != rebuilt["archive_sha256"] or previous["members"] != rebuilt["member_sha256"]):
        raise ValueError("Source archive evidence needs both roles under the pinned metric")

    components = {}
    for name, component in record["components"].items():
        data = receipt(component["receipt"])
        key = component.get("entry")
        if key:
            data = data["entries"][key]
        identity = data[component["identity_field"]]
        task = component["task"]
        source = component.get("source_rebuild")
        if not is_digest(identity) or (key and key != identity) or task not in TASKS:
            raise ValueError(f"Invalid component identity: {name}")
        if source:
            builds_record = receipt(source)
            builds = builds_record["builds"]
            intake = receipt(component["source_intake"])["dqi_source"]
            if (intake["archive_sha256"] != builds_record["archive_sha256"] or intake["dqi_sha256"] != identity
                    or len(builds) != 2 or builds[0]["build"] == builds[1]["build"]
                    or any(build["members"].get(f"{task}.kmb") != identity for build in builds)):
                raise ValueError(f"Source rebuilds do not bind the same component: {name}")
        components[name] = {**component, "artifact_sha256": identity,
                            "exact_cost": str(receipt_cost(data[component["cost_field"]]))}

    return {"baseline_costs": baselines, "components": components, "projections": record["projections"],
            "public_comparison": observed, "source_archive": previous,
            "runtime_inputs_verified": verify_runtime, "runtime_input_count": len(runtime),
            "registration_sha256": expected_sha256, "parent_commit": record["parent_commit"],
            "research_base": record["research_base"]}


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


def current_frontier(registration: dict, *, margin: Fraction = DEFAULT_MARGIN) -> dict:
    components = registration["components"]
    baselines = registration["baseline_costs"]

    def price(costs: dict) -> dict:
        budget = allowance(baselines, {task: receipt_cost(cost) for task, cost in costs.items()}, margin=margin)
        headroom = Fraction(budget["exact_fractional_headroom"])
        budget["exact_required_cost_product_reduction"] = str(max(Fraction(0), -headroom / (1 - headroom)))
        return budget

    observed = registration["public_comparison"]
    source = registration["source_archive"]
    projections = {}
    for name, selected in registration["projections"].items():
        if set(selected) != set(TASKS) or any(task != components[key]["task"] for task, key in selected.items()):
            raise ValueError(f"Projection does not reference one observation per task: {name}")
        projections[name] = {"components": selected, "budget": price({
            task: components[key]["exact_cost"] for task, key in selected.items()})}
    return {"kind": "development_frontier", "registration_sha256": registration["registration_sha256"],
            "parent_commit": registration["parent_commit"], "research_base": registration["research_base"],
            "runtime_input_count": registration["runtime_input_count"], "runtime_inputs_verified": registration["runtime_inputs_verified"],
            "public_cloud_comparison": {"archive_sha256": observed["archive_sha256"],
                                        "observed_score": observed["aggregate"], "budget": price(observed["costs"])},
            "historical_rebuilt_archive": {"archive_sha256": source["archive_sha256"], "roles": {
                role: {"observed_score": result["aggregate"], "budget": price(result["costs"])}
                for role, result in source["verifications"].items()}},
            "component_observations": components, "projections": projections}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for component in TASKS:
        parser.add_argument(f"--{component}", type=Fraction)
    parser.add_argument("--width", type=int)
    parser.add_argument("--failures", type=int, default=0)
    parser.add_argument("--shots", type=int, default=102400)
    parser.add_argument("--margin", type=Fraction, default=DEFAULT_MARGIN)
    parser.add_argument("--registration", choices=("historical", "optimization-v1", "optimization-v2"), default="historical")
    parser.add_argument("--verify-runtime", action="store_true", help="Verify the v2 native asset inventory as well")
    args = parser.parse_args()
    costs = {name: getattr(args, name) for name in TASKS if getattr(args, name) is not None}
    if args.verify_runtime and args.registration != "optimization-v2":
        parser.error("--verify-runtime requires --registration optimization-v2")
    if args.registration == "optimization-v2":
        registration = verify_current_freeze(ROOT, CURRENT_FREEZE, verify_runtime=args.verify_runtime)
        if not costs:
            if args.width is not None or args.failures or args.shots != 102400:
                parser.error("Supply two component costs when deriving a DQI allowance")
            print(json.dumps(current_frontier(registration, margin=args.margin), indent=2, sort_keys=True))
            raise SystemExit(0)
        registration = {key: registration[key] for key in (
            "baseline_costs", "registration_sha256", "parent_commit", "runtime_input_count", "runtime_inputs_verified")}
    elif args.registration == "optimization-v1":
        registration = verify_optimization_freeze(ROOT, OPTIMIZATION_FREEZE)
    else:
        registration = {"baseline_costs": verify_freeze(ROOT, read_json(FREEZE))}
    baselines = registration.pop("baseline_costs")
    report = allowance(baselines, costs, width=args.width, failures=args.failures, shots=args.shots, margin=args.margin)
    print(json.dumps({**report, **registration, "component_cost_evidence": "user_supplied_development"},
                     indent=2, sort_keys=True))
