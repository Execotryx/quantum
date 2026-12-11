"""Verify exact predecessor inputs and scoped endpoint exclusion predicates."""

from fractions import Fraction
from pathlib import Path

import pytest

from tools.chem_angle_endpoint_budget_intake import (
    BOUND_PREMISES,
    FIXTURES,
    ROOT,
    STATIC_BASE,
    _bounds,
    applicable_bounds,
    prepared_lanes,
    quotient_rank,
    recover_intake,
    verify_review,
)


def test_frozen_review_binds_all_predecessor_bytes() -> None:
    record = verify_review()
    assert set(record["fixture_bindings"]) == set(FIXTURES)
    assert record["audit_verified_entries"] == 17
    assert record["predecessor_verified_entries"] == 68
    assert record["predecessor_selected_charges"] == {"original": 1245, "completed": 1245}
    assert record["expected_interval_diversity"] == {"original": [3] * 5, "completed": [3] * 5}
    assert Fraction(record["exact_family_allowance"]) < Fraction("2500.725")


def test_exact_recovery_and_prepared_aliases(tmp_path: Path) -> None:
    first = recover_intake(ROOT, tmp_path)
    assert {path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file()} == set(
        FIXTURES
    )
    assert recover_intake(ROOT, tmp_path) == first
    prepared = prepared_lanes(tmp_path)
    assert set(prepared) == {"original", "completed"}
    for members in prepared.values():
        assert len(members) == 5
        assert all(len(member.active) == 95 for member in members)
        assert all(len(member.slot.physical_to_folded) == 2380 for member in members)
    changed = tmp_path / FIXTURES[-1]
    changed.write_bytes(b"edited")
    with pytest.raises(ValueError, match="payload bytes"):
        recover_intake(ROOT, tmp_path)
    assert changed.read_bytes() == b"edited"


def test_fanout_scope_requires_retained_inventory_and_fixed_accounting() -> None:
    scope = STATIC_BASE | {"same_required_endpoint_deltas"}
    assert applicable_bounds(scope) == ("static_endpoint_delta",)
    assert applicable_bounds(scope | {"materializes_all_reviewed_fanout_functions"}) == (
        "old_exposed_fanout",
        "static_endpoint_delta",
    )
    assert not applicable_bounds(scope - {"static_scalar"} | {"conditional_mean"})
    assert not applicable_bounds(scope - {"disjoint_fixed_wrappers"} | {"fused_wrapper"})
    assert applicable_bounds(BOUND_PREMISES["canonical_decoder"]) == (
        "static_endpoint_delta",
        "canonical_decoder",
    )


def test_difference_rank_and_floor_arithmetic() -> None:
    assert quotient_rank((0b1111, 0b1100), (0b0011, 0b1010)) == 1
    rows = [
        {
            "body_charge": 1231,
            "wrapper_charge": 16,
            "interval_count": 5,
            "physical_fanout_rank": rank,
            "physical_delta_rank": delta,
            "difference_rank_mod_constant": delta,
        }
        for rank, delta in zip((1216, 1211, 1211, 1211, 1211), (95, 90, 90, 90, 90), strict=True)
    ]
    report = _bounds(rows, Fraction("2500.724"))
    assert report["old_combined"] == 12_470
    assert report["old_ideal_free_cache_floor"] == 12_420
    assert report["old_exposed_fanout_floor"] == 12_280
    assert report["general_static_scalar_floor"] == 1_070
    assert report["general_static_slot_zero_ceiling"] == 810
    assert report["canonical_literal_inverse_floor"] == 1_980
    assert report["canonical_literal_inverse_decoder_sum_ceiling"] == 585
    assert report["canonical_literal_inverse_slot_zero_decoder_ceiling"] == 225
    assert not report["passing_bound_establishes_candidate"]
