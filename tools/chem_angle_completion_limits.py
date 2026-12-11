"""Own finite ANGLE factorial phases and their external evidence directories."""

import fcntl
import gzip
import os
import re
import resource
import signal
import sys
import threading
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

from qcompile.io import canonical_json, read_json
from qcompile.io import sha256 as sha256_file

DEFAULT_LIMITS = {
    "construction_rewrite_seconds": 300,
    "scheduling_seconds": 450,
    "verification_seconds": 120,
    "cell_closeout_seconds": 30,
    "per_cell_wall_seconds": 900,
    "four_cell_wall_seconds": 3600,
    "shared_coordination_seconds": 600,
    "campaign_wall_seconds": 4200,
    "worker_process_tree_memory_bytes": 4 << 30,
    "graph_nodes": 262_144,
    "scheduler_states": 1_000_000,
    "retained_tape_events": 250_000,
    "retained_bytes_per_cell": 128 << 20,
    "aggregate_retained_bytes": 1 << 30,
    "aggregate_closeout_reserve_bytes": 32 << 20,
}
PHASE_LIMITS = {
    "construction": "construction_rewrite_seconds",
    "scheduling": "scheduling_seconds",
    "verification": "verification_seconds",
}
COUNTERS = ("graph_nodes", "scheduler_states", "retained_tape_events")
CELLS = ("A", "B", "C", "D")
SHARED = ("intake", "comparison", "aggregate-closeout")
UNQUALIFIED = {
    "complete_body_cost": None,
    "complete_body_verified": False,
    "cost_within_allowance": False,
    "phase_proved": False,
    "native_verified": False,
    "complete_family_verified": False,
}
INCOMPLETE = (
    "invalid",
    "source_mismatch",
    "backend_unavailable",
    "schedule_incomplete",
    "timeout",
    "memory_limited",
    "output_limited",
    "cancelled",
)


class ExecutionStop(RuntimeError):
    """A distinct terminal reason whose bounded receipt can still be recorded."""

    def __init__(self, status: str, reason: str) -> None:
        super().__init__(reason)
        if status not in INCOMPLETE:
            raise ValueError(f"Unknown incomplete outcome {status}")
        self.status = status


def require_worker(memory_limit: int = DEFAULT_LIMITS["worker_process_tree_memory_bytes"]) -> None:
    """Check a serial Linux process under a preinstalled hard address-space ceiling."""
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    if sys.platform != "linux" or not 0 < soft <= hard <= memory_limit:
        raise ValueError(f"Run one Linux worker under a hard address-space cap of {memory_limit} bytes")
    if any(
        os.environ.get(key) != "1" for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
    ):
        raise ValueError("Set all numerical thread limits to one before starting the ANGLE worker")
    if (
        threading.current_thread() is not threading.main_thread()
        or sum(1 for _ in Path("/proc/self/task").iterdir()) != 1
    ):
        raise ValueError("The ANGLE worker must have one thread and own the process timers")
    if Path("/proc/thread-self/children").read_text().strip():
        raise ValueError("The in-process ANGLE worker has a live child")


def _atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(payload)
            stream.close()
            temporary.replace(path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def _bytes_under(root: Path) -> int:
    return sum(path.stat().st_size for path in _files_under(root))


def _files_under(root: Path) -> Iterator[Path]:
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Evidence directory contains a symbolic link: {path}")
        if path.is_file():
            yield path
        elif not path.is_dir():
            raise ValueError(f"Evidence directory contains a non-file entry: {path}")


class BoundedRun:
    """A cell or shared phase with a distinct directory and reserved final.json."""

    def __init__(
        self,
        path: Path,
        name: str,
        digest: str,
        limits: Mapping[str, int],
        *,
        started: float,
        seconds: float,
        body_bytes: int,
        final_bytes: int,
        receipt_base: Mapping[str, object],
    ) -> None:
        self.path = path
        self.name = name
        self.digest = digest
        self.limits = limits
        self.started = started
        self.deadline = started + seconds
        self.compute_deadline = self.deadline - limits["cell_closeout_seconds"]
        self.body_bytes = body_bytes
        self.final_bytes = final_bytes
        self.terminal_bytes = min(64 << 10, final_bytes // 2)
        self.manifest_bytes = final_bytes - self.terminal_bytes
        self.receipt_base = dict(receipt_base)
        self.counters = dict.fromkeys(COUNTERS, 0)
        self.phases: dict[str, dict[str, object]] = {}
        self.result: dict[str, object] | None = None
        self._active: str | None = None
        self._timer_active = False
        self._closing = False
        self._written = 0
        self._manifest_estimate = len(canonical_json({}))
        self._closeout_memory = bytearray(4 << 20)
        self.path.mkdir(exist_ok=False)

    def _arm(self, deadline: float) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ExecutionStop("timeout", self._active or "run")
        signal.setitimer(signal.ITIMER_REAL, remaining)

    @contextmanager
    def supervise(self) -> Iterator[None]:
        if signal.getitimer(signal.ITIMER_REAL) != (0.0, 0.0):
            raise ValueError("The ANGLE worker needs exclusive ownership of SIGALRM")

        def interrupt(signum: int, _frame: object) -> None:
            if signum == signal.SIGALRM:
                raise ExecutionStop("timeout", self._active or "run")
            if self._closing:
                return
            raise ExecutionStop("cancelled", signal.Signals(signum).name)

        signals = (signal.SIGALRM, signal.SIGINT, signal.SIGTERM)
        previous = {signum: signal.signal(signum, interrupt) for signum in signals}
        try:
            self._timer_active = True
            if time.monotonic() >= self.compute_deadline:
                self._failure("timeout", "aggregate_compute_reservation_exhausted")
                raise ExecutionStop("timeout", "aggregate_compute_reservation_exhausted")
            try:
                self._arm(self.compute_deadline)
                yield
                if self.result is None:
                    raise ValueError("The ANGLE run ended without a terminal receipt")
            except ExecutionStop as error:
                self._failure(error.status, str(error))
            except MemoryError:
                self._failure("memory_limited", "worker_address_space")
            except KeyboardInterrupt:
                self._failure("cancelled", "KeyboardInterrupt")
            except Exception as error:
                self._failure("invalid", f"{type(error).__name__}: {error}")
                raise
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            self._timer_active = False
            for signum, handler in previous.items():
                signal.signal(signum, handler)

    @contextmanager
    def phase(self, name: str) -> Iterator[None]:
        if (
            self.result is not None
            or not self._timer_active
            or self._active is not None
            or name in self.phases
        ):
            raise ValueError("A named phase must open exactly once in an active ANGLE run")
        if name not in PHASE_LIMITS:
            raise ValueError(f"Unknown ANGLE phase {name}")
        start = time.monotonic()
        self._active = name
        outcome = "interrupted"
        try:
            self._arm(min(self.compute_deadline, start + self.limits[PHASE_LIMITS[name]]))
            yield
            outcome = "completed"
        finally:
            self.phases[name] = {"elapsed_seconds": time.monotonic() - start, "status": outcome}
            self._active = None
            if outcome == "completed":
                self._arm(self.compute_deadline)
            else:
                signal.setitimer(signal.ITIMER_REAL, 0)

    def count(self, name: str, value: int) -> None:
        if name not in self.counters or type(value) is not int or value < self.counters[name]:
            raise ValueError(f"Invalid absolute ANGLE counter {name}={value}")
        self.counters[name] = value
        if value > self.limits[name]:
            raise ExecutionStop("schedule_incomplete", f"{name}_limit")

    def write_bytes(self, relative: str, payload: bytes) -> str:
        parts = PurePosixPath(relative).parts
        if (
            self.result is not None
            or not parts
            or relative != "/".join(parts)
            or any(part in {"..", "final.json", "manifest.json"} or part.startswith(".") for part in parts)
            or Path(relative).is_absolute()
            or "\\" in relative
        ):
            raise ValueError(f"Unsafe or reserved ANGLE artifact path: {relative}")
        path = self.path / relative
        if path.resolve() != path or path.exists():
            raise ValueError(f"ANGLE artifact path would follow a link or overwrite a file: {relative}")
        if self._written + len(payload) > self.body_bytes:
            raise ExecutionStop("output_limited", f"artifact_bytes:{relative}")
        digest = sha256(payload).hexdigest()
        # A standalone canonical row contributes its formatted length minus the
        # enclosing empty object, plus at most one separator.
        single = canonical_json({relative: {"bytes": len(payload), "sha256": digest}})
        estimate = self._manifest_estimate + len(single) - len(canonical_json({})) + 1
        if estimate > self.manifest_bytes:
            raise ExecutionStop("output_limited", f"manifest_entry_bytes:{relative}")
        _atomic(path, payload)
        self._written += len(payload)
        self._manifest_estimate = estimate
        return digest

    def write_json(self, relative: str, value: object, *, compressed: bool = False) -> str:
        payload = canonical_json(value)
        return self.write_bytes(relative, gzip.compress(payload, mtime=0) if compressed else payload)

    def _failure(self, status: str, reason: str) -> None:
        if self.result is None:
            self.finish({"status": status, "stop_reason": reason[:4096]})

    def finish(self, receipt: Mapping[str, object]) -> dict[str, object]:
        if self._active is not None or self.result is not None or not self._timer_active:
            raise ValueError("Finish the ANGLE run once, outside its compute phases")
        self._closeout_memory.clear()
        self._closing = True
        closeout_started = time.monotonic()
        reserved_seconds = min(self.deadline - closeout_started, self.limits["cell_closeout_seconds"])
        signal.setitimer(signal.ITIMER_REAL, max(0.000001, reserved_seconds))
        status = receipt.get("status", receipt.get("outcome"))
        if not isinstance(status, str) or status not in (
            *INCOMPLETE,
            "complete_verified",
            "complete_over_budget",
            "shared_execution",
        ):
            raise ValueError("A terminal ANGLE receipt requires a registered status")
        result = {**self.receipt_base, **receipt, "status": status}
        if status in INCOMPLETE:
            result.update(UNQUALIFIED)
        if "outcome" in result:
            result["outcome"] = status
        inventory = {
            entry.relative_to(self.path).as_posix(): {
                "bytes": entry.stat().st_size,
                "sha256": sha256_file(entry),
            }
            for entry in _files_under(self.path)
        }
        manifest = canonical_json(inventory)
        if len(manifest) > self.manifest_bytes:
            raise ValueError("Committed artifacts exceed the reserved ANGLE manifest size")
        body_bytes = sum(entry["bytes"] for entry in inventory.values())
        _atomic(self.path / "manifest.json", manifest)
        self._written = body_bytes + len(manifest)
        base = {
            "round_registration_sha256": self.digest,
            "registration_sha256": self.receipt_base.get("registration_sha256", self.digest),
            "run": self.name,
            "manifest_sha256": sha256(manifest).hexdigest(),
            "resources": {
                "elapsed_seconds": closeout_started - self.started,
                # Use the reserved remainder in the later aggregate accounting.
                # Wall time for writing a terminal receipt cannot provide credit.
                "charged_seconds": max(0.0, closeout_started - self.started + reserved_seconds),
                "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "phases": self.phases,
                "counters": self.counters,
                "body_bytes": body_bytes,
                "manifest_bytes": len(manifest),
                "final_reserve_bytes": self.final_bytes,
            },
        }
        result.update(base)
        payload = self._terminal_bytes(result)
        if len(payload) > self.terminal_bytes:
            terminal_status = status if status in INCOMPLETE else "output_limited"
            result = {
                **base,
                **UNQUALIFIED,
                "status": terminal_status,
                "reported_status": status,
                "stop_reason": "closeout_record_bytes",
                "reported_stop_reason": str(receipt.get("stop_reason", ""))[:512],
            }
            payload = self._terminal_bytes(result)
        if len(payload) > self.terminal_bytes:
            raise ValueError("ANGLE terminal reservation is smaller than the bounded minimal receipt")
        _atomic(self.path / "final.json", payload)
        self.result = result
        signal.setitimer(signal.ITIMER_REAL, 0)
        return result

    def _terminal_bytes(self, result: dict[str, object]) -> bytes:
        resources = result["resources"]
        if not isinstance(resources, dict):
            raise ValueError("Missing ANGLE resource accounting")
        resources["retained_bytes"] = self._written
        while True:
            payload = canonical_json(result)
            size = self._written + len(payload)
            if size == resources["retained_bytes"]:
                return payload
            resources["retained_bytes"] = size


class CompletionRound:
    """Serialize cells and share elapsed time and retained bytes across worktrees."""

    def __init__(
        self,
        output_root: Path,
        source_root: Path,
        registration_sha256: str,
        limits: Mapping[str, int] = DEFAULT_LIMITS,
    ) -> None:
        self.root = output_root.resolve()
        source = source_root.resolve(strict=True)
        if self.root.is_relative_to(source) or source.is_relative_to(self.root):
            raise ValueError("ANGLE output must be outside the source checkout")
        if re.fullmatch(r"[a-f0-9]{64}", registration_sha256) is None:
            raise ValueError("ANGLE round requires its independently recorded registration digest")
        if set(limits) != set(DEFAULT_LIMITS) or any(
            type(value) is not int or not 0 < value <= DEFAULT_LIMITS[key] for key, value in limits.items()
        ):
            raise ValueError("ANGLE limits must bind the complete registered policy")
        if (
            not 32_768 <= limits["aggregate_closeout_reserve_bytes"] < limits["aggregate_retained_bytes"]
            or limits["retained_bytes_per_cell"] < 8192
        ):
            raise ValueError("ANGLE output policy must reserve enough bytes for terminal receipts")
        closeout = limits["cell_closeout_seconds"]
        if (
            limits["per_cell_wall_seconds"] <= closeout
            or limits["four_cell_wall_seconds"] <= len(CELLS) * closeout
            or limits["shared_coordination_seconds"] <= len(SHARED) * closeout
            or limits["campaign_wall_seconds"] <= (len(CELLS) + len(SHARED)) * closeout
        ):
            raise ValueError("ANGLE wall policy must reserve closeout time for all registered stages")
        self.digest = registration_sha256
        self.limits = dict(limits)

    def cell(self, cell: str, *, receipt_base: Mapping[str, object] | None = None):
        if cell not in CELLS:
            raise ValueError(f"Unknown ANGLE factorial cell {cell}")
        return self._run(cell, shared=False, receipt_base=receipt_base or {})

    def shared(self, name: str, *, receipt_base: Mapping[str, object] | None = None):
        if name not in SHARED:
            raise ValueError(f"Unknown ANGLE coordination stage {name}")
        return self._run(name, shared=True, receipt_base=receipt_base or {})

    @contextmanager
    def _run(self, name: str, *, shared: bool, receipt_base: Mapping[str, object]) -> Iterator[BoundedRun]:
        started = time.monotonic()
        require_worker(self.limits["worker_process_tree_memory_bytes"])
        self.root.mkdir(parents=True, exist_ok=True)
        lock_path = self.root / ".run.lock"
        if lock_path.is_symlink():
            raise ValueError("ANGLE round lock must be a regular file")
        with lock_path.open("a+b") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise RuntimeError("The ANGLE round already has an active worker") from error
            marker = self.root / "round.json"
            binding = {"registration_sha256": self.digest, "limits": self.limits}
            if not marker.exists():
                _atomic(marker, canonical_json(binding))
            if marker.is_symlink() or read_json(marker) != binding:
                raise ValueError("ANGLE output belongs to another registration or limit policy")
            previous = _bytes_under(self.root)
            cell_seconds, shared_seconds = self._previous_seconds()
            closeout = self.limits["cell_closeout_seconds"]
            cell_pending = sum(name != cell and not (self.root / cell).exists() for cell in CELLS)
            shared_pending = sum(name != stage and not (self.root / stage).exists() for stage in SHARED)
            cell_room = self.limits["four_cell_wall_seconds"] - cell_seconds - cell_pending * closeout
            shared_room = (
                self.limits["shared_coordination_seconds"] - shared_seconds - shared_pending * closeout
            )
            round_room = self.limits["campaign_wall_seconds"] - cell_seconds - shared_seconds
            round_room -= (cell_pending + shared_pending) * closeout
            stage_seconds = shared_room if shared else min(cell_room, self.limits["per_cell_wall_seconds"])
            seconds = min(stage_seconds, round_room)
            reserve = self.limits["aggregate_closeout_reserve_bytes"]
            aggregate_room = self.limits["aggregate_retained_bytes"] - previous
            run_limit = (
                self.limits["aggregate_retained_bytes"] if shared else self.limits["retained_bytes_per_cell"]
            )
            final_bytes = min(1 << 20, reserve // 8, run_limit // 2, aggregate_room)
            if final_bytes < 4096:
                raise ExecutionStop("output_limited", "aggregate_closeout_reserve_exhausted")
            run = BoundedRun(
                self.root / name,
                name,
                self.digest,
                self.limits,
                started=started,
                seconds=seconds,
                body_bytes=max(0, min(aggregate_room - reserve, run_limit - final_bytes)),
                final_bytes=final_bytes,
                receipt_base=receipt_base,
            )
            with run.supervise():
                yield run

    def _previous_seconds(self) -> tuple[float, float]:
        used = []
        for names in (CELLS, SHARED):
            total = 0.0
            for name in names:
                location = self.root / name
                if location.exists():
                    final = location / "final.json"
                    if not final.is_file():
                        raise ValueError(f"Interrupted ANGLE run has no final receipt: {location}")
                    record = read_json(final)
                    if record.get("round_registration_sha256") != self.digest or record.get("run") != name:
                        raise ValueError(f"Invalid prior ANGLE receipt: {final}")
                    seconds = record["resources"]["charged_seconds"]
                    if type(seconds) not in (int, float) or seconds < 0:
                        raise ValueError(f"Invalid prior ANGLE runtime: {final}")
                    total += seconds
            used.append(total)
        return used[0], used[1]
