"""Reprice the two frozen v259 draws and export their exact submission bytes."""

import argparse
import csv
import hashlib
import math
import shutil
import zipfile
from fractions import Fraction
from pathlib import Path

from paired_submission import verify_pair

from qcompile.io import read_json, sha256, write_json
from qcompile.portfolio import cost_product_ceiling
from qcompile.reference.scoring import aggregate

TARGET = Fraction(337, 10)
BUDGET = Path(__file__).resolve().parents[1] / "docs/evidence/score338-20261213/budget.json"
MANIFEST = "f349c61d865fc87dc98d0ebd278a4b0e9029d6b8a49cfaa35251bb8d8eefa1a6"


def compare(baseline, costs):
    score = aggregate(baseline, costs)
    ceiling = cost_product_ceiling(baseline, 1) / TARGET**3
    product = math.prod(map(Fraction, costs.values()), start=Fraction(1))
    return dict(score=score, ceiling=str(ceiling), product=str(product), passes=product <= ceiling)


def check_zip(path: Path, digest: str, members: dict):
    if sha256(path) != digest:
        raise ValueError("Archive identity changed")
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(members):
            raise ValueError("Unexpected or duplicate members")
        for name, expected in members.items():
            with archive.open(name) as file:
                member = hashlib.sha256()
                while block := file.read(1024 * 1024):
                    member.update(block)
                if member.hexdigest() != expected:
                    raise ValueError(f"Member mismatch {name}")


def catalog(path, baseline):
    if sha256(path) != MANIFEST:
        raise ValueError("Expected public catalog 269")
    with path.open(encoding="utf-8") as f:
        rows = [item for item in csv.DictReader(f) if item["licence"] == "Apache-2.0"]
    best = {}
    for task in baseline:
        key = "chemistry" if task == "dfthcsos" else task
        col = "dqi_zero_failure_cost" if task == "dqi" else "local_task_score"
        entry = min((x for x in rows if x["task"] == key and x[col]), key=lambda x: float(x[col]))
        best[task] = dict(cost=float(entry[col]), sha256=entry["sha256"], source=entry["source_notebook_url"])
    return dict(
        version=269,
        digest=MANIFEST,
        eligible=len(rows),
        minima=best,
        projected_only=aggregate(baseline, {k: v["cost"] for k, v in best.items()}),
    )


def reprice(work: Path):
    budget = read_json(BUDGET)
    decision = read_json(work / "decision.json")
    if sha256(work / "decision.json") != budget["decision"] or verify_pair(work) != decision:
        raise ValueError("Prior receipts do not match")
    frozen = read_json(work / "freeze.json")
    if decision["archive"] != budget["archive"] or sha256(work / "independent.zip") != decision["archive"]:
        raise ValueError("Build mismatch")
    check_zip(work / "submission.zip", decision["archive"], frozen["members"])
    baseline = read_json(work / "control.json")["baseline"]
    if baseline != budget["base"]:
        raise ValueError("Changed baseline")
    roles = {}
    for role in ("development", "confirmation"):
        old = decision["roles"][role]
        result = compare(baseline, old["costs"])
        if result["product"] != old["product"] or old != budget["roles"][role]["verified"]:
            raise ValueError("Role drift")
        roles[role] = dict(**result, errors=old["errors"], verification=old["verification"])
    return dict(
        target=str(TARGET),
        archive=decision["archive"],
        members=len(frozen["members"]),
        coverage=frozen["coverage"],
        roles=roles,
        paired_pass=all(r["passes"] for r in roles.values()),
        provenance="Repriced frozen v259 receipts. No new draws or upload.",
    )


def export(work: Path, destination: Path, manifest: Path | None = None):
    report = reprice(work)
    if manifest:
        report["public_comparison"] = catalog(manifest, read_json(BUDGET)["base"])
    destination.mkdir(parents=True, exist_ok=False)
    target = destination / "submission.zip"
    with (work / "submission.zip").open("rb") as source, target.open("xb") as output:
        shutil.copyfileobj(source, output)
    if sha256(target) != report["archive"]:
        target.unlink()
        raise ValueError("Export mismatch")
    write_json(destination / "comparison.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    export(args.work, args.destination, args.manifest)
