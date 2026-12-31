"""Private Kaggle CPU comparison. Run once per role, with the two frozen inputs."""

import hashlib
import importlib
import json
import math
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

ROLE = "development"
SALTS = {
    "development": "83ae05ea65ab95c13353d1fa684495a0b314efefdc9dae68b6b1e670d773a835",
    "confirmation": "d4b03a44a55eae2b66f096f59dd73a98a9168af294a619d1737894e08d26f8ef",
}
BUNDLES = {
    "original": "1a0d616ff8a846dfd6d2d189ddb08b88b0dbf91031bd4978dbabeee642603a11",
    "alternate": "a5fb340be1859ef02764728852c83ad1bfcd8081d24b89c5c6414d89a5f32452",
}
REFERENCE = {"dfthcsos": 3355599588.3155375, "dqi": 24439461432712.35, "invsqrt": 2076774.233715282}
DQI = "89e4534223a82faddb816f77135f96da7ad39e241fc8d9fa52c0ae10156a8879"
ROOT = Path("/kaggle/input")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def one(name: str) -> Path:
    (path,) = ROOT.rglob(name)
    return path


def main():
    binary = one("kickmix.so")
    verifiers = one("verify_submission_dqi.py").parents[1]
    sys.path[:0] = [str(binary.parent), str(verifiers)]
    km = importlib.import_module("kickmix")
    inv = importlib.import_module("invsqrt.verify_submission_invsqrt")
    chem = importlib.import_module("dfthcsos.verify")
    dqi = importlib.import_module("dqi.verify_submission_dqi")
    salt = SALTS[ROLE]
    result: dict[str, Any] = dict(
        role=ROLE,
        salt=salt,
        bundles=BUNDLES,
        origins={Path(str(m.__file__)).name: digest(Path(str(m.__file__))) for m in [km, inv, chem, dqi]},
    )
    started = time.monotonic()

    def save():
        result["seconds"] = time.monotonic() - started
        Path(f"{ROLE}.json").write_text(json.dumps(result, indent=2, allow_nan=False))
        print(ROLE, list(result), result["seconds"], flush=True)

    def circuit(path: Path):
        return km.Circuit.from_file(path, format="kmb")

    def verify_pair(name, expected):
        bundle = one(name + ".bin")
        assert digest(bundle) == expected
        with tempfile.TemporaryDirectory() as temp, zipfile.ZipFile(bundle) as z:
            files = ["invsqrt.kmb", "dfthcsos/submission.npz"] + [
                f"dfthcsos/angle_k_{i}.kmb" for i in range(15)
            ]
            assert sorted(z.namelist()) == sorted(files)
            for path in files:
                z.extract(path, temp)
            root = Path(temp)
            with np.load(root / files[1], allow_pickle=False) as data:
                arrays = dict(data)
            tree = arrays.pop("tree_edges")
            angles = [circuit(root / f) for f in files[2:]]
            report = chem.verify(angles, arrays, tree, salt=salt)
            assert report["status"] == "PASS" and report["verified_shots"] == 78016
            result[name] = {"dfthcsos": report, "members": {f: digest(root / f) for f in files}}
            save()
            report = inv.verify(circuit(root / files[0]), inv.ProblemSpecInvSqrt.for_n_p(10), salt=salt)
            assert report["status"] == "PASS" and report["verified_shots"] == 200540928
            assert report["circuit_sha256"] == digest(root / files[0])
            result[name]["invsqrt"] = report
            save()

    for name, expected in BUNDLES.items():
        verify_pair(name, expected)
    decoder = one("repaired")
    assert digest(decoder) == DQI
    c = circuit(decoder)
    assert c.num_qubits == 900 and c.operation_statistics().num_toffoli_like == 319472
    info = dqi.verify(c, dqi.ProblemSpecDQI.benchmark_instance(num_shots=102400), salt=salt)
    assert info["verified_shots"] == 102400 and info["circuit_sha256"] == DQI and info["status"] == "PASS"
    result["dqi"] = info
    scores = {}
    for i in BUNDLES:
        for j in BUNDLES:
            costs = {
                "dqi": info["score"],
                "invsqrt": result[i]["invsqrt"]["score"],
                "dfthcsos": result[j]["dfthcsos"]["score"],
            }
            scores[i + "_" + j] = math.prod(REFERENCE[k] / costs[k] for k in REFERENCE) ** (1 / 3)
    result["reference_scores"] = scores
    save()


if __name__ == "__main__":
    main()
