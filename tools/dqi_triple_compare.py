"""Replay the paired 33.6 decision from the published full metric receipts."""

import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

from dqi_triple_portfolio import Q36, ROOT, TARGET

from qcompile.component_confirmations import HYBRID_COVERAGE, has_full_hybrid_coverage
from qcompile.io import identity, read_json, sha256
from qcompile.official import review_verification_request
from qcompile.portfolio import cost_product_ceiling
from qcompile.reference.scoring import aggregate

COVERAGE = {**HYBRID_COVERAGE, "dfthcsos": (76 + 9 * 127) * 64}
ROLES = ("development", "confirmation")
# Canonical JSON digest of the registered backend without its runtime source directory.
BACKEND = "064b3f583a668ab10bbcdaef6b238e202c66a2d1a9cc164e581d1431798553f7"
CONTRACT = "8c94e0139e19f60b2141c11861e5576c23e38e374f7c11f530e71da2b09aee79"


def meets_target(baselines: dict, costs: dict) -> bool:
    # Reuse the exact baseline product with a rational decimal threshold.
    ceiling = cost_product_ceiling(baselines, 1) / Fraction(str(TARGET)) ** 3
    return math.prod(map(Fraction, costs.values())) <= ceiling


def compare(root: Path) -> dict:
    path = root / "registration.json"
    reg = read_json(path)
    build = read_json(root / "build.json")
    matched = read_json(root / "matched.json")
    if (reg["target"] != TARGET or set(reg["salts"]) != set(ROLES)
            or len(set(reg["salts"].values())) != 2 or len(reg["members"]) != 18
            or reg["members"]["invsqrt.kmb"] != Q36
            or reg["members"]["dqi.kmb"] != build["candidate"]
            or build["backend"] != reg["backend"]
            or matched["candidate_sha256"] != build["candidate"] or not matched["zero_errors"]
            or any(sha256(root / f"{key}.json") != reg[key] for key in ("build", "matched"))):
        raise ValueError("Invalid paired registration")
    baseline = read_json(ROOT / "docs/evidence/aggregate34-20261126/public-cloud-registration.json")
    costs = baseline["baseline_costs"]
    scores = {}
    passed = {}
    extraction_paths: set[str] = set()
    for role in ROLES:
        receipt = root / f"{role}-verification.json"
        report = read_json(receipt)
        result = read_json(root / f"{role}-comparison.json")
        raw = report["official_results"]
        request_path = root / f"{role}-request.json"
        backend = review_verification_request(report, request_path)
        request = read_json(request_path)
        paths = {item["path"] for item in request["artifacts"].values()}
        if (request["contract_hash"] != CONTRACT or request["expected_coverage"] != COVERAGE
                or paths & extraction_paths
                or len(paths) != len(reg["members"])
                or identity({k: v for k, v in backend.items() if k != "project_root"}) != BACKEND):
            raise ValueError(f"Inconsistent {role} request")
        extraction_paths.update(paths)
        if (report["role"] != role or report["tier"] != "full"
                or report["status"] != "passed" or report["complete"] is not True
                or report["kind"] != "official_metric_execution"
                or report["artifact_hashes"] != reg["members"]
                or report["seed_policy"] != {"role": role, "salt": reg["salts"][role],
                                             "distribution": reg["scope"]}
                or raw["verification_shot_divisor"] != 1 or raw["completed"] is not True
                or not has_full_hybrid_coverage(report, COVERAGE)):
            raise ValueError(f"Inconsistent {role} verification")
        scores[role] = aggregate(costs, raw["costs"])
        passed[role] = meets_target(costs, raw["costs"])
        if (result["role"] != role or result["registration"] != sha256(path)
                or result["archive"] != reg["archive"] or result["verification"] != sha256(receipt)
                or result["costs"] != raw["costs"] or result["at_least_33_6"] is not passed[role]
                or not math.isclose(result["score"], scores[role], rel_tol=1e-14)):
            raise ValueError(f"Inconsistent {role} comparison")
    return {"scores": scores, "at_least_33_6": passed, "paired_target_met": all(passed.values()),
            "matched_cost_gate": matched["cost_gate"], "pilot_pass": build["pilot_pass"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    print(json.dumps(compare(parser.parse_args().evidence), indent=2))
