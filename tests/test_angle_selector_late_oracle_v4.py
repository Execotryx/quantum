"""Checks the exact late directional kernels and their serialized tape proofs."""

from copy import deepcopy
from dataclasses import replace
from itertools import combinations, product

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.chemistry.endpoint_frames import column_relations
from qcompile.chemistry.relative_selector import RelativeCut
from tools.chem_angle_low_cost_affine_v3 import reduced_two_product_fixture
from tools.chem_angle_selector_late_cut_v4 import LateCut, close_cut
from tools.chem_angle_selector_late_oracle_v4 import LateOracle, _joint_candidate


def _late_cut() -> LateCut:
    states = []
    # All eight physical addresses occur twice to retain the paired alias convention.
    folded = tuple(range(8)) * 2
    for orientation, address in product(range(2), folded):
        a, b, c = (address >> i & 1 for i in range(3))
        s = c ^ (orientation & (1 ^ (a & b)))
        u = orientation & b
        states.append(address | (s << 22) | (u << 23))
    reference = RelativeCut(folded, tuple(states), (22, 23), (), {"fixture": "late-v4"})
    cut, events = close_cut(LateCut.from_reference(reference))
    assert cut.rank == cut.raw_rank == 2 and cut.selector is None and not events
    return cut


def _mask(cut: LateCut, *wires: int) -> int:
    return sum(1 << cut.controls.index(wire) for wire in wires)


def _truth(cut: LateCut, coefficient: int) -> int:
    result = 0
    for i, wire in enumerate(cut.controls):
        if coefficient & (1 << i):
            result ^= cut.planes[wire]
    return result


def _brute_drop(cut: LateCut, lefts: tuple[int, ...], active: tuple[int, ...]) -> bool:
    active_indices = tuple(cut.controls.index(wire) for wire in active)
    rights_order = tuple(
        sum(((p >> i) & 1) << index for i, index in enumerate(active_indices))
        for p in range(1 << len(active))
    )
    candidates = tuple(
        tuple((right, _truth(cut, left) & _truth(cut, right)) for right in rights_order) for left in lefts
    )
    for solution in product(*candidates):
        f = 0
        masks = (*lefts, *(right for right, _ in solution))
        for _, q in solution:
            f ^= q
        f = cut.quotient(cut.difference(f))
        for d in range(1, 1 << len(cut.mutable)):
            wire_mask = sum(1 << cut.controls.index(wire) for i, wire in enumerate(cut.mutable) if d >> i & 1)
            if any((control & wire_mask).bit_count() & 1 for control in masks):
                continue
            columns = tuple(q ^ (f if d >> i & 1 else 0) for i, q in enumerate(cut.columns))
            if column_relations(columns)[0] == cut.rank - 1:
                return True
    return False


def test_optional_selector_is_promoted_after_proved_single_drop() -> None:
    cut = _late_cut()
    charged: list[None] = []
    oracle = LateOracle(cut, lambda: charged.append(None))
    outcome = oracle.query(_mask(cut, FOLDED_SELECTION[0]))
    assert outcome.status == "found"
    result = oracle.realize(outcome)
    assert result.cut.rank == 1 and result.cut.selector == 22
    assert result.cut.planes[22] & cut.pair_mask != 0
    assert result.cut.wire_difference(22) == cut.pair_mask
    assert result.counts["CCX"] == 1 and len(charged) >= 7
    assert oracle.reopen(result.record()).record() == result.record()
    assert oracle.reopen_query(outcome.record()).record() == outcome.record()

    stale = cut.advance((GateEvent("X", (23,)),))
    with pytest.raises(ValueError, match="current support"):
        LateOracle(stale).realize(outcome)

    bad = deepcopy(result.record())
    bad["block_events"].insert(0, ["CX", [RAW_CHILD, 22]])
    with pytest.raises(ValueError, match="Malformed saved directional reduction|parity contract"):
        oracle.reopen(bad)

    assert outcome.witness is not None
    forged = replace(outcome, witness=replace(outcome.witness, rights=(_mask(cut, 22),)))
    with pytest.raises(ValueError, match="homogeneous control"):
        oracle.realize(forged)


def test_projected_kernels_match_exhaustive_full_cut_right_choices() -> None:
    cut = _late_cut()
    active = (*FOLDED_SELECTION[:3], *cut.mutable)
    assert all(cut.planes[wire] == 0 for wire in cut.controls if wire not in active)
    anchors = tuple(_mask(cut, wire) for wire in active) + (_mask(cut, *active[:3]),)
    oracle = LateOracle(cut)
    for left in anchors:
        result = oracle.query(left)
        assert (result.status == "found") == _brute_drop(cut, (left,), active)
        assert oracle.reopen_query(result.record()).record() == result.record()
    for pair in combinations(anchors, 2):
        result = oracle.query(*pair)
        assert (result.status == "found") == _brute_drop(cut, pair, active)


def test_four_nonzero_maps_can_cover_the_entire_kernel() -> None:
    maps = ((1, 0), (0, 2), (1, 1), (0, 3))
    candidate, evidence = _joint_candidate(maps, 2, None)
    assert candidate is None and evidence["survivor_count"] == "0x0"
    assert all(any(columns) for columns in maps)
    assert len(evidence["subset_ranks"]) == 16


def test_subset_counts_and_canonical_recovery_match_brute_force() -> None:
    charges: list[None] = []
    for x, y, z in product(range(4), repeat=3):
        first, second, third = (x, 1), (y, 2), (z, 0)
        maps = (
            first,
            second,
            third,
            tuple(a ^ b ^ c for a, b, c in zip(first, second, third, strict=True)),
        )
        expected = [
            a + 2 * b
            for a, b in product((0, 1), repeat=2)
            if all(((row[0] if a else 0) ^ (row[1] if b else 0)) != 0 for row in maps)
        ]
        candidate, evidence = _joint_candidate(maps, 2, lambda: charges.append(None))
        assert int(evidence["survivor_count"], 16) == len(expected)
        assert candidate == (expected[0] if expected else None)
    assert charges


def test_pair_emits_normalized_global_tape_and_reopens() -> None:
    source, _, anchors = reduced_two_product_fixture()
    cut = LateCut(source.reference, source.planes, source.mutable, source.selector)
    oracle = LateOracle(cut)
    left, second = (_mask(cut, wire) for wire in anchors)
    outcome = oracle.query(left, second)
    assert outcome.status == "found" and outcome.witness is not None
    result = oracle.realize(outcome)
    assert result.cut.rank == cut.rank - 1
    assert result.counts["CCX"] in (1, 2)
    assert result.proof["independent_polar_rank"] == 2 * result.counts["CCX"]
    broken = deepcopy(outcome.record())
    broken["kernel_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="does not match"):
        oracle.reopen_query(broken)
    reopened = oracle.reopen(result.record())
    assert reopened.cut.support_sha256 == result.cut.support_sha256
