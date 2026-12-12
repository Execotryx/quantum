"""V4 exact matched gate and conditional pilot budget regression."""

import pytest

from tools.chem_angle_selector_late_contract_v4 import cell_comparison, load_policy


def _cell(slot: int, arm: str, drops: int, paid_after_intake: int) -> dict:
    raw = 95 if slot == 0 else 90
    initial_rank = raw - int(arm == "q22")
    initial_paid = 13 if arm == "q22" else 0
    rank, paid = initial_rank - drops, initial_paid + paid_after_intake
    return {
        "slot": slot,
        "arm": arm,
        "status": "depth_reached" if drops == 8 else "exhausted",
        "initial_rank": initial_rank,
        "initial_paid": initial_paid,
        "rank": rank,
        "paid": paid,
        "drops": drops,
        "progress": [{"rank": initial_rank, "paid": initial_paid}, {"rank": rank, "paid": paid}],
    }


def _matched() -> list[dict]:
    return [_cell(0, "late", 8, 10), _cell(0, "q22", 8, 8), _cell(1, "late", 8, 10), _cell(1, "q22", 8, 8)]


def test_matched_gate_uses_slot_one_prefix_in_pilot_ceiling() -> None:
    result = cell_comparison(_matched(), load_policy())
    assert result["admitted"]
    assert result["combined_late_excess"] == 4
    assert result["floors"] == [95, 92, 90, 90, 90]
    assert result["slot_zero_ceiling"] == 223


@pytest.mark.parametrize("replacement", [_cell(1, "late", 8, 11), _cell(1, "late", 7, 7)])
def test_matched_gate_stops_for_excess_or_insufficient_coverage(replacement: dict) -> None:
    cells = _matched()
    cells[2] = replacement
    result = cell_comparison(cells, load_policy())
    assert not result["admitted"]
    assert result["slot_zero_ceiling"] is None


def test_matched_gate_rejects_wrong_order_and_false_prefix_ledger() -> None:
    cells = _matched()
    with pytest.raises(ValueError, match="registered order"):
        cell_comparison(list(reversed(cells)), load_policy())
    cells[0]["paid"] = 7
    with pytest.raises(ValueError, match="inconsistent"):
        cell_comparison(cells, load_policy())
