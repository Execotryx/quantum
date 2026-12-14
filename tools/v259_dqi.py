"""Matched decoder replays. Execute each member in a fresh Linux process."""

import argparse
import hashlib
import resource
import time
from pathlib import Path

import numpy as np
from dqi_history_depth import runtime
from dqi_restoration_replay import cases, reconstruct
from dqi_triple_replay import observe
from v259_control import LOCK, PUBLIC

from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json


def benchmark(backend: Path, member: Path, work: Path, label: str):
    start = time.monotonic()
    control = read_json(work / "control.json")
    pin = control["members"]["dqi.kmb"] if label == "retained" else read_json(LOCK)["audit"][PUBLIC]
    if (
        sha256(backend) != control["backend"]
        or sha256(member) != pin
        or sha256(work / "control.json") != read_json(work / "registration.json")["control"]
    ):
        raise ValueError("Unregistered run")
    output = work / f"{label}.json"
    if output.exists():
        raise FileExistsError(output)
    _, km, api, _ = runtime(backend)
    spec = api.ProblemSpecDQI.benchmark_instance()
    circuit = km.Circuit.from_file(member, format="kmb")
    tables = api.FieldTables(km.GF2Field(spec.degree))
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    records, _, _ = reconstruct(api, spec, GF4096(), tables, weights)
    historical = []

    def draw(seed, n):
        batch = api.sample_shots(spec, tables, np.random.default_rng(seed), n, weights)
        return batch, hashlib.sha256(b"".join(x.tobytes() for x in batch)).hexdigest()

    for name, seed, sim, lane, digest in cases(api):
        batch, actual = draw(seed, 256)
        if digest != actual:
            raise ValueError("Drifted historical batch")
        row = observe(km, api, spec, circuit, batch, sim)
        changed = row.pop("syndrome_changes")
        historical.append(
            dict(
                case=name,
                input=digest,
                lane=lane,
                flips=len(changed),
                support=hashlib.sha256(np.asarray(changed, dtype="<i8").tobytes()).hexdigest(),
                **row,
            )
        )
    panels = []
    s, m, a = api.validate_registers(circuit, spec)
    for seed in (36071, 36073):
        (x, y, p), digest = draw(seed, 4096)
        sim = km.Simulator(batch_size=len(p), counting_operations=True, seed=seed)
        sim.use_same_registers_as(circuit)
        xb, mb = api.to_bits(x, 12), api.to_bits(y, 12)
        sim.write_across_shots(km.array(s), xb)
        sim.write_across_shots(km.array(m), mb)
        then = time.monotonic()
        sim.do(circuit)
        seconds = time.monotonic() - then
        scratch = sim.read_across_shots(a).any(axis=0)
        syndrome = (sim.read_across_shots(km.array(s)) ^ xb).any(axis=0)
        mask = (sim.read_across_shots(km.array(m)) ^ mb).any(axis=0)
        raw = sim.read_phase_flipped_across_shots() ^ p
        value = syndrome | scratch
        panels.append(
            dict(
                seed=seed,
                shots=len(p),
                input=digest,
                seconds=seconds,
                charged=int(sim.operation_statistics().num_toffoli_like),
                syndrome=int(syndrome.sum()),
                scratch=int(scratch.sum()),
                mask=int(mask.sum()),
                raw_phase=int(raw.sum()),
                value=int(value.sum()),
                phase=int((raw & ~value).sum()),
            )
        )
    write_json(
        output,
        dict(
            member=pin,
            width=int(circuit.num_qubits),
            historical=historical,
            registration=sha256(work / "registration.json"),
            panels=panels,
            controls=records,
            alignment="input only",
            peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            elapsed=time.monotonic() - start,
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("backend", "member", "work"):
        parser.add_argument(key, type=Path)
    parser.add_argument("label", choices=("retained", "public"))
    benchmark(**vars(parser.parse_args()))
