"""Compile the pinned DQI forward triples and verify the exact reset transcript."""

import argparse
import hashlib
import importlib
import re
import shutil
import sys
from collections import Counter
from itertools import islice
from pathlib import Path

from dqi_executed_stages import ASSEMBLY, RELEASE
from dqi_field3_bridge import NATIVE_HASH, VERIFIER_HASH, compare

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend

# First and last CCX (inclusive, one-based), original field products.
WINDOWS = (
    (9893603, 9920580, 27), (9921078, 9963155, 36), (9963754, 10019224, 45),
    (10020367, 10089687, 54), (10090190, 10166592, 63), (10168537, 10269546, 72),
    (10270308, 10375192, 81), (10375601, 10491517, 90), (10493828, 10639611, 99),
)
WIDTH = 900
PATTERN = re.compile(rb"(?:CX q\d+ q\d+|CCX q\d+ q\d+ q\d+|R q\d+|HMR q\d+ b\d+)\n")
Gate = tuple[tuple[int, ...], int, bytes]


def parse(line: bytes) -> Gate:
    if not PATTERN.fullmatch(line):
        raise ValueError(f"Unexpected triple instruction {line!r}")
    wires = tuple(int(w[1:]) for w in line.split()[1:] if w.startswith(b"q"))
    if max(wires) >= WIDTH or len(set(wires)) != len(wires):
        raise ValueError("Invalid qubit operands")
    return wires[:-1], wires[-1], line


def check(original: list[Gate], emitted: list[Gate]) -> None:
    # Intern ANDs across both traces. Treating distinct products as independent
    # is conservative and avoids expanding high-degree Boolean polynomials.
    products: dict[tuple[int, int], int] = {}

    def trace(gates: list[Gate]):
        state = [1 << i for i in range(WIDTH)]
        events = []
        for controls, target, line in gates:
            if not controls:
                events.append((line, state[target]))
                state[target] = 0
            elif len(controls) == 1:
                state[target] ^= state[controls[0]]
            else:
                x, y = state[controls[0]], state[controls[1]]
                key = (min(x, y), max(x, y))
                state[target] ^= 1 << products.setdefault(key, WIDTH + len(products))
        return state, events

    if trace(original) != trace(emitted):
        raise ValueError("Changed triple outputs or ordered reset transcript")


def share_xors(gates: list[Gate]) -> list[Gate]:
    """Factor common controls in disjoint linear fanouts and restore the pivot."""
    output: list[Gate] = []
    rows: dict[int, set[int]] = {}
    targets: set[int] = set()

    def cx(a: int, b: int) -> Gate:
        return (a,), b, f"CX q{a} q{b}\n".encode()

    def flush() -> None:
        # A shared parity with t targets replaces 2t operations by t + 2.
        # Rejecting overlaps of size two also avoids unproductive basis swaps.
        heavy = [key for key, row in rows.items() if len(row) >= 3]
        for j, a in enumerate(heavy):
            if len(rows[a]) < 3:
                continue
            for b in heavy[j + 1:]:
                common = rows[a] & rows[b]
                if len(common) >= 3:
                    output.append(cx(a, b))
                    output.extend(cx(b, t) for t in sorted(common))
                    output.append(cx(a, b))
                    rows[a] -= common
                    rows[b] -= common
                    if len(rows[a]) < 3:
                        break
        for a, row in rows.items():
            output.extend(cx(a, b) for b in sorted(row))
        targets.clear()
        rows.clear()

    for gate in gates:
        controls, t, _ = gate
        if len(controls) != 1:
            flush()
            output.append(gate)
        else:
            a = controls[0]
            if a in targets or t in rows:
                flush()
            rows.setdefault(a, set()).symmetric_difference_update((t,))
            targets.add(t)
    flush()
    return output


def fuse(lines: list[bytes]) -> tuple[list[bytes], dict]:
    gates = [parse(line) for line in lines]
    # An additive write may pass other writes to its target. A target
    # observation, reset, or mutation of either control ends that freedom.
    versions = [0] * WIDTH
    observed = [0] * WIDTH
    pending: dict[tuple, int] = {}
    removed: set[int] = set()
    for i, (controls, t, _) in enumerate(gates):
        if controls:
            args = tuple(sorted((c, versions[c]) for c in controls))
            key = (args, t, observed[t])
            previous = pending.pop(key, None)
            if previous is None:
                pending[key] = i
            else:
                removed.update((previous, i))
            for c in controls:
                observed[c] += 1
        else:
            observed[t] += 1
        versions[t] += 1

    # Schedule from the outputs back. A write must follow the previous
    # writer and all intervening reads. Keep resets globally ordered.
    last = [-1] * WIDTH
    reads: list[list[int]] = [[] for _ in range(WIDTH)]
    reset = -1
    parents: dict[int, list[int]] = {}
    for i, (controls, t, _) in enumerate(gates):
        if i in removed:
            continue
        deps = reads[t]
        deps.append(last[t])
        for c in controls:
            deps.append(last[c])
            reads[c].append(i)
        if not controls:
            deps.append(reset)
            reset = i
        parents[i] = deps
        reads[t] = []
        last[t] = i
    order: list[int] = []
    stack = last.copy()
    done = {-1}
    while stack:
        i = stack.pop()
        if i in done:
            continue
        deps = parents.pop(i, None)
        if deps is None:
            order.append(i)
            done.add(i)
        else:
            stack.append(i)
            stack.extend(deps)
    result = share_xors([gates[i] for i in order])
    direct = share_xors(gates)
    if len(direct) < len(result):
        result = direct
    check(gates, result)
    before = Counter(len(c) for c, _, _ in gates)
    after = Counter(len(c) for c, _, _ in result)
    return [row[2] for row in result], {
        "original_ops": len(gates), "emitted_ops": len(result),
        "original_ccx": before[2], "emitted_ccx": after[2],
        "reset_events": after[0], "exact_transcript": True,
    }


def compile_stage(source: Path, target: Path) -> list[dict]:
    records = []
    with source.open("rb") as f, target.open("xb") as out:
        previous = 0
        for start, end, calls in WINDOWS:
            out.writelines(islice(f, start - previous - 1))
            lines = list(islice(f, end - start + 1))
            emitted, row = fuse(lines)
            if row["original_ccx"] != 42 * calls or row["reset_events"] != 124:
                raise ValueError("Unexpected native triple")
            records.append(dict(row, first=start, last=end, products=calls))
            out.writelines(emitted)
            previous = end
        shutil.copyfileobj(f, out)
    return records


def build(staged: Path, control: Path, backend: Path, output: Path, build_only: bool) -> None:
    paths = [staged / f"stage-{i:02}.kmx" for i in range(15)]
    digest = hashlib.sha256()
    for path in paths:
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1 << 20), b""):
                digest.update(chunk)
    if digest.hexdigest() != ASSEMBLY or sha256(control) != RELEASE:
        raise ValueError("Wrong control assembly or circuit")
    cfg = read_json(backend)
    validate_backend(cfg)
    if (cfg["kickmix_files"]["kickmix.so"] != NATIVE_HASH
            or cfg["verifiers_files"]["dqi/verify_submission_dqi.py"] != VERIFIER_HASH):
        raise ValueError("Unexpected verifier")
    sys.path[:0] = [cfg["kickmix_root"], cfg["verifiers_root"]]
    km = importlib.import_module("kickmix")
    api = importlib.import_module("dqi.verify_submission_dqi")
    spec = api.ProblemSpecDQI.benchmark_instance()
    output.mkdir(exist_ok=False)
    stage = output / "forward.kmx"
    rows = compile_stage(paths[3], stage)
    paths[3] = stage
    assembly = output / "full.kmx"
    with assembly.open("xb") as stream:
        for path in paths:
            with path.open("rb") as source:
                shutil.copyfileobj(source, stream, 1 << 20)
    candidate = output / "dqi.kmb"
    km.Circuit.from_file(assembly, format="kmx").to_file(candidate, format="kmb")
    compiled = km.Circuit.from_file(candidate, format="kmb")
    registers = api.validate_registers(compiled, spec)[:2]
    counts = dict(compiled.operation_statistics())
    if compiled.num_qubits != WIDTH:
        raise ValueError("Changed complete width")
    del compiled
    baseline = km.Circuit.from_file(control, format="kmb")
    if api.validate_registers(baseline, spec)[:2] != registers:
        raise ValueError("Changed syndrome or mask registers")
    write_json(output / "build.json", {
        "control": RELEASE, "source": ASSEMBLY, "assembly": sha256(assembly),
        "candidate": sha256(candidate), "backend": sha256(backend), "width": WIDTH,
        "original": dict(baseline.operation_statistics()), "compiled": counts, "windows": rows,
        "pilot_pass": rows[-1]["emitted_ccx"] <= 85 * 42,
    })
    if not build_only:
        result = compare(km, api, spec, baseline, candidate)
        result["scope"] = "same inputs and measurement order, complete circuits"
        result.pop("width_gate")
        write_json(output / "matched.json", result)
        if not result["zero_errors"]:
            raise ValueError("Native panel mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staged", "control", "backend", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--build-only", action="store_true")
    build(**vars(parser.parse_args()))
