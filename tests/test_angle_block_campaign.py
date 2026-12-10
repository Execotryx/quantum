"""Focused portable controls for proposal selection and budget accounting."""

from dataclasses import replace

import pytest

from qcompile.chemistry.endpoint_composition import GateTape
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.writer_bounds import WorkspaceAllocation
from qcompile.chemistry.writer_composition import Encoding, prepare_slot, verify_member
from tools import chem_angle_block_campaign as campaign
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_writer_execution import CampaignOutput

LIMITS = {"attempts_per_member": 2, "seconds_per_member": 600, "campaign_wall_seconds": 5400}


def _prepared():
    frame = AffineFrame(tuple(1 << x for x in range(105)), (0,) * 105, (0,) * 105, 11, tuple(range(10)))
    addresses = tuple(range(16))
    slot = PairedSlot(
        addresses,
        addresses,
        (0,) * len(addresses),
        tuple((int(low & 3 == 3) ^ int(low & 12 == 12)) << 10 for low in addresses),
    )
    return prepare_slot(slot, Encoding(frame))


def test_same_allocation_fair_basis_controls_and_exact_reemission(monkeypatch):
    def no_route(_tape: GateTape, _external: tuple[int, ...], _inverse: bool) -> None:
        pass

    monkeypatch.setattr(campaign, "route_b128", no_route)
    prepared = _prepared()
    choices = list(campaign.choices(prepared))
    assert {choice.allocation_key for choice in choices} == {(14, 7), (5, 7), (5, 8)}
    assert len(choices) == 18
    for start in range(0, len(choices), 3):
        identity, first, second = choices[start : start + 3]
        assert identity.row_xor is None
        assert first.row_xor is not None
        block, source, target = first.row_xor
        assert second.row_xor == (block, target, source)
        assert identity.order == first.order == second.order
        assert identity.allocation == first.allocation == second.allocation
    for choice in choices[:3]:
        search_tape, search_ledger = campaign._compose(prepared, choice, details=False)
        final_tape, final_ledger = campaign._compose(prepared, choice, details=True)
        assert campaign._observe(search_tape, choice, search_ledger) == campaign._observe(
            final_tape, choice, final_ledger
        )
        verify_member(final_tape)


def _observation(
    high: int,
    low: int,
    charge: int,
    *,
    row_xor: tuple[int, int, int] | None = None,
    high_preparation: int = 20,
    high_reuses: int = 0,
    products: tuple[int, ...] = (),
) -> campaign.Observation:
    allocation = WorkspaceAllocation(f"{high}-{low}", tuple(range(high)), tuple(range(20, 20 + low)), ())
    return campaign.Observation(
        choice=campaign.Choice(allocation, "mask", int(row_xor is not None), row_xor),
        identity=f"{high}-{low}-{row_xor}",
        complete_charge=charge,
        gates=100,
        stage_counts={},
        high_preparation=high_preparation,
        high_reuses=high_reuses,
        high_recreations=10 - high_reuses,
        used_high_wires=(0, 1, 2, 3),
        used_low_wires=allocation.low,
        maximum_high_live=4,
        recovery_products=products,
        used_recovery_wires=products,
        rank_sum=2,
        emitted_terms={"bilinear": 2},
    )


def test_ablation_requires_same_setup_and_attributable_charged_saving():
    identity = _observation(14, 7, 100)
    use = _observation(14, 8, 92, high_preparation=12, high_reuses=2, products=(27,))
    transform = _observation(14, 8, 88, row_xor=(0, 0, 1), high_preparation=12, high_reuses=2)
    rebalance = _observation(5, 8, 82)
    contrasts = list(campaign.matched_contrasts([identity, use, transform, rebalance]))
    assert len(contrasts) == 2  # The cheaper different high allocation is not the ablation.
    capacity, basis = contrasts
    assert capacity.mechanism == "low_capacity"
    assert capacity.additional_recovery_products == (27,)
    assert capacity.responsive and capacity.complete_charge_saved == 8
    assert basis.mechanism == "basis" and not basis.responsive
    mere_rank = replace(use, complete_charge=101, rank_sum=1)
    change = next(campaign.matched_contrasts([identity, mere_rank]))
    assert change.high_charge_saved == 8 and not change.responsive


def test_cumulative_attempt_cap_and_expired_campaign():
    budget = campaign.CampaignBudget(LIMITS)
    assert budget.begin_attempt("original", 0) == 0
    assert budget.begin_attempt("original", 0) == 1
    assert budget.begin_attempt("original", 1) == 0
    with pytest.raises(campaign.CampaignStop, match="attempt_limit"):
        budget.begin_attempt("original", 0)
    assert budget.started_attempts == {"original/0": 2, "original/1": 1}

    expired = campaign.CampaignBudget({**LIMITS, "campaign_wall_seconds": 0})
    with pytest.raises(campaign.CampaignStop, match="campaign_time_limit"):
        with expired.compute("original", 0):
            pytest.fail("Expired campaign began an evaluation")
    budget.member_seconds["original/0"] = LIMITS["seconds_per_member"]
    with pytest.raises(campaign.CampaignStop, match="member_time_limit"):
        with budget.compute("original", 0):
            pytest.fail("Expired member began an evaluation")


def test_atomic_recording_refuses_next_attempt_without_losing_first(tmp_path):
    records = CampaignOutput(tmp_path / "campaign", limit=1220, final_reserve=1024)
    attempts = {"lane": "original", "member": 0, "attempts": 1}
    campaign._save(records, "saved.json", {"trace": "x" * 95}, **attempts)
    with pytest.raises(campaign.CampaignStop, match="recording_limit"):
        campaign._save(records, "rejected.json", {"trace": "x" * 95}, **attempts)
    result = records.finish({"outcome": "completed"})
    assert result["outcome"] == "budget_limited"
    assert result["recording"]["retained_attempts_by_member"] == {"original/0": 1}
    assert result["recording"]["unretained_attempts_by_member"] == {"original/0": 1}
    assert (records.root / "saved.json").is_file()
    assert not (records.root / "rejected.json").exists()
