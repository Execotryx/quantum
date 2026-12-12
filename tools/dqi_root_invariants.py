"""Separate Q900 root detections, mask response and restoration on the pinned failures."""

import argparse
import hashlib
import mmap
import re
import shutil
import tempfile
from pathlib import Path

import numpy as np
from dqi_executed_stages import ASSEMBLY, RELEASE, SEEDS
from dqi_history_depth import runtime
from dqi_restoration_replay import EVIDENCE, reconstruct
from dqi_return_bank_screen import scan

from qcompile.dqi.decoder import syndrome
from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json


def identify(hits, support, start=8, stop=1536):
    """Identify positions using only calibration shots. Fail on ambiguous labels."""
    if not 0 < start < stop < hits.shape[1] or support.shape[1] != hits.shape[1]:
        raise ValueError("Missing calibration or holdout")
    labels = {row.tobytes(): i for i, row in enumerate(support[:, start:stop])}
    if len(labels) != len(support):
        raise ValueError("Ambiguous support")
    positions = [labels.get(row.tobytes(), -1) for row in hits[:, start:stop]]
    if -1 in positions or len(set(positions)) != len(hits):
        raise ValueError("Unknown or repeated predicate")
    expected = support[positions]
    if not np.array_equal(hits[:, stop:], expected[:, stop:]):
        raise ValueError("Held-out support mismatch")
    return positions, [
        {
            "expected": int(e.sum()),
            "detected": int(h.sum()),
            "missing": np.flatnonzero(e & ~h).tolist(),
            "extra": np.flatnonzero(h & ~e).tolist(),
        }
        for h, e in zip(hits[:, :start].T, expected[:, :start].T, strict=True)
    ]


def direct_response(km, api, circuit, registers, xs, errors, omitted, seed, background):
    """Difference two full KMB executions at identical seeds with one mask bit changed per lane."""
    s, b, a = registers
    rows = []
    for offset in (0, 4):
        indices = []
        for j in range(offset, offset + 4):
            indices.extend((j, i) for i in sorted(set(errors[j]) | omitted))
        lanes, locations = np.array(indices).T.repeat(12, axis=1)
        bits = np.arange(len(lanes)) % 12
        # Leave padding unchanged as a same-seed negative control.
        n = (len(lanes) // 256 + 1) * 256
        inputs = api.to_bits(xs[np.pad(lanes, (0, n - len(lanes)))], 12)
        masks = np.random.default_rng(background + offset).integers(0, 4096, size=(n, 4095))

        def execute():
            sim = km.Simulator(batch_size=n, seed=seed)
            sim.use_same_registers_as(circuit)
            sim.write_across_shots(s, inputs)
            mask_bits = api.to_bits(masks, 12)
            sim.write_across_shots(b, mask_bits)
            sim.do(circuit)
            if sim.read_across_shots(a).any() or not np.array_equal(sim.read_across_shots(b), mask_bits):
                raise ValueError("Changed mask or dirty scratch")
            return sim.read_phase_flipped_across_shots(), sim.read_across_shots(s) ^ inputs

        phase, wrong = execute()
        masks[np.arange(len(lanes)), locations] ^= 1 << bits
        altered, changed = execute()
        delta = phase ^ altered
        if not np.array_equal(wrong, changed) or delta[len(lanes) :].any():
            raise ValueError("Mask-dependent value change or unstable padding")
        words = delta[: len(lanes)].reshape(-1, 12).astype(np.int64) @ (1 << np.arange(12))
        for j in range(offset, offset + 4):
            observed = {i: int(w) for (k, i), w in zip(indices, words, strict=True) if k == j}
            rows.append(
                {
                    "lane": j,
                    "positions": len(observed),
                    "value_errors": int(wrong[:, : len(lanes)][:, lanes == j].any(axis=0).sum()),
                    "response": observed,
                    "disagree": [i for i, w in observed.items() if w != errors[j].get(i, 0)],
                }
            )
    return rows


def tap(source: bytes):
    """Read the twelve wires before the guard and copy the active equality after CCZ."""

    def expose(match):
        nonlocal index
        wires = list(dict.fromkeys(re.findall(rb"^X (q\d+)\n", match[0], flags=re.M)))
        if len(wires) != 12:
            raise ValueError("Expected a 12-bit word")
        before = b"".join(b"CX " + w + f" q{8948 + 12 * index + j}\n".encode() for j, w in enumerate(wires))
        after = b"CCX " + match[1] + b" " + match[2] + f" q{900 + index}\nX q{4924 + index}\n".encode()
        index += 1
        return before + match[0] + after

    index = 0
    pattern = rb"PUSH_CONDITION if b4915[89]\n(?:X q\d+\n|CCX q\d+ q\d+ q\d+\n)+CCZ (q\d+) (q\d+) q\d+\n"
    modified = re.sub(pattern, expose, source)
    if index != 4024:
        raise ValueError("Unexpected predicate count")
    return modified


def variants(errors, field):
    """Repeat the registered perturbations, preserving order within each group of four."""
    for err in errors[::2]:
        key = next(iter(err))
        rest = {j: v for j, v in err.items() if j != key}
        for i in range(16):
            factor = field.exp[i + 1]
            moved = next(j for j in range(i * 100, 4095) if j not in err)
            yield {j: field.mul(v, factor) for j, v in err.items()}
            yield {**rest, key: field.mul(err[key], factor)}
            yield {**rest, moved: err[key]}
            yield {(j + i + 1) % 4095: v for j, v in err.items()}


def panel(api, spec, tables, weights, xs, errors):
    class Recorder:
        def __init__(self):
            self.rng = np.random.default_rng(SEEDS[0])
            self.positions = iter(np.flatnonzero([]))
            self.support = np.zeros((4095, 2048), dtype=bool)

        def choice(self, *args, **kwargs):
            result = self.rng.choice(*args, **kwargs)
            if args[0] == 4095:
                self.support[result, next(self.positions)] = True
            else:
                self.positions = iter(np.flatnonzero(result))
            return result

        def integers(self, *args, **kwargs):
            return self.rng.integers(*args, **kwargs)

    recorder = Recorder()
    x, masks, _ = api.sample_shots(spec, tables, recorder, 2048, weights)
    x[:8] = xs
    recorder.support[:, :8] = False
    for j, e in enumerate(errors):
        recorder.support[list(e), j] = True
    field = GF4096()
    extra = list(variants(errors, field))
    targets = np.array([syndrome(e, field) for e in extra])
    support = np.pad(recorder.support, ((0, 0), (0, len(extra))))
    for j, e in enumerate(extra, len(x)):
        support[list(e), j] = True
    changed = np.random.default_rng(36072).integers(0, 4096, size=(len(extra), 4095))
    return np.vstack((x, targets)), np.vstack((masks, changed)), support


def root_map(km, api, circuit, registers, stages, data, temp, destination):
    s, b, a = registers
    x, masks, support = data
    inputs = api.to_bits(x, 12)
    probe = temp / "probe.kmx"
    probe.write_bytes(tap(stages[7].read_bytes()))

    seed = SEEDS[0]
    bits = api.to_bits(masks, 12)

    def execute(parts):
        sim = km.Simulator(batch_size=len(x), seed=seed)
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(s, inputs)
        sim.write_across_shots(b, bits)
        if parts:
            for i, path in enumerate(stages):
                sim.do(km.Circuit.from_file(probe if i == 7 else path, format="kmx"))
        else:
            sim.do(circuit)
        if not np.array_equal(sim.read_across_shots(b), bits) or sim.read_across_shots(a).any():
            raise ValueError("Mask or scratch mismatch")
        return sim

    original = execute(False)
    modified = execute(True)
    if not np.array_equal(original.read_across_shots(s), modified.read_across_shots(s)) or not np.array_equal(
        original.read_phase_flipped_across_shots(), modified.read_phase_flipped_across_shots()
    ):
        raise ValueError("Instrumentation changed circuit outputs")
    value = (original.read_across_shots(s) ^ inputs).any(0)
    del original
    observed, active = np.split(modified.read_across_shots(km.array([km.q(i) for i in range(900, 8948)])), 2)
    raw = modified.read_across_shots(km.array([km.q(i) for i in range(8948, 8948 + 4024 * 12)])).reshape(
        4024, 12, len(x)
    )
    hits = ~raw.any(1)
    if not np.array_equal(observed, hits & active):
        raise ValueError("Predicate mismatch")
    np.savez(
        destination / "words.npz",
        supports=support,
        probes=np.packbits(raw, axis=2, bitorder="little"),
    )
    positions, cases = identify(hits[:, :2048], support[:, :2048])
    return {
        "value_failures": np.flatnonzero(value).tolist(),
        "inactive": int((~active).sum()),
        "positions": positions,
        "cases": cases,
        "holdout_shots": 512,
        "calibration_shots": 1528,
        "support_sha256": hashlib.sha256(support.tobytes()).hexdigest(),
        "hits_sha256": hashlib.sha256(hits.tobytes()).hexdigest(),
    }


def joined_scan(stages):
    """Let displacement constraints cross fragment boundaries."""
    with tempfile.TemporaryFile() as body:
        for path in stages:
            with path.open("rb") as stream:
                shutil.copyfileobj(stream, body, length=1 << 20)
        body.flush()
        with mmap.mmap(body.fileno(), 0, access=mmap.ACCESS_READ) as data:
            if hashlib.sha256(data).hexdigest() != ASSEMBLY:
                raise ValueError("Unexpected assembly")
            return scan(data, 900, relaxed=True)


def run(backend: Path, member: Path, source: Path, output: Path):
    if sha256(member) != RELEASE or sha256(backend) != read_json(EVIDENCE / "registration.json")["backend"]:
        raise ValueError("Control or backend mismatch")
    stages = [source / f"stage-{i:02}.kmx" for i in range(15)]
    digest = hashlib.sha256()
    for path in stages:
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                digest.update(block)
    if digest.hexdigest() != ASSEMBLY:
        raise ValueError("Unexpected assembly")
    output.mkdir(parents=True, exist_ok=False)
    _, km, api, _ = runtime(backend)
    spec = api.ProblemSpecDQI.benchmark_instance()
    tables = api.FieldTables(km.GF2Field(spec.degree))
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    records, errors, (xs, _, _) = reconstruct(api, spec, GF4096(), tables, weights)
    circuit = km.Circuit.from_file(member, format="kmb")
    s, b, a = api.validate_registers(circuit, spec)
    registers = km.array(s), km.array(b), a
    with tempfile.TemporaryDirectory() as temp:
        roots = root_map(
            km,
            api,
            circuit,
            registers,
            stages,
            panel(api, spec, tables, weights, xs, errors),
            Path(temp),
            output,
        )
    pins = {"member": RELEASE, "backend": sha256(backend), "assembly": ASSEMBLY, "cases": records}
    write_json(output / "roots.json", {**pins, "probe": roots})
    omitted = set(range(4095)) - set(roots["positions"])
    for seed, background in ((SEEDS[0], SEEDS[0]), (SEEDS[1], SEEDS[0]), (SEEDS[1], SEEDS[1])):
        rows = direct_response(km, api, circuit, registers, xs, errors, omitted, seed, background)
        print(seed, [len(r["disagree"]) for r in rows], flush=True)
        write_json(
            output / f"response-{seed}-{background}.json",
            {**pins, "seed": seed, "background": background, "rows": rows},
        )
    displacement_screen(stages, output)


def displacement_screen(stages, output):
    counts = []
    for path in stages:
        with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
            counts.append(scan(data, 900, relaxed=True))
    write_json(
        output / "opportunities.json",
        {"assembly": ASSEMBLY, "independent_stages": counts, "concatenated": joined_scan(stages)},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("backend", "member", "source", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
