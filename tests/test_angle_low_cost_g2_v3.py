"""Reduced checks for the v3 G2 exact target-free grammar and tape verifier."""

from dataclasses import replace
from itertools import islice

import pytest

from qcompile.chemistry.common_recovery import FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.chemistry.endpoint_frames import column_relations
from tools.chem_angle_low_cost_affine_v3 import V3Cut, reduced_cut, reduced_two_product_fixture
from tools.chem_angle_low_cost_g2_v3 import (
    G2Oracle,
    normalize_g2,
    realize_g2,
    solve_g2,
    verify_g2,
    verify_g2_negative,
    verify_g2_plant,
)


def test_exact_two_product_solution_and_canonical_reopen() -> None:
    cut, target, pair = reduced_two_product_fixture()
    eliminations = []
    tracked = cut.tracked(lambda: eliminations.append("rank"))
    oracle = G2Oracle(tracked)
    system = oracle.system(target, *pair)
    result = solve_g2(system, lambda: eliminations.append("solve"))
    assert result.particular is not None
    assert len(result.pivots) < len(system.columns)
    transition = realize_g2(oracle, system, result, lambda: eliminations.append("tape-rank"))
    assert transition.polar_rank == 4
    assert transition.counts["CCX"] == 2
    assert len(eliminations) == 6
    assert transition.input_rank == 2 and transition.output_rank == 1
    assert not transition.cut.wire_difference(target)
    assert target in transition.cut.protected
    assert transition.cut.planes[RAW_CHILD] == tracked.planes[RAW_CHILD]
    assert verify_g2_plant(oracle, transition)["individual_product_differences_outside_useful_span"]
    reopened = verify_g2(oracle, system, transition.record(), transition.events)
    assert reopened.cut.support_sha256 == transition.cut.support_sha256
    with pytest.raises(ValueError, match="global Boolean polynomial"):
        verify_g2(oracle, system, transition.record(), transition.events[:-1])
    with pytest.raises(ValueError, match="wire contract"):
        verify_g2(
            oracle, system, transition.record(), (*transition.events, GateEvent("CX", (RAW_CHILD, target)))
        )
    stale = G2Oracle(tracked.advance((GateEvent("X", (target,)),)))
    with pytest.raises(ValueError, match="actual current support"):
        verify_g2(stale, system, transition.record(), transition.events)


def test_full_dual_and_saved_certificate_reopen() -> None:
    cut, target, _ = reduced_two_product_fixture()
    oracle = G2Oracle(cut)
    system = oracle.system(target, *FOLDED_SELECTION[2:4])
    negative = solve_g2(system)
    assert negative.particular is None and negative.dual
    assert verify_g2_negative(system, negative.record()) == negative
    with pytest.raises(ValueError, match="discrepancy|inconsistency certificate"):
        verify_g2_negative(system, {**negative.record(), "dual_rows": "0x0"})
    with pytest.raises(ValueError, match="differs from"):
        verify_g2_negative(system, {**negative.record(), "rank": 0})


def test_315_formal_columns_and_exact_boolean_dependencies() -> None:
    cut, target, pair = reduced_two_product_fixture()
    reference = replace(cut.reference, targets=tuple(range(22, 117)))
    full_controls = V3Cut(reference, cut.planes, cut.mutable)
    system = G2Oracle(full_controls).system(target, *pair)
    assert len(system.controls) == 105
    assert len(system.columns) == 315
    assert target not in system.controls and RAW_CHILD not in system.controls
    width = len(system.controls)
    first, second = (system.controls.index(wire) for wire in system.left)
    assert system.columns[first] == system.columns[2 * width + first]
    assert system.columns[width + second] == system.columns[2 * width + second]
    assert system.columns[second] == system.columns[width + first]
    formal = (1 << first) | (1 << second)
    formal |= formal << width
    formal |= 1 << (2 * width + first)
    normalized = normalize_g2(system, formal)
    assert normalized.constant == 0 and normalized.linear == 1 << second
    assert not normalized.products
    oracle = G2Oracle(full_controls)
    solution = solve_g2(system)
    transition = realize_g2(oracle, system, solution)
    assert transition.counts["CCX"] == 2 and transition.output_rank == 1


def test_round_robin_order_uses_target_specific_pairs_and_rejects_bad_literals() -> None:
    cut, target, _ = reduced_two_product_fixture()
    oracle = G2Oracle(cut)
    first, second, third = FOLDED_SELECTION[:3]
    assert tuple(islice(oracle.queries(), 4)) == (
        (23, first, second),
        (24, first, second),
        (23, first, third),
        (24, first, third),
    )
    candidate_wires = cut.controls
    for wire in cut.mutable:
        seen = [(left, right) for attempt_target, left, right in oracle.queries() if attempt_target == wire]
        assert len(seen) == len(set(seen)) == (len(candidate_wires) - 1) * (len(candidate_wires) - 2) // 2
        assert all(wire not in pair for pair in seen)
    for left, right in ((first, first), (second, first), (first, target), (first, RAW_CHILD)):
        with pytest.raises(ValueError, match="literal"):
            oracle.system(target, left, right)


def test_target_equality_without_rank_drop_cannot_be_retained() -> None:
    cut, target, _ = reduced_two_product_fixture()
    before = (0,) * 8
    after = tuple(1 | (6 * (raw & 1)) for raw in range(8))
    dependent = reduced_cut(before, after, (22, 23, 24))
    assert dependent.rank == 1 < len(dependent.mutable) and cut.rank == 2
    oracle = G2Oracle(dependent)
    system = oracle.system(target, *FOLDED_SELECTION[:2])
    result = solve_g2(system)
    assert result.particular is not None
    with pytest.raises(ValueError, match="dependent mutable target"):
        realize_g2(oracle, system, result)


def test_two_literal_grammar_is_a_restriction_even_at_polar_rank_two() -> None:
    cut, target, pair = reduced_two_product_fixture()
    system = G2Oracle(cut).system(target, *pair)
    width = len(system.controls)
    edges = {(left, right) for left in range(3) for right in range(3, 6)}
    rows = [0] * width
    for left, right in edges:
        rows[left] ^= 1 << right
        rows[right] ^= 1 << left
    assert column_relations(rows)[0] == 2
    queries = (query for query in G2Oracle(cut).queries() if query[0] == target)
    for _, left, right in queries:
        literals = (system.controls.index(left), system.controls.index(right))
        assert any(all(pivot not in edge for pivot in literals) for edge in edges)
