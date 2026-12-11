"""Exact relative labels, checked inconsistency and physical shear replay."""

from dataclasses import dataclass, replace

import pytest

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.relative_selector import (
    DifferentialMatrix,
    RelativeCut,
    _solve,
    differential_matrix,
    physical_cut,
    solve_target,
    verify_component,
    verify_dual,
)
from qcompile.chemistry.writer_composition import Encoding, prepare_slot


def _encoded_selection(raw: int, folded: int) -> int:
    physical = sum((folded >> i & 1) << wire for i, wire in enumerate(FOLDED_SELECTION))
    return physical | (raw & (1 << RAW_CHILD))


def _cut(
    addresses: tuple[int, ...],
    before: tuple[int, ...],
    after: tuple[int, ...],
    *,
    targets: tuple[int, ...] = (12, 13, 14),
) -> RelativeCut:
    states = tuple(
        _encoded_selection(raw, address) | (words[address] << 12)
        for words in (before, after)
        for raw, address in enumerate(addresses)
    )
    return RelativeCut(addresses, states, targets, (), {"fixture": True})


def _positive() -> RelativeCut:
    before = (0, 1, 0, 1)
    after = tuple((before[a] ^ 1 ^ ((a & 1) * (a >> 1))) | ((a & 1) << 1) | ((a >> 1) << 2) for a in range(4))
    return _cut((0, 1, 2, 3) * 33, before, after)


def test_nonconstant_relative_baseline_paid_quadratic_and_aliases() -> None:
    cut = _positive()
    result = solve_target(cut, 12)
    assert result.events
    report = result.record()
    assert report["status"] == "verified_component"
    assert report["matrix_rows"] == 132
    assert report["control_order"] == (*FOLDED_SELECTION, 13, 14)
    assert report["portable_component_cost"] == 1
    assert report["peak_work"] == 0
    assert report["phase_proved"] is True
    assert report["native_verified"] is False
    assert report["complete_body_cost"] is None
    assert (
        verify_component(
            cut, differential_matrix(cut, 12), int(str(report["witness_coefficients"]), 16), result.events
        )["relative_baseline_is_nonconstant"]
        is True
    )
    proof = report["proof"]
    assert isinstance(proof, dict)
    assert proof["forward_endpoint_cases"] == proof["inverse_endpoint_cases"] == 264
    assert proof["prepared_factor_reads_and_repayments"] == 1
    assert cut.planes[RAW_CHILD] != 0


def test_raw_child_alias_omission_changes_cut_binding() -> None:
    cut = _positive()
    states = list(cut.states)
    states[128] ^= 1 << RAW_CHILD
    with pytest.raises(ValueError, match="raw child"):
        replace(cut, states=tuple(states))
    removed = (0, 1, 2, 3) * 32
    retained = replace(
        cut,
        physical_to_folded=removed,
        states=cut.states[:128] + cut.states[132:260],
    )
    assert cut.record()["points_sha256"] != retained.record()["points_sha256"]
    assert differential_matrix(cut, 12).sha256 != differential_matrix(retained, 12).sha256


def test_coincident_row_and_nontrivial_dual_verify_against_original_matrix() -> None:
    cut = _cut((0, 1, 2, 3), (0, 0, 0, 0), (1, 3, 0, 5))
    result = solve_target(cut, 12)
    assert result.events is None
    record = result.record()
    assert record["status"] == "no_solution_in_grammar"
    assert record["dual_verified"] is True
    matrix = differential_matrix(cut, 12)
    verify_dual(matrix, int(str(record["dual_rows"]), 16))
    with pytest.raises(ValueError, match="inconsistency"):
        verify_dual(matrix, 1)

    nontrivial = DifferentialMatrix((13, 14), ((), (0,), (1,)), (0, 0b110, 0b101), 12, 3, 0b100)
    witness, dual, pivots = _solve(nontrivial)
    assert (witness, dual, pivots) == (None, 0b111, (2, 1))
    verify_dual(nontrivial, 0b111)


def test_full_grammar_finds_witness_outside_short_feature_prefix() -> None:
    targets = tuple(range(22, 117))
    last_word, target_word = 1 << (targets[-1] - B128_WORDS[0]), 1 << (targets[0] - B128_WORDS[0])
    cut = _cut((0, 1), (0, 0), (last_word, target_word | last_word), targets=targets)
    matrix = differential_matrix(cut, targets[0])
    assert len(matrix.controls) == 105 and len(matrix.features) == 5566
    truncated = replace(matrix, features=matrix.features[:32], columns=matrix.columns[:32])
    assert _solve(truncated)[0] is None
    result = solve_target(cut, targets[0]).record()
    assert result["status"] == "verified_component"
    assert int(str(result["witness_coefficients"]), 16).bit_length() > 32


def test_target_read_stale_control_and_wrong_witness_fail_exact_replay() -> None:
    cut = _positive()
    matrix = differential_matrix(cut, 12)
    result = solve_target(cut, 12)
    assert result.events
    witness = int(str(result.record()["witness_coefficients"]), 16)
    with pytest.raises(ValueError, match="target-excluded"):
        verify_component(cut, matrix, witness, (*result.events, GateEvent("CX", (12, 13))))
    with pytest.raises(ValueError, match="forward replay"):
        verify_component(cut, matrix, witness, (*result.events, GateEvent("X", (13,))))
    with pytest.raises(ValueError, match="registered full physical differential"):
        verify_component(cut, matrix, 0, result.events)


def test_existing_frame_intake_expands_real_format_and_keeps_all_owned_leases() -> None:
    @dataclass(frozen=True)
    class Fixture:
        folded: tuple[int, ...] = (0, 1)
        physical_to_folded: tuple[int, ...] = (0, 1) * 65
        before: tuple[int, ...] = (0, 0)
        after: tuple[int, ...] = (1 << 10, 1 << 10)

    count = len(B128_WORDS)
    frame = AffineFrame(
        tuple(1 << bit for bit in range(count)),
        (0,) * count,
        (0,) * count,
        len(FOLDED_SELECTION),
        tuple(range(10)),
    )
    prepared = prepare_slot(Fixture(), Encoding(frame))
    cut = physical_cut(prepared)
    assert cut.binding == prepared.binding()
    assert cut.pairs == 130 and len(cut.planes) == 128
    assert len(cut.work) == 21 and not any(cut.planes[wire] for wire in cut.work)
    result = solve_target(cut, 22)
    assert result.events == ()
    assert result.record()["portable_component_cost"] == 0
