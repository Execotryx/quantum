"""Continue the registered bounded DQI search on every unaudited survivor."""

import argparse
from pathlib import Path

from dqi_bounded_synthesis import SPEC, comparison, inputs, registration, templates
from dqi_history_depth import runtime
from dqi_normalized41 import physical
from dqi_obstruction_audit import EVIDENCE, FieldTest
from dqi_orbit41 import CANONICAL, SECONDS, pair_cuts, solve, system
from dqi_patch_product import original, transfer
from dqi_triples41 import DRIVER, bounded, roster
from dqi_triples41_replay import SCREEN, SOURCE, tied

from qcompile.io import read_json, sha256, write_json

AUDIT = "4d4c61f785698812c1f004b8f3b20c24e95797e1f7a3df3fd57bb6adc5e20939"


def remaining(screen, audit):
    rows = screen["records"]
    excluded = {tuple(c["case"]) for c in audit["checks"]}
    prior = screen["queue"] + tied(screen)
    if [r["case"] for r in rows] != roster() or len(excluded) != 31:
        raise ValueError("incomplete prior coverage")
    if excluded != {tuple(r["case"]) for r in rows if not r["passed"]} | {tuple(c) for c in prior}:
        raise ValueError("audit and selection disagree")
    rows = sorted(rows, key=lambda r: (-r["case"][0], -r["strength"], r["case"][1:]))
    queue = [r["case"] for r in rows if tuple(r["case"]) not in excluded]
    if len(queue) != 17 or queue[:2] != [[448, 396, 220], [448, 396, 336]]:
        raise ValueError("unexpected continuation")
    return queue


def policy(backend, data):
    if sha256(SOURCE / "screen.json") != SCREEN or sha256(SOURCE / "audit.json") != AUDIT:
        raise ValueError("screen or audit changed")
    audit = read_json(SOURCE / "audit.json")
    queue = remaining(read_json(SOURCE / "screen.json"), audit)
    prior = read_json(SOURCE / "registration.json")
    reg = registration(backend, data)
    keys = ("versions", "seed", "backend", "registry", "worker_count")
    if any(prior[k] != reg[k] for k in keys) or prior["seconds_per_search"] != SECONDS:
        raise ValueError("environment changed")
    drivers = {**prior["tools"], "dqi_triples41_replay.py": audit["driver"]}
    if any(sha256(DRIVER.with_name(k)) != v for k, v in drivers.items()):
        raise ValueError("search driver changed")
    drivers[Path(__file__).name] = sha256(Path(__file__))
    if sha256(EVIDENCE / "alternate-frames.json") != prior["control"]:
        raise ValueError("control changed")
    return dict(
        **{k: reg[k] for k in keys},
        queue=queue,
        seconds_per_search=SECONDS,
        screen=SCREEN,
        audit=AUDIT,
        control=prior["control"],
        tools=drivers,
        design=sha256(SPEC / "joint17.md"),
    )


def run(backend, output):
    data = inputs()
    reg = policy(backend, data)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "registration.json", reg)
    _, km, _, _ = runtime(backend)
    layouts = templates(data)
    alt = read_json(EVIDENCE / "alternate-frames.json")
    control = transfer(original(alt["terms"]), alt["frame"], CANONICAL)
    labels = [v for _, _, v in control]
    f = FieldTest()
    active, words = system(f, labels)
    recovered = solve(f, labels, active, words, pair_cuts(f, active, words), control)
    if recovered.get("terms") != [list(t) for t in control]:
        raise ValueError("known endpoints failed")
    recovered["native"] = physical(km, layouts, control, recovered["terms"], 42)
    if recovered["native"] != alt["controls"]:
        raise ValueError("control drift")
    write_json(output / "control.json", recovered)
    print("Native controls passed", flush=True)
    for case in reg["queue"]:
        print("Starting", case, flush=True)
        result = bounded(case)
        if result["case"] != case:
            raise ValueError("worker returned wrong case")
        if result["solver"]["status"] == "sat":
            result["native"] = physical(km, layouts, control, result["solver"]["terms"], 41)
        write_json(output / f"{case[1]}-{case[2]}.json", result)
        print(case, result["solver"]["status"], round(result["seconds"], 2), result.get("visits"), flush=True)
    write_json(
        output / "comparison.json", [r for r in comparison(data["budget"]) if r["removed"] in (0, 3495)]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.backend, args.output)
