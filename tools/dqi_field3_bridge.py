"""Build the pinned phase-safe Tony Li DQI field-3 bridge."""

import argparse
import hashlib
import importlib
import lzma
import re
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

import numpy as np
from dqi_executed_stages import ASSEMBLY, RELEASE, SEEDS, stages
from dqi_matched_batches import verify

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend
from qcompile.reference.scoring import cp_upper, repetition

WIDTH, LOCAL_WIDTH, CLASSICAL_BASE = 900, 894, 691866
MATCHED_SHOTS = 4096
SOURCE_FILES = {
    "stages.json": "1c786c2d2c5f02c4656a761f14025d9305511f9e8eb6649f69dd8f1e7d0c1681",
    "build.py": "0fe25ad1c92dabcbfae116e11181a0103c24e33ac4af56ca6ec046b998ef2b3f",
    "arithmetic.py": "8414f94028b78af05663fdf4019158e8849827e69d656296150d51287efe9b32",
    "selector.py": "b8449157b11e8b97aebfd0079d5e5a3d629250353515e317e171bc4208f2c4d7",
}
KERNEL_HASH = "6491415502cf8f0210ecd083b885dc95fcac92f1dca46e2daf217c1f6a528350"
FIELD3_HASH = "a3e44924c9bf73025217abdee173c3bd171a03a7eadfc01ff20fd5b4b5198dc7"
NATIVE_HASH = "c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
VERIFIER_HASH = "f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65"
LEFT, RIGHT = ("root_1330_phase_to_field_3", 4429119), ("field_3_to_field_4", 1392)
X = (23, 41, 93, 163, 216, 332, 403, 479, 515, 582, 630, 679)
U = (887, 35, 298, 43, 860, 814, 65, 13, 648, 719, 169, 271)
LEFT_ZERO = (77, 99, 119, 134, 172, 179, 203, 240, 254, 366, 395, 404)
RIGHT_ZERO = (70, 99, 119, 140, 193, 203, 240, 366, 395, 404, 542, 545)
KERNEL_QUBITS = (
    50, 150, 214, 262, 302, 571, 600, 636, 650, 717, 749, 854,
    68, 80, 104, 294, 317, 340, 457, 517, 631, 677, 752, 818, 3, 16, 19, 46, 141, 258,
)
KERNEL_BITS = (49612, 54953, 55911, 57035)
X_FRAME = (1, 2290, 2371, 2, 1494, 1183, 590, 536, 3431, 109, 2599, 2315)
OUTPUT_FRAME = (2892, 97, 1950, 3687, 4055, 2950, 3216, 1507, 3471, 3228, 1132, 46)
QUBIT = re.compile(rb"\bq(\d+)\b")
BIT = re.compile(rb"\bb(\d+)\b")
UNCONDITIONAL_HMR = re.compile(rb"HMR q\d+ b\d+")


@dataclass(frozen=True)
class Placement:
    gap: dict[int, int]
    entry: dict[int, int]
    exit: dict[int, int]
    recovery: dict[int, int]


def placement() -> Placement:
    # Retain every existing label inside the regular bank unless it belongs to U.
    bank_width = WIDTH - len(U)
    gap = {q: q for q in range(bank_width) if q not in U}
    gap.update(zip(range(bank_width, WIDTH), sorted(U), strict=True))
    entry = {q: slot for q, slot in gap.items() if q not in LEFT_ZERO}
    entry.update({word: gap[zero] for word, zero in zip(U, LEFT_ZERO, strict=True)})
    output_slots = tuple(gap[q] for q in RIGHT_ZERO[6:]) + tuple(range(len(gap), LOCAL_WIDTH))
    recovery = gap | dict(zip(U, output_slots, strict=True))
    exit_map = {q: slot for q, slot in recovery.items() if q not in RIGHT_ZERO}
    return Placement(gap, entry, exit_map, recovery)


def swaps(mapping: Mapping[int, int]) -> list[bytes]:
    """Complete a partial placement using zero owners and emit its cycles."""
    indices = set(range(WIDTH))
    targets = set(mapping.values())
    if not mapping.keys() <= indices or not targets <= indices or len(targets) != len(mapping):
        raise ValueError("Placement must be injective on the full decoder coordinates")
    remaining = indices - mapping.keys()
    vacant = indices - targets
    fixed = remaining & vacant
    full = dict(mapping)
    full.update({i: i for i in fixed})
    full.update(zip(sorted(remaining - fixed), sorted(vacant - fixed), strict=True))
    seen = set()
    result = []
    for start in range(WIDTH):
        if start in seen:
            continue
        seen.add(start)
        slot = full[start]
        while slot != start:
            result.append(f"SWAP q{start} q{slot}\n".encode())
            seen.add(slot)
            slot = full[slot]
    return result


def linear(columns: Sequence[int], wires: Sequence[int]) -> list[bytes]:
    """Emit the reversible 12-bit map described by little-endian columns."""
    rows = [sum(((c >> i) & 1) << j for j, c in enumerate(columns)) for i in range(12)]
    gates = []
    for i in range(12):
        pivot = next(j for j in range(i, 12) if (rows[j] >> i) & 1)
        if i != pivot:
            rows[i], rows[pivot] = rows[pivot], rows[i]
            gates.append(f"SWAP q{wires[i]} q{wires[pivot]}\n".encode())
        for j in range(12):
            if j != i and (rows[j] >> i) & 1:
                rows[j] ^= rows[i]
                gates.append(f"CX q{wires[i]} q{wires[j]}\n".encode())
    return list(reversed(gates))

def rewrite_ids(text: bytes, pattern: re.Pattern[bytes], prefix: bytes, mapping: Mapping[int, int]) -> bytes:
    return pattern.sub(lambda match: prefix + str(mapping[int(match[1])]).encode(), text)


def split_cut(
    path: Path, head: Path, tail: Path, line_number: int, zeroes: Sequence[int], first_reset: int
) -> None:
    """Split at a stack-neutral boundary with an unconditional last touch for each loan."""
    depth = 0
    last_reset: dict[int, bool] = {}
    loans = set(zeroes)
    with path.open("rb") as source, head.open("wb") as before, tail.open("wb") as after:
        for i in range(1, line_number + 1):
            line = source.readline()
            if not line.endswith(b"\n"):
                raise ValueError("Source ended before the registered cut")
            depth += line.startswith(b"PUSH_CONDITION ") - line.startswith(b"POP_CONDITION")
            if depth < 0:
                raise ValueError("Unbalanced conditions before the registered cut")
            if i >= first_reset:
                for wire in loans & set(map(int, QUBIT.findall(line))):
                    last_reset[wire] = depth == 0 and UNCONDITIONAL_HMR.fullmatch(line.strip()) is not None
            before.write(line)
        if depth or set(last_reset) != loans or not all(last_reset.values()):
            raise ValueError("Cut requires an empty guard stack and unconditional zero loans")
        shutil.copyfileobj(source, after, length=1 << 20)


def validate_middle(text: bytes) -> None:
    """Verify U is absent and X serves only as a control on the pinned phase readers."""
    phase_reads = 0
    for line in text.splitlines():
        used = set(map(int, QUBIT.findall(line)))
        if used.intersection(U):
            raise ValueError("Erased word is live in the field-3 interval")
        if used.intersection(X):
            if not line.startswith(b"CZ ") or b" if b" not in line:
                raise ValueError("Retained source word has an unexpected observer")
            phase_reads += 1
    if phase_reads != 144:
        raise ValueError("The registered 144 phase readers must remain in the middle")


def reconstruct(source: Path, recovery: Mapping[int, int]) -> bytes:
    kernel = source / "decoder/quantum_decoder_to_field_1.kmx.xz"
    with lzma.open(kernel, "rb") as stream:
        body = b"".join(islice(stream, 152394, 158024))
    if hashlib.sha256(body).hexdigest() != KERNEL_HASH:
        raise ValueError("The reviewed inverse-copy kernel changed")
    keep_x = tuple(recovery[q] for q in X)
    store_u = tuple(recovery[q] for q in U)
    scratch = tuple(recovery[q] for q in RIGHT_ZERO[:6])
    qubits: dict[int, int] = dict(zip(KERNEL_QUBITS, keep_x + store_u + scratch, strict=True))
    bits: dict[int, int] = dict(zip(KERNEL_BITS, range(CLASSICAL_BASE + 12, CLASSICAL_BASE + 16), strict=True))
    transform = linear(X_FRAME, keep_x)
    return b"".join((
        *(f"BIT_STORE0 b{bit}\n".encode() for bit in bits.values()),
        *transform,
        rewrite_ids(rewrite_ids(body, QUBIT, b"q", qubits), BIT, b"b", bits),
        *reversed(transform),
        *linear(OUTPUT_FRAME, store_u),
        *(f"Z q{q} if b{CLASSICAL_BASE + i}\n".encode() for i, q in enumerate(store_u)),
    ))


def make_window(source: Path, middle: bytes, mapping: Placement) -> tuple[bytes, bytes]:
    validate_middle(middle)
    erase = b"".join(
        f"HMR q{mapping.entry[q]} b{CLASSICAL_BASE + i}\n".encode() for i, q in enumerate(U)
    )
    packed = erase + rewrite_ids(middle, QUBIT, b"q", mapping.gap) + reconstruct(source, mapping.recovery)
    pad_left = f"HMR q{LEFT_ZERO[0]} b{CLASSICAL_BASE}\n".encode() * 12
    pad_right = f"HMR q{RIGHT_ZERO[0]} b{CLASSICAL_BASE + 12}\n".encode() * 17
    return packed, pad_left + middle + pad_right


def splice(
    paths: list[tuple[str, Path]], scratch: Path, source: Path, mapping: Placement
) -> tuple[list[Path], list[Path], Path]:
    by_name = dict(paths)
    left_head, left_tail = scratch / "left-head.kmx", scratch / "left-tail.kmx"
    right_head, right_tail = scratch / "right-head.kmx", scratch / "right-tail.kmx"
    split_cut(by_name[LEFT[0]], left_head, left_tail, LEFT[1], LEFT_ZERO, 4429068)
    split_cut(by_name[RIGHT[0]], right_head, right_tail, RIGHT[1], RIGHT_ZERO, 1)
    field = by_name["d16_field_3"]
    if sha256(field) != FIELD3_HASH:
        raise ValueError("The generated D16 body differs from the reviewed field-3 body")
    middle = left_tail.read_bytes() + field.read_bytes() + right_head.read_bytes()
    packed, padded = make_window(source, middle, mapping)
    window, embedded, aligned = (scratch / name for name in ("window.kmx", "embedded.kmx", "aligned.kmx"))
    window.write_bytes(packed)
    embedded.write_bytes(b"".join(swaps(mapping.entry)) + packed + b"".join(reversed(swaps(mapping.exit))))
    aligned.write_bytes(padded)
    names = [name for name, _ in paths]
    before = [path for _, path in paths[:names.index(LEFT[0])]] + [left_head]
    after = [right_tail] + [path for _, path in paths[names.index(RIGHT[0]) + 1:]]
    return before + [embedded] + after, before + [aligned] + after, window


def assemble(parts: Sequence[Path], path: Path) -> None:
    with path.open("wb") as output:
        for part in parts:
            with part.open("rb") as source:
                shutil.copyfileobj(source, output, length=1 << 20)

def compare(km, api, spec, aligned, candidate: Path) -> dict:
    tables = api.FieldTables(km.GF2Field(spec.degree))
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    panels = [
        api.sample_shots(spec, tables, np.random.default_rng(seed), MATCHED_SHOTS, weights)
        for seed in SEEDS
    ]

    def run_panels(circuit) -> list[dict]:
        return [
            verify(circuit, spec, api, km, syndromes, masks, expected, seed)
            for seed, (syndromes, masks, expected) in zip(SEEDS, panels, strict=True)
        ]

    baseline = run_panels(aligned)
    trial = km.Circuit.from_file(candidate, format="kmb")
    results = run_panels(trial)
    valid = all(
        not row[key] for row in [*baseline, *results]
        for key in ("phase_offsets", "value_offsets", "dirty_offsets", "mask_offsets")
    )
    # With zero value errors the native check's phase offsets are the raw phase offsets.
    r0 = repetition(cp_upper(0, MATCHED_SHOTS))
    comparisons = []
    improvements = []
    for seed, a, b in zip(SEEDS, baseline, results, strict=True):
        control_cost = WIDTH ** 2 * a["mean_toffoli_like"] * r0
        trial_cost = trial.num_qubits ** 2 * b["mean_toffoli_like"] * r0
        improvement = 1 - trial_cost / control_cost
        improvements.append(improvement)
        comparisons.append({
            "seed": seed, "aligned_control": a, "candidate": b,
            "added_mean_toffoli_like": b["mean_toffoli_like"] - a["mean_toffoli_like"],
            "fractional_improvement": improvement if valid else None,
        })
    return {
        "scope": "outcome_aligned_development",
        "shots_per_panel": MATCHED_SHOTS,
        "candidate_sha256": sha256(candidate),
        "zero_errors": valid,
        "panels": comparisons,
        "width_gate": trial.num_qubits <= 895,
        "cost_gate": valid and all(improvement >= 0.01 for improvement in improvements),
    }


def run(source: Path, control: Path, backend: Path, output: Path, scratch: Path, build_only: bool) -> None:
    source = source.resolve()
    if sha256(control) != RELEASE or any(sha256(source / p) != pin for p, pin in SOURCE_FILES.items()):
        raise ValueError("The reviewed public source and original KMB are required")
    settings = read_json(backend)
    validate_backend(settings)
    if (settings["kickmix_files"].get("kickmix.so") != NATIVE_HASH
            or settings["verifiers_files"].get("dqi/verify_submission_dqi.py") != VERIFIER_HASH):
        raise ValueError("The native backend or DQI verifier differs from the reviewed source")
    sys.path[:0] = [settings["kickmix_root"], settings["verifiers_root"]]
    km = importlib.import_module("kickmix")
    api = importlib.import_module("dqi.verify_submission_dqi")
    spec = api.ProblemSpecDQI.benchmark_instance()
    original = km.Circuit.from_file(control, format="kmb")
    expected = api.validate_registers(original, spec)[:2]
    if original.num_qubits != WIDTH or original.num_bits != CLASSICAL_BASE:
        raise ValueError("Unexpected original physical register span")
    del original
    output.mkdir(parents=True, exist_ok=False)
    mapping = placement()
    candidate = output / "dqi.kmb"
    window = output / "field3-window.kmb"
    with tempfile.TemporaryDirectory(prefix="qcompile-dqi-field3-", dir=scratch) as work:
        temp = Path(work)
        packed, padded, chunk = splice(stages(source, temp), temp, source, mapping)
        assembly = temp / "complete.kmx"
        assemble(packed, assembly)
        compiled = km.Circuit.from_file(assembly, format="kmx")
        local = km.Circuit.from_file(chunk, format="kmx")
        compiled.to_file(candidate, format="kmb")
        local.to_file(window, format="kmb")
        del compiled, local
        control_placement = km.Circuit.from_file(candidate, format="kmb")
        local_width = km.Circuit.from_file(window, format="kmb").num_qubits
        if (
            api.validate_registers(control_placement, spec)[:2] != expected
            or control_placement.num_bits != CLASSICAL_BASE + 16
            or control_placement.num_qubits != WIDTH
            or local_width != LOCAL_WIDTH
        ):
            raise ValueError("The serialized circuit changed the tested physical or logical contract")
        write_json(output / "build.json", {
            "source_files": SOURCE_FILES, "backend_sha256": sha256(backend), "driver_sha256": sha256(Path(__file__)),
            "control_sha256": RELEASE, "control_assembly_sha256": ASSEMBLY, "assembly_sha256": sha256(assembly),
            "candidate_sha256": sha256(candidate), "window_sha256": sha256(window),
            "candidate_width": control_placement.num_qubits, "window_width": local_width,
            "left_cut": LEFT, "right_cut": RIGHT, "left_zeroes": LEFT_ZERO, "right_zeroes": RIGHT_ZERO,
            "kept_word": X, "erased_word": U, "classical_bits": list(range(CLASSICAL_BASE, CLASSICAL_BASE + 16)),
            "entry_map": mapping.entry, "exit_map": mapping.exit,
            "entry_swap_count": len(swaps(mapping.entry)), "exit_swap_count": len(swaps(mapping.exit)),
        })
        del control_placement
        if not build_only:
            # The same initial seed alone cannot align original HMR events across the inserted bridge.
            assemble(padded, assembly)
            aligned = km.Circuit.from_file(assembly, format="kmx")
            decision = compare(km, api, spec, aligned, candidate)
            write_json(output / "matched.json", decision)
            if not decision["zero_errors"]:
                raise ValueError("The field-3 bridge changed native endpoint or phase checks")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "control", "backend", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--scratch", type=Path, required=True, help="Existing directory for large staged builds")
    parser.add_argument("--build-only", action="store_true", help="Regenerate KMBs without replaying the panels")
    run(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
