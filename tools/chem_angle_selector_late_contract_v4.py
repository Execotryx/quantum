"""Frozen v4 policy, implementation identities and bounded evidence references."""

from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path

from qcompile.io import read_json, sha256
from tools.chem_angle_low_cost_contract_v3 import retained
from tools.chem_angle_successor_contract import external, source_record
from tools.chem_angle_writer_execution import ROOT, revision
from tools.degree35_budget import trusted_registration

MAIN = "1f8713663b1391d8bc9dfabd411b5e85899698ad"
PLAN = "d8970f484899d9cd193b76a6cf40d5e054b15298"
POLICY_FILE = "docs/angle-research/selector-late-policy-v4.json"
POLICY_SHA256 = "9afc2c3ff4ceaccb08fa9f8c923d500b242cd536bb9fbc279fcafe9ae42bbe14"
ARCHIVE = ROOT / "docs/evidence/angle-v3-witness-20261212/corrected-screen/original-witness.zip"
RESULT = "independent/result.json"
SOURCE_ROLES = (
    "src",
    "tools",
    "tests",
    "configs",
    "contracts",
    "pyproject.toml",
    "uv.lock",
    "LICENSE",
    "NOTICE",
)
CAMPAIGN_COUNTS = {"capability": 1, "cell": 4, "member": 5, "family": 1}


def allowance(policy: dict) -> Fraction:
    economic = policy["economics"]
    return Fraction(int(economic["allowance_numerator"]), int(economic["allowance_denominator"]))


def reservation(policy: dict, name: str) -> dict:
    row = policy["reservations"][name]
    phases = row["phases_seconds"]
    return {
        "phases_seconds": phases,
        "total_seconds": sum(phases.values()),
        "artifact_bytes": row["artifact_mib"] << 20,
        "closeout_reserve_bytes": row["closeout_mib"] << 20,
        "workers": policy["execution"]["workers"],
        "numerical_threads": policy["execution"]["numerical_threads"],
        "process_tree_memory_bytes": policy["execution"]["process_tree_memory_bytes"],
        "phase_transfer_allowed": False,
    }


def load_policy() -> dict:
    policy = trusted_registration(ROOT / POLICY_FILE, POLICY_SHA256)
    config = policy["execution"]
    limits = {name: reservation(policy, name) for name in CAMPAIGN_COUNTS}
    economic = policy["economics"]
    if (
        policy["schema"] != "angle-selector-late-policy-v4"
        or policy["reviewed_main_sha"] != MAIN
        or economic["raw_rank_floors"] != [95, 90, 90, 90, 90]
        or (allowance(policy) - economic["wrapper_family_ccx"]) // 4 != economic["encoder_sum_ceiling"]
        or economic["encoder_sum_ceiling"] - sum(economic["raw_rank_floors"])
        != economic["encoder_excess_family_ceiling"]
        or sha256(ARCHIVE) != policy["control_archive_sha256"]
    ):
        raise ValueError("V4 frozen policy or archived control failed reconciliation")
    for name, field, scale in (
        ("conditional_route_seconds", "total_seconds", 1),
        ("conditional_route_artifact_mib", "artifact_bytes", 1 << 20),
        ("conditional_route_closeout_mib", "closeout_reserve_bytes", 1 << 20),
    ):
        if sum(limits[key][field] * count for key, count in CAMPAIGN_COUNTS.items()) != scale * config[name]:
            raise ValueError("V4 aggregate reservation changed")
    return policy


def frozen_source(approved: str, branch: str) -> dict:
    source = source_record(MAIN, branch)
    head = source["execution_source_sha"]
    if (
        revision(ROOT, "merge-base", PLAN, approved) != PLAN
        or revision(ROOT, "diff", "--name-only", approved, head, "--", *SOURCE_ROLES)
        or revision(ROOT, "diff", "--name-only", PLAN, head, "--", POLICY_FILE)
    ):
        raise ValueError("V4 execution checkout differs from its frozen plan or implementation")
    return {**source, "plan_sha": PLAN, "approved_sha": approved}


def terminal(pair: Sequence[str], name: str, approved: str, campaign: str) -> tuple[dict, dict, dict]:
    path = external(Path(pair[0]))
    final = trusted_registration(path / "final.json", pair[1])
    manifest = trusted_registration(path / "manifest.json", final["manifest_sha256"])
    registered = trusted_registration(path / "registration.json", final["registration_sha256"])
    retained(path, manifest, "registration.json")
    if final["policy_sha256"] != POLICY_SHA256 or final["reservation_name"] != name:
        raise ValueError("V4 terminal receipt uses a different policy or reservation")
    if (
        registered["source"]["approved_sha"] != approved
        or registered["campaign"] != campaign
        or registered["policy_sha256"] != POLICY_SHA256
        or final.get("omitted_artifact_count", 0)
        or final["status"] not in {"completed", "completed_with_censorship"}
    ):
        raise ValueError("V4 terminal prerequisite has a different campaign, source or completed inventory")
    file = retained(path, manifest, RESULT)
    proof = read_json(file)
    ref = {"path": str(path), "sha256": pair[1], "result_sha256": sha256(file)}
    return ref, proof, registered


def cell_comparison(cells: Sequence[dict], policy: dict) -> dict:
    expected = [tuple(row) for row in policy["search"]["cell_order"]]
    if [(row["slot"], row["arm"]) for row in cells] != expected:
        raise ValueError("V4 comparison must use the four original cells in registered order")
    minimum = policy["search"]["minimum_depth_per_late_seed"]
    economic = policy["economics"]
    floors = economic["raw_rank_floors"]
    for row in cells:
        raw = floors[row["slot"]]
        initial_rank = raw - int(row["arm"] == "q22")
        initial_paid = 13 if row["arm"] == "q22" else 0
        progress = row["progress"]
        if (
            row["status"] not in {"depth_reached", "exhausted", "censored"}
            or row["initial_rank"] != initial_rank
            or row["initial_paid"] != initial_paid
            or row["drops"] != initial_rank - row["rank"]
            or not 0 <= row["drops"] <= minimum
            or not initial_paid + row["drops"] <= row["paid"] <= initial_paid + 2 * row["drops"]
            or progress[-1]["paid"] != row["paid"]
            or progress[-1]["rank"] != row["rank"]
        ):
            raise ValueError("V4 independent cell ledger is inconsistent")
    late = (cells[0], cells[2])
    excess = sum(row["paid"] + row["rank"] - floors[row["slot"]] for row in late)
    admitted = (
        all(row["status"] == "depth_reached" and row["drops"] == minimum for row in late)
        and excess <= policy["search"]["max_combined_late_excess"]
    )
    comparison = []
    for late_cell, fixed in ((cells[0], cells[1]), (cells[2], cells[3])):
        a = {row["rank"]: row["paid"] for row in late_cell["progress"]}
        b = {row["rank"]: row["paid"] for row in fixed["progress"]}
        comparison.append(
            {
                "slot": late_cell["slot"],
                "common_rank": [
                    {"rank": rank, "late_paid": a[rank], "q22_paid": b[rank]}
                    for rank in sorted(a.keys() & b.keys(), reverse=True)
                ],
            }
        )
    floors = list(floors)
    if admitted:
        floors[1] = max(floors[1], late[1]["paid"] + late[1]["rank"])
    return {
        "status": "pilot_admitted" if admitted else "pilot_gate_closed",
        "admitted": admitted,
        "combined_late_excess": excess,
        "slot_zero_ceiling": economic["encoder_sum_ceiling"] - sum(floors[1:]) if admitted else None,
        "floors": floors,
        "comparison": comparison,
    }
