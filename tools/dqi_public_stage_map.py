"""Locate source landmarks and profile the exact public v227 DQI member."""

import argparse
import hashlib
import lzma
import sys
from importlib import import_module
from mmap import ACCESS_READ, mmap
from pathlib import Path
from tempfile import TemporaryDirectory

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend
from tools.dqi_executed_stages import profile_panels

CIRCUIT = "6f292c66cf0b24c0c462aafbb499e050c5dd45274fa712bdcdcb59eb6679c03e"
STAGES = (
    "decoder/quantum_decoder_to_field_1",
    "d16/field_1_entry",
    "decoder/field_1_to_field_2",
    "d16/field_2_entry",
    "decoder/field_2_to_root_1330_phase",
    "decoder/root_1330_phase_to_field_3",
    "d16/field_3_entry",
    "decoder/field_3_to_field_4",
    "d16/field_4_entry",
    "decoder/decoder_return",
)


def locate_landmark(kmx: mmap, anchor: bytes, previous: int) -> int | None:
    """Return a single ordered, line-aligned occurrence."""
    cursor = 0
    found = None
    while (position := kmx.find(anchor, cursor)) != -1:
        if position == 0 or kmx[position - 1:position] == b"\n":
            if found is not None:
                return None
            found = position
        cursor = position + 1
    return found if found is not None and found > previous else None


def split_kmx(selected: Path, source: Path, work: Path) -> tuple[list[tuple[str, Path]], list[dict]]:
    boundaries = [("prefix", 0)]
    landmarks = []
    with selected.open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as kmx:
        for item in STAGES:
            path = source / f"{item}.kmx.xz"
            with lzma.open(path, "rb") as compressed:
                lines = [compressed.readline() for _ in range(32)]
            anchor = b"".join(lines)
            if not all(lines) or not anchor.endswith(b"\n"):
                raise ValueError(f"Incomplete source landmark for {item}")
            offset = locate_landmark(kmx, anchor, boundaries[-1][1])
            landmarks.append({"reference_stage": item, "native_byte_offset": offset,
                              "anchor_sha256": hashlib.sha256(anchor).hexdigest(),
                              "reference_fragment_sha256": sha256(path)})
            if offset is not None:
                boundaries.append((Path(item).name, offset))

        segments = []
        for (name, start), stop in zip(boundaries, [offset for _, offset in boundaries[1:]] + [len(kmx)],
                                       strict=True):
            part = work / f"{len(segments):02}.kmx"
            with part.open("xb") as output:
                for cursor in range(start, stop, 1 << 20):
                    output.write(kmx[cursor:min(cursor + (1 << 20), stop)])
            segments.append((name, part))
    return segments, landmarks


def run(asset: Path, reference: Path, backend: Path, output: Path, scratch: Path) -> None:
    settings = read_json(backend)
    validate_backend(settings)
    if sha256(asset) != CIRCUIT:
        raise ValueError("Unexpected public DQI member")
    sys.path[:0] = [settings["kickmix_root"], settings["verifiers_root"]]
    km = import_module("kickmix")
    api = import_module("dqi.verify_submission_dqi")
    full = km.Circuit.from_file(asset, format="kmb")
    with TemporaryDirectory(prefix="qcompile-dqi-v227-", dir=scratch) as directory:
        work = Path(directory)
        kmx = work / "public.kmx"
        full.to_file(kmx, format="kmx")
        segments, landmarks = split_kmx(kmx, reference, work)
        if len(segments) < 2:
            raise ValueError("No reference landmark located in the published member")
        print(f"Matched {len(segments) - 1} ordered source landmarks", flush=True)
        lanes = profile_panels(km, api, full, segments)
        write_json(output, {"classification": "public_landmark_development_profile", "circuit_sha256": CIRCUIT,
                            "backend_sha256": sha256(backend), "native_kmx_sha256": sha256(kmx),
                            "driver_sha256": sha256(Path(__file__)),
                            "qubits": full.num_qubits, "batch_size": api.DEFAULT_BATCH_SIZE,
                            "landmarks": landmarks, "batches": lanes})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("asset", "reference", "backend", "output", "scratch"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
