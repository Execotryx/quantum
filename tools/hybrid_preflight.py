"""Check an archive through pinned metric readers and register validators, without simulation."""

import argparse
import os
import platform
import sys
from contextlib import contextmanager
from importlib import import_module
from io import BytesIO
from pathlib import Path
from shutil import disk_usage
from tempfile import gettempdir
from traceback import format_exc
from zipfile import BadZipFile

from qcompile.artifacts import extract_archive
from qcompile.chemistry.schema import MAX_NPZ_BYTES, SPEC, read_factorization
from qcompile.component_confirmations import HYBRID_COVERAGE
from qcompile.io import read_json, sha256, write_json
from qcompile.official import validate_backend
from qcompile.worker import load_metric

DIAGNOSTICS = "preflight-execution.json"


class AngleSerializationError(ValueError):
    """The selected native circuit could not be serialized to a temporary file."""


@contextmanager
def boundary(origin: str, name: str):
    try:
        yield
    except (ValueError, BadZipFile) as error:
        raise ValueError(f"{origin}: {name}: {error}") from error


def circuit_summary(path, register_cap, read_circuit, validate, spec):
    with boundary("pinned_metric", path.name):
        circuit = read_circuit(path, register_cap)
        validate(circuit, spec)
        if path.name == "dqi.kmb" and "Z_POW" in circuit.operation_statistics():
            raise ValueError("DQI does not permit Z_POW")
    return {"qubits": circuit.num_qubits, "bits": circuit.num_bits, "registers": circuit.num_registers}


def factorization_shape(path, read_npz) -> tuple[int, int, int]:
    with boundary("local_guard", path.name):
        if path.stat().st_size > MAX_NPZ_BYTES:
            raise ValueError("physical NPZ exceeds 64 MiB")
    with boundary("pinned_metric", path.name):
        r, b, c = read_npz(path, SPEC)["W"].shape
    with boundary("local_guard", path.name):
        read_factorization(path, allow_extra=True)
    return r, b, c


def serialize_angle(circuit, path: Path, diagnostic: dict[str, object]) -> None:
    diagnostic.update(member=f"dfthcsos/{path.name}", member_sha256=sha256(path))
    try:
        scratch = Path(os.environ.get("TMPDIR") or gettempdir()).resolve()
        diagnostic["temp_directory"] = str(scratch)
        diagnostic["temp_available_bytes"] = disk_usage(scratch).free
    except OSError as error:
        diagnostic["temp_observation_error"] = str(error)
    try:
        with BytesIO() as stream:
            circuit.to_file(stream, format="kmb")
    except Exception as error:
        raise AngleSerializationError(
            f"local_guard: native ANGLE serialization through temporary storage: {error}"
        ) from error
    diagnostic["completed"] = True


def angle_summary(
    root, angle_count, r, b, read_circuit, chemistry, circuits, *, check_serialization=False,
    serialization: dict[str, object] | None = None,
):
    with boundary("pinned_metric", "ANGLE family"):
        paths = [root / f"angle_k_{index}.kmb" for index in range(angle_count)]
        angles = [read_circuit(path, chemistry.QUBIT_CAP) for path in paths]
        layout = circuits.register_layout(angles)
        circuits._reject_rotations(angles)
        max_qubits = max(circuit.num_qubits for circuit in angles)
        if max_qubits > chemistry.QUBIT_CAP:
            raise ValueError("ANGLE family exceeds 128-qubit cap")
        if (
            angle_count != (75 + layout.batch_size - 1) // layout.batch_size
            or len(layout.selection) != (75 + r * b).bit_length()
        ):
            raise ValueError("ANGLE layout does not cover the factorization")
    if check_serialization:
        largest = max(range(angle_count), key=lambda index: paths[index].stat().st_size)
        serialize_angle(angles[largest], paths[largest], {} if serialization is None else serialization)
    return {
        "angle_count": angle_count, "brot": layout.brot, "batch_size": layout.batch_size,
        "max_angle_qubits": max_qubits,
    }


def preflight(
    archive: Path, backend_path: Path, output: Path, *, check_serialization: bool = False,
    development_attempt: dict[str, object] | None = None, retry_of: dict[str, str] | None = None,
) -> None:
    output.mkdir(parents=True, exist_ok=False)
    serialization: dict[str, object] = {"requested": check_serialization, "completed": False}
    diagnostic: dict[str, object] = {
        "schema_version": 1,
        "kind": "execution_preflight",
        "archive_path": str(archive.resolve()),
        "backend_path": str(backend_path.resolve()),
        "driver_sha256": sha256(Path(__file__)),
        "runtime": {"python": platform.python_version(), "platform": sys.platform, "machine": platform.machine()},
        "serialization": serialization,
    }
    if development_attempt is not None:
        diagnostic["development_attempt"] = development_attempt
    if retry_of is not None:
        diagnostic["retry_of"] = retry_of
    stage = "inputs"
    try:
        diagnostic["archive_sha256"] = archive_hash = sha256(archive)
        diagnostic["backend_sha256"] = backend_hash = sha256(backend_path)
        if development_attempt is not None and (
            archive_hash != development_attempt["archive_sha256"]
            or backend_hash != development_attempt["backend_sha256"]
        ):
            raise ValueError("Development archive or backend differs from the frozen preflight inputs")
        stage = "backend"
        backend = read_json(backend_path)
        if sha256(backend_path) != backend_hash:
            raise ValueError("backend configuration changed during preflight")
        diagnostic["metric_sha256"] = backend.get("metric_sha256")
        validate_backend(backend)
        stage = "archive_structure"
        shape = _archive_summary(archive, archive_hash, output, backend, serialization)
    except Exception as error:
        if isinstance(error, AngleSerializationError):
            stage = "native_angle_serialization"
        try:
            write_json(output / DIAGNOSTICS, {
                **diagnostic, "status": "failed", "stage": stage, "error": str(error), "traceback": format_exc(),
            })
        except OSError as receipt_error:
            error.add_note(f"Could not preserve preflight diagnostics: {receipt_error}")
        raise
    write_json(output / DIAGNOSTICS, {**diagnostic, "status": "passed", "stage": "structural_preflight"})
    write_json(output / "preflight.json", shape)


def _archive_summary(archive: Path, archive_hash: str, output: Path, backend, serialization: dict[str, object]):
    root = output / "extracted"
    with boundary("local_guard", "canonical ZIP members"):
        members = extract_archive(archive, root)
    if sha256(archive) != archive_hash:
        raise ValueError("archive changed during preflight extraction")
    metric = load_metric(backend)
    invsqrt = import_module("invsqrt.verify_submission_invsqrt")
    dqi = import_module("dqi.verify_submission_dqi")
    chemistry = import_module("dfthcsos.verify")
    circuits = import_module("dfthcsos.scoreinfra.circuits")
    read_circuit = metric["read_circuit"]

    dqi_spec = dqi.ProblemSpecDQI.benchmark_instance()
    summaries = {
        "invsqrt": circuit_summary(
            root / "invsqrt.kmb", 1, read_circuit, invsqrt.validate_registers, invsqrt.ProblemSpecInvSqrt.for_n_p(10),
        ),
        "dqi": circuit_summary(root / "dqi.kmb", dqi_spec.n + dqi_spec.m, read_circuit, dqi.validate_registers, dqi_spec),
    }
    r, b, c = factorization_shape(root / "dfthcsos/submission.npz", metric["read_npz"])
    angle_count = len(members) - 3
    summaries["dfthcsos"] = {
        "shape": [r, b, c],
        **angle_summary(root / "dfthcsos", angle_count, r, b, read_circuit, chemistry, circuits,
                        check_serialization=serialization["requested"] is True, serialization=serialization),
    }
    return {
        "archive_sha256": archive_hash, "members": members, "metric_sha256": backend["metric_sha256"],
        "checks": summaries, "expected_full_coverage": {**HYBRID_COVERAGE, "dfthcsos": (76 + r * b) * 64},
        "kind": "structural_preflight",
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check-serialization", action="store_true", help="exercise native ANGLE temporary storage")
    args = parser.parse_args(argv)
    preflight(args.archive, args.backend, args.output, check_serialization=args.check_serialization)


if __name__ == "__main__":
    main()
