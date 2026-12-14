"""Register and run the two-template bounded field-product investigation."""

import argparse
import math
import os
import platform
import time
from collections import Counter
from importlib import import_module
from pathlib import Path

import numpy as np
import scipy
from dqi_history_depth import runtime
from dqi_mixed_patch_bound import SOURCE
from dqi_patch_product import native, original, transfer
from dqi_patch_solver import FALSE_LIST, SEED, Patch, search
from dqi_product_frame import coordinates

from qcompile.io import identity, read_json, sha256, write_json

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "openspec/changes/investigate-bounded-dqi-synthesis"
PIN = "74561edcba21538bc6968fa5b982123e861b83ae59cce2c6e3dc84fc5d2ba13a"
TEMPLATES = (1308, 2187)
BASELINE = ROOT / "docs/evidence/score338-20261213/bounded.json"
BASELINE_SHA = "0032b233ab9817626af941b4bfba141a664f587f1fc0d2d3a1e05e998bc79cf8"


def inputs():
    path = SPEC / "inputs.json"
    if sha256(path) != PIN:
        raise ValueError("Registry changed")
    result = {}
    for name, digest in read_json(path).items():
        if sha256(ROOT / name) != digest:
            raise ValueError(f"Changed evidence {name}")
        result[Path(name).stem] = read_json(ROOT / name)
    if result["challenge"]["constraints_sha256"] != sha256(SOURCE) or result["product-frames"][
        "templates"
    ] != sha256(SOURCE):
        raise ValueError("Different field templates")
    if result["challenge"]["reference_archive"] != result["budget"]["archive"]:
        raise ValueError("Different control archive")
    return result


def queue(challenge):
    jobs = []
    for size, count in [(36, 9), (4095, 19)]:
        for cost in (22, 23):
            for calls in TEMPLATES:
                group = challenge["models"][str(calls)]["eight_group_check"]
                masks = group[f"unresolved_{size}_labels"]
                if (
                    len(masks) != count
                    or len(set(masks)) != count
                    or any(not 0 < m < 16384 or m.bit_count() != 8 for m in masks)
                ):
                    raise ValueError("Invalid masks")
                for mask in sorted(masks):
                    jobs.append(
                        dict(sites=calls, mask=mask, alphabet22=size, cost=cost, seed=SEED + len(jobs))
                    )
    if len({(j["sites"], j["cost"], j["mask"]) for j in jobs}) != 112:
        raise ValueError("Duplicate case")
    return jobs


def registration(backend, data) -> dict:
    if sha256(BASELINE) != BASELINE_SHA:
        raise ValueError("Prior campaign changed")
    if sha256(backend) != data["product-frames"]["backend"]:
        raise ValueError("Unexpected backend")
    versions = [
        platform.python_version(),
        np.__version__,
        scipy.__version__,
        import_module("z3").get_version_string(),
    ]
    if not versions[0].startswith("3.13.") or versions[1:] != ["2.3.5", "1.17.0", "4.15.4"]:
        raise ValueError("Wrong solver environment")
    if any(os.environ.get(k) != "1" for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")):
        raise ValueError("Use one numerical worker")
    drivers = [
        Path(__file__).name,
        "dqi_patch_product.py",
        "dqi_patch_solver.py",
        "dqi_mixed_patch_bound.py",
        "dqi_product_frame.py",
        "dqi_history_depth.py",
    ]
    return dict(
        registry=PIN,
        baseline=BASELINE_SHA,
        feedback="verified-inverse-cuts-v1",
        design=sha256(SPEC / "design.md"),
        backend=sha256(backend),
        tools={name: sha256(ROOT / "tools" / name) for name in drivers},
        versions=versions,
        seed=SEED,
        worker_count=1,
        seconds_per_solve=1,
        proposals=[4, 2],
        jobs=queue(data["challenge"]),
    )


def templates(data):
    result = {}
    for sites in TEMPLATES:
        modes = {r["mode"]: r["terms"] for r in data["constraints"] if r["calls"] == sites}
        group = [modes[j] for j in range(3)]
        frame = next(v for v in data["product-frames"]["controls"] if v["sites"] == sites)
        if tuple(frame[k] for k in ["left", "right", "output"]) != coordinates(
            list(zip(*group, strict=True))
        ):
            raise ValueError("Coordinate mismatch")
        result[sites] = (group, frame)
    return result


def layouts(km, cases, sites, terms, cost):
    result = {}
    for target, (modes, frame) in cases.items():
        model = terms if sites == target else transfer(terms, cases[sites][1], frame)
        result[str(target)] = native(km, model, original(modes), cost)
    return result


def controls(km, cases):
    negative = Patch(cases[2187][0], 4066).screen(FALSE_LIST)
    if negative != dict(status="inverse", label=1, tight=899, dimension=4):
        raise ValueError("Inverse-pairing control failed")
    record: dict = {"false_positive": negative}
    for sites, (modes, _) in cases.items():
        control = original(modes)
        patch = Patch(modes, 1)
        if patch.screen(patch.labels)["status"] != "eligible":
            raise ValueError("Incorrectly excluded control")
        recovery = patch.solve(patch.labels)
        if recovery["status"] != "model":
            raise ValueError("Held-out triplet not recovered")
        record[str(sites)] = dict(
            held_out=recovery["terms"],
            original=layouts(km, cases, sites, control, 42),
            restored=layouts(km, cases, sites, recovery["terms"] + control[3:], 42),
        )
    return record


def comparison(budget):
    rows = []
    for width, count, saving in [
        (900, 0, 0),
        (900, 3495, 0),
        (900, 6990, 0),
        (901, 6990, 0),
        (902, 6990, 0),
        (900, 6138, 0),
        (900, 6140, 0),
        (900, 6990, 2),
        (900, 6990, 3),
        (900, 3495, 15),
    ]:
        for errors, penalty in enumerate(budget["penalties"][:3]):
            price = width**2 * (budget["source_mean"] - count) * penalty
            scores = {}
            for role, entry in budget["roles"].items():
                costs = entry["verified"]["costs"]
                product = price * (costs["invsqrt"] - 36 * saving) * costs["dfthcsos"]
                scores[role] = math.cbrt(math.prod(budget["base"].values()) / product)
            rows.append(
                dict(
                    width=width,
                    removed=count,
                    q36_net=saving,
                    errors=errors,
                    projected=scores,
                    worse=min(scores.values()),
                )
            )
    return rows


def process(km, cases, job, previous):
    started = time.monotonic()
    sites, mask = job["sites"], job["mask"]
    modes = cases[sites][0]
    patch = Patch(modes, mask)
    if job != previous["job"]:
        raise ValueError("Cannot transfer a conflict between jobs")
    result = search(
        patch,
        job["cost"],
        job["alphabet22"] == 36,
        job["seed"],
        previous,
        include_control=(sites, mask, job["cost"]) == (2187, 4066, 22),
    )
    for item in result["attempts"]:
        if item["status"] == "model":
            unchanged = [t for i, t in enumerate(original(modes)) if not mask >> (i // 3) & 1]
            complete = unchanged + item["terms"]
            item["native"] = layouts(km, cases, sites, complete, 18 + job["cost"])
            item["status"] = "verified_product"
    return dict(job=job, seconds=round(time.monotonic() - started, 6), **result)


def summarize(jobs, results):
    if [r["job"] for r in results] != jobs:
        raise ValueError("Incomplete or reordered campaign")
    rows = {}
    for r in results:
        j = r["job"]
        stage = f"{j['alphabet22']}/{j['cost']}"
        expected = 4 if stage == "36/22" else 2
        if len(r["attempts"]) != expected:
            raise ValueError("Missing solver attempts")
        counts = rows.setdefault(stage, Counter())
        for x in r["attempts"]:
            if x["status"] not in {
                "limited",
                "solver_no_list",
                "duplicate",
                "rank",
                "image",
                "inverse",
                "endpoint_unsat",
                "endpoint_limit",
                "verified_product",
            }:
                raise ValueError("Unresolved solver status")
            if x["status"] == "verified_product":
                if set(x["native"]) != {"1308", "2187"} or any(
                    not (
                        row.get("phase_clean")
                        and row.get("restored")
                        and row.get("ccx") == 18 + j["cost"]
                        and row.get("qubits") == 36
                        and row.get("basis") == 144
                        and row.get("extra") == 112
                    )
                    for row in x["native"].values()
                ):
                    raise ValueError("Incomplete native evidence")
            counts[x["status"]] += 1
    return rows


def run(backend: Path, work: Path):
    start = time.monotonic()
    data = inputs()
    reg = registration(backend, data)
    previous = read_json(BASELINE)
    if summarize(reg["jobs"], previous["cases"]) != previous["summary"]:
        raise ValueError("Prior cases incomplete")
    work.mkdir(parents=True, exist_ok=False)
    write_json(work / "registration.json", reg)
    _, km, _, _ = runtime(backend)
    cases = templates(data)
    control = controls(km, cases)
    if identity(control) != identity(previous["controls"]):
        raise ValueError("Native control drift")
    write_json(work / "controls.json", control)
    print("Native controls passed", flush=True)
    results = []
    for i, job in enumerate(reg["jobs"]):
        receipt = process(km, cases, job, previous["cases"][i])
        write_json(work / f"case-{i:03d}.json", receipt)
        results.append(receipt)
        if (i + 1) % 8 == 0:
            print(i + 1, "cases", round(time.monotonic() - start, 1), "seconds", flush=True)
    if registration(backend, inputs()) != reg:
        raise ValueError("Experiment changed during execution")
    summary = summarize(reg["jobs"], results)
    report = dict(
        registration=reg,
        controls=control,
        cases=results,
        summary=summary,
        projections=comparison(data["budget"]),
        seconds=round(time.monotonic() - start, 6),
    )
    write_json(work / "campaign.json", report)
    print(identity(report), summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("work", type=Path)
    run(**vars(parser.parse_args()))
