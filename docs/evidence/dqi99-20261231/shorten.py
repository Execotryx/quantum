"""Reduce the physical instruction count. Compare the original charged gate sequence exactly."""

import hashlib
import importlib
import json
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

PARENT = "a5fb340be1859ef02764728852c83ad1bfcd8081d24b89c5c6414d89a5f32452"
SALTS = {
    "development": "83ae05ea65ab95c13353d1fa684495a0b314efefdc9dae68b6b1e670d773a835",
    "confirmation": "d4b03a44a55eae2b66f096f59dd73a98a9168af294a619d1737894e08d26f8ef",
}


def remove_pairs(lines):
    # Each pair must have an identical guard. Stop at every condition or classical write.
    pool: dict[str, int] = {}
    last_read: dict[str, int] = {}
    last_write: dict[str, int] = {}
    deleted = set()
    for i, line in enumerate(lines):
        t = line.split()
        k = t[0]
        if k not in {"X", "CX", "CCX", "Z", "CZ", "CCZ", "Z_POW", "NEG", "SWAP", "CSWAP", "R"}:
            pool.clear()
            continue
        if "if" in t:
            t = t[: t.index("if")]
        q = {x for x in t if x.startswith("q")}
        can = k in {"X", "CX", "Z", "CZ", "NEG"}
        if k in {"X", "CX", "CCX"}:
            writes = {t[-1]}
            reads = q - writes
        elif k in {"Z", "CZ", "CCZ", "Z_POW", "NEG"}:
            reads = q
            writes = set()
        else:
            reads = q
            writes = q
        # Target flips commute with each other. A read of a written wire blocks a move.
        previous = pool.get(line)
        if (
            previous is not None
            and all(last_read.get(q, -1) < previous for q in writes)
            and all(last_write.get(q, -1) < previous for q in reads)
        ):
            deleted.update((pool.pop(line), i))
            continue
        for wire in reads:
            last_read[wire] = i
        for wire in writes:
            last_write[wire] = i
        if can:
            pool[line] = i
    return [t for i, t in enumerate(lines) if i not in deleted]


def clean(lines):
    while True:
        after = remove_pairs(lines)
        if len(after) == len(lines):
            return after
        lines = after


def compact(source: str):
    original = source.splitlines()
    short = clean(original)
    removed = Counter(original) - Counter(short)
    counts = Counter()
    for op, n in removed.items():
        assert n % 2 == 0
        counts[op.split()[0]] += n
    assert set(counts) <= {"X", "CX", "Z", "CZ", "NEG"}
    assert [z for z in short if z.split()[0] not in counts] == [
        z for z in original if z.split()[0] not in counts
    ]
    return "\n".join(short) + "\n", dict(counts)


def main():
    root = Path("/kaggle/input")
    sys.path[:0] = [
        str(next(root.rglob("kickmix.so")).parent),
        str(next(root.rglob("verify_submission_dqi.py")).parents[1]),
    ]
    km = importlib.import_module("kickmix")
    inv = importlib.import_module("invsqrt.verify_submission_invsqrt")
    chem = importlib.import_module("dfthcsos.verify")
    bundle = next(root.rglob("alternate.bin"))
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == PARENT
    files = ["invsqrt.kmb"] + [f"dfthcsos/angle_k_{k}.kmb" for k in range(15)]
    changed = {}
    reports = {}

    def save():
        Path("short.json").write_text(
            json.dumps(
                {"parent": PARENT, "changes": changed, "salts": SALTS, "tests": reports},
                indent=2,
                allow_nan=False,
            )
        )

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(bundle) as archive:
        path = Path(tmp)
        with zipfile.ZipFile("short.zip", "w", zipfile.ZIP_DEFLATED) as out:
            for index, f in enumerate(files):
                old = archive.read(f)
                kmb = path / "input.kmb"
                kmb.write_bytes(old)
                c = km.Circuit.from_file(kmb, format="kmb")
                kmx = path / "assembly.kmx"
                c.to_file(kmx, format="kmx")
                source = kmx.read_text()
                revised, removed = compact(source)
                if removed:
                    kmx.write_text(revised)
                    d = km.Circuit.from_file(kmx, format="kmx")
                    assert (
                        d.operation_statistics().num_toffoli_like == c.operation_statistics().num_toffoli_like
                    )
                    assert d.num_qubits == c.num_qubits and len(c) - len(d) == sum(removed.values())
                    d.to_file(kmb, format="kmb")
                    blob = kmb.read_bytes()
                    out.writestr(f, blob)
                    changed[f] = {
                        "counts": removed,
                        "before": len(c),
                        "after": len(d),
                        "sha256": hashlib.sha256(blob).hexdigest(),
                    }
                if f != "invsqrt.kmb":
                    (path / f"angle_k_{index - 1}.kmx").write_text(source)
            print(changed, flush=True)
        with zipfile.ZipFile("angles.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for angle in path.glob("angle_k_*.kmx"):
                z.write(angle, angle.name)
        save()
        circuits = []
        with zipfile.ZipFile("short.zip") as out:
            for f in files:
                kmb = path / "input.kmb"
                kmb.write_bytes((out if f in changed else archive).read(f))
                circuits.append(km.Circuit.from_file(kmb, format="kmb"))
        with archive.open("dfthcsos/submission.npz") as stream, np.load(stream, allow_pickle=False) as raw:
            params = {k: raw[k] for k in ("U", "W", "H2_I", "H1_I", "Hsym_lower")}
            edges = raw["tree_edges"]
        for role, salt in SALTS.items():
            tests = {}
            reports[role] = tests
            if any(k.startswith("dfthcsos/") for k in changed):
                tests["dfthcsos"] = chem.verify(circuits[1:], params, edges, salt=salt)
                save()
            tests["invsqrt"] = inv.verify(circuits[0], inv.ProblemSpecInvSqrt.for_n_p(10), salt=salt)
            save()
            print(role, tests["invsqrt"]["score"], flush=True)


if __name__ == "__main__":
    main()
