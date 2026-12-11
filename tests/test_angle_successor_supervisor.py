"""Verify exact process reservations, custody and Linux containment."""

import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

import pytest

from qcompile.io import read_json, write_json
from tools import chem_angle_successor_supervisor as supervisor
from tools.chem_angle_successor_contract import POLICY_SHA256, ROOT

SMALL = {
    "phases_seconds": {"first": 1, "second": 2, "closeout": 1},
    "total_seconds": 4,
    "process_tree_memory_bytes": 4 << 30,
    "artifact_bytes": 32 << 10,
    "closeout_reserve_bytes": 8 << 10,
    "workers": 1,
    "numerical_threads": 1,
    "phase_transfer_allowed": False,
}
COMMANDS = {"second": ["test-worker", "second"], "first": ["test-worker", "$(first);exit"]}


def _record() -> dict:
    return {
        "reservation_name": "small",
        "policy_sha256": POLICY_SHA256,
        "reservation": SMALL,
        "phase_commands": COMMANDS,
    }


def test_frozen_reservation_and_ordered_argv() -> None:
    member = supervisor.reservation(ROOT, "selector_member")
    assert member["total_seconds"] == 3600
    assert tuple(member["phases_seconds"]) == (
        "construction_search",
        "final_schedule",
        "verification",
        "closeout",
    )
    assert tuple(supervisor._validate_request(_record(), "small", SMALL, COMMANDS)) == ("first", "second")
    with pytest.raises(ValueError, match="exactly"):
        supervisor._validate_request(_record(), "small", SMALL, {"first": ["test-worker"]})
    with pytest.raises(ValueError, match="explicit process argv"):
        supervisor._validate_request(
            _record(), "small", SMALL, {"first": "test-worker", "second": ["worker"]}
        )
    with pytest.raises(ValueError, match="exact policy"):
        supervisor._validate_request(
            {**_record(), "reservation": {**SMALL, "total_seconds": 5}}, "small", SMALL, COMMANDS
        )


def test_closeout_preserves_partial_artifacts_and_censors_output_overshoot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    registration = tmp_path / "request.json"
    output = tmp_path / "output"
    write_json(registration, {**_record(), "output": str(output.resolve())})
    digest = sha256(registration.read_bytes()).hexdigest()
    # This fixture checks the controller and artifact guards without needing
    # systemd on CI. The Linux smoke test below exercises the actual worker.
    monkeypatch.setattr(supervisor.sys, "platform", "linux")
    mock_cgroup = tmp_path / "cgroup"
    mock_cgroup.mkdir()
    (mock_cgroup / "cgroup.controllers").touch()
    monkeypatch.setattr(supervisor, "CGROUP_ROOT", mock_cgroup)
    monkeypatch.setattr(supervisor, "reservation", lambda _root, _name: SMALL)
    observed = []

    def fake_phase(_root, staging, name, argv, seconds, _memory, _cap, _env):
        observed.append((name, argv, seconds))
        (staging / (name + ".bin")).write_bytes(b"x" * (30 << 10) if name == "second" else b"partial")
        return {"status": "completed"}

    monkeypatch.setattr(supervisor, "_phase", fake_phase)
    result = supervisor.supervise(source, registration, digest, "small", output, COMMANDS)
    assert observed == [
        ("first", ["test-worker", "$(first);exit"], 1),
        ("second", ["test-worker", "second"], 2),
    ]
    assert result["status"] == "output_limited"
    final = read_json(output / "final.json")
    inventory = read_json(output / "manifest.json")
    assert final["omitted_artifact_count"] == 1
    assert inventory["registration.json"]["sha256"] == digest
    assert inventory["first.bin"]["sha256"] == sha256(b"partial").hexdigest()
    assert final["manifest_sha256"] == sha256((output / "manifest.json").read_bytes()).hexdigest()
    actual_retained = sum(path.stat().st_size for path in output.rglob("*") if path.is_file())
    assert actual_retained == final["retained_bytes"] <= SMALL["artifact_bytes"]
    with pytest.raises(FileExistsError):
        supervisor.supervise(source, registration, digest, "small", output, COMMANDS)
    with pytest.raises(ValueError, match="resolved output directory"):
        supervisor.supervise(source, registration, digest, "small", tmp_path / "rerun", COMMANDS)


@pytest.fixture
def linux_scope() -> None:
    if sys.platform != "linux" or not (supervisor.CGROUP_ROOT / "cgroup.controllers").is_file():
        pytest.skip("requires Linux cgroup v2")
    try:
        scope = subprocess.run(
            (
                "systemd-run",
                "--user",
                "--scope",
                "--quiet",
                "--property=MemoryMax=4294967296",
                "--property=MemorySwapMax=0",
                "--property=KillMode=control-group",
                "--",
                sys.executable,
                "-c",
                "pass",
            ),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        pytest.skip("requires a user systemd manager")
    if scope.returncode:
        pytest.skip("requires delegated cgroup memory controls")


def test_linux_worker_hard_memory_cap_and_literal_argv(tmp_path: Path, linux_scope: None) -> None:
    import os

    demand = "literal $(false); exit 7"
    result = supervisor._phase(
        tmp_path,
        tmp_path,
        "one",
        (
            sys.executable,
            "-c",
            "import os,sys; print(sys.argv[1]); print(os.environ['OMP_NUM_THREADS'])",
            demand,
        ),
        8,
        4 << 30,
        2 << 20,
        os.environ,
    )
    assert result["status"] == "completed", (result, (tmp_path / "one/stderr.log").read_text())
    assert result["memory_control"]["memory_max_bytes"] == 4 << 30
    assert result["memory_control"]["swap_max_bytes"] == 0
    assert (tmp_path / "one/stdout.log").read_text().splitlines() == [demand, "1"]


def test_linux_timeout_stops_a_detached_descendant(tmp_path: Path, linux_scope: None) -> None:
    import os

    worker = (
        "import pathlib,subprocess,sys,time; "
        "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)'],start_new_session=True); "
        "pathlib.Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(120)"
    )
    pid_file = tmp_path / "pid"
    result = supervisor._phase(
        tmp_path,
        tmp_path,
        "one",
        (sys.executable, "-c", worker, str(pid_file)),
        2,
        4 << 30,
        2 << 20,
        os.environ,
    )
    assert result["status"] == "timeout", result
    pid = int(pid_file.read_text())
    deadline = time.monotonic() + 2
    while True:
        status = Path(f"/proc/{pid}/stat")
        try:
            process_state = status.read_text().rsplit(")", 1)[1].split()[0]
        except FileNotFoundError:
            break
        if process_state == "Z":
            break
        assert time.monotonic() < deadline, "Detached worker descendant survived the timeout"
        time.sleep(0.02)
