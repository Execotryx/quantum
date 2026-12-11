from copy import deepcopy
from pathlib import Path

import pytest

from tools.chem_angle_successor_contract import (
    allowance,
    canonical_prefix_admitted,
    family_gate,
    load_policy,
    pilot_gate,
    static_body,
    tape_rows,
    validate_budget_arithmetic,
    validate_reservations,
)


def test_policy_reconciles_exact_caps_and_detects_drift() -> None:
    policy = load_policy()
    assert 2500 < allowance(policy) < 2501
    modified = deepcopy(policy)
    modified["economics"]["canonical"]["slot_zero_encoder_ceiling"] = 405
    with pytest.raises(ValueError, match="family ledger"):
        validate_budget_arithmetic(modified)
    modified = deepcopy(policy)
    modified["reservations"]["base_member"]["phases_seconds"]["verification"] -= 1
    with pytest.raises(ValueError, match="reservation"):
        validate_budget_arithmetic(modified)


def test_missing_or_changed_reviewed_text_fails_closed(tmp_path: Path) -> None:
    with pytest.raises((ValueError, OSError)):
        load_policy(tmp_path)


def test_canonical_and_general_pilots_admit_separate_prices() -> None:
    policy = load_policy()
    assert pilot_gate(policy, "selector", encoder=225, body=450, premises=True)["family_entry"]
    assert (
        pilot_gate(policy, "selector", encoder=226, body=452, premises=True)["status"]
        == "complete_over_budget"
    )
    assert pilot_gate(policy, "base", body=810, premises=True, matched_arms=True)["family_entry"]
    assert (
        pilot_gate(policy, "base", body=811, premises=True, matched_arms=True)["status"]
        == "complete_over_budget"
    )
    assert pilot_gate(policy, "base", body=1, premises=True)["status"] == "blocked_incomplete_matched_pair"
    assert pilot_gate(policy, "selector", body=None, premises=False)["status"] == "gate_inapplicable"
    with pytest.raises(ValueError, match="twice"):
        pilot_gate(policy, "selector", encoder=225, body=449, premises=True)


def test_prefix_and_family_cannot_transfer_rank_or_missing_prices() -> None:
    policy = load_policy()
    assert canonical_prefix_admitted(13, 94, 225, restored=True, append_only=True)
    assert not canonical_prefix_admitted(133, 93, 225, restored=True, append_only=True)
    with pytest.raises(ValueError, match="gate_inapplicable"):
        canonical_prefix_admitted(13, 94, 225, restored=True, append_only=False)
    assert family_gate(policy, "selector", [225, 90, 90, 90, 90], premises=True, composition_verified=True)[
        "family_admitted"
    ]
    assert not family_gate(
        policy, "selector", [226, 90, 90, 90, 90], premises=True, composition_verified=True
    )["cost_within_allowance"]
    assert (
        family_gate(policy, "base", [680, 90, None, 90, 90], premises=True, composition_verified=False)[
            "complete_family_charge"
        ]
        is None
    )


def test_reservations_count_the_pilot_once_and_reject_extra_attempts() -> None:
    policy = load_policy()
    assert (
        validate_reservations(policy, "selector", {"selector_member": 5, "family_verification": 1})[
            "total_seconds"
        ]
        == 18720
    )
    assert (
        validate_reservations(
            policy, "base", {"base_admission": 1, "base_member": 6, "family_verification": 1}
        )["total_seconds"]
        == 23340
    )
    with pytest.raises(ValueError, match="overspent"):
        validate_reservations(policy, "base", {"base_member": 7})


def test_static_tape_parser_rejects_measurement_alias_and_q7() -> None:
    rows = [["CX", [3, 22]], ["CCX", [10, 12, 24]]]
    assert tape_rows(static_body(rows)) == rows
    for row in [["CCX", [3, 7, 24]], ["CCX", [3, 3, 24]], ["HMR", [24]], ["X", [True]]]:
        with pytest.raises(ValueError, match="Invalid static"):
            static_body([row])
