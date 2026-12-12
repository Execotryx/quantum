"""Freeze and evaluate a triple-fusion portfolio with the pinned v245 companions."""

import argparse
import secrets
from pathlib import Path

from hybrid_preflight import preflight

from qcompile.artifacts import deterministic_zip, hashes, manifest
from qcompile.contract import load_contract
from qcompile.io import read_json, sha256, write_json
from qcompile.official import verify_candidate
from qcompile.reference.scoring import aggregate

ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = "c4e11af149dc58634c43eb1552d10a15462f76618bc243863bc76792b22fcdd8"
Q36 = "1e3077c34b0888390dbaeff60eda4748d7e47a14359cff04137bda3495743019"
TARGET = 33.6


def freeze(work: Path, public: Path, backend: Path) -> None:
    output = work / "portfolio.zip"
    build = read_json(work / "a/build.json")
    matched = read_json(work / "a/matched.json")
    candidate = build["candidate"]
    if (build != read_json(work / "b/build.json") or not matched["zero_errors"]
            or matched["candidate_sha256"] != candidate
            or any(sha256(work / run / "dqi.kmb") != candidate for run in ("a", "b"))):
        raise ValueError("Require matching builds and a clean native comparison")
    assembly = public / "assembly_best.json"
    if sha256(assembly) != ASSEMBLY:
        raise ValueError("Unexpected public companion registration")
    record = read_json(assembly)
    inputs = {"dqi.kmb": work / "a/dqi.kmb", "invsqrt.kmb": public / "invsqrt/1e3077c34b08.kmb",
              "dfthcsos/submission.npz": public / "chemistry/submission.npz"}
    pins = {"dqi.kmb": candidate, "invsqrt.kmb": Q36, "dfthcsos/submission.npz": record["npz"]["sha256"]}
    for slot in record["slots"]:
        name = f"angle_k_{slot['slot']}.kmb"
        inputs[f"dfthcsos/{name}"] = public / "chemistry" / name
        pins[f"dfthcsos/{name}"] = slot["file_sha256"]
    if {name: sha256(path) for name, path in inputs.items()} != pins or len(inputs) != 18:
        raise ValueError("Changed portfolio input")
    deterministic_zip(output, inputs)
    write_json(work / "registration.json", {
        "target": TARGET, "archive": sha256(output), "members": pins, "backend": sha256(backend),
        "salts": {role: secrets.token_hex(32) for role in ("development", "confirmation")},
        "scope": "paired full metric comparison with retained public companions",
        "build": sha256(work / "a/build.json"), "matched": sha256(work / "a/matched.json"),
    })


def run(work: Path, assets: Path, role: str) -> None:
    backend = assets / "vendor/backend.json"
    if role == "freeze":
        freeze(work, assets / "runs/aggregate36-public-v245", backend)
        return
    archive = work / "portfolio.zip"
    reg = read_json(work / "registration.json")
    if (len(set(reg["salts"].values())) != 2 or reg["target"] != TARGET
            or sha256(archive) != reg["archive"] or sha256(backend) != reg["backend"]):
        raise ValueError("Changed archive, registration or backend")
    contract = load_contract(ROOT / "contracts/contract.json")
    contract.require_ready(assets)
    dest = work / role
    preflight(archive, backend, dest, check_serialization=True)
    members = manifest(dest / "extracted", origin="retained_reference", provenance="Public v245 companions")
    members["dqi.kmb"].update(origin="generated", provenance="Tony Li and Areeb Ali v2 triple fusion")
    if hashes(members) != reg["members"]:
        raise ValueError("Extraction differs from frozen portfolio")
    report = verify_candidate(
        members, contract, "full",
        {"role": role, "salt": reg["salts"][role], "distribution": reg["scope"]},
        {**read_json(backend), "project_root": str(ROOT)}, dest / "verification",
        verification_profile="candidate-v1",
    )
    if not report["complete"] or report["status"] != "passed":
        raise ValueError(f"Incomplete {role} metric")
    baseline = read_json(ROOT / "docs/evidence/aggregate34-20261126/public-cloud-registration.json")
    costs = report["official_results"]["costs"]
    score = aggregate(baseline["baseline_costs"], costs)
    result = {"role": role, "score": score, "at_least_33_6": score >= TARGET, "costs": costs,
              "verification": sha256(dest / "verification/verification.json"),
              "registration": sha256(work / "registration.json"), "archive": reg["archive"]}
    write_json(dest / "comparison.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("role", choices=("freeze", "development", "confirmation"))
    run(**vars(parser.parse_args()))
