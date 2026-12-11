"""Reduced exact fixtures for goal-aware selector synthesis and proof gates."""

from dataclasses import replace
from pathlib import Path

import pytest

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.relative_selector import RelativeCut, differential_matrix, physical_cut, verify_dual
from qcompile.chemistry.writer_composition import Encoding, PreparedSlot, prepare_slot
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_selector_successor import (
    PackedCut,
    SelectorResourceLimit,
    _discard,
    _search,
    eliminate,
    goal_system,
    historical_selector,
    realize,
    verify_body,
    verify_historical_controls,
)
from tools.chem_angle_successor_contract import tape_rows


def _policy(features: int = 79) -> dict:
    return {
        "target_window": 8,
        "beam_width": 2,
        "max_payload_layers": 94,
        "max_total_matrices_per_member": 1441,
        "max_polynomial_candidates_per_member": 4321,
        "complete_body_event_cap": 250000,
        "features_per_matrix": features,
    }


def _paired_inputs(*, insoluble: bool = False) -> PairedSlot:
    folded = (0, 1, 2, 3)
    before = tuple(((address >> 1) & 1) << 10 for address in folded)
    after = []
    for address, word in zip(folded, before, strict=True):
        diff23 = int(address == 3) if insoluble else (address & 1)
        diff24 = 1 if insoluble else (address & 1)
        after.append(word ^ (1 << 10) ^ (diff23 << 11) ^ (diff24 << 12))
    return PairedSlot(folded, folded * 33, before, tuple(after))


def _cut(*, insoluble: bool = False) -> RelativeCut:
    slot = _paired_inputs(insoluble=insoluble)
    states = []
    for endpoint in (slot.before, slot.after):
        for raw, address in enumerate(slot.physical_to_folded):
            selection = sum((address >> bit & 1) << wire for bit, wire in enumerate(FOLDED_SELECTION))
            states.append(selection | (raw & (1 << RAW_CHILD)) | (endpoint[address] << 12))
    return RelativeCut(slot.physical_to_folded, tuple(states), (22, 23, 24), (), {"reduced": True})


def _prepared() -> PreparedSlot:
    width = len(B128_WORDS)
    frame = AffineFrame(
        tuple(1 << wire for wire in range(width)),
        (0,) * width,
        (0,) * width,
        len(FOLDED_SELECTION),
        tuple(range(10)),
    )
    return prepare_slot(_paired_inputs(), Encoding(frame))


def test_target_filter_matches_legacy_and_full_aliased_goal_zero() -> None:
    base = _cut()
    cut = PackedCut(base, base.planes)
    one = goal_system(cut, 22, 1)
    old = differential_matrix(base, 22)
    assert one.matrix == old and one.matrix.sha256 == old.sha256
    assert one.sha256 != old.sha256
    zero = goal_system(cut, 23, 0)
    assert len(zero.matrix.columns) == 1 + 13 + 13 * 12 // 2 == 92
    assert 23 not in zero.matrix.controls and RAW_CHILD not in zero.matrix.controls
    result = eliminate(zero, variants=True)
    assert result.particular is not None and len(result.pivots) < zero.matrix.rows
    assert len(result.kernels) == 2
    assert result.directions[0] == (0, "affine_only")
    assert result.kernels[0] >> 14 and result.kernels[1] >> 14
    assert result.kernels[0] >> 14 != result.kernels[1] >> 14
    assert tuple(sorted(result.directions)) == result.directions
    component = realize(cut, zero, result.particular, (22,))
    assert component.cut.wire_difference(23) == 0
    assert component.cut.wire_difference(22) == base.pair_mask
    assert component.cut.planes[RAW_CHILD] == cut.planes[RAW_CHILD]
    reduced = replace(
        base, physical_to_folded=base.physical_to_folded[:-4], states=base.states[:128] + base.states[132:260]
    )
    assert goal_system(PackedCut(reduced, reduced.planes), 23, 0).sha256 != zero.sha256


def test_wrong_goal_stale_controls_and_protected_boundary_are_rejected() -> None:
    base = _cut()
    cut = PackedCut(base, base.planes)
    payload = goal_system(cut, 23, 0)
    wrong_goal = eliminate(goal_system(cut, 23, 1), variants=False).particular
    assert wrong_goal is not None
    with pytest.raises(ValueError, match="coefficients"):
        realize(cut, payload, wrong_goal, (22,))
    fit = eliminate(payload, variants=False).particular
    assert fit is not None
    component = realize(cut, payload, fit, (22,))
    with pytest.raises(ValueError, match="Stale"):
        realize(component.cut, payload, fit, (22,))
    with pytest.raises(ValueError, match="target a protected"):
        realize(cut, payload, fit, (22, 23))
    with pytest.raises(ValueError, match="invariant changed"):
        realize(cut, payload, fit, (22, 24))
    with pytest.raises(ValueError, match="net shear target"):
        goal_system(cut, RAW_CHILD, 0)


def test_checked_inconsistency_and_registered_window_are_distinct() -> None:
    base = _cut(insoluble=True)
    cut = PackedCut(base, base.planes)
    system = goal_system(cut, 23, 0)
    failed = eliminate(system, variants=True)
    assert failed.particular is None and failed.dual
    verify_dual(system.matrix, failed.dual)
    with pytest.raises(ValueError, match="inconsistency"):
        verify_dual(system.matrix, 0)
    assert eliminate(goal_system(cut, 24, 0), variants=False).particular is not None
    report = _search(base, {**_policy(92), "target_window": 1}, 225, None, _discard).record()
    assert report["status"] == "registered_search_exhausted"
    assert report["matrix_systems"] == 2 and report["inconsistent_systems"] == 1
    assert report["complete_body_cost"] is None


def test_reduced_complete_static_body_and_literal_inverse() -> None:
    prepared = _prepared()
    observations: dict[str, dict] = {}
    found = _search(physical_cut(prepared), _policy(5566), 225, None, observations.__setitem__)
    assert found.record()["status"] == "complete_encoder"
    assert found.record()["depth"] == 2 and found.record()["remaining_rank"] == 0
    assert found.encoder is not None
    body = found.body()
    proof = verify_body(prepared, found.encoder, tape_rows(body))
    assert proof["encoder_cost"] == 1 and proof["complete_body_cost"] == 2
    assert proof["endpoint_cases"] == proof["inverse_endpoint_cases"] == 264
    assert proof["relative_baseline_is_nonconstant"] is True
    assert observations["accepted/layer-002/state-0.json"]["component"]["restored_parity_blocks"] == 1
    with pytest.raises(ValueError, match="literal encoder/decoder"):
        verify_body(prepared, found.encoder, tape_rows((*body[:-1], GateEvent("X", (23,)))))
    with pytest.raises(ValueError, match="invariant payload"):
        verify_body(prepared, (), [["X", [22]]])


def test_scope_limits_retain_no_unverified_cost() -> None:
    base = _cut()
    policy = _policy(92)
    with pytest.raises(SelectorResourceLimit, match="matrix"):
        _search(base, {**policy, "max_total_matrices_per_member": 1}, 225, None, _discard)
    with pytest.raises(SelectorResourceLimit, match="polynomial"):
        _search(base, {**policy, "max_polynomial_candidates_per_member": 1}, 225, None, _discard)
    censored = _search(base, {**policy, "complete_body_event_cap": 1}, 225, None, _discard)
    assert censored.record()["status"] == "resource_censored"
    assert censored.record()["complete_body_cost"] is None
    with pytest.raises(ValueError, match="no complete body"):
        censored.body()
    blocked = _search(base, policy, 0, None, _discard)
    assert blocked.record()["status"] == "prefix_budget_exhausted"


def test_historical_stale_compositions_and_lone_flip_remain_negative() -> None:
    root = Path(__file__).resolve().parents[1]
    pin = historical_selector(root)
    assert len(pin.events) == 2125
    observations = verify_historical_controls(root)
    assert len(observations["stale_ordered_compositions"]) == 12
    assert set(observations["selector_only_failed_endpoint_rows"].values()) == {4760}
