"""Bind and build the external MIT Polytof BASE v2 optimizer and its little-endian ABI."""

import platform
import shutil
import struct
import subprocess
import tarfile
from collections.abc import Sequence
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import TypeAlias

from qcompile.io import sha256, write_json
from tools.degree35_budget import trusted_registration

REVISION = "0dcac107d15adc34dc646242d222f21ae7d32699"
ARCHIVE_URL = f"https://codeload.github.com/ZIB-IOL/polytof/tar.gz/{REVISION}"
ARCHIVE_SHA256 = "130ef54a9ba3db73f3bdbe73c02746a64567e99928535c755c73179f87521e59"
HISTORICAL_BUILD_SHA256 = "f40b3ddd9b7930d5d1686c541dc5d35567af4dbc4b3f6ef4579eff761cb8ccc2"
COMPILER_RECEIPT_SHA256 = "efcfea2600ab1f38ea3f5974b80794aaab5fedf238272ac46449689d1936c59f"
HISTORICAL_REGISTRATION_SHA256 = "1ae4ae9e74ff36c22acd8163812159321773afa0ec83ab1caebb59dbb6187a41"
DRIVER = Path(__file__).with_name("angle_base_v2_driver.cpp")
IDENTITY = f"ANGLE_BASE_V2 {REVISION} BASE VEC_WORDS=2 SHA256 GF2"
BASELINE = "polytof-base-v2-serial-centered-truth-from-0dcac107"
METHOD_AUTHORS = ("Kirill Khoruzhii", "Patrick Gelß", "Sebastian Pokutta")
TOOL_COPYRIGHT = "2026 Kirill Khoruzhii"
SHA_SOURCE = Path("/usr/lib/x86_64-linux-gnu/libcrypto.so.3")
LICENSE_PATHS = (Path("/usr/share/doc/libssl3t64/copyright"),)
MAX_COMPILER_TREE_BYTES = 320 << 20
MAX_SOURCE_TREE_BYTES = 16 << 20

SEED = 20261212
MAX_EPOCHS = 100_000
CHECKPOINTS = 64
TERM_CAP = 4096
DIMENSIONS = (63, 31, 95)
MIXED_MAGIC = b"ABV2T001"
FACTOR_MAGIC = b"ABV2F001"
MOVES_MAGIC = b"ABV2M001"
HEADER = struct.Struct("<8sHHHHI")
WORD = struct.Struct("<QQ")
FACTOR = struct.Struct("<QQQQ")
MOVE_HEADER = struct.Struct("<8sII")
MOVE = struct.Struct("<BBH")
MASK_64 = (1 << 64) - 1
TERM_LIMITS = tuple(1 << width for width in DIMENSIONS)
FIELD = 2
FLIP, REDUCE, PLUS = 1, 2, 3
UNCHANGED, ACCEPTED, CAPACITY_REFUSED = 0, 1, 2

FactorTerm: TypeAlias = tuple[int, int, int]
MixedRows: TypeAlias = tuple[tuple[int, ...], ...]

POLICY = {
    "backend": BASELINE,
    "method_authors": list(METHOD_AUTHORS),
    "dimension_order": list(DIMENSIONS),
    "seed": SEED,
    "epochs": MAX_EPOCHS,
    "checkpoints": CHECKPOINTS,
    "capacity": TERM_CAP,
    "trajectory": "one persistent serial upstream Scheme and one public operation attempt per epoch",
    "operation_order": "plus on multiples of 1000, otherwise reduce on multiples of 100, otherwise flip",
    "capacity_rule": "refuse plus before mutation when live rank is 4096",
    "incumbent": "fewest canonical XOR-cancelled terms, then exact factor SHA-256",
    "snapshot_rule": "epoch 0 and ceil(k*epochs/63) for k=1..63",
    "tensor_wire_abi": "<8sHHHHI header plus row-major compact centered output <QQ>",
    "factor_wire_abi": "<8sHHHHI header plus ordered canonical <QQQQ>",
    "move_wire_abi": "<8sII header plus chronological <BBH>",
}


def _header(magic: bytes, count: int) -> bytes:
    return HEADER.pack(magic, *DIMENSIONS, FIELD, count)


def _read_header(payload: bytes, magic: bytes, *, cap: int, record_bytes: int) -> int:
    if len(payload) < HEADER.size:
        raise ValueError("Missing complete BASE v2 binary header")
    kind, low, high, outputs, field, count = HEADER.unpack_from(payload)
    if kind != magic or (low, high, outputs) != DIMENSIONS or field != FIELD:
        raise ValueError("Invalid BASE v2 magic, axis order, or GF(2) field")
    if count > cap or len(payload) != HEADER.size + count * record_bytes:
        raise ValueError("BASE v2 binary exceeds its shape, capacity or byte length")
    return count


def encode_mixed(rows: Sequence[Sequence[int]]) -> bytes:
    if len(rows) != DIMENSIONS[0] or any(len(row) != DIMENSIONS[1] for row in rows):
        raise ValueError("BASE v2 mixed tensor requires exactly the centered 63 by 31 rows")
    values = tuple(value for row in rows for value in row)
    if any(type(value) is not int or not 0 <= value < TERM_LIMITS[2] for value in values):
        raise ValueError("BASE v2 mixed tensor has an output padding bit or invalid coefficient")
    return _header(MIXED_MAGIC, len(values)) + b"".join(
        WORD.pack(value & MASK_64, value >> 64) for value in values
    )


def decode_mixed(payload: bytes) -> MixedRows:
    low, high, _ = DIMENSIONS
    if _read_header(payload, MIXED_MAGIC, cap=low * high, record_bytes=WORD.size) != low * high:
        raise ValueError("Centered BASE v2 tensor does not contain all 1953 output masks")
    values = tuple(a | b << 64 for a, b in WORD.iter_unpack(payload[HEADER.size :]))
    rows = tuple(values[offset : offset + high] for offset in range(0, len(values), high))
    if encode_mixed(rows) != payload:
        raise ValueError("BASE v2 tensor is not canonical")
    return rows


def canonical_terms(terms: Sequence[FactorTerm]) -> tuple[FactorTerm, ...]:
    if len(terms) > TERM_CAP:
        raise ValueError("BASE v2 term capacity exceeded before cancellation")
    parity: set[FactorTerm] = set()
    for term in terms:
        if len(term) != 3 or any(
            type(value) is not int or not 0 < value < bound
            for value, bound in zip(term, TERM_LIMITS, strict=True)
        ):
            raise ValueError("BASE v2 factor has zero direction, invalid axis or nonzero padding")
        parity.symmetric_difference_update((term,))
    return tuple(sorted(parity))


def encode_factors(terms: Sequence[FactorTerm]) -> bytes:
    ordered = canonical_terms(terms)
    return _header(FACTOR_MAGIC, len(ordered)) + b"".join(
        FACTOR.pack(low, high, word & MASK_64, word >> 64) for low, high, word in ordered
    )


def decode_factors(payload: bytes) -> tuple[FactorTerm, ...]:
    _read_header(payload, FACTOR_MAGIC, cap=TERM_CAP, record_bytes=FACTOR.size)
    ordered = tuple(
        (low, high, lower | upper << 64)
        for low, high, lower, upper in FACTOR.iter_unpack(payload[HEADER.size :])
    )
    if encode_factors(ordered) != payload:
        raise ValueError("BASE v2 factor file is not canonical or includes cancelled terms")
    return ordered


def snapshot_epochs(epochs: int) -> tuple[int, ...]:
    if type(epochs) is not int or not CHECKPOINTS - 1 <= epochs <= MAX_EPOCHS:
        raise ValueError("BASE v2 needs a registered 63 through 100000 epoch trajectory")
    return tuple((index * epochs + CHECKPOINTS - 2) // (CHECKPOINTS - 1) for index in range(CHECKPOINTS))


def _operation(epoch: int) -> int:
    if epoch % 1000 == 0:
        return PLUS
    return REDUCE if epoch % 100 == 0 else FLIP


def decode_moves(payload: bytes, epochs: int) -> tuple[tuple[int, int, int], ...]:
    snapshot_epochs(epochs)
    if len(payload) != MOVE_HEADER.size + epochs * MOVE.size or MOVE_HEADER.unpack_from(payload) != (
        MOVES_MAGIC,
        SEED,
        epochs,
    ):
        raise ValueError("BASE v2 move trace does not cover the frozen seed and epochs")
    moves = tuple(MOVE.iter_unpack(payload[MOVE_HEADER.size :]))
    for epoch, (operation, status, rank) in enumerate(moves, start=1):
        if (
            operation != _operation(epoch)
            or status not in (UNCHANGED, ACCEPTED, CAPACITY_REFUSED)
            or not 0 <= rank <= TERM_CAP
            or (status == CAPACITY_REFUSED and (operation != PLUS or rank != TERM_CAP))
        ):
            raise ValueError("BASE v2 move trace violates the epoch operation or capacity")
    return moves


def optimizer_command(executable: Path, epochs: int, mixed: Path, initial: Path, output: Path) -> list[str]:
    snapshot_epochs(epochs)
    return [str(executable), "run", str(SEED), str(epochs), str(mixed), str(initial), str(output)]


def capacity_command(executable: Path, initial: Path) -> list[str]:
    return [str(executable), "--probe-capacity", str(initial)]


def _exact(path: Path, digest: str) -> str:
    if path.is_symlink() or not path.is_file() or sha256(path) != digest:
        raise ValueError(f"Missing or changed BASE custody bytes at {path}")
    return digest


def _historical_metadata(history: Path) -> tuple[dict, dict, list[dict]]:
    setup = history / "polytof-setup"
    compiler_root = history / "private-gcc"
    build = trusted_registration(setup / "build-receipt.json", HISTORICAL_BUILD_SHA256)
    compiler = trusted_registration(compiler_root / "compiler-receipt.json", COMPILER_RECEIPT_SHA256)
    if (
        build["archive_sha256"] != ARCHIVE_SHA256
        or build["revision"] != REVISION
        or build["source_url"] != ARCHIVE_URL
        or build["license"] != "MIT"
        or build["compiler_intake_sha256"] != COMPILER_RECEIPT_SHA256
    ):
        raise ValueError("Historical BASE source and toolchain identity disagree")
    _exact(setup / "polytof.tar.gz", ARCHIVE_SHA256)
    metadata = compiler_root / "package-metadata-recovery.tsv"
    _exact(metadata, compiler["packages_sha256"])
    packages = []
    for line in metadata.read_text(encoding="utf-8").splitlines():
        specification, relative, size, digest = line.split("\t")
        name = PurePosixPath(relative).name
        if not relative.startswith("pool/") or not name.endswith(".deb"):
            raise ValueError("Compiler package manifest contains an unsupported payload")
        path = compiler_root / "packages" / name
        _exact(path, digest)
        if path.stat().st_size != int(size):
            raise ValueError("Compiler package byte count differs from the original metadata")
        packages.append({"specification": specification, "file": name, "bytes": int(size), "sha256": digest})
    if (
        len({item["file"] for item in packages}) != 27
        or sum(item["bytes"] for item in packages) != compiler["download_bytes"]
    ):
        raise ValueError("Recovered private compiler package inventory is incomplete")
    return build, compiler, packages


def _source_bytes(archive: Path, expected: dict[str, str], destination: Path | None = None) -> dict[str, str]:
    from hashlib import sha256 as sha_bytes

    root = f"polytof-{REVISION}/"
    verified = {}
    total = 0
    with tarfile.open(archive, "r:gz") as source:
        for entry in source:
            name = entry.name.removeprefix(root)
            if name not in expected:
                continue
            if entry.name != root + name or not entry.isfile() or name in verified:
                raise ValueError("Duplicate or unsupported file in the pinned BASE source archive")
            total += entry.size
            if total > MAX_SOURCE_TREE_BYTES:
                raise ValueError("Pinned BASE source extraction exceeded its scratch limit")
            member = source.extractfile(entry)
            if member is None:
                raise ValueError("Pinned BASE source archive member cannot be opened")
            with member:
                content = member.read()
            digest = sha_bytes(content).hexdigest()
            if digest != expected[name]:
                raise ValueError(f"Pinned BASE upstream source changed: {name}")
            verified[name] = digest
            if destination is not None:
                path = destination / name
                if not path.resolve().is_relative_to(destination.resolve()):
                    raise ValueError("Pinned BASE source escapes its clean extraction path")
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as file:
                    file.write(content)
    if verified != expected:
        raise ValueError("Pinned BASE source archive lacks the complete compiler input inventory")
    return dict(sorted(verified.items()))


def verify_historical_custody(history_root: Path) -> dict:
    """Authenticate local historical raw files while keeping historical counts unreplayed."""
    history = history_root.resolve(strict=True)
    setup = history / "polytof-setup"
    build, compiler, packages = _historical_metadata(history)
    sources = _source_bytes(setup / "polytof.tar.gz", build["upstream_sources"])
    for name, digest in sources.items():
        patched = build["patched_walk_sha256"] if name == "src/cpd/walk.h" else digest
        _exact(setup / "source" / name, patched)
    for replay in ("tiny-primary", "tiny-repeat"):
        _exact(setup / replay / "run.log", build["tiny_replay"]["log_sha256"])
        _exact(setup / replay / "data/cpd/base/0001-00001.npy", build["tiny_replay"]["pool_sha256"])
    return {
        "historical_project_evidence_commit": "3181580bb3825c79a1f8b9c0f981ad4eb7e8cfca",
        "historical_project_execution_commit": "4fbe5aba0d2582be29c92043bff1da114a2cd1f5",
        "build_receipt_sha256": HISTORICAL_BUILD_SHA256,
        "compiler_receipt_sha256": COMPILER_RECEIPT_SHA256,
        "archive_sha256": ARCHIVE_SHA256,
        "source_files": sources,
        "license_sha256": sources["LICENSE"],
        "historical_binary_sha256": _exact(setup / "angle-polytof-base", build["executable_sha256"]),
        "historical_patch_sha256": _exact(setup / "serial-stop.patch", build["patch_sha256"]),
        "historical_registration_sha256": _exact(
            history / "polytof_base-registration-11-12-2026-03-45-06.json", HISTORICAL_REGISTRATION_SHA256
        ),
        "original_compiler_launcher_present": Path(compiler["compiler"]).is_file(),
        "private_compiler_binary_sha256": compiler["compiler_binary_sha256"],
        "toolchain_recovery_manifest_sha256": compiler["packages_sha256"],
        "toolchain_packages": packages,
        "archived_tiny_runs_both_matched": True,
        "execution_replayed": False,
    }


def _runtime() -> dict:
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("The retained private BASE compiler requires Linux x86_64")
    root = Path("/usr/lib/x86_64-linux-gnu")
    fixed = (
        Path("/usr/bin/as"),
        Path("/usr/bin/ld"),
        Path("/usr/bin/dpkg-deb"),
        Path("/etc/os-release"),
        *LICENSE_PATHS,
        SHA_SOURCE,
        *(
            root / library
            for library in (
                "ld-linux-x86-64.so.2",
                "libstdc++.so.6",
                "libgcc_s.so.1",
                "libc.so.6",
                "libm.so.6",
                "libz.so.1",
                "libzstd.so.1",
                "libgmp.so.10",
            )
        ),
    )
    records = {}
    for path in fixed:
        actual = path.resolve(strict=True)
        records[str(path)] = {"resolved_path": str(actual), "sha256": sha256(actual)}
    return {"architecture": platform.machine(), "libc": list(platform.libc_ver()), "files": records}


def build_inputs(history_root: Path, driver: Path = DRIVER) -> dict:
    return {
        "baseline": BASELINE,
        "archive_url": ARCHIVE_URL,
        "archive_sha256": ARCHIVE_SHA256,
        "upstream_revision": REVISION,
        "driver_sha256": sha256(driver),
        "patches": [],
        "historical_custody": verify_historical_custody(history_root),
        "runtime": _runtime(),
    }


def _command(argv: Sequence[str], environment: dict[str, str], cwd: Path, log: Path | None = None) -> str:
    if log is None:
        process = subprocess.run(
            argv,
            check=False,
            env=environment,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        raw = process.stdout
    else:
        with log.open("xb") as stream:
            process = subprocess.run(
                argv,
                check=False,
                env=environment,
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
        with log.open("rb") as stream:
            raw = stream.read((1 << 20) + 1)
    if len(raw) > 1 << 20:
        raise ValueError("BASE setup command exceeded its retained log bound")
    stdout = raw.decode("utf-8", errors="replace")
    if process.returncode:
        raise ValueError(
            f"BASE setup command failed in {Path(argv[0]).name} ({process.returncode})\n{stdout[-4096:]}"
        )
    return stdout


def _sysroot(history: Path, scratch: Path, custody: dict, environment: dict[str, str]) -> Path:
    prefix = scratch / "compiler"
    prefix.mkdir()
    for package in custody["toolchain_packages"]:
        path = history / "private-gcc/packages" / package["file"]
        _exact(path, package["sha256"])
        _command(["/usr/bin/dpkg-deb", "--extract", str(path), str(prefix)], environment, scratch)
    total = sum(path.stat().st_size for path in prefix.rglob("*") if not path.is_symlink() and path.is_file())
    if total > MAX_COMPILER_TREE_BYTES:
        raise ValueError("Private compiler extraction exceeded its separate scratch limit")
    compiler = prefix / "usr/bin/x86_64-linux-gnu-g++-15"
    _exact(compiler, custody["private_compiler_binary_sha256"])
    native = prefix / "usr/lib/x86_64-linux-gnu"
    library = prefix / "lib64"
    library.mkdir(exist_ok=True)
    loader = library / "ld-linux-x86-64.so.2"
    if not loader.exists():
        loader.symlink_to("../usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2")
    if loader.resolve(strict=True) != (native / loader.name).resolve(strict=True):
        raise ValueError("Private compiler loader link differs from its isolated sysroot")
    local_runtime = scratch / "runtime"
    local_runtime.mkdir()
    for dependency in ("libisl.so.23", "libmpc.so.3"):
        (local_runtime / dependency).symlink_to((native / dependency).resolve(strict=True))
    environment["LD_LIBRARY_PATH"] = str(local_runtime)
    return compiler


def build_backend(
    history_root: Path,
    output: Path,
    *,
    driver: Path = DRIVER,
    expected_inputs: dict | None = None,
    scratch_root: Path = Path("/var/tmp"),
) -> dict:
    """Build the unchanged upstream headers twice under the registered external supervisor."""
    history = history_root.resolve(strict=True)
    output = output.resolve()
    driver = driver.resolve(strict=True)
    if output.is_relative_to(driver.parent.parent) or driver.is_relative_to(output):
        raise ValueError("Compile BASE only to a separate external phase directory")
    scratch_parent = scratch_root.resolve(strict=True)
    if scratch_parent.is_relative_to(output) or scratch_parent.is_relative_to(driver.parent.parent):
        raise ValueError("Unpacked BASE compiler scratch must be outside source and retained artifacts")
    inputs = build_inputs(history, driver)
    if expected_inputs is not None and inputs != expected_inputs:
        raise ValueError("BASE source or build dependencies differ from the frozen admission registration")
    output.mkdir(parents=True, exist_ok=True)
    target = output / "angle-base-v2"
    repeat_target = output / "repeat/angle-base-v2"
    receipt = output / "build-receipt.json"
    if target.exists() or repeat_target.exists() or receipt.exists():
        raise FileExistsError("BASE admission outputs must be new")
    components = inputs["historical_custody"]
    repeat_target.parent.mkdir()
    builds = []
    license_artifacts = {}
    try:
        for origin, relative in (
            (history / "polytof-setup/source/LICENSE", "Polytof-LICENSE"),
            (LICENSE_PATHS[0], "OpenSSL-package-copyright"),
        ):
            target_notice = output / relative
            with origin.open("rb") as source_notice, target_notice.open("xb") as notice:
                shutil.copyfileobj(source_notice, notice)
            license_artifacts[relative] = sha256(target_notice)
        if license_artifacts["Polytof-LICENSE"] != components["license_sha256"]:
            raise ValueError("Retained MIT license bytes differ from the pinned upstream license")
        # Keep unpacked compiler symlinks out of retained supervisor artifacts.
        with TemporaryDirectory(prefix="angle-base-toolchain-", dir=scratch_parent) as temp:
            scratch = Path(temp)
            environment = {
                "PATH": "/usr/bin:/bin",
                "LC_ALL": "C",
                "SOURCE_DATE_EPOCH": "1",
                "HOME": str(scratch),
                "TMPDIR": str(scratch),
                "OMP_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
            }
            compiler = _sysroot(history, scratch, components, environment)
            prefix = compiler.parents[2]
            version = _command([str(compiler), f"--sysroot={prefix}", "--version"], environment, scratch)
            for label, destination in (("primary", target), ("independent", repeat_target)):
                source = scratch / label
                upstream = source / "polytof"
                _source_bytes(history / "polytof-setup/polytof.tar.gz", components["source_files"], upstream)
                local_driver = source / driver.name
                shutil.copyfile(driver, local_driver)
                _exact(local_driver, inputs["driver_sha256"])
                argv = [
                    str(compiler),
                    f"--sysroot={prefix}",
                    "-std=c++20",
                    "-O2",
                    "-DBASE",
                    "-DVEC_WORDS=2",
                    "-pthread",
                    "-frandom-seed=angle-base-v2-20261212",
                    f"-ffile-prefix-map={source}=/build/angle-base-v2",
                    "-Wl,--build-id=sha1",
                    "-Wl,-rpath-link,/usr/lib/x86_64-linux-gnu",
                    "-I",
                    str(upstream / "src"),
                    "-I",
                    str(upstream / "third_party"),
                    str(local_driver),
                    str(SHA_SOURCE),
                    "-o",
                    str(destination),
                ]
                log = destination.parent / "compile.log"
                _command(argv, environment, source, log)
                identity = _command([str(destination), "--identity"], environment, source).strip()
                if identity != IDENTITY:
                    raise ValueError("Built BASE executable reported a different optimizer ABI")
                builds.append(
                    {
                        "label": label,
                        "argv": argv,
                        "version": version,
                        "source_files": components["source_files"],
                        "bytes": destination.stat().st_size,
                        "sha256": sha256(destination),
                        "log_sha256": sha256(log),
                        "identity": identity,
                    }
                )
            if builds[0]["bytes"] != builds[1]["bytes"] or builds[0]["sha256"] != builds[1]["sha256"]:
                raise ValueError("BASE v2 failed the required byte-identical independent builds")
            if build_inputs(history, driver) != inputs:
                raise ValueError("BASE v2 build inputs changed during isolated replay")
    except (OSError, ValueError) as error:
        write_json(
            receipt,
            {
                **inputs,
                "schema": "angle-base-v2-build-v1",
                "builds": builds,
                "binary_reproducible": False,
                "status": "blocked_build",
                "reason": str(error),
            },
        )
        raise
    record = {
        **inputs,
        "schema": "angle-base-v2-build-v1",
        "status": "passed",
        "copyright": TOOL_COPYRIGHT,
        "license": "MIT",
        "license_artifacts": license_artifacts,
        "builds": builds,
        "executable": "angle-base-v2",
        "executable_sha256": builds[0]["sha256"],
        "repeat_executable_sha256": builds[1]["sha256"],
        "binary_reproducible": True,
        "compiler_scratch": {
            "location": str(scratch_parent),
            "scope": "temporary private sysroot and two isolated source directories",
            "removed_on_worker_exit": True,
            "outside_retained_artifacts": True,
            "compiler_tree_ceiling_bytes": MAX_COMPILER_TREE_BYTES,
        },
        "legacy_patch_used": False,
        "actual_optimizer_called": False,
    }
    write_json(receipt, record)
    return record
