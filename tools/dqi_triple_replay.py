"""Locate and replay registered value failures on the original and compiled decoder."""

import argparse
import hashlib
import importlib
import sys
from pathlib import Path

import numpy as np
from dqi_triple_fusion import RELEASE

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/dqi-triple-fusion-20261212"


def draw_seeds(seed: int) -> np.ndarray:
    return np.random.SeedSequence(seed, pool_size=8).generate_state(
        8 * 400, dtype=np.uint64
    ).reshape(400, 2, 4)


def observe(km, api, spec, circuit, shots, seed: int) -> dict:
    syndrome, mask, scratch = api.validate_registers(circuit, spec)
    syndromes, masks, expected = shots
    sim = km.Simulator(batch_size=len(expected), counting_operations=True, seed=seed)
    sim.use_same_registers_as(circuit)
    outputs = {}
    for name, wires, words in (("syndrome", syndrome, syndromes), ("mask", mask, masks)):
        bits = api.to_bits(words, spec.degree)
        outputs[name] = (km.array(wires), bits)
        sim.write_across_shots(*outputs[name])
    sim.do(circuit)
    diff = {name: sim.read_across_shots(wires) ^ bits for name, (wires, bits) in outputs.items()}
    flags = {name: changed.any(axis=0) for name, changed in diff.items()}
    flags["scratch"] = sim.read_across_shots(scratch).any(axis=0)
    flags["raw_phase"] = sim.read_phase_flipped_across_shots() ^ expected
    flags["value"] = flags["syndrome"] | flags["scratch"]
    flags["phase"] = flags["raw_phase"] & ~flags["value"]
    return {**{name: np.flatnonzero(values).tolist() for name, values in flags.items()},
            "syndrome_changes": np.argwhere(diff["syndrome"]).tolist()}


def replay(backend: Path, candidate: Path, original: Path, output: Path, role: str) -> None:
    path = EVIDENCE / "registration.json"
    reg = read_json(path)
    digest = reg["members"]["dqi.kmb"]
    if sha256(backend) != reg["backend"] or sha256(candidate) != digest or sha256(original) != RELEASE:
        raise ValueError("Changed backend or circuit")
    cfg = read_json(backend)
    validate_backend(cfg)
    sys.path[:0] = [cfg["kickmix_root"], cfg["verifiers_root"]]
    km = importlib.import_module("kickmix")
    api = importlib.import_module("dqi.verify_submission_dqi")
    spec = api.ProblemSpecDQI.benchmark_instance()
    tables = api.FieldTables(km.GF2Field(spec.degree))
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    circuit = km.Circuit.from_file(candidate, format="kmb")
    seeds = draw_seeds(api._initial_seed(digest, reg["salts"][role]))

    def batch(j: int):
        rng = np.random.default_rng(int.from_bytes(seeds[j, 0], "little"))
        return api.sample_shots(spec, tables, rng, 256, weights)

    def check(j: int):
        inputs = batch(j)
        seed = int.from_bytes(seeds[j, 1], "little")
        exact = observe(km, api, spec, circuit, inputs, seed)
        if exact["value"] or exact["phase"]:
            return {"batch_start": j * 256, "candidate": exact,
                    "input_sha256": hashlib.sha256(b"".join(x.tobytes() for x in inputs)).hexdigest(),
                    "simulator_seed": str(seed)}
        return None

    # Persist each small group separately so an interrupted diagnostic can
    # resume without mixing circuits, seed streams or verifier versions.
    folder = output.parent / f"{role}-{sha256(path)}-{sha256(Path(__file__))}"
    witnesses = []
    for start in range(0, 400, 40):
        part = folder / f"{start}.json"
        if not part.exists():
            results = api._run_parallel(check, list(range(start, start + 40)), 4)
            write_json(part, {"start": start, "batches": results})
        block = read_json(part)
        if block["start"] != start or len(block["batches"]) != 40:
            raise ValueError("Invalid replay checkpoint")
        witnesses.extend(row for row in block["batches"] if row)
        print(start + 40, flush=True)
    circuit = None
    if witnesses:
        control = km.Circuit.from_file(original, format="kmb")
        for row in witnesses:
            j = row["batch_start"] // 256
            inputs = batch(j)
            rng = np.random.default_rng(int.from_bytes(seeds[j, 0], "little"))
            drawn = rng.choice(len(weights), size=256, p=weights)
            row["value_error_weights"] = drawn[row["candidate"]["value"]].tolist()
            row["control"] = observe(km, api, spec, control, inputs, int(row["simulator_seed"]))
    write_json(output, {"role": role, "registration": sha256(path), "control": RELEASE,
                        "candidate": digest, "witnesses": witnesses,
                        "scope": "400 exact candidate batches and original decoder on flagged batches only"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("backend", "candidate", "original", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("role", choices=("development", "confirmation"))
    replay(**vars(parser.parse_args()))
