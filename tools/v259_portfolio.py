"""Screen v259 combinations and bind the paired verification to the selected bytes."""

import argparse
import math
import secrets
from fractions import Fraction
from pathlib import Path

from dqi_triple_compare import BACKEND, CONTRACT, COVERAGE, ROLES
from dqi_triple_portfolio import ROOT
from hybrid_preflight import preflight
from v259_control import BASE, LEGACY, LOCK, PLAN, PUBLIC, check

from qcompile.artifacts import deterministic_zip, hashes, manifest
from qcompile.component_confirmations import has_full_hybrid_coverage
from qcompile.contract import load_contract
from qcompile.io import identity, read_json, sha256, write_json
from qcompile.official import review_verification_request, verify_candidate
from qcompile.portfolio import cost_product_ceiling
from qcompile.reference.scoring import aggregate

TARGET = Fraction(168, 5)
NAMES = {"invsqrt", "dqi", "dfthcsos"}


def price(baseline, costs):
    if any(
        set(row) != NAMES
        or any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in row.values())
        for row in (baseline, costs)
    ):
        raise ValueError("Invalid component prices")
    ceiling = cost_product_ceiling(baseline, 1) / TARGET**3
    actual = math.prod(map(Fraction, costs.values()))
    return dict(
        costs=costs,
        score=aggregate(baseline, costs),
        product=str(actual),
        ceiling=str(ceiling),
        margin=str(1 - actual / ceiling),
        passes=actual <= ceiling,
    )


def project(control, role, errors, *, saving: float = 0, angle=0, mean=None, width=900):
    row = control["roles"][role]
    chem = control["chemistry"]
    costs = dict(
        invsqrt=row["costs"]["invsqrt"] - 36 * saving,
        dfthcsos=chem["score"] - 2 * angle * chem["num_qubits"] * chem["lambda_eff"],
        dqi=width**2 * (row["mean"] if mean is None else mean) * control["penalties"][errors],
    )
    return price(control["baseline"], costs)


def budgets(c):
    result = {}
    for role in ROLES:
        rows = []
        for k in range(5):
            p = project(c, role, 1, saving=k)
            need = next(i for i in range(32) if project(c, role, 1, saving=k, angle=i)["passes"])
            rows.append(dict(saved=k, score=p["score"], angle_per_pass=need))
        result[role] = rows
    return result


def choose(candidates):
    def key(c):
        def minimum(e):
            return min(Fraction(c["scenarios"][role][e]["margin"]) for role in ROLES)

        return (-minimum(1), -minimum(2), c["changes"], identity(c["members"]))

    valid = [c for c in candidates if all(c["scenarios"][r][1]["passes"] for r in ROLES)]
    return min(valid, key=key)["name"] if valid else None


def controls(work):
    c = read_json(work / "control.json")
    pins = read_json(LOCK)
    if (
        c["inputs"] != sha256(LOCK)
        or c["members"] != pins["comparison_control"]
        or c["policy"] != sha256(PLAN / "experiment-policy.md")
        or c["baseline"] != read_json(BASE)["baseline_costs"]
        or read_json(work / "registration.json")["control"] != sha256(work / "control.json")
    ):
        raise ValueError("Unbound control")
    return c


def screen(work):
    c = controls(work)
    reg = sha256(work / "registration.json")

    def evidence(name):
        data = read_json(work / f"{name}.json")
        if data["registration"] != reg:
            raise ValueError("Unregistered evidence")
        return data

    recovery = evidence("recovery")
    trace = evidence("trace")
    angle = evidence("angle")
    diagnosis = evidence("diagnosis")
    lowering = evidence("lowering")
    slots = angle["slots"]
    if (
        trace["inputs"] != 3133452
        or trace["q29_entry_ones"] != 30
        or trace["q29_later_ones"] != {"30592": 63, "32579": 63}
        or len(trace["witnesses"]) != 191
        or int(trace["domain"], 16).bit_count() != 191
        or recovery["bound"] != dict(rank=163, subspaces=97155, degree_four=False, hits=0)
        or [item["products"] for item in recovery["results"]] != [5, 6]
        or any(
            item["status"] not in {"sat", "unsat", "capped"} or item["keys"] != 191
            for item in recovery["results"]
        )
        or [s["slot"] for s in slots] != list(range(15))
        or sum(s["products"] for s in slots) != 3220
        or sum(s["relations"] for s in slots) != 40
        or sum(s["support"] for s in slots) != 713
        or [s["slot"] for s in slots if s["proposals"]] != [0, 1, 5, 7, 11]
        or any(sum(r.values()) != 64 for s in slots for r in s["proposals"].values())
        or angle["checks"] != 64
        or len(angle["passes"]) != 3
        or diagnosis["perturbations"] != 256
        or diagnosis["weights"] != 36
    ):
        raise ValueError("Incomplete registered screen")
    if lowering["recovery"] != sha256(work / "recovery.json") or [
        v["products"] for v in lowering["results"]
    ] != [r["products"] for r in recovery["results"] if r["status"] == "sat"]:
        raise ValueError("Unaccounted synthesis result")
    if (
        Fraction(recovery["fallback"].get("mean", "41/4")) < Fraction(41, 4)
        or any(
            s["live"] or any(row.get("needs-lowering") for row in s["proposals"].values())
            for s in angle["slots"]
        )
        or diagnosis["native_repair"]
    ):
        raise ValueError("Unpriced witness requires a complete native build before ranking")
    candidates = []
    prior = None
    for label in ["retained", "public"] if c["public"] else ["retained"]:
        matched = evidence(label)
        panels = matched["panels"]
        hist = matched["historical"]
        members = c["members"].copy()
        if label == "public":
            members["dqi.kmb"] = read_json(LOCK)["audit"][PUBLIC]
        if (
            matched["member"] != members["dqi.kmb"]
            or matched["width"] != 900
            or any(type(p["charged"]) is not int or p["charged"] <= 0 for p in panels)
            or any(r[key] for r in hist for key in ("scratch", "mask", "raw_phase"))
            or [(p["seed"], p["shots"]) for p in panels] != [(36071, 4096), (36073, 4096)]
            or any(
                p[key]
                for p in panels
                for key in ("mask", "scratch", "syndrome", "value", "phase", "raw_phase")
            )
            or [(r["value"], r["flips"]) for r in hist]
            != [([254], 427), ([134], 405), ([236], 417), ([143], 419)]
        ):
            raise ValueError("Decoder replay changed")
        signature = ([p["input"] for p in panels], [(r["input"], r["support"]) for r in hist])
        if prior and signature != prior:
            raise ValueError("Mismatched input or failure support")
        prior = signature
        mean = max(p["charged"] / p["shots"] for p in panels) if label == "public" else None
        options = [(label, members, 0.0)]
        for result in lowering["results"]:
            if "receipt" not in result:
                continue
            build = result["receipt"]
            net = float(Fraction(build["old_mean"]) - Fraction(build["new_mean"]))
            if (
                build["control"] != members["invsqrt.kmb"]
                or build["backend"] != c["backend"]
                or build["legal_inputs"] != 3133452
                or net != 9.75 - build["recovery_ccx"]
                or [(p["seed"], p["shots"]) for p in build["panels"]] != [(36071, 4096), (36073, 4096)]
                or any(not p["mutation_mismatches"] or not p["missing_carry"] for p in build["panels"])
            ):
                raise ValueError("Unverified recovery")
            if net > 0:
                options.append(
                    (f"{label}-q36-{result['products']}", members | {"invsqrt.kmb": build["candidate"]}, net)
                )
        for name, parts, saving in options:
            scenarios = {r: [project(c, r, e, mean=mean, saving=saving) for e in range(4)] for r in ROLES}
            candidates.append(
                dict(
                    name=name,
                    members=parts,
                    changes=sum(v != c["members"][k] for k, v in parts.items()),
                    scenarios=scenarios,
                    matched=sha256(work / f"{label}.json"),
                )
            )
    winner = choose(candidates)
    return dict(
        schema="v259-selection-v1",
        registration=reg,
        combinations=candidates,
        decision="freeze" if winner else "stop-before-freeze",
        selected=winner,
        repair=False,
        budget=budgets(c),
        evidence={
            n: sha256(work / f"{n}.json") for n in ("angle", "diagnosis", "recovery", "lowering", "trace")
        },
    )


def selected(work):
    decision = read_json(work / "selection.json")
    if decision != screen(work) or decision["selected"] is None:
        raise ValueError("No eligible v259 selection")
    return next(c for c in decision["combinations"] if c["name"] == decision["selected"])


def reserve(salts):
    prior = set(read_json(LEGACY / "registration.json")["salts"].values())
    if (
        set(salts) != set(ROLES)
        or len(set(salts.values())) != 2
        or prior.intersection(salts.values())
        or any(len(bytes.fromhex(v)) != 32 for v in salts.values())
    ):
        raise ValueError("Reused or invalid role reservation")


def freeze(work: Path, assets: Path):
    chosen = selected(work)
    pins = chosen["members"]
    # Independent build/import roots, each populated with canonical member names.
    for label in ("build-a", "build-b"):
        folder = work / label
        if hashes(manifest(folder, origin="retained_reference", provenance="hash check")) != pins:
            raise ValueError("Changed build")
    backend = assets / "vendor/backend.json"
    if sha256(backend) != controls(work)["backend"]:
        raise ValueError("Unexpected backend")
    out = work / "portfolio.zip"
    deterministic_zip(out, {k: work / "build-a" / k for k in pins})
    preflight(out, backend, work / "preflight", check_serialization=True)
    check(work / "preflight/extracted", pins)
    salts = {r: secrets.token_hex(32) for r in ROLES}
    reserve(salts)
    write_json(
        work / "freeze.json",
        dict(
            members=pins,
            archive=sha256(out),
            target=str(TARGET),
            selection=sha256(work / "selection.json"),
            salts=salts,
            coverage=COVERAGE,
            contract=CONTRACT,
            backend=sha256(backend),
            scope="v259 paired local metric",
        ),
    )


def frozen(work):
    chosen = selected(work)
    f = read_json(work / "freeze.json")
    reserve(f["salts"])
    if (
        f["members"] != chosen["members"]
        or f["selection"] != sha256(work / "selection.json")
        or f["archive"] != sha256(work / "portfolio.zip")
        or f["target"] != str(TARGET)
        or f["coverage"] != COVERAGE
        or f["contract"] != CONTRACT
        or f["backend"] != controls(work)["backend"]
    ):
        raise ValueError("Freeze changed")
    return f


def policy(f, role):
    return dict(role=role, salt=f["salts"][role], distribution=f["scope"])


def evaluate_role(work, assets, role):
    f = frozen(work)
    backend = assets / "vendor/backend.json"
    contract = load_contract(ROOT / "contracts/contract.json")
    contract.require_ready(assets)
    if sha256(backend) != f["backend"] or contract.hash != CONTRACT:
        raise ValueError("Verifier identity changed")
    dest = work / role
    if dest.exists():
        raise FileExistsError(dest)
    preflight(work / "portfolio.zip", backend, dest, check_serialization=True)
    members = manifest(
        dest / "extracted", origin="retained_reference", provenance="v259 audit, see research-inputs.json"
    )
    if f["members"]["dqi.kmb"] == controls(work)["members"]["dqi.kmb"]:
        members["dqi.kmb"].update(origin="generated", provenance="Tony Li and Areeb Ali v2 triple fusion")
    if f["members"]["invsqrt.kmb"] != controls(work)["members"]["invsqrt.kmb"]:
        members["invsqrt.kmb"].update(origin="generated", provenance="v259 constrained Q36 recovery")
    if hashes(members) != f["members"]:
        raise ValueError("Changed extraction")
    report = verify_candidate(
        members,
        contract,
        "full",
        policy(f, role),
        {**read_json(backend), "project_root": str(ROOT)},
        dest / "verification",
        verification_profile="candidate-v1",
    )
    if not report["complete"]:
        raise ValueError("Incomplete verification")
    write_json(dest / "comparison.json", review(work, f, role)[0])


def review(work, f, role):
    folder = work / role / "verification"
    file = folder / "verification.json"
    report = read_json(file)
    request = read_json(folder / "request.json")
    inv = review_verification_request(report, folder / "request.json")
    raw = report["official_results"]
    paths = {item["path"] for item in request["artifacts"].values()}
    if (
        request["expected_coverage"] != COVERAGE
        or len(paths) != 18
        or report["tier"] != "full"
        or report["contract_hash"] != CONTRACT
        or report["seed_policy"] != policy(f, role)
        or report["artifact_hashes"] != f["members"]
        or raw["verification_shot_divisor"] != 1
        or raw["completed"] is not True
        or not has_full_hybrid_coverage(report, COVERAGE)
        or any(raw["costs"][k] != raw["raw_verifier_results"][k]["score"] for k in NAMES)
    ):
        raise ValueError("Inconsistent role")
    d = raw["raw_verifier_results"]["dqi"]
    count = d["value_errors"] + d["phase_errors"]
    if (
        any(type(d[k]) is not int or d[k] < 0 for k in ("value_errors", "phase_errors"))
        or count > 102400
        or d["log2_delta"] != -128
        or (count < 4 and d["repetition_factor"] != controls(work)["penalties"][count])
    ):
        raise ValueError("Counter mismatch")
    result = price(controls(work)["baseline"], raw["costs"])
    result.update(
        verification=sha256(file),
        freeze=sha256(work / "freeze.json"),
        errors=count,
        role=role,
        backend=identity({k: v for k, v in inv.items() if k != "project_root"}),
    )
    if result["backend"] != BACKEND:
        raise ValueError("Wrong backend identity")
    return result, paths


def compare(work):
    f = frozen(work)
    paths = set()
    results = {}
    for r in ROLES:
        record, seen = review(work, f, r)
        if paths & seen or record != read_json(work / r / "comparison.json"):
            raise ValueError("Reused extraction or changed comparison")
        paths.update(seen)
        results[r] = record
    if len({r["backend"] for r in results.values()}) != 1:
        raise ValueError("Mismatched backends")
    return dict(roles=results, paired_target_met=all(r["passes"] for r in results.values()), repair=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("screen", "freeze", *ROLES, "compare"))
    cli.add_argument("work", type=Path)
    cli.add_argument("--assets", type=Path)
    args = cli.parse_args()
    if args.action in ("screen", "compare"):
        dest = args.work / ("selection.json" if args.action == "screen" else "decision.json")
        if dest.exists():
            raise FileExistsError(dest)
        write_json(dest, (screen if args.action == "screen" else compare)(args.work))
    elif args.assets is None:
        cli.error("--assets required")
    elif args.action == "freeze":
        freeze(args.work, args.assets)
    else:
        evaluate_role(args.work, args.assets, args.action)
