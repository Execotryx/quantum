"""Check directional constructive accounting independently from eligibility."""

from fractions import Fraction

import pytest

from tools.chem_angle_global_witness import VISIT_ORDER, ConstructiveVisit, screen_constructive_counts

ALLOWANCE = Fraction(
    582742458555921292389229649440140519200791684070552548,
    233029415298307618550116011457479067038719762966125,
)


def test_known_slot_rejects_before_other_members() -> None:
    visits = (
        ConstructiveVisit("forward", 0, 1259, 16),
        ConstructiveVisit("return", 0, 1259, 16),
    )
    screen = screen_constructive_counts(visits, ALLOWANCE)
    assert screen["optimistic_charge"] == 2550
    assert screen["outcome"] == "rejected_constructive_completion"
    assert not screen["complete_family"]
    assert not screen["budget_admitted"]


def test_passing_partial_count_remains_inconclusive() -> None:
    result = screen_constructive_counts((ConstructiveVisit("return", 4, 1259, 16),), ALLOWANCE)
    assert result["outcome"] == "inconclusive_incomplete_family"


def test_complete_count_keeps_unequal_directions_and_exact_allowance() -> None:
    visits = tuple(
        ConstructiveVisit(direction, slot, 60 if direction == "forward" else 85, 2, 1)
        for direction, slot in VISIT_ORDER
    )
    assert screen_constructive_counts(visits, Fraction(755))["outcome"] == "not_rejected_by_count"
    result = screen_constructive_counts(visits, Fraction(1509, 2))
    assert result["complete_family"]
    assert result["optimistic_charge"] == 755
    assert result["outcome"] == "rejected_constructive_completion"
    assert result["remaining_room"] == "-1/2"
    assert not result["budget_admitted"]


@pytest.mark.parametrize(
    "visits",
    [
        (ConstructiveVisit("return", 0, 1, 0), ConstructiveVisit("forward", 0, 1, 0)),
        (ConstructiveVisit("forward", 0, 1, 0), ConstructiveVisit("forward", 0, 2, 0)),
        (ConstructiveVisit("forward", 5, 1, 0),),
        (ConstructiveVisit("forward", 0, -1, 0),),
    ],
)
def test_count_rejects_wrong_inventory_or_charge(visits: tuple[ConstructiveVisit, ...]) -> None:
    with pytest.raises(ValueError):
        screen_constructive_counts(visits, ALLOWANCE)
