"""Follow up the v259 screen with full-budget Q36 searches and paired submission validation.

The separate submission policy may verify the highest ranked fallback. It cannot
change the economic decision of the original 33.6 screen or either full draw.
"""

import argparse
import platform
import secrets
import zlib
from fractions import Fraction
from pathlib import Path

from hybrid_preflight import preflight
from v259_control import LOCK, PUBLIC
from v259_portfolio import (
    CONTRACT,
    COVERAGE,
    ROLES,
    ROOT,
    TARGET,
    choose,
    controls,
    policy,
    project,
    reserve,
    review,
    screen,
)

from qcompile.artifacts import deterministic_zip, hashes, manifest
from qcompile.contract import load_contract
from qcompile.io import identity, read_json, sha256, write_json
from qcompile.official import verify_candidate

PARENT = ROOT / "docs/evidence/v259-336-20261213"
SCOPE = "v259 full-budget Q36 follow-up, one paired submission check"
SIZES = (5, 6)


def basis(work):
    c = controls(work)
    reg = read_json(work / "registration.json")
    if (
        reg["seconds_per_size"] != 1800
        or reg["models_per_size"] != 256
        or reg["workers"] != 1
        or reg["seed"] != 36071
    ):
        raise ValueError("Wrong solver policy")
    drivers = {p.name: sha256(p) for p in (ROOT / "tools").glob("v259_*.py")}
    if reg["drivers"] != drivers or reg["source"] != drivers["v259_recovery.py"]:
        raise ValueError("Search driver drift")
    prior = read_json(PARENT / "selection.json")
    if (
        screen(PARENT) != prior
        or c != controls(PARENT)
        or set(row["name"] for row in prior["combinations"]) != {"retained", "public"}
    ):
        raise ValueError("Parent comparison drift")
    return dict(
        scope=SCOPE,
        limit=str(TARGET),
        parent=sha256(PARENT / "selection.json"),
        registration=sha256(work / "registration.json"),
        driver=sha256(Path(__file__)),
        policy="best minimum one-error margin, then two errors, changed count and member digest",
        fallback="verify highest-ranked valid portfolio for submission when neither search qualifies",
    )


def route(candidates):
    qualified = choose(candidates)

    def order(row):
        return (
            *(-min(Fraction(row["scenarios"][r][k]["margin"]) for r in ROLES) for k in (1, 2)),
            row["changes"],
            identity(row["members"]),
        )

    if not candidates:
        raise ValueError("No valid portfolio")
    return qualified or min(candidates, key=order)["name"], qualified is not None


def selection(work):
    if read_json(work / "protocol.json") != basis(work):
        raise ValueError("Different follow-up protocol")
    c = controls(work)
    reg = sha256(work / "registration.json")
    recovery = read_json(work / "recovery.json")
    lower = read_json(work / "lowering.json")
    if (
        recovery["registration"] != reg
        or lower["registration"] != reg
        or lower["recovery"] != sha256(work / "recovery.json")
        or recovery["bound"] != read_json(PARENT / "recovery.json")["bound"]
    ):
        raise ValueError("Mismatched search evidence")
    sat = []
    for n, result in zip(SIZES, recovery["results"], strict=True):
        checkpoint = read_json(work / f"sat{n}.json")
        if (
            result["products"] != n
            or result["keys"] != 191
            or result["status"] not in ("sat", "unsat", "capped")
            or checkpoint != {"result": result, "registration": reg, "digest": identity(result)}
        ):
            raise ValueError("Mismatched solver checkpoint")
        if result["status"] == "sat":
            sat.append(n)
    if [r["products"] for r in lower["results"]] != sat:
        raise ValueError("Unpriced solution")
    options = read_json(PARENT / "selection.json")["combinations"]
    parents = options.copy()
    for row in lower["results"]:
        if "receipt" not in row:
            if not row.get("reason"):
                raise ValueError("Missing lowering decision")
            continue
        b = row["receipt"]
        net = Fraction(b["old_mean"]) - Fraction(b["new_mean"])
        if (
            b["control"] != c["members"]["invsqrt.kmb"]
            or b["backend"] != c["backend"]
            or b["legal_inputs"] != 3133452
            or net != Fraction(39, 4) - b["recovery_ccx"]
            or [(x["seed"], x["shots"]) for x in b["panels"]] != [(36071, 4096), (36073, 4096)]
            or any(not p["mutation_mismatches"] or not p["missing_carry"] for p in b["panels"])
        ):
            raise ValueError("Unverified sign recovery")
        if net <= 0:
            continue
        for parent in parents:
            mean = None
            if parent["name"] == "public":
                panels = read_json(PARENT / "public.json")["panels"]
                mean = max(p["charged"] / p["shots"] for p in panels)
            scenarios = {r: [project(c, r, e, saving=float(net), mean=mean) for e in range(4)] for r in ROLES}
            options.append(
                dict(
                    name=f"{parent['name']}-q36-{row['products']}",
                    scenarios=scenarios,
                    changes=parent["changes"] + 1,
                    members=parent["members"] | {"invsqrt.kmb": b["candidate"]},
                )
            )
    winner, qualifies = route(options)
    return dict(
        selected=winner,
        target_screen_passed=qualifies,
        combinations=options,
        protocol=sha256(work / "protocol.json"),
        lowering=sha256(work / "lowering.json"),
        repair=False,
    )


def chosen(work):
    s = read_json(work / "submission-selection.json")
    if s != selection(work):
        raise ValueError("Selection drift")
    return next(row for row in s["combinations"] if row["name"] == s["selected"])


def inputs(work, audit, decoder, row, side):
    files = {k: audit / "chemistry" / Path(k).name for k in row["members"] if k.startswith("dfthcsos/")}
    files["dqi.kmb"] = (
        audit / PUBLIC if row["name"].startswith("public") else decoder.parent.parent / side / "dqi.kmb"
    )
    files["invsqrt.kmb"] = audit / "q36.kmb"
    if "-q36-" in row["name"]:
        qdir = work / f"q36-{row['name'].split('-')[-1]}" / side
        receipt = read_json(qdir / "build.json")
        if receipt not in [r.get("receipt") for r in read_json(work / "lowering.json")["results"]]:
            raise ValueError("Changed build receipt")
        files["invsqrt.kmb"] = qdir / "invsqrt.kmb"
    if len(files) != 18 or {k: sha256(v) for k, v in files.items()} != row["members"]:
        raise ValueError("Build or import changed")
    return files


def freeze(work, audit, decoder, assets):
    row = chosen(work)
    backend = assets / "vendor/backend.json"
    contract = load_contract(ROOT / "contracts/contract.json")
    contract.require_ready(assets)
    if sha256(backend) != controls(work)["backend"] or contract.hash != CONTRACT:
        raise ValueError("Verifier drift")
    archive = work / "submission.zip"
    runtime = zlib.ZLIB_RUNTIME_VERSION
    digests = []
    for side in ("a", "b"):
        files = inputs(work, audit, decoder, row, side)
        target = archive if side == "a" else work / "independent.zip"
        deterministic_zip(target, files, compression="deflate9", zlib_runtime=runtime)
        digests.append(sha256(target))
    if len(set(digests)) != 1:
        raise ValueError("Independent packs disagree")
    preflight(archive, backend, work / "preflight", check_serialization=True)
    inspect(work / "preflight/extracted", row["members"])
    salts = {r: secrets.token_hex(32) for r in ROLES}
    reserve(salts)
    write_json(
        work / "freeze.json",
        dict(
            scope=SCOPE,
            members=row["members"],
            archive=digests[0],
            imports=digests,
            selection=sha256(work / "submission-selection.json"),
            target=str(TARGET),
            contract=CONTRACT,
            backend=sha256(backend),
            coverage=COVERAGE,
            salts=salts,
            python=platform.python_version(),
            compression="deflate9",
            zlib=runtime,
            license_review="compiled public inputs, technical verification only",
        ),
    )


def inspect(folder, pins):
    files = manifest(folder, origin="retained_reference", provenance="v259 catalog, compiled inputs")
    if hashes(files) != pins:
        raise ValueError("Changed extracted bytes")
    lock = read_json(LOCK)
    if pins["dqi.kmb"] != lock["audit"][PUBLIC]:
        files["dqi.kmb"].update(origin="generated", provenance="Tony Li and Areeb Ali v2 triple fusion")
    if pins["invsqrt.kmb"] != lock["comparison_control"]["invsqrt.kmb"]:
        files["invsqrt.kmb"].update(origin="generated", provenance="Q36 reversible sign recovery")
    return files


def frozen(work):
    row = chosen(work)
    f = read_json(work / "freeze.json")
    reserve(f["salts"])
    if (
        f["scope"] != SCOPE
        or f["members"] != row["members"]
        or f["contract"] != CONTRACT
        or f["backend"] != controls(work)["backend"]
        or f["target"] != str(TARGET)
        or f["coverage"] != COVERAGE
        or f["selection"] != sha256(work / "submission-selection.json")
        or f["imports"] != [f["archive"]] * 2
        or f["archive"] != sha256(work / "submission.zip")
    ):
        raise ValueError("Changed freeze")
    return f


def execute(work, assets, role):
    f = frozen(work)
    backend = assets / "vendor/backend.json"
    contract = load_contract(ROOT / "contracts/contract.json")
    contract.require_ready(assets)
    if contract.hash != CONTRACT or sha256(backend) != f["backend"]:
        raise ValueError("Changed verifier")
    dest = work / role
    preflight(work / "submission.zip", backend, dest, check_serialization=True)
    members = inspect(dest / "extracted", f["members"])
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
        raise ValueError(f"Incomplete {role}")
    result, _ = review(work, f, role)
    write_json(dest / "comparison.json", result)
    print(role, result["score"], result["errors"], flush=True)


def verify_pair(work):
    f = frozen(work)
    results = {}
    seen = set()
    for r in ROLES:
        record, paths = review(work, f, r)
        if paths & seen or record != read_json(work / r / "comparison.json"):
            raise ValueError("Overlapping extractions or altered comparison")
        results[r] = record
        seen.update(paths)
    return dict(
        roles=results,
        archive=f["archive"],
        freeze=sha256(work / "freeze.json"),
        paired_full_metric_passed=True,
        paired_target_met=all(v["passes"] for v in results.values()),
        historical_repair=False,
        remote_submission=False,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("action", choices=("register", "select", "freeze", "compare", *ROLES))
    for arg in ("assets", "decoder", "audit"):
        p.add_argument("--" + arg, type=Path)
    args = p.parse_args()
    w = args.work.resolve()
    if args.action == "register":
        write_json(w / "protocol.json", basis(w))
    elif args.action == "select":
        write_json(w / "submission-selection.json", selection(w))
    elif args.action == "freeze":
        freeze(w, args.audit, args.decoder, args.assets)
    elif args.action == "compare":
        write_json(w / "decision.json", verify_pair(w))
    else:
        execute(w, args.assets, args.action)
