"""Reconstruct the four registered failures and exercise a serialized restoration candidate."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from dqi_executed_stages import RELEASE, SEEDS
from dqi_history_depth import runtime
from dqi_triple_replay import EVIDENCE, draw_seeds

from qcompile.dqi.decoder import decode, syndrome
from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json

PINS = {
    "development-replay.json": "8fe2b9fe4fb24d5d50e6e559bbfb54e4794516024fb08996a98c229e1501b039",
    "../dqi-compatibility-20261212/confirmation-replay.json": "7748b6080df1117867ae5b59072adec78eb147d1b531f1f97c15d1c70c216660",
    "../dqi-field3-bridge-20261212/failure-replay.json": "961b7cb3ef203b711611a4ebf1bea7ade992096511fa90cb37b1ae3cf567eb87",
}


def cases(api):
    path = EVIDENCE / "registration.json"
    reg = read_json(path)
    for key, pin in PINS.items():
        record = EVIDENCE / key
        if sha256(record) != pin:
            raise ValueError(f"Changed replay {key}")
        replay = read_json(record)
        if "batches" in replay:
            for w in replay["batches"]:
                yield (
                    f"bridge-{w['batch_start']}",
                    int(w["input_seed"]),
                    int(w["simulator_seed"]),
                    w["global_value_errors"][0] - w["batch_start"],
                    w["inputs_sha256"],
                )
        else:
            role = replay["role"]
            if replay["registration"] != sha256(path):
                raise ValueError("Stale seed registration")
            (w,) = replay["witnesses"]
            initial = api._initial_seed(reg["members"]["dqi.kmb"], reg["salts"][role])
            row = draw_seeds(initial)[w["batch_start"] // 256]
            yield (
                role,
                int.from_bytes(row[0], "little"),
                int.from_bytes(row[1], "little"),
                w["control"]["value"][0],
                w["input_sha256"],
            )


def parity(errors, mask):
    return bool(sum((int(mask[j]) & v).bit_count() for j, v in errors.items()) & 1)


def reconstruct(api, spec, field, tables, weights):
    groups, records, vectors = [], [], []

    def draw(seed, probs):
        return api.sample_shots(spec, tables, np.random.default_rng(seed), 256, probs)

    for label, seed, sim, lane, pin in cases(api):
        batch = draw(seed, weights)
        if hashlib.sha256(b"".join(row.tobytes() for row in batch)).hexdigest() != pin:
            raise ValueError("Input replay mismatch")
        weight = int(np.random.default_rng(seed).choice(len(weights), 256, p=weights)[lane])
        next_weights = np.random.default_rng(seed + 1).choice(len(weights), 256, p=weights)
        candidates = np.flatnonzero(next_weights == weight)
        probs = weights if len(candidates) else np.eye(len(weights))[weight]
        other = draw(seed + 1, probs)
        control = int(candidates[0]) if len(candidates) else 0
        records.append(
            {
                "case": label,
                "batch": pin,
                "seed": str(seed),
                "measurement_seed": str(sim),
                "weight": weight,
                "lane": lane,
                "neighbor": control,
                "forced": not len(candidates),
            }
        )
        for (x, m, p), j in [(batch, lane), (other, control)]:
            moments = x[j].tolist()
            errors = decode(moments, field)
            if (
                len(errors) != weight
                or errors != decode(moments, field, "eea")
                or syndrome(errors, field) != moments
                or parity(errors, m[j]) != p[j]
            ):
                raise ValueError("Independent reference disagreement")
            vectors.append(errors)
            groups.append((x[j], m[j], p[j]))
    return records, vectors, tuple(np.array(column) for column in zip(*groups, strict=True))


def exercise(backend: Path, member: Path, output: Path, *, control: bool = False) -> None:
    digest = sha256(member)
    if (
        sha256(backend) != read_json(EVIDENCE / "registration.json")["backend"]
        or control
        and digest != RELEASE
    ):
        raise ValueError("Changed backend or control")
    _, km, api, _ = runtime(backend)
    spec = api.ProblemSpecDQI.benchmark_instance()
    circuit = km.Circuit.from_file(member, format="kmb")
    s, b, a = api.validate_registers(circuit, spec)
    s, b = km.array(s), km.array(b)
    field = GF4096()
    tables = api.FieldTables(km.GF2Field(spec.degree))
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    records, errors, (xs, ms, ps) = reconstruct(api, spec, field, tables, weights)
    output.mkdir(parents=True, exist_ok=True)
    if control:
        batch, _, _ = api.sample_shots(spec, tables, np.random.default_rng(SEEDS[0]), 2048, weights)
        batch[:8] = xs
        sim = km.Simulator(batch_size=2048, counting_operations=True, seed=SEEDS[0])
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(s, api.to_bits(batch, 12))
        q = sim.read_across_shots(km.array([km.q(i) for i in range(900)]))
        packed = np.packbits(q, axis=1, bitorder="little")
        write_json(output / "bulk.json", {"q": [int.from_bytes(row, "little") for row in packed], "b": []})
    rows = []

    def run(test, inputs, seed, groups):
        x, m, p = inputs
        sim = km.Simulator(batch_size=len(x), counting_operations=True, seed=seed)
        sim.use_same_registers_as(circuit)
        xb, mb = api.to_bits(x, 12), api.to_bits(m, 12)
        sim.write_across_shots(s, xb)
        sim.write_across_shots(b, mb)
        if control and test == "zero" and seed == SEEDS[0]:
            q = sim.read_across_shots(km.array([km.q(i) for i in range(900)]))
            entry = np.packbits(q[:, ::32], axis=1, bitorder="little")[:, 0]
            write_json(output / "entry.json", {"q": entry.tolist(), "b": []})
        sim.do(circuit)
        syndrome_error = (sim.read_across_shots(s) ^ xb).any(axis=0)
        scratch = sim.read_across_shots(a).any(axis=0)
        value = syndrome_error | scratch
        raw = sim.read_phase_flipped_across_shots() ^ p
        mask = (sim.read_across_shots(b) ^ mb).any(axis=0)
        stats = {
            "syndrome": syndrome_error,
            "scratch": scratch,
            "mask": mask,
            "raw_phase": raw,
            "value": value,
            "disjoint_phase": raw & ~value,
        }
        counts = {name: arr.reshape(groups, -1).sum(1).tolist() for name, arr in stats.items()}
        rows.append(
            {
                "test": test,
                "shots": len(x),
                "seed": seed,
                **counts,
                "charged": int(sim.operation_statistics().num_toffoli_like),
            }
        )
        print(test, seed, int(value.sum()), int(raw.sum()), flush=True)
        return raw

    x = xs.repeat(32, axis=0)
    m = np.random.default_rng(SEEDS[0]).integers(0, 4096, size=(256, 4095))
    expected = np.array([parity(errors[i // 32], mask) for i, mask in enumerate(m)])
    interactions = []
    for seed in SEEDS:
        run("original", (x, ms.repeat(32, axis=0), ps.repeat(32)), seed, 8)
        zero = run("zero", (x, np.zeros_like(m), np.zeros_like(expected)), seed, 8)
        random = run("random", (x, m, expected), seed, 8)
        interactions.append((random ^ zero).reshape(8, 32).sum(1).tolist())
    variants = []
    for err in errors[::2]:
        key = next(iter(err))
        for i in range(16):
            factor = field.exp[i + 1]
            moved = next(j for j in range(i * 100, 4095) if j not in err)
            rest = {j: v for j, v in err.items() if j != key}
            variants.extend(
                (
                    {j: field.mul(v, factor) for j, v in err.items()},
                    {**rest, key: field.mul(err[key], factor)},
                    {**rest, moved: err[key]},
                    {(j + i + 1) % 4095: v for j, v in err.items()},
                )
            )
    perturbed = np.array([syndrome(e, field) for e in variants])
    truth = np.array([parity(e, mask) for e, mask in zip(variants, m, strict=True)])
    run("perturbed", (perturbed, m, truth), SEEDS[0], 4)
    for start in range(0, 36, 4):
        batches = [
            api.sample_shots(spec, tables, np.random.default_rng(94000 + i), 256, np.eye(36)[i])
            for i in range(start, start + 4)
        ]
        run(
            f"weight-{start}-{start + 3}", tuple(map(np.concatenate, zip(*batches, strict=True))), SEEDS[0], 4
        )
    for seed in SEEDS:
        run("matched", api.sample_shots(spec, tables, np.random.default_rng(seed), 4096, weights), seed, 1)
    clean = all(not any(r[k]) for r in rows for k in ("value", "mask", "raw_phase"))
    write_json(
        output / ("control.json" if control else "trial.json"),
        {
            "backend": sha256(backend),
            "circuit": digest,
            "width": circuit.num_qubits,
            "cases": records,
            "rows": rows,
            "zero_errors": clean,
            "raw_phase_error_xor_zero_mask": interactions,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("backend", "member", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--control", action="store_true")
    exercise(**vars(parser.parse_args()))
