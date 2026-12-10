"""Screen the exact v227 decoder return for static fusion and measurement opportunities."""

import argparse
import mmap
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend
from tools import dqi_return_bank_screen, dqi_return_fusion_screen
from tools.dqi_public_stage_map import CIRCUIT

PROFILE = "4ce52d9fe8023fcf8cf62dbc6dee489d2716627b130e8327f74699e6b3ab666f"


def run(asset: Path, profile: Path, backend: Path, output: Path, scratch: Path,
        interval: str = "decoder_return") -> None:
    if sha256(profile) != PROFILE or sha256(asset) != CIRCUIT:
        raise ValueError("Unexpected v227 profile or circuit")
    receipt = read_json(profile)
    landmarks = receipt["landmarks"]
    indices = [index for index, row in enumerate(landmarks)
               if Path(row["reference_stage"]).name == interval]
    index, = indices
    start = landmarks[index]["native_byte_offset"]
    end = landmarks[index + 1]["native_byte_offset"] if index + 1 < len(landmarks) else None
    expected_lines, = [row["instructions"] for row in receipt["batches"][0]["stages"] if row["stage"] == interval]
    settings = read_json(backend)
    validate_backend(settings)
    sys.path.insert(0, settings["kickmix_root"])
    km = import_module("kickmix")
    with TemporaryDirectory(prefix="qcompile-dqi-v227-return-", dir=scratch) as root:
        assembly = Path(root) / "public.kmx"
        full = km.Circuit.from_file(asset, format="kmb")
        full.to_file(assembly, format="kmx")
        del full
        if sha256(assembly) != receipt["native_kmx_sha256"]:
            raise ValueError("KMX export does not match the profiled member")
        with assembly.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as body:
            fenced_end = len(body) if end is None else end
            body.seek(start)

            def interval_lines():
                while body.tell() < fenced_end:
                    yield body.readline()
                if body.tell() != fenced_end:
                    raise ValueError("Measured boundary is not line-aligned")

            fusion = dqi_return_fusion_screen.screen_operations(interval_lines())
            print("Scored affine CCX pairs", flush=True)
            strict = dqi_return_bank_screen.scan(body, receipt["qubits"], beginning=start, end=fenced_end)
            relaxed = dqi_return_bank_screen.scan(body, receipt["qubits"], beginning=start, end=fenced_end,
                                                relaxed=True)
        if strict["lines"] != expected_lines or relaxed["lines"] != expected_lines:
            raise ValueError("Scan does not cover the complete measured interval")
    write_json(output, {"circuit_sha256": CIRCUIT, "profile_sha256": PROFILE, "return_start": start,
                        "interval": interval, "interval_end": fenced_end,
                        "native_kmx_sha256": receipt["native_kmx_sha256"], "backend_sha256": sha256(backend),
                        "driver_sha256": sha256(Path(__file__)),
                        "bank_solver_sha256": sha256(Path(dqi_return_bank_screen.__file__)),
                        "fusion_solver_sha256": sha256(Path(dqi_return_fusion_screen.__file__)),
                        "affine_pair": fusion, "measured_bank_strict": strict,
                        "measured_bank_relaxed": relaxed})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("asset", "profile", "backend", "output", "scratch"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--interval", default="decoder_return")
    run(**vars(parser.parse_args()))
