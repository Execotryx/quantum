"""Run fresh official chemistry checks on the matched parent and the fitted weights."""

import hashlib
import importlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

SALTS = {
    "development": "83ae05ea65ab95c13353d1fa684495a0b314efefdc9dae68b6b1e670d773a835",
    "confirmation": "d4b03a44a55eae2b66f096f59dd73a98a9168af294a619d1737894e08d26f8ef",
}
BUNDLE = "a5fb340be1859ef02764728852c83ad1bfcd8081d24b89c5c6414d89a5f32452"
FITTED = "1046a5a8d52de2528627c8551b8bd3e50654710f7cc2fc789952d13ef4d16375"


def main():
    root = Path("/kaggle/input")
    sys.path[:0] = [
        str(next(root.rglob("kickmix.so")).parent),
        str(next(root.rglob("verify_submission_dqi.py")).parents[1]),
    ]
    km = importlib.import_module("kickmix")
    chem = importlib.import_module("dfthcsos.verify")
    bundle = next(root.rglob("alternate.bin"))
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == BUNDLE
    new = next(root.rglob("coefficient.bin")).read_bytes()
    assert hashlib.sha256(new).hexdigest() == FITTED
    with zipfile.ZipFile(bundle) as z, tempfile.TemporaryDirectory() as tmp:
        old = z.read("dfthcsos/submission.npz")
        angles = [
            km.Circuit.from_file(z.extract(f"dfthcsos/angle_k_{j}.kmb", tmp), format="kmb") for j in range(15)
        ]
    params = {}
    for key, data in [("parent", old), ("refit", new)]:
        with np.load(io.BytesIO(data), allow_pickle=False) as arrays:
            params[key] = dict(arrays)
    assert set(params["parent"]) == set(params["refit"])
    assert sorted(k for k, v in params["parent"].items() if not np.array_equal(v, params["refit"][k])) == [
        "H2_I",
        "W",
    ]
    reports = {}
    for role, salt in SALTS.items():
        group = {}
        for name in ("parent", "refit"):
            raw = params[name]
            fields = {k: raw[k] for k in ("U", "W", "H2_I", "H1_I", "Hsym_lower")}
            result = chem.verify(angles, fields, raw["tree_edges"], salt=salt)
            assert result["status"] == "PASS" and result["verified_shots"] == 78016
            group[name] = result
        reports[role] = group
        print(role, group["parent"]["score"] - group["refit"]["score"], flush=True)
        Path("chemistry.json").write_text(
            json.dumps(
                {"parent": BUNDLE, "fitted": FITTED, "salts": SALTS, "tests": reports},
                indent=2,
                allow_nan=False,
            )
        )


if __name__ == "__main__":
    main()
