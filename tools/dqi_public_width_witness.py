"""Witness GF(2) affine dimensions at pinned public DQI circuit cuts."""

import argparse
import hashlib
import re
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import BinaryIO

import numpy as np

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend
from tools.dqi_public_return_screen import PROFILE
from tools.dqi_public_stage_map import CIRCUIT

SEED = 35882
SHOTS = 1024
MEASURE = re.compile(rb"(?m)^HMR (q[0-9]+) (b[0-9]+)( if [^\n]+)?\n")


def zero_outcomes(chunk: bytes) -> tuple[bytes, int]:
    """Replay values at zero X-basis outcomes while preserving operation guards."""
    def replace(match: re.Match[bytes]) -> bytes:
        qubit, bit, guard = match.groups()
        guard = guard or b""
        return b"R " + qubit + guard + b"\nBIT_STORE0 " + bit + guard + b"\n"

    return MEASURE.subn(replace, chunk)


def rewrite_segment(source: BinaryIO, target: BinaryIO, end: int) -> int:
    count = 0
    while (at := source.tell()) < end:
        chunk = source.read(min(1 << 20, end - at))
        if source.tell() < end and not chunk.endswith(b"\n"):
            chunk += source.readline(end - source.tell())
        if not chunk.endswith(b"\n"):
            raise ValueError("KMX interval ended inside an instruction")
        rewritten, replaced = zero_outcomes(chunk)
        target.write(rewritten)
        count += replaced
    return count


def affine_rank(samples: np.ndarray) -> int:
    """Rank quantum wire functions across sample points, modulo their constant term."""
    packed = np.packbits(samples ^ samples[:, :1], axis=1, bitorder="little")
    pivots: dict[int, int] = {}
    for row in packed:
        value = int.from_bytes(row.tobytes(), "little")
        while value:
            pivot = value.bit_length()
            if pivot not in pivots:
                pivots[pivot] = value
                break
            value ^= pivots[pivot]
    return len(pivots)


def run(asset: Path, profile: Path, backend: Path, output: Path, scratch: Path) -> None:
    if sha256(profile) != PROFILE or sha256(asset) != CIRCUIT:
        raise ValueError("Unexpected v227 profile or circuit")
    receipt = read_json(profile)
    settings = read_json(backend)
    validate_backend(settings)
    sys.path[:0] = [settings["kickmix_root"], settings["verifiers_root"]]
    km = import_module("kickmix")
    api = import_module("dqi.verify_submission_dqi")
    rng = np.random.default_rng(SEED)
    spec = api.ProblemSpecDQI.benchmark_instance()
    full = km.Circuit.from_file(asset, format="kmb")
    syndrome, masks, scratch_wires = api.validate_registers(full, spec)
    wire_count = full.num_qubits
    table = api.FieldTables(km.GF2Field(spec.degree))
    mask = rng.integers(0, table.order + 1, size=spec.m, dtype=np.int64)
    raw_syndromes = np.empty((SHOTS, spec.n), dtype=np.int64)
    phases = np.empty(SHOTS, dtype=bool)
    powers = np.arange(1, spec.n + 1, dtype=np.int64)[:, None]
    for index in range(SHOTS):
        positions = rng.choice(spec.m, size=spec.max_errors, replace=False)
        values = rng.integers(1, table.order + 1, size=spec.max_errors, dtype=np.int64)
        lookup = (table.log[values][None, :] + powers * positions[None, :]) % table.order
        raw_syndromes[index] = np.bitwise_xor.reduce(table.antilog[lookup], axis=1)
        phases[index] = bool(sum(int(word).bit_count() for word in values & mask[positions]) & 1)

    syndrome = km.array(syndrome)
    masks = km.array(masks)
    wires = km.array([km.q(i) for i in range(wire_count)])
    inputs = api.to_bits(raw_syndromes, spec.degree)
    mask_bits = api.to_bits(np.broadcast_to(mask, (SHOTS, spec.m)), spec.degree)
    sim = km.Simulator(batch_size=SHOTS, seed=SEED)
    sim.use_same_registers_as(full)
    sim.write_across_shots(syndrome, inputs)
    sim.write_across_shots(masks, mask_bits)
    original = km.Simulator(batch_size=SHOTS, seed=SEED)
    original.use_same_registers_as(full)
    original.write_across_shots(syndrome, inputs)
    original.write_across_shots(masks, mask_bits)
    del mask_bits
    original.do(full)
    original_bad = ((original.read_across_shots(syndrome) != inputs).any(axis=0)
                    | original.read_across_shots(scratch_wires).any(axis=0))
    phase_bad = (original.read_phase_flipped_across_shots() != phases) & ~original_bad
    del original
    rows = []
    samples = []
    replaced = 0
    with TemporaryDirectory(prefix="qcompile-dqi-v227-width-", dir=scratch) as root:
        kmx = Path(root) / "public.kmx"
        full.to_file(kmx, format="kmx")
        census = dict(full.operation_statistics())
        del full
        if sha256(kmx) != receipt["native_kmx_sha256"]:
            raise ValueError("KMX export does not match the profiled member")
        cuts = [(x["reference_stage"], x["native_byte_offset"]) for x in receipt["landmarks"]]
        cuts.append(("output", kmx.stat().st_size))
        part = Path(root) / "postselected.kmx"
        with kmx.open("rb") as source:
            for name, end in cuts:
                with part.open("wb") as target:
                    replaced += rewrite_segment(source, target, end)
                sim.do(km.Circuit.from_file(part, format="kmx"))
                values = sim.read_across_shots(wires)
                rank = affine_rank(values)
                samples.append(values)
                rows.append({"cut": name, "native_byte_offset": end, "rank": rank,
                             "witness_sha256": hashlib.sha256(np.packbits(values, bitorder="little")).hexdigest()})
                print(f"{name}: {rank}", flush=True)
    if replaced != census["HMR"]:
        raise ValueError("Postselection did not cover all native measurements")
    values_bad = ((sim.read_across_shots(syndrome) != inputs).any(axis=0)
                  | sim.read_across_shots(scratch_wires).any(axis=0))
    # Native R can introduce a random phase, invisible to subsequent value gates.
    # The unmodified KMB replay above checks the verifier phase for these inputs.
    valid = ~(values_bad | original_bad | phase_bad)
    if not valid.any():
        raise ValueError("Postselected replay produced no validated shots")
    for row, values in zip(rows, samples, strict=True):
        row["rank_on_validated_shots"] = affine_rank(values[:, valid])
    print(f"Validated {int(valid.sum())}/{SHOTS} shots", flush=True)
    write_json(output, {"circuit_sha256": CIRCUIT, "profile_sha256": PROFILE, "backend_sha256": sha256(backend),
                        "driver_sha256": sha256(Path(__file__)), "shots": SHOTS, "seed": SEED,
                        "weight": spec.max_errors, "forced_hmr_sites": replaced, "ranks": rows,
                        "fixed_outcome_value_failure_offsets": np.flatnonzero(values_bad).tolist(),
                        "native_value_failure_offsets": np.flatnonzero(original_bad).tolist(),
                        "native_phase_failure_offsets": np.flatnonzero(phase_bad).tolist()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("asset", "profile", "backend", "output", "scratch"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
