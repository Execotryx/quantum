"""Compare a separate public decoder on the same two salts and frozen repair inputs."""

import hashlib
import importlib
import json
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path("/kaggle/input")
EXPECTED = "fa058871a9c41d0f331b7043d50719c898f0432a31cf5d192ba8cb41af1dcbb1"
SALTS = {
    "development": "83ae05ea65ab95c13353d1fa684495a0b314efefdc9dae68b6b1e670d773a835",
    "confirmation": "d4b03a44a55eae2b66f096f59dd73a98a9168af294a619d1737894e08d26f8ef",
}


def replay(km, api, c):
    spec = api.ProblemSpecDQI.benchmark_instance()
    s, m, anc = api.validate_registers(c, spec)
    s, m = km.array(s), km.array(m)
    tab = api.FieldTables(km.GF2Field(12))
    w = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    seed = api._initial_seed(
        "7bfa5695b5829c31d1b16bd0d6a098b5c28139ced9e386c85ef0e2a5852581c0",
        "b3a89297cffb3c2b0df60d4d8e2bcee4be74c3693e0bed699dafc429a09aa098",
    )
    sd = np.random.SeedSequence(seed, pool_size=8).generate_state(3200, dtype=np.uint64).reshape(-1, 2, 4)
    rows = []
    for index in (22435, 58979, 0, 17408, 47360, 82176):
        ib, j = divmod(index, 256)
        rs, ss = [int.from_bytes(q, "little") for q in sd[ib]]
        x, y, z = api.sample_shots(spec, tab, np.random.default_rng(rs), 256, w)
        sim = km.Simulator(batch_size=256, counting_operations=True, seed=ss)
        sim.use_same_registers_as(c)
        xb, yb = api.to_bits(x, 12), api.to_bits(y, 12)
        sim.write_across_shots(s, xb)
        sim.write_across_shots(m, yb)
        sim.do(c)
        syndrome = (sim.read_across_shots(s) ^ xb).any(axis=0)
        mask = (sim.read_across_shots(m) ^ yb).any(axis=0)
        scratch = sim.read_across_shots(anc).any(axis=0)
        phase = sim.read_phase_flipped_across_shots() ^ z
        bad = syndrome | mask | scratch | phase
        rows.append(
            dict(
                target=index,
                target_error=bool(bad[j]),
                errors=int(bad.sum()),
                syndrome=int(syndrome.sum()),
                mask=int(mask.sum()),
                scratch=int(scratch.sum()),
                raw_phase=int(phase.sum()),
                mean=sim.operation_statistics().num_toffoli_like / 256,
            )
        )
    return rows


def main():
    sys.path[:0] = [
        str(next(ROOT.rglob("kickmix.so")).parent),
        str(next(ROOT.rglob("verify_submission_dqi.py")).parents[1]),
    ]
    km = importlib.import_module("kickmix")
    api = importlib.import_module("dqi.verify_submission_dqi")
    (zpath,) = [p for p in ROOT.rglob("submission.zip") if p.stat().st_size == 93271096]
    assert (
        hashlib.sha256(zpath.read_bytes()).hexdigest()
        == "86d852299265e2c98359e84d883bd7313c353e1314b03cef1bcf7295af38d5ef"
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "dqi.kmb"
        with zipfile.ZipFile(zpath) as z, z.open("dqi.kmb") as src, path.open("wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == EXPECTED
        c = km.Circuit.from_file(path, format="kmb")
    started = time.monotonic()
    result = {"input": EXPECTED, "salts": SALTS, "repairs": replay(km, api, c)}

    def save():
        print("seconds", round(time.monotonic() - started), list(result), flush=True)
        Path("control.json").write_text(json.dumps(result, indent=2, allow_nan=False))

    save()
    for role, salt in SALTS.items():
        r = api.verify(c, api.ProblemSpecDQI.benchmark_instance(num_shots=102400), salt=salt)
        assert r["verified_shots"] == 102400 and r["circuit_sha256"] == EXPECTED and r["status"] == "PASS"
        result[role] = r
        save()


if __name__ == "__main__":
    main()
