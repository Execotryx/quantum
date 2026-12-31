"""Reconcile the private paired controls. Compare cost products before rounding."""

import json
import math
from fractions import Fraction
from itertools import product
from pathlib import Path

from scipy.stats import beta

HERE = Path(__file__).resolve().parent
BASE = {"dfthcsos": 3355599588.3155375, "dqi": 24439461432712.35, "invsqrt": 2076774.233715282}
TARGET = Fraction(337, 10)
N = 102_400


def read(name):
    return json.loads((HERE / name).read_bytes())


def score(i, c, d):
    costs = {"invsqrt": i, "dfthcsos": c, "dqi": d}
    if any(not math.isfinite(v) or v <= 0 for v in costs.values()):
        raise ValueError("Invalid component cost")
    cube = math.prod(Fraction(BASE[k]) / Fraction(v) for k, v in costs.items())
    return {"estimate": float(cube) ** (1 / 3), "above_33_7": bool(cube > TARGET**3)}


def dqi_cost(mean, width, errors):
    epsilon = beta.isf(2.0**-128, errors + 1, N - errors) if errors else -math.expm1(-128 * math.log(2) / N)
    multiplier = math.log(2) / (-math.log(0.5 + 2 * math.sqrt(epsilon)))
    return float(mean * width * width * multiplier)


def check_dqi(row, expected):
    assert row["verified_shots"] == N and row["status"] == "PASS" and row["num_qubits"] <= 900
    assert row["circuit_sha256"] == expected and row["log2_delta"] == -128
    failures = row["value_errors"] + row["phase_errors"]
    total = sum(row["shot_operation_counts"].get(op, 0) for op in ("CCX", "CCZ", "CSWAP"))
    assert total / N == row["toffoli_count"]
    assert math.isclose(dqi_cost(total / N, row["num_qubits"], failures), row["score"], rel_tol=1e-12)
    return {"failed_shots": failures, "executed": total, "shots": N, "mean": total / N}


def check_pair(row, public, original):
    d = row["dqi"]
    obs = check_dqi(d, original["dqi.kmb"])
    assert d["max_toffoli_count"] == 319472 and d["num_qubits"] == 900
    margins = {}
    for name, expected in [("original", original), ("alternate", public)]:
        inputs = row[name]
        assert inputs["members"] == {k: v for k, v in expected.items() if k != "dqi.kmb"}
        inv, chem = inputs["invsqrt"], inputs["dfthcsos"]
        assert inv["status"] == chem["status"] == "PASS"
        assert inv["verified_shots"] == 200540928 and inv["circuit_sha256"] == expected["invsqrt.kmb"]
        assert (
            chem["verified_shots"] == 78016
            and chem["num_circuits"] == 15
            and chem["resources"]["angles_within_cap"]
        )
        m = chem["metrics"]
        margins[name] = {
            "first": 0.02 - m["error_1"],
            "second": 0.02 - m["error_2"],
            "gap": m["E_gap"] - 3.914898,
            "cap": 128 - chem["resources"]["angles_qubits"],
            "norm": m["Lambda"] - 49,
            "upper": 2 * m["Lambda"] - m["E_gap"],
        }
        assert min(margins[name].values()) >= 0 and margins[name]["gap"] > 0
    estimates = {}
    for left, right in product(("original", "alternate"), repeat=2):
        label = left + "_" + right
        i, c = row[left]["invsqrt"]["score"], row[right]["dfthcsos"]["score"]
        result = score(i, c, d["score"])
        assert math.isclose(result["estimate"], row["reference_scores"][label], rel_tol=1e-13)
        by_error = [score(i, c, dqi_cost(obs["mean"], 900, k)) for k in range(12)]
        assert not by_error[-1]["above_33_7"]
        estimates[label] = dict(
            **result,
            errors_passing=[k for k, y in enumerate(by_error) if y["above_33_7"]],
            at_three_errors=by_error[3]["estimate"],
        )
    return {"repaired": obs, "chemistry_margins": margins, "combinations": estimates}


def main():
    orig = read("restore.json")["members"]
    public = read("public.json")["files"]
    control = read("control.json")
    chemistry = read("chemistry.json")
    assert chemistry["salts"] == control["salts"]
    results = {}
    salt_set = set()
    for role in ("development", "confirmation"):
        row = read(role + ".json")
        assert row["role"] == role and row["salt"] == control["salts"][role]
        salt_set.add(row["salt"])
        results[role] = check_pair(row, public, orig)
        results[role]["public_control"] = check_dqi(control[role], public["dqi.kmb"])
        tests = chemistry["tests"][role]
        parent = tests["parent"]
        fitted = tests["refit"]
        assert row["bundles"]["alternate"] == chemistry["parent"]
        assert row["alternate"]["dfthcsos"] == parent
        assert fitted["status"] == "PASS" and fitted["verified_shots"] == 78016
        assert fitted["resources"] == parent["resources"] and fitted["score"] < parent["score"]
        assert math.isclose(
            fitted["score"],
            fitted["lambda_eff"] * fitted["toffoli_count"] * fitted["num_qubits"],
            rel_tol=1e-14,
        )
        results[role]["refit"] = {
            "chemistry_saving": parent["score"] - fitted["score"],
            "repaired_decoder": score(
                row["alternate"]["invsqrt"]["score"], fitted["score"], row["dqi"]["score"]
            ),
            "public_decoder": score(
                row["alternate"]["invsqrt"]["score"], fitted["score"], control[role]["score"]
            ),
        }
        results[role]["public_score_estimate"] = score(
            row["alternate"]["invsqrt"]["score"],
            row["alternate"]["dfthcsos"]["score"],
            control[role]["score"],
        )
    assert len(salt_set) == 2 and read("development.json")["origins"] == read("confirmation.json")["origins"]
    # The strict replay also checks mask preservation. The competition scores
    # syndrome, scratch and phase. Here all batches are unanimous on each check.
    by_mask = []
    for t in control["repairs"]:
        assert t["syndrome"] == t["scratch"] == t["raw_phase"] == 0
        assert t["errors"] == t["mask"] == 256 and t["target_error"]
        by_mask.append(t["target"])
    assert len(by_mask) == 6 and {22435, 58979} <= set(by_mask)
    results["public_fixtures"] = {
        "scored_failures": 0,
        "mask_changes": 256 * len(by_mask),
        "batches": len(by_mask),
    }
    # The public decoder is a separate control. Do not label it as the restored decoder.
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
