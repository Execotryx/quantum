"""Supervise separately registered ANGLE successor phases outside the worker tree."""

import os
import re
import signal
import stat
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from qcompile.io import canonical_json, read_json, write_json
from qcompile.io import sha256 as sha256_file
from qcompile.profiling import proportional_memory
from tools.chem_angle_successor_contract import POLICY_SHA256, load_policy
from tools.degree35_budget import trusted_registration

THREAD_ENV = dict.fromkeys(
    (
        "BLIS_NUM_THREADS",
        "CARGO_BUILD_JOBS",
        "CMAKE_BUILD_PARALLEL_LEVEL",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "RAYON_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
    ),
    "1",
)
SAMPLE_INTERVAL = 0.1
CGROUP_ROOT = Path("/sys/fs/cgroup")
_RESERVED_OUTPUT = {"registration.json", "manifest.json", "final.json"}
_BOOTSTRAP = """
import json
import os
import resource
import subprocess
import sys
from pathlib import Path

record, final, memory_limit, file_limit, scope, *argv = sys.argv[1:]
entry = Path("/proc/self/cgroup").read_text().strip()
if not entry.startswith("0::/"):
    raise SystemExit("ANGLE supervisor requires a unified cgroup v2 scope")
path = Path("/sys/fs/cgroup") / entry[4:]
if (path.name != scope or (path / "memory.max").read_text().strip() != memory_limit
        or (path / "memory.swap.max").read_text().strip() != "0"):
    raise SystemExit("ANGLE worker did not acquire the registered aggregate memory cap")
_, inherited = resource.getrlimit(resource.RLIMIT_FSIZE)
limit = int(file_limit)
if inherited != resource.RLIM_INFINITY:
    limit = min(limit, inherited)
resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
with open(record, "x", encoding="utf-8") as stream:
    json.dump({"cgroup": str(path), "memory_max_bytes": int(memory_limit),
               "swap_max_bytes": 0, "file_size_limit_bytes": limit,
               "process_group": os.getpgrp(), "launcher_pid": os.getpid()}, stream)
worker = subprocess.run(argv, check=False)
events = {key: int(count) for key, count in
          (line.split() for line in (path / "memory.events").read_text().splitlines())}
with open(final, "x", encoding="utf-8") as stream:
    json.dump({"worker_exit_code": worker.returncode, "memory_events": events}, stream)
raise SystemExit(worker.returncode if worker.returncode >= 0 else 128 - worker.returncode)
"""


def reservation(source_root: Path, name: str) -> dict:
    """Derive a named reservation from the immutable shared numeric policy."""
    data = load_policy(source_root)["reservations"]
    if name not in data:
        raise ValueError(f"Unknown ANGLE successor reservation: {name}")
    result = data[name]
    phases = result["phases_seconds"]
    if (
        not phases
        or next(reversed(phases)) != "closeout"
        or any(re.fullmatch(r"[a-z][a-z0-9_]*", phase) is None for phase in phases)
        or any(type(value) is not int or value <= 0 for value in phases.values())
        or sum(phases.values()) != result["total_seconds"]
        or result["process_tree_memory_bytes"] != 4 << 30
        or result["workers"] != 1
        or result["numerical_threads"] != 1
        or result["phase_transfer_allowed"] is not False
        or not 0 < result["closeout_reserve_bytes"] < result["artifact_bytes"]
    ):
        raise ValueError("Malformed frozen ANGLE successor reservation")
    return result


def _validate_request(
    registration: dict,
    name: str,
    limits: dict,
    commands: Mapping[str, Sequence[str]],
    *,
    policy_sha256: str = POLICY_SHA256,
) -> dict:
    phases = tuple(phase for phase in limits["phases_seconds"] if phase != "closeout")
    if set(commands) != set(phases):
        raise ValueError("Phase commands must cover exactly the reserved non-closeout phases")
    ordered = {}
    for phase in phases:
        vector = commands[phase]
        if (
            isinstance(vector, str)
            or not vector
            or any(not isinstance(token, str) or "\0" in token for token in vector)
        ):
            raise ValueError(f"ANGLE phase {phase} must name an explicit process argv")
        if not vector[0]:
            raise ValueError(f"ANGLE phase {phase} has no executable")
        ordered[phase] = list(vector)
    if (
        registration.get("policy_sha256") != policy_sha256
        or registration.get("reservation_name") != name
        or registration.get("reservation") != limits
        or registration.get("phase_commands") != ordered
    ):
        raise ValueError("ANGLE registration does not bind the exact policy, reservation and phase commands")
    return ordered


def _outside(source: Path, path: Path) -> Path:
    resolved = path.resolve()
    if resolved.is_relative_to(source) or source.is_relative_to(resolved):
        raise ValueError("ANGLE supervisor inputs and outputs must be outside the source checkout")
    return resolved


def _inventory(root: Path) -> tuple[dict[str, int], list[str]]:
    files = {}
    invalid = []
    for folder, directories, names in os.walk(root, followlinks=False):
        parent = Path(folder)
        for name in tuple(directories):
            entry = parent / name
            if entry.is_symlink():
                invalid.append(entry.relative_to(root).as_posix())
                directories.remove(name)
        for name in names:
            entry = parent / name
            relative = entry.relative_to(root).as_posix()
            try:
                details = entry.lstat()
            except FileNotFoundError:
                continue
            if stat.S_ISREG(details.st_mode) and details.st_nlink == 1 and relative not in _RESERVED_OUTPUT:
                files[relative] = details.st_size
            else:
                invalid.append(relative)
    return files, invalid


@contextmanager
def _cancellable():
    def interrupt(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def _scope(record: Path, unit: str) -> tuple[Path, dict] | None:
    try:
        item = read_json(record)
    except (OSError, ValueError):
        return None
    path = Path(item["cgroup"])
    if path.name != unit or not path.is_relative_to(CGROUP_ROOT):
        raise ValueError("ANGLE worker reported an unrelated cgroup")
    return path, item


def _cgroup_snapshot(path: Path) -> dict | None:
    try:
        pids = tuple(map(int, (path / "cgroup.procs").read_text().split()))
        current = int((path / "memory.current").read_text())
        peak_path = path / "memory.peak"
        peak = int(peak_path.read_text()) if peak_path.exists() else None
        events = {
            name: int(value)
            for name, value in (line.split() for line in (path / "memory.events").read_text().splitlines())
        }
    except OSError:
        return None
    readings = tuple(proportional_memory(pid) for pid in pids)
    usable = [row for row in readings if row is not None]
    return {
        "pids": pids,
        "memory_current_bytes": current,
        "memory_peak_bytes": peak,
        "memory_oom": events.get("oom", 0),
        "memory_oom_kill": events.get("oom_kill", 0),
        "pss_bytes": sum(row["Pss"] for row in usable),
        "rss_bytes": sum(row["Rss"] for row in usable),
        "missing_process_reads": len(pids) - len(usable),
    }


def _kill_scope(process: subprocess.Popen, unit: str) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        subprocess.run(
            ("systemctl", "--user", "kill", "--kill-whom=all", "--signal=KILL", unit),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=1,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        # A regular process-group kill already happened. The caller separately
        # checks whether a detached member is still visible in the scope.
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        pass


def _live_scope_members(scope: tuple[Path, dict] | None) -> tuple[int, ...]:
    if scope is None:
        return ()
    try:
        return tuple(map(int, (scope[0] / "cgroup.procs").read_text().split()))
    except FileNotFoundError:
        return ()


def _phase(
    root: Path,
    staging: Path,
    name: str,
    argv: Sequence[str],
    seconds: float,
    memory: int,
    artifact_cap: int,
    environment: Mapping[str, str],
) -> dict:
    started = time.monotonic()
    directory = staging / name
    directory.mkdir()
    scope_record = directory / "worker-scope.json"
    worker_final_path = directory / "worker-exit.json"
    unit = f"qcompile-angle-{uuid4().hex}.scope"
    command = (
        "systemd-run",
        "--user",
        "--scope",
        "--quiet",
        f"--unit={unit}",
        f"--property=MemoryMax={memory}",
        "--property=MemorySwapMax=0",
        "--property=KillMode=control-group",
        "--",
        sys.executable,
        "-c",
        _BOOTSTRAP,
        str(scope_record),
        str(worker_final_path),
        str(memory),
        str(artifact_cap),
        unit,
        *argv,
    )
    child_env = {
        **environment,
        **THREAD_ENV,
        "QCOMPILE_SUCCESSOR_OUTPUT": str(staging),
        "QCOMPILE_SUCCESSOR_PHASE": name,
        "QCOMPILE_SUCCESSOR_PHASE_OUTPUT": str(directory),
    }
    stats: dict[str, int] = dict.fromkeys(
        (
            "samples",
            "peak_process_count",
            "missing_process_reads",
            "peak_sampled_pss_bytes",
            "peak_sampled_summed_rss_bytes",
            "peak_cgroup_memory_bytes",
            "cgroup_oom_events",
            "cgroup_oom_kills",
            "peak_observed_artifact_bytes",
        ),
        0,
    )
    scope = None
    outcome = "launch_failed"
    reason = None
    returncode = None
    worker_final = None
    with (
        (directory / "stdout.log").open("xb") as stdout,
        (directory / "stderr.log").open("xb") as stderr,
    ):
        try:
            process = subprocess.Popen(
                command,
                cwd=root,
                env=child_env,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                start_new_session=True,
            )
        except OSError as error:
            reason = str(error)
        else:
            try:
                while True:
                    scope = scope or _scope(scope_record, unit)
                    sampled = _cgroup_snapshot(scope[0]) if scope else None
                    if sampled is not None:
                        stats["samples"] += 1
                        stats["missing_process_reads"] += sampled["missing_process_reads"]
                        for key, value in (
                            ("peak_process_count", len(sampled["pids"])),
                            ("peak_sampled_pss_bytes", sampled["pss_bytes"]),
                            ("peak_sampled_summed_rss_bytes", sampled["rss_bytes"]),
                            (
                                "peak_cgroup_memory_bytes",
                                sampled["memory_peak_bytes"] or sampled["memory_current_bytes"],
                            ),
                            ("cgroup_oom_events", sampled["memory_oom"]),
                            ("cgroup_oom_kills", sampled["memory_oom_kill"]),
                        ):
                            stats[key] = max(stats[key], value)
                    sizes, invalid = _inventory(staging)
                    produced = sum(sizes.values())
                    stats["peak_observed_artifact_bytes"] = max(
                        stats["peak_observed_artifact_bytes"], produced
                    )
                    returncode = process.poll()
                    if returncode is not None and worker_final_path.is_file():
                        worker_final = read_json(worker_final_path)
                        events = worker_final["memory_events"]
                        stats["cgroup_oom_events"] = max(stats["cgroup_oom_events"], events["oom"])
                        stats["cgroup_oom_kills"] = max(stats["cgroup_oom_kills"], events["oom_kill"])
                    elapsed = time.monotonic() - started
                    if invalid:
                        outcome, reason = "invalid_artifact", "Generated output contains nonregular files"
                    elif (
                        produced > artifact_cap
                        or (worker_final or {}).get("worker_exit_code") == -signal.SIGXFSZ
                    ):
                        outcome, reason = (
                            "output_limited",
                            "Generated artifacts exceed the registered allowance",
                        )
                    elif stats["cgroup_oom_kills"]:
                        outcome, reason = (
                            "memory_limited",
                            "Aggregate cgroup memory limit killed a descendant",
                        )
                    elif elapsed >= seconds:
                        outcome, reason = "timeout", "Nontransferable phase or total wall deadline expired"
                    elif returncode is not None:
                        if _live_scope_members(scope):
                            outcome, reason = (
                                "worker_left_descendants",
                                "The phase exited before all descendants",
                            )
                        elif scope is None:
                            outcome, reason = "memory_control_unavailable", "No verified cgroup memory cap"
                        elif (
                            returncode == 0
                            and worker_final is not None
                            and worker_final["worker_exit_code"] == 0
                        ):
                            outcome = "completed"
                        else:
                            outcome, reason = "worker_failed", f"Worker exit status {returncode}"
                    else:
                        time.sleep(max(0.0, min(SAMPLE_INTERVAL, seconds - elapsed)))
                        continue
                    break
            except KeyboardInterrupt:
                outcome, reason = "cancelled", "Supervisor signal"
            except (OSError, ValueError) as error:
                outcome, reason = "supervision_failed", str(error)
            finally:
                if outcome != "completed":
                    _kill_scope(process, unit)
                    if process.poll() is None or _live_scope_members(scope):
                        outcome, reason = "containment_failed", f"Worker descendants survived after {outcome}"
                returncode = process.poll()
    return {
        "phase": name,
        "status": outcome,
        "stop_reason": reason,
        "exit_code": returncode,
        "worker_exit_code": worker_final["worker_exit_code"] if worker_final else None,
        "elapsed_seconds": time.monotonic() - started,
        "allowed_seconds": seconds,
        "memory_control": scope[1] if scope else None,
        "memory_samples": stats,
    }


def _closeout(output: Path, staging: Path, limits: dict, record: dict, deadline: float) -> dict:
    started = time.monotonic()
    files, invalid = _inventory(staging)
    observed_bytes = sum(files.values())
    body_room = limits["artifact_bytes"] - limits["closeout_reserve_bytes"]
    omitted = []
    original = output / "registration.json"
    retained = {"registration.json": {"bytes": original.stat().st_size, "sha256": sha256_file(original)}}
    used = retained["registration.json"]["bytes"]
    manifest_estimate = len(canonical_json(retained))
    manifest_limit = limits["closeout_reserve_bytes"] // 2
    # Keep whole files only. A capacity hit is always a censored run, including
    # any file that was produced between the observer's final two samples.
    for name, size in sorted(files.items()):
        entry_estimate = len(canonical_json({name: {"bytes": size, "sha256": "0" * 64}})) - 2
        if (
            used + size > body_room
            or manifest_estimate + entry_estimate > manifest_limit
            or time.monotonic() >= deadline
        ):
            omitted.append(name)
            continue
        source = staging / name
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        digest = sha256_file(source)
        if time.monotonic() >= deadline:
            omitted.append(name)
            continue
        source.rename(destination)
        retained[name] = {"bytes": size, "sha256": digest}
        used += size
        manifest_estimate += entry_estimate
    if omitted or invalid:
        if record["status"] in {"completed", "completed_with_censorship"}:
            record.update(
                status="output_limited" if omitted else "invalid_artifact",
                stopped_phase="closeout",
            )
        record["omitted_artifact_count"] = len(omitted) + len(invalid)
        record["omitted_artifact_sample"] = (*omitted[:16], *invalid[:16])
    manifest = canonical_json(retained)
    if len(manifest) > manifest_limit:
        raise ValueError("Retained ANGLE file inventory cannot fit its reserved manifest")
    write_json(output / "manifest.json", retained)
    record.update(
        manifest_sha256=sha256(manifest).hexdigest(),
        generated_artifact_bytes=observed_bytes,
        retained_body_bytes=used,
        manifest_bytes=len(manifest),
        closeout_elapsed_seconds=time.monotonic() - started,
    )
    record["retained_bytes"] = used + len(manifest)
    while True:
        retained_bytes = used + len(manifest) + len(canonical_json(record))
        if record["retained_bytes"] == retained_bytes:
            break
        record["retained_bytes"] = retained_bytes
    if retained_bytes > limits["artifact_bytes"]:
        raise ValueError("ANGLE terminal receipt exceeds the registered retained-byte ceiling")
    write_json(output / "final.json", record)
    return record


def supervise(
    source_root: Path,
    registration_path: Path,
    registration_sha256: str,
    reservation_name: str,
    output: Path,
    commands: Mapping[str, Sequence[str]],
    *,
    environment: Mapping[str, str] | None = None,
) -> dict:
    """Run the unchanged v2 reservation and stop on its first censored phase."""
    return supervise_registered_policy(
        source_root,
        registration_path,
        registration_sha256,
        reservation_name,
        output,
        commands,
        limits=reservation(source_root, reservation_name),
        policy_sha256=POLICY_SHA256,
        environment=environment,
    )


def supervise_registered_policy(
    source_root: Path,
    registration_path: Path,
    registration_sha256: str,
    reservation_name: str,
    output: Path,
    commands: Mapping[str, Sequence[str]],
    *,
    limits: dict,
    policy_sha256: str,
    recoverable_phases: Sequence[str] = (),
    environment: Mapping[str, str] | None = None,
) -> dict:
    """Run a separately validated policy using the same process-tree containment."""
    if set(recoverable_phases) - set(commands):
        raise ValueError("Unregistered ANGLE recoverable phases")
    if sys.platform != "linux" or not (CGROUP_ROOT / "cgroup.controllers").is_file():
        raise ValueError("ANGLE successor supervision requires Linux cgroup v2")
    source = source_root.resolve(strict=True)
    registration_file = _outside(source, registration_path)
    registered = trusted_registration(registration_file, registration_sha256)
    if tuple(registered.get("recoverable_phases", ())) != tuple(recoverable_phases):
        raise ValueError("ANGLE registration does not bind its recoverable phases")
    ordered = _validate_request(registered, reservation_name, limits, commands, policy_sha256=policy_sha256)
    destination = _outside(source, output)
    if registered.get("output") != str(destination):
        raise ValueError("ANGLE registration does not bind this exact resolved output directory")
    registration_bytes = registration_file.read_bytes()
    if sha256(registration_bytes).hexdigest() != registration_sha256:
        raise ValueError("ANGLE registration changed before retention")
    payload_cap = limits["artifact_bytes"] - limits["closeout_reserve_bytes"] - len(registration_bytes)
    if payload_cap <= 0:
        raise ValueError("ANGLE registration exhausts the artifact body reservation")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.mkdir(exist_ok=False)
    (destination / "registration.json").write_bytes(registration_bytes)
    run_started = time.monotonic()
    closeout = limits["phases_seconds"]["closeout"]
    compute_deadline = run_started + limits["total_seconds"] - closeout
    record = {
        "schema": "angle-successor-supervisor-receipt-v1",
        "registration_sha256": registration_sha256,
        "policy_sha256": policy_sha256,
        "reservation_name": reservation_name,
        "reservation": limits,
        "phase_order": tuple(ordered),
        "phases": [],
        "status": "completed",
        "sampling_interval_seconds": SAMPLE_INTERVAL,
        "measurement_scope": (
            "cgroup v2 hard aggregate charged memory with no swap; PSS and summed RSS sampled via /proc. "
            "Process samples can miss short-lived descendants; shared RSS double counts and PSS may be unreadable. "
            "Staged artifact sizes are polled and can transiently overshoot, while retained files are byte-budgeted."
        ),
        "numerical_thread_environment": THREAD_ENV,
    }
    child_env = os.environ.copy()
    child_env.update(environment or {})
    with TemporaryDirectory(prefix="angle-successor-work-", dir=destination.parent) as temporary:
        staging = Path(temporary)
        try:
            with _cancellable():
                for phase, argv in ordered.items():
                    seconds = min(limits["phases_seconds"][phase], compute_deadline - time.monotonic())
                    if seconds <= 0:
                        record.update(status="timeout", stopped_phase=phase)
                        break
                    report = _phase(
                        source,
                        staging,
                        phase,
                        argv,
                        seconds,
                        limits["process_tree_memory_bytes"],
                        payload_cap,
                        child_env,
                    )
                    record["phases"].append(report)
                    if report["status"] != "completed":
                        if phase in recoverable_phases and report["status"] in {"timeout", "memory_limited"}:
                            record.setdefault("censored_phases", []).append(phase)
                            record["status"] = "completed_with_censorship"
                            continue
                        record.update(status=report["status"], stopped_phase=phase)
                        break
        except KeyboardInterrupt:
            record["status"] = "cancelled"
        close_started = time.monotonic()
        record["compute_elapsed_seconds"] = close_started - run_started
        return _closeout(
            destination,
            staging,
            limits,
            record,
            min(run_started + limits["total_seconds"], close_started + closeout),
        )
