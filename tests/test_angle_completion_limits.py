"""Exercise the experiment's serial resource owner using small POSIX fixtures."""

import gzip
import os
import signal
import time
from hashlib import sha256
from pathlib import Path

import pytest

from qcompile.io import canonical_json, read_json
from tools import chem_angle_completion_limits as budget

ROUND = "a" * 64
ATTEMPT = "b" * 64


@pytest.fixture
def owners(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    # The scientific workers must inherit a real kernel cap. Keep pytest's own
    # process unrestricted while independently exercising the round manager.
    monkeypatch.setattr(budget, "require_worker", lambda _memory_limit: None)
    source = tmp_path / "source"
    source.mkdir()
    return source, tmp_path / "external"


def _round(owners: tuple[Path, Path], **limit_overrides: int) -> budget.CompletionRound:
    source, output = owners
    return budget.CompletionRound(output, source, ROUND, budget.DEFAULT_LIMITS | limit_overrides)


def _verify_manifest(output: Path, final: dict) -> dict:
    manifest_path = output / "manifest.json"
    assert final["manifest_sha256"] == sha256(manifest_path.read_bytes()).hexdigest()
    manifest = read_json(manifest_path)
    assert set(manifest) == {
        path.relative_to(output).as_posix()
        for path in output.rglob("*")
        if path.is_file() and path.name not in {"manifest.json", "final.json"}
    }
    for relative, entry in manifest.items():
        payload = (output / relative).read_bytes()
        assert entry == {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}
    return manifest


def test_registered_policies_match_contract_template() -> None:
    root = Path(__file__).resolve().parents[1]
    template = read_json(root / "docs/angle-research/completion-factorial-registration-template.json")
    assert budget.DEFAULT_LIMITS == template["limits"]


def test_round_rejects_source_paths_parallel_workers_and_duplicate_cell(owners: tuple[Path, Path]) -> None:
    source, output = owners
    with pytest.raises(ValueError, match="outside"):
        budget.CompletionRound(source / "runs", source, ROUND)
    with _round(owners).cell("A") as run:
        with pytest.raises(RuntimeError, match="already has an active worker"), _round(owners).cell("B"):
            pytest.fail("A concurrent cell must never start")
        with run.phase("construction"):
            value = {"nodes": [1, 2, 3]}
            digest = run.write_json("graphs/canonical.json.gz", value, compressed=True)
            retained = output / "A/graphs/canonical.json.gz"
            assert digest == sha256(retained.read_bytes()).hexdigest()
            assert gzip.decompress(retained.read_bytes()) == canonical_json(value)
        run.finish({"status": "complete_over_budget", "complete_body_cost": 815})
    assert run.result == read_json(output / "A/final.json")
    assert run.result is not None
    assert run.result["complete_body_cost"] == 815
    assert len(_verify_manifest(output / "A", run.result)) == 1
    resources = read_json(output / "A/final.json")["resources"]
    assert resources["phases"]["construction"]["status"] == "completed"
    assert resources["retained_bytes"] == sum(
        path.stat().st_size for path in (output / "A").rglob("*") if path.is_file()
    )
    with pytest.raises(FileExistsError), _round(owners).cell("A"):
        pytest.fail("Historical cell results are immutable")
    with (
        pytest.raises(ValueError, match="another registration"),
        budget.CompletionRound(output, source, ATTEMPT).cell("B"),
    ):
        pytest.fail("Another registration cannot reuse this round directory")


def test_phase_timeout_preserves_attempt_identity_and_resource_ledger(owners: tuple[Path, Path]) -> None:
    previous = signal.getsignal(signal.SIGALRM)
    with _round(owners, construction_rewrite_seconds=1).cell(
        "A", receipt_base={"registration_sha256": ATTEMPT, "complete_body_cost": 1}
    ) as run:
        run.write_json("registration.json", {"identity": ATTEMPT})
        with run.phase("construction"):
            run.count("graph_nodes", 7)
            time.sleep(2)
        pytest.fail("Construction should be stopped by its own clock")
    final = read_json(owners[1] / "A/final.json")
    assert final["status"] == "timeout"
    assert final["stop_reason"] == "construction"
    assert final["round_registration_sha256"] == ROUND
    assert final["registration_sha256"] == ATTEMPT
    assert final["complete_body_cost"] is None
    assert final["resources"]["phases"]["construction"]["status"] == "interrupted"
    assert final["resources"]["counters"]["graph_nodes"] == 7
    assert final["resources"]["elapsed_seconds"] < 2
    assert set(_verify_manifest(owners[1] / "A", final)) == {"registration.json"}
    assert signal.getsignal(signal.SIGALRM) == previous
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)


@pytest.mark.parametrize(
    ("failure", "expected", "reason"),
    [
        ("memory", "memory_limited", "worker_address_space"),
        ("cancel", "cancelled", "SIGTERM"),
        ("counter", "schedule_incomplete", "scheduler_states_limit"),
        ("cell-bytes", "output_limited", "artifact_bytes:large.bin"),
        ("final-bytes", "output_limited", "closeout_record_bytes"),
    ],
)
def test_capped_outcomes_keep_partial_evidence(
    owners: tuple[Path, Path], failure: str, expected: str, reason: str
) -> None:
    with _round(owners, retained_bytes_per_cell=16_384, scheduler_states=2).cell("A") as run:
        with run.phase("scheduling"):
            run.write_bytes("partial.bin", b"observed")
            if failure == "memory":
                raise MemoryError
            if failure == "cancel":
                os.kill(os.getpid(), signal.SIGTERM)
            if failure == "counter":
                run.count("scheduler_states", 3)
            if failure == "cell-bytes":
                run.write_bytes("large.bin", bytes(16_384))
        assert failure == "final-bytes"
        run.finish({"status": "complete_verified", "complete_body_cost": 1, "oversized": "x" * 32_000})
    output = owners[1] / "A"
    assert (output / "partial.bin").read_bytes() == b"observed"
    assert not (output / "large.bin").exists()
    final = read_json(output / "final.json")
    assert final["status"] == expected
    assert final["stop_reason"] == reason
    assert final["complete_body_cost"] is None
    assert final["complete_body_verified"] is False
    assert final["resources"]["retained_bytes"] <= 16_384
    assert set(_verify_manifest(output, final)) == {"partial.bin"}


def test_aggregate_retention_and_stale_directory_are_enforced(owners: tuple[Path, Path]) -> None:
    overrides = {"aggregate_retained_bytes": 75_000, "aggregate_closeout_reserve_bytes": 32_768}
    with _round(owners, **overrides).shared("intake") as run:
        run.write_bytes("fixture.bin", bytes(40_000))
        run.finish({"status": "complete_verified"})
    with _round(owners, **overrides).cell("A") as run:
        run.write_bytes("fit.bin", bytes(4_000))
        pytest.fail("The aggregate byte limit must charge retained intake")
    assert read_json(owners[1] / "A/final.json")["status"] == "output_limited"
    (owners[1] / "B").mkdir()
    with pytest.raises(ValueError, match="Interrupted ANGLE run"), _round(owners, **overrides).cell("C"):
        pytest.fail("A missing terminal receipt must fail closed")


def test_prior_charged_wall_time_limits_next_stage(
    owners: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    current = 0.0
    monkeypatch.setattr(budget.time, "monotonic", lambda: current)
    limits = {"shared_coordination_seconds": 6, "cell_closeout_seconds": 1}
    with _round(owners, **limits).shared("intake") as run:
        current += 2.5
        first = run.finish({"status": "complete_verified"})
    recorded = read_json(owners[1] / "intake/final.json")
    assert first == recorded
    assert recorded["resources"]["elapsed_seconds"] == 2.5
    assert recorded["resources"]["charged_seconds"] == 3.5
    with _round(owners, **limits).shared("comparison") as run:
        # 6 s minus first-stage charged 3.5 s, the 1 s remaining-stage
        # reserve, and this stage's own 1 s closeout leaves 0.5 s.
        current += 0.75
        with run.phase("verification"):
            pytest.fail("Prior time must constrain a new process's phase")
    final = read_json(owners[1] / "comparison/final.json")
    assert final["status"] == "timeout"
    assert final["resources"]["charged_seconds"] == 1.5


def test_worker_guard_rejects_unbounded_address_space(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(budget.resource, "getrlimit", lambda _kind: (-1, -1))
    with pytest.raises(ValueError, match="hard address-space cap"):
        budget.require_worker()
