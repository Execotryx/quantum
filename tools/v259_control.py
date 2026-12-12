"""Hash-locked intake for the v259 experiment. Run from the project root."""

import argparse
import json
import math
from importlib import import_module
from pathlib import Path

from dqi_history_depth import runtime
from dqi_triple_compare import ROLES, compare
from dqi_triple_portfolio import ROOT

from qcompile.io import read_json, sha256, write_json

PLAN = ROOT / "openspec/changes/qualify-v259-portfolio-336"
LOCK = PLAN / "research-inputs.json"
LEGACY = ROOT / "docs/evidence/dqi-triple-fusion-20261212"
BASE = ROOT / "docs/evidence/aggregate34-20261126/public-cloud-registration.json"
PUBLIC = "7bfa5695b582.kmb"


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate key")
    return data


def check(root, pins):
    for name, digest in pins.items():
        file = (root / name).resolve()
        if not file.is_relative_to(root.resolve()) or sha256(file) != digest:
            raise ValueError(f"Invalid input {name}")


def intake(audit: Path, decoder: Path, backend: Path, output: Path):
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=unique)
    check(ROOT, lock["repository"])
    old = compare(LEGACY)
    if sha256(backend) != read_json(LEGACY / "registration.json")["backend"]:
        raise ValueError("Wrong backend")
    public = (audit / PUBLIC).is_file()
    check(audit, {k: v for k, v in lock["audit"].items() if k != PUBLIC or public})
    assembly = read_json(audit / "assembly.json")
    members = lock["comparison_control"]
    if sha256(decoder) != members["dqi.kmb"] or sha256(audit / "q36.kmb") != members["invsqrt.kmb"]:
        raise ValueError("Wrong control")
    slots = assembly["slots"]
    if [s["slot"] for s in slots] != list(range(15)):
        raise ValueError("Wrong slot order")
    files = {f"angle_k_{s['slot']}.kmb": s["file_sha256"] for s in slots}
    files["submission.npz"] = assembly["npz"]["sha256"]
    if {k.removeprefix("dfthcsos/"): v for k, v in members.items() if k.startswith("dfthcsos/")} != files:
        raise ValueError("Wrong family")
    check(audit / "chemistry", files)
    _, _, api, _ = runtime(backend)
    chem = import_module("dfthcsos.verify").verify(audit / "chemistry")
    expected = read_json(audit / "component.json")
    for key in ("submission_sha256", "status", "verified_shots", "num_qubits", "toffoli_count"):
        if chem[key] != expected[key]:
            raise ValueError(key)
    for key in ("error_1", "error_2", "lambda_eff"):
        if not math.isclose(chem["metrics"][key], expected["metrics"][key], rel_tol=1e-12):
            raise ValueError(key)
    roles = {}
    for role in ROLES:
        raw = read_json(LEGACY / f"{role}-verification.json")["official_results"]
        d = raw["raw_verifier_results"]["dqi"]
        if (d["value_errors"], d["phase_errors"], d["verified_shots"], d["log2_delta"]) != (
            1,
            0,
            102400,
            -128,
        ):
            raise ValueError("Unexpected paired control")
        roles[role] = dict(costs=raw["costs"], mean=d["toffoli_count"], score=old["scores"][role])
    penalties = [
        api.repetition_overhead(api.clopper_pearson_upper_bound(i, 102400, log2_delta=-128)) for i in range(4)
    ]
    if output.exists():
        raise FileExistsError(output)
    write_json(
        output,
        dict(
            schema="v259-control-v1",
            inputs=sha256(LOCK),
            policy=sha256(PLAN / "experiment-policy.md"),
            backend=sha256(backend),
            members=members,
            roles=roles,
            penalties=penalties,
            chemistry=chem,
            public=public,
            assembly=lock["audit"]["assembly.json"],
            baseline=read_json(BASE)["baseline_costs"],
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("audit", "decoder", "backend", "output"):
        parser.add_argument(arg, type=Path)
    intake(**vars(parser.parse_args()))
