"""Frozen ANGLE v3 plan, physical budgets and evidence identities."""

import json
from collections.abc import Sequence
from fractions import Fraction
from hashlib import sha256 as hash_bytes
from math import comb
from pathlib import Path
from zipfile import ZipFile

from qcompile.io import identity
from tools.chem_angle_successor_contract import external, source_record
from tools.chem_angle_writer_execution import ROOT, revision
from tools.degree35_budget import pinned_inputs, trusted_registration

PLAN_HEAD = "1735490da076e16f58fe587a88c57f9751ce48dc"
POLICY = "docs/angle-research/low-cost-payload-policy-v3.json"
POLICY_SHA256 = "ccb3d9f5912f88f72ed443af770f6a928c81aee743935752cf837d60068002f0"
PLAN_FILES = {
    "docs/angle-research/low-cost-payload-algebra-12-12-2026.md": "7d1f8aef38d5e974e9d61b03bc720669269ac75d1de55aaa66dc65c02c54df77",
    "docs/angle-research/angle-next-optimization-path-12-12-2026.md": "37f7907bab314adfe582f882a86cdf53fab6798a58a3dd4ebe38d0ab8818f411",
    "openspec/changes/probe-angle-low-cost-payload-v3/design.md": "438768fce23a85bc2a273d38eb77ea0715e203a58adca6a7d131d3c67314c504",
    "openspec/changes/probe-angle-low-cost-payload-v3/specs/angle-low-cost-payload-v3/spec.md": "b48678b479a9f6bc09b1dfe5f0aa24461cee30aba5aa26d2ddaea8364a9c45ed",
}
REVIEW = Path("docs/evidence/angle-next-path-review-20261212")
SELECTOR_ARCHIVE = Path("docs/evidence/angle-selector-successor-20261212/selector-original.zip")
AUDIT_ARCHIVE = REVIEW / "audit-inputs.zip"
RAW_PINS = {
    AUDIT_ARCHIVE.as_posix(): "b8c48db6152ea0af9805349fa6c329de18855d2b76236a3e5112faab1ce8e57b",
    (REVIEW / "manifest.json").as_posix(): "4387bf754da71e04bbc3778ba29809d2cce5a6f948515055d72f7cda7daa308a",
    SELECTOR_ARCHIVE.as_posix(): "50ad219767c19bf0c52597bef3d42121295896e84cce99b6d9f4b915810f61b0",
    "docs/evidence/angle-base-admission-20261212/base-admission.zip": "4bf2c945dcc051c061c122bf712e1326acbcd515cccbf247e9cfef5d1d1a84a2",
    "docs/evidence/angle-base-zero-20261212/base-zero.zip": "86decd1928bf75afad138d81b41b38b49ceef4b086171c3ea9ecb5a8ffd6eb33",
    "docs/evidence/angle-base-alternate-20261212/base-alternate.zip": "3077e2dd5392a5101b614b5ba6f21132bcfc0849f4a45834a41e6276a9c47ff7",
}


def load_v3_policy(root: Path = ROOT) -> dict:
    policy = trusted_registration(root / POLICY, POLICY_SHA256)
    pinned_inputs(root, PLAN_FILES)
    validate_policy(policy)
    return policy


def allowance(policy: dict) -> Fraction:
    economic = policy["economics"]
    return Fraction(int(economic["allowance_numerator"]), int(economic["allowance_denominator"]))


def validate_policy(policy: dict) -> None:
    physical, economic, initial, later = (
        policy["physical"],
        policy["economics"],
        policy["initial_screen"],
        policy["continuation"],
    )
    controls = physical["address_bits"] + physical["active_word_bits"]
    floors = economic["canonical_decoder_floors"]
    charge = economic["retained_selector_charge"]
    rank = economic["post_selector_rank"]
    limit = (allowance(policy) - economic["wrapper_family_charge"]) // 4
    two_per_drop = charge + 2 * rank
    if (
        policy["schema"] != "angle-low-cost-payload-policy-v3"
        or controls != 106
        or physical["allowed_parity_coordinates"] != controls
        or physical["fixed_target_controls"] != controls - 1
        or physical["selector_wire"] != 22
        or physical["raw_child_wire"] != 7
        or physical["new_raw_q7_use_allowed"]
        or not physical["literal_unitary_inverse_required"]
        or physical["body_grammar"] != ["X", "CX", "CCX"]
        or physical["endpoint_states_per_member"] != 2 * physical["physical_addresses"]
        or physical["work_bits"] != physical["external_clean_work"] + physical["affine_leases"]
        or physical["allocated_width"] != controls + physical["work_bits"] + 1
        or len(floors) != physical["members_per_lane"]
        or economic["wrapper_family_charge"] != 160
        or limit != economic["encoder_sum_ceiling"]
        or limit - sum(floors[1:]) != economic["slot_zero_encoder_ceiling"]
        or economic["slot_zero_body_ceiling"] != 2 * economic["slot_zero_encoder_ceiling"]
        or economic["encoder_excess_family_ceiling"] != limit - sum(floors)
        or charge + rank != economic["post_selector_encoder_floor"]
        or economic["post_selector_remaining_charge_ceiling"]
        != economic["slot_zero_encoder_ceiling"] - charge
        or economic["two_ccx_every_drop_pilot_encoder"] != two_per_drop
        or economic["later_floor_surplus_after_201_pilot"] != limit - two_per_drop - sum(floors[1:])
        or economic["cross_component_ccx_rewriting_allowed"]
        or initial["g1"]["left_anchor_count"] != comb(controls, 2)
        or later["g1_anchor_count"] != controls + comb(controls, 2)
        or initial["g2"]["left_pairs_per_target"] != comb(controls - 1, 2)
        or initial["g2"]["max_systems"] != initial["g2"]["target_window"] * comb(controls - 1, 2)
        or initial["g2"]["variables_per_system"] != 3 * (controls - 1)
        or initial["g2"]["unique_boolean_monomials_before_care_set_dependencies"]
        != initial["g2"]["variables_per_system"] - initial["g2"]["structural_dependencies"]
    ):
        raise ValueError("Frozen ANGLE v3 arithmetic or physical model failed reconciliation")
    for reservation in policy["reservations"].values():
        phases = reservation["phases_seconds"]
        if (
            next(reversed(phases), None) != "closeout"
            or any(type(seconds) is not int or seconds <= 0 for seconds in phases.values())
            or sum(phases.values()) != reservation["total_seconds"]
            or reservation["process_tree_memory_bytes"] != 4 << 30
            or not 0 < reservation["closeout_reserve_bytes"] < reservation["artifact_bytes"]
            or reservation["workers"] != 1
            or reservation["numerical_threads"] != 1
            or reservation["phase_transfer_allowed"] is not False
        ):
            raise ValueError("Invalid ANGLE v3 nontransferable phase limits")
    validate_reservations(
        policy,
        {"capability": 1, "witness_screen": 1, "member": 5, "family_verification": 1},
        exact=True,
    )


def validate_reservations(policy: dict, counts: dict[str, int], *, exact: bool = False) -> dict:
    cap = {"capability": 1, "witness_screen": 1, "member": 5, "family_verification": 1}
    if set(counts) - set(cap) or any(
        type(count) is not int or not 0 <= count <= cap[name] for name, count in counts.items()
    ):
        raise ValueError("Unregistered or overspent ANGLE v3 reservation")
    fields = ("total_seconds", "artifact_bytes", "closeout_reserve_bytes")
    applied = {
        field: sum(policy["reservations"][name][field] * n for name, n in counts.items()) for field in fields
    }
    campaign = policy["campaign_caps"]["original_route"]
    if any(
        applied[field] > campaign[field] or exact and applied[field] != campaign[field] for field in fields
    ):
        raise ValueError("ANGLE v3 aggregate limits differ from the reviewed campaign")
    return applied


def reviewed_sources(root: Path = ROOT) -> dict[str, str]:
    pinned_inputs(root, RAW_PINS)
    with ZipFile(root / AUDIT_ARCHIVE) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        if set(archive.namelist()) != set(manifest) | {"manifest.json"}:
            raise ValueError("Review archive contains a changed member inventory")
        for name, row in manifest.items():
            data = archive.read(name)
            if len(data) != row["bytes"] or hash_bytes(data).hexdigest() != row["sha256"]:
                raise ValueError(f"Changed review input: {name}")
    return RAW_PINS.copy()


def frozen_source(base: str, approved: str, branch: str, root: Path = ROOT) -> dict:
    if base != PLAN_HEAD or revision(root, "merge-base", base, approved) != base:
        raise ValueError("V3 source must start at the actual reviewed post-plan main SHA")
    source = source_record(base, branch, root=root)
    if revision(
        root,
        "diff",
        "--name-only",
        approved,
        source["execution_source_sha"],
        "--",
        "src",
        "tools",
        "tests",
        "configs",
        "contracts",
        "pyproject.toml",
        "uv.lock",
        "LICENSE",
        "NOTICE",
    ):
        raise ValueError("Result checkout changed its approved implementation closure")
    return {**source, "v3_base_sha": base, "v3_implementation_sha": approved}


def prefix_budget(policy: dict, proofs: Sequence[dict]) -> dict:
    economic = policy["economics"]
    floors = economic["canonical_decoder_floors"]
    if len(proofs) != len(floors) or any(
        record.get("slot") != slot
        or record.get("verified") is not True
        or not record.get("prefix_sha256")
        or type(record.get("ccx")) is not int
        or record["ccx"] < 0
        or type(record.get("rank")) is not int
        or not 0 <= record["rank"] <= floor
        for slot, (record, floor) in enumerate(zip(proofs, floors, strict=True))
    ):
        raise ValueError("Five exact independently verified prefix proofs are mandatory")
    if (proofs[0]["ccx"], proofs[0]["rank"]) != (
        economic["retained_selector_charge"],
        economic["post_selector_rank"],
    ):
        raise ValueError("Original slot-zero q22 price or rank differs from the registered control")
    measured = [max(floor, row["ccx"] + row["rank"]) for floor, row in zip(floors, proofs, strict=True)]
    bound = economic["encoder_sum_ceiling"]
    ok = sum(measured) <= bound
    return {
        "schema": "angle-v3-fixed-prefix-budget",
        "status": "admitted" if ok else "fixed_prefix_floor_over_budget",
        "prefixes_sha256": identity(proofs),
        "decoder_floors": floors,
        "fixed_prefix_floors": measured,
        "sum_fixed_prefix_floors": sum(measured),
        "slot_zero_ceiling": min(economic["slot_zero_encoder_ceiling"], bound - sum(measured[1:]))
        if ok
        else None,
    }


def seed_admitted(prefix_ccx: int, block_ccx: int, post_rank: int, ceiling: int) -> bool:
    if any(type(number) is not int or number < 0 for number in (prefix_ccx, block_ccx, post_rank, ceiling)):
        raise ValueError("Invalid ANGLE v3 component ledger")
    return block_ccx in (1, 2) and prefix_ccx + block_ccx + post_rank <= ceiling


def verified_run(path: Path, digest: str, reservation_name: str) -> tuple[dict, dict, dict]:
    run = external(path)
    final = trusted_registration(run / "final.json", digest)
    manifest = trusted_registration(run / "manifest.json", final["manifest_sha256"])
    registration = trusted_registration(run / "registration.json", final["registration_sha256"])
    if (
        final["policy_sha256"] != POLICY_SHA256
        or final["reservation_name"] != reservation_name
        or manifest["registration.json"]["sha256"] != final["registration_sha256"]
        or registration["policy_sha256"] != POLICY_SHA256
    ):
        raise ValueError("V3 prerequisite registration identity changed")
    return final, manifest, registration


def retained(path: Path, inventory: dict, name: str) -> Path:
    pinned_inputs(path, {name: inventory[name]["sha256"]})
    result = path / name
    if result.stat().st_size != inventory[name]["bytes"]:
        raise ValueError(f"V3 retained evidence size differs: {name}")
    return result
