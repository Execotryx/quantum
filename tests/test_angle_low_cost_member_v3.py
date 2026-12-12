"""Reduced tests for ANGLE v3 member ladder receipts and node boundaries."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION
from qcompile.io import read_json, sha256, write_json
from tools import chem_angle_low_cost_member_v3 as member
from tools.chem_angle_low_cost_affine_v3 import reduced_cut
from tools.chem_angle_low_cost_contract_v3 import load_v3_policy
from tools.chem_angle_low_cost_g1_v3 import G1Oracle, realize_g1
from tools.chem_angle_low_cost_g2_v3 import G2Oracle, realize_g2, solve_g2
from tools.chem_angle_low_cost_search_v3 import envelope, metered
from tools.chem_angle_selector_run import CATALOG, ROOT


def _source(head: str = "a") -> dict:
    return {
        "execution_source_sha": head * 40,
        "catalog_sha256": sha256(ROOT / CATALOG),
        "closure_sha256": "a" * 64,
        "uv_lock_sha256": sha256(ROOT / "uv.lock"),
        "license_sha256": sha256(ROOT / "LICENSE"),
        "notice_sha256": sha256(ROOT / "NOTICE"),
    }


def _small_cut():
    before = tuple((address >> 1) & 1 for address in range(8))
    after = tuple(value ^ 1 ^ ((address & 1) << 1) for address, value in enumerate(before))
    return reduced_cut(before, after, (22, 23))


def _component(cut, grammar: str, source: dict) -> dict:
    if grammar == "g1":
        left = 1 << cut.controls.index(FOLDED_SELECTION[0])
        certificate = G1Oracle(cut).query(left)
        observed = realize_g1(cut, certificate)
        return envelope("g1", cut, observed.after, observed.events, observed.record(), source, (left,))
    query = (23, *FOLDED_SELECTION[:2])
    oracle = G2Oracle(cut)
    system = oracle.system(*query)
    result = realize_g2(oracle, system, solve_g2(system))
    return envelope("g2", cut, result.cut, result.events, result.record(), source, query)


def _mock_node(calls: list[str], *, g1_times_out: bool, later_censored: bool = False):
    def run(directory: Path, spec: dict, seconds: float):
        grammar = spec["grammar"]
        calls.append(grammar)
        assert seconds <= (180 if grammar == "g1" else 300)
        (directory / "meter.bin").write_bytes(b"qee")
        if grammar == "g1" and g1_times_out:
            return None, "node_wall_limit", seconds
        if later_censored:
            return None, "node_wall_limit", seconds
        reference = member._node_reference(directory, spec["reference_sha256"])
        cut = member.V3Cut.from_record(reference, spec["cut"])
        candidate = _component(cut, grammar, spec["source"])
        write_json(directory / "candidate-0.json", candidate)
        write_json(
            directory / "result.json",
            {
                "grammar": grammar,
                "status": "complete_with_witness",
                "reason": None,
                "queries_started": 1,
                "queries_completed": 1,
                "gf2_eliminations": 2,
                "local_pass_candidates": 1,
            },
        )
        return 0, None, 0.02

    return run


@pytest.mark.parametrize("g1_times_out", (False, True))
def test_cheaper_first_coverages_and_independent_encoder(
    tmp_path: Path, monkeypatch, g1_times_out: bool
) -> None:
    source = _source()
    cut = _small_cut()
    calls: list[str] = []
    monkeypatch.setattr(member, "_execute_node", _mock_node(calls, g1_times_out=g1_times_out))
    result = member.member_search(
        {"source": source, "member_ceiling": 1},
        load_v3_policy(),
        cut.reference,
        cut,
        (),
        (),
        tmp_path,
        initial_queries=1,
        initial_eliminations=2,
    )
    assert calls == (["g1", "g2"] if g1_times_out else ["g1"])
    assert result["status"] == "complete_encoder"
    assert result["oracle_queries_total"] == 1 + len(calls)
    assert result["gf2_eliminations_total"] == 2 + 2 * len(calls) + metered(tmp_path / "member-meter.bin")[1]
    assert result["censored_node_coverage"] is g1_times_out
    assert result["complete_body_cost"] is None
    final, encoder, proof = member.reopen_member(cut, (), tmp_path, source, ceiling=1)
    assert not final.mutable and encoder
    assert proof["state"]["counts"]["CCX"] == 1
    with pytest.raises(ValueError, match="frozen policy, ceiling"):
        member.reopen_member(cut, (), tmp_path, source, ceiling=2)
    atom = tmp_path / proof["state"]["atoms"][-1]["path"]
    atom.write_text("{}")
    with pytest.raises(ValueError, match="digest"):
        member.reopen_member(cut, (), tmp_path, source)


def test_imported_seed_is_used_once_with_its_original_source(tmp_path: Path) -> None:
    cut = _small_cut()
    original_source, source = _source("b"), _source()
    seed = (_component(cut, "g2", original_source), original_source)
    result = member.member_search(
        {"source": source, "member_ceiling": 1},
        load_v3_policy(),
        cut.reference,
        cut,
        (),
        (seed,),
        tmp_path,
    )
    assert result["status"] == "complete_encoder" and result["node_attempts"] == 0
    _, _, proof = member.reopen_member(cut, (), tmp_path, source, (seed,), ceiling=1)
    assert proof["state"]["atoms"][0]["seed"] == 0
    with pytest.raises(ValueError, match="registered seed"):
        member.reopen_member(cut, (), tmp_path, source, ceiling=1)


def test_censored_attempt_meter_remains_distinct_from_no_witness(tmp_path: Path, monkeypatch) -> None:
    cut = _small_cut()
    calls: list[str] = []
    monkeypatch.setattr(member, "_execute_node", _mock_node(calls, g1_times_out=True, later_censored=True))
    result = member.member_search(
        {"source": _source(), "member_ceiling": 1},
        load_v3_policy(),
        cut.reference,
        cut,
        (),
        (),
        tmp_path,
    )
    assert result["status"] == "censored"
    assert result["oracle_queries_total"] == 2
    assert result["complete_body_cost"] is None
    assert len(list(tmp_path.glob("nodes/*/node-receipt.json"))) == 2
    assert read_json(tmp_path / "nodes" / "node-002-g2" / "node-receipt.json")["reason"] == "node_wall_limit"


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups enforce the nested wall limit")
def test_nested_deadline_terminates_its_worker_group(tmp_path: Path, monkeypatch) -> None:
    launcher = subprocess.Popen
    workers = []

    def launch(command, **kw):
        assert command[:3] == (sys.executable, "-m", "tools.chem_angle_low_cost_member_v3")
        assert kw["start_new_session"]
        proc = launcher((sys.executable, "-c", "import time; time.sleep(10)"), **kw)
        workers.append(proc)
        return proc

    monkeypatch.setattr(member.subprocess, "Popen", launch)
    code, reason, elapsed = member._execute_node(tmp_path, {}, 0.1)
    assert code is None and reason == "node_wall_limit"
    assert workers[0].poll() is not None
    assert 0.08 < elapsed < 5
