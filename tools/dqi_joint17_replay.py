"""Replay the continuation with a standalone, independent tight-selector enumerator."""

import argparse
import subprocess
import time
from pathlib import Path

from dqi_joint17 import SOURCE, SPEC, remaining
from dqi_obstruction_audit import FieldTest
from dqi_orbit41 import SECONDS, map_pair
from dqi_triples41_replay import SCREEN

from qcompile.io import read_json, sha256, write_json

CRATE = Path(__file__).resolve().with_name("dqi_orbit_replay")


def run(directory, binary):
    screen = read_json(SOURCE / "screen.json")
    reg = read_json(directory / "registration.json")
    if sha256(SOURCE / "screen.json") != SCREEN or reg["queue"] != remaining(
        screen, read_json(SOURCE / "audit.json")
    ):
        raise ValueError("different continuation")
    anchors = {tuple(r["case"]): r["tested"][0]["pair"] for r in screen["records"]}
    control = read_json(directory / "control.json")
    f = FieldTest()
    fixture = "".join(
        f"{map_pair(a, f.reverse)} {map_pair(b, f.reverse)} {label}\n" for a, b, label in control["terms"]
    )
    reply = subprocess.run([binary, "control"], input=fixture, text=True, capture_output=True, check=True)
    if reply.stdout.strip() != "control_ok":
        raise ValueError("positive control failed")
    policy = dict(
        driver=sha256(Path(__file__)),
        registration=sha256(directory / "registration.json"),
        control=sha256(directory / "control.json"),
        executable=sha256(binary),
        design=sha256(SPEC / "joint17-replay.md"),
        seconds=SECONDS,
        sources={name: sha256(CRATE / name) for name in ("Cargo.toml", "Cargo.lock", "src/main.rs")},
    )
    write_json(directory / "replay-registration.json", policy)
    results = []
    for case in reg["queue"]:
        _, x, y = case
        path = directory / f"{x}-{y}.json"
        worker = read_json(path)
        pair = anchors[tuple(case)]
        if worker["case"] != case or worker.get("pair", pair) != pair:
            raise ValueError("incorrect search identity")
        start = time.monotonic()
        reply = subprocess.run(
            [binary, str(pair[0]), str(x), str(y)], check=True, text=True, capture_output=True
        )
        status, *depths = reply.stdout.split()
        if status not in ("excluded", "time_limit", "dimension_limit", "compatible"):
            raise ValueError("unknown replay outcome")
        if status == "excluded" and worker["solver"]["status"] == "sat":
            raise ValueError("incompatible solver results")
        result = dict(
            case=case,
            first=pair[0],
            status=status,
            visits=list(map(int, depths)),
            seconds=time.monotonic() - start,
            source=sha256(path),
        )
        results.append(result)
        print(case, status, result["visits"], round(result["seconds"], 3), flush=True)
    write_json(
        directory / "replay.json",
        dict(results=results, policy=sha256(directory / "replay-registration.json")),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    run(args.directory, args.binary)
