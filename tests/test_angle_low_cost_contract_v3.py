"""Exact budget boundaries and immutable evidence references for ANGLE v3."""

from pathlib import Path

import pytest

from qcompile.io import sha256
from tools.chem_angle_low_cost_contract_v3 import (
    load_v3_policy,
    prefix_budget,
    retained,
    reviewed_sources,
    seed_admitted,
)


def test_v3_fixed_prefix_boundary_and_verified_ineligible_seed() -> None:
    policy = load_v3_policy()
    proofs = [
        {"slot": slot, "verified": True, "prefix_sha256": "a" * 64, "ccx": ccx, "rank": rank}
        for slot, (ccx, rank) in enumerate(((13, 94), (30, 90), (30, 90), (29, 90), (29, 90)))
    ]
    bound = prefix_budget(policy, proofs)
    assert bound["fixed_prefix_floors"] == [107, 120, 120, 119, 119]
    assert bound["sum_fixed_prefix_floors"] == 585
    assert bound["slot_zero_ceiling"] == 107
    assert seed_admitted(13, 1, 93, 107)
    assert not seed_admitted(13, 2, 93, 107)
    with pytest.raises(ValueError, match="Five exact"):
        prefix_budget(policy, proofs[:-1])
    proofs[-1]["ccx"] += 1
    assert prefix_budget(policy, proofs)["sum_fixed_prefix_floors"] == 586
    assert prefix_budget(policy, proofs)["slot_zero_ceiling"] is None


def test_v3_evidence_is_pinned_and_changed_prefix_is_rejected(tmp_path: Path) -> None:
    assert len(reviewed_sources()) == 6
    path = tmp_path / "prefix.json"
    path.write_bytes(b"original")
    manifest = {"prefix.json": {"sha256": sha256(path), "bytes": len(path.read_bytes())}}
    assert retained(tmp_path, manifest, "prefix.json") == path
    path.write_bytes(b"replaced")
    with pytest.raises(ValueError, match="Frozen bytes changed"):
        retained(tmp_path, manifest, "prefix.json")


def test_v3_keeps_grammar_censor_and_runs_independent_phase(tmp_path: Path, monkeypatch) -> None:
    from qcompile.io import write_json
    from tools import chem_angle_successor_supervisor as supervisor
    from tools.chem_angle_low_cost_contract_v3 import POLICY_SHA256

    limits = load_v3_policy()["reservations"]["witness_screen"]
    source = tmp_path / "source"
    source.mkdir()
    cgroup = tmp_path / "simulated-cgroup"
    cgroup.mkdir()
    (cgroup / "cgroup.controllers").touch()
    output = tmp_path / "output"
    path = tmp_path / "registration.json"
    commands = {key: ["frozen-worker", key] for key in limits["phases_seconds"] if key != "closeout"}
    first = "directional_weight_two"
    write_json(
        path,
        {
            "policy_sha256": POLICY_SHA256,
            "reservation_name": "witness_screen",
            "reservation": limits,
            "phase_commands": commands,
            "output": str(output),
            "recoverable_phases": [first],
        },
    )
    monkeypatch.setattr(supervisor, "CGROUP_ROOT", cgroup)
    monkeypatch.setattr(supervisor.sys, "platform", "linux")
    invoked = []

    def simulated_phase(root, stage, name, argv, seconds, memory, artifact_cap, env):
        invoked.append((name, seconds))
        return {"phase": name, "status": "timeout" if name == first else "completed"}

    monkeypatch.setattr(supervisor, "_phase", simulated_phase)
    report = supervisor.supervise_registered_policy(
        source,
        path,
        sha256(path),
        "witness_screen",
        output,
        commands,
        limits=limits,
        policy_sha256=POLICY_SHA256,
        recoverable_phases=(first,),
    )
    assert report["status"] == "completed_with_censorship"
    assert report["censored_phases"] == [first]
    assert invoked == [(name, limits["phases_seconds"][name]) for name in commands]


def test_screen_default_meter_recovers_a_reduced_g2_witness(tmp_path: Path, monkeypatch) -> None:
    from tools.chem_angle_low_cost_affine_v3 import reduced_two_product_fixture
    from tools.chem_angle_low_cost_g2_v3 import G2Oracle
    from tools.chem_angle_low_cost_search_v3 import grammar_search, metered
    from tools.chem_angle_selector_run import CATALOG
    from tools.chem_angle_writer_execution import ROOT

    policy = load_v3_policy()
    cut, target, pair = reduced_two_product_fixture()
    monkeypatch.setattr(G2Oracle, "queries", lambda self, window: iter(((target, *pair),)))
    policy["initial_screen"]["g2"].update(target_window=1, left_pairs_per_target=1)
    source = {
        "catalog_sha256": sha256(ROOT / CATALOG),
        "execution_source_sha": "a" * 40,
        "closure_sha256": "b" * 64,
        "uv_lock_sha256": sha256(ROOT / "uv.lock"),
        "license_sha256": sha256(ROOT / "LICENSE"),
        "notice_sha256": sha256(ROOT / "NOTICE"),
    }
    observed = grammar_search(cut, "g2", source, policy, tmp_path, initial=True)
    assert observed["status"] == "complete_with_witness"
    assert observed["queries_started"] == 1
    assert observed["local_pass_candidates"] == 1
    assert metered(tmp_path / "meter.bin") == (1, observed["gf2_eliminations"])
