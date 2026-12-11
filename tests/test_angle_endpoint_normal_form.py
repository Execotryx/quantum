"""Verify exact paired shears, reversible middle operations and scoped gates."""

from dataclasses import dataclass, replace
from fractions import Fraction

import pytest

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION
from qcompile.chemistry.endpoint_composition import GateEvent, bitplanes
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.endpoint_normal_form import (
    EndpointCut,
    StaticSchedule,
    VectorResidual,
    _evaluate_schedule,
    _paired_system,
    _swapped_planes,
    search_normal_form,
    verify_factorization,
)
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from qcompile.chemistry.writer_composition import Encoding, PreparedSlot, prepare_slot


def _cut(
    *,
    selection: tuple[int, ...],
    words: tuple[int, ...],
    before: tuple[int, ...],
    after: tuple[int, ...],
    work: tuple[int, ...] = (),
) -> EndpointCut:
    addresses = tuple(range(1 << len(selection)))
    assert len(before) == len(after) == len(addresses)
    states = []
    for endpoints in (before, after):
        for address, word in zip(addresses, endpoints, strict=True):
            selection_word = sum((address >> bit & 1) << wire for bit, wire in enumerate(selection))
            physical_word = sum((word >> bit & 1) << wire for bit, wire in enumerate(words))
            states.append(selection_word | physical_word)
    width = max(selection + words + work) + 1
    return EndpointCut(addresses, selection, words, work, tuple(bitplanes(states, width)))


def test_target_free_fit_and_stale_cut_rejection() -> None:
    cut = _cut(selection=(0,), words=(1, 2), before=(0, 0), after=(2, 3))
    shear, fit = _paired_system(cut, 1)
    assert shear is not None
    assert fit["complete_target_free_system"] is True
    assert fit["feature_columns"] == 4  # constant, both available controls, product
    assert shear.compiled.charge == 1
    reduced, encoded = shear.apply(cut)
    assert reduced.rank == 1 and reduced.selector == 2
    assert reduced.replay(tuple(reversed(encoded))) == cut
    with pytest.raises(ValueError, match="stale"):
        shear.apply(reduced)

    forged = replace(shear, compiled=replace(shear.compiled, target=2))
    with pytest.raises(ValueError, match="distinct owned roles"):
        forged.apply(cut)


def test_impossible_target_free_discrepancy_is_reported() -> None:
    cut = _cut(selection=(0,), words=(1,), before=(0, 0), after=(1, 1))
    shear, fit = _paired_system(cut, 1)
    assert shear is None
    assert fit["disposition"] == "inconsistent"
    assert fit["feature_columns"] == 2


def test_product_kernel_moves_can_improve_the_first_gaussian_solution() -> None:
    cut = _cut(
        selection=(0, 1, 2, 3),
        words=(4, 5, 6, 7, 8),
        before=(14, 30, 20, 19, 15, 17, 9, 3, 31, 29, 15, 8, 5, 13, 28, 17),
        after=(29, 27, 16, 19, 24, 20, 31, 31, 0, 26, 13, 29, 19, 18, 0, 3),
    )
    shear, fit = _paired_system(cut, 4)
    assert shear is not None
    reduced, _ = shear.apply(cut)
    assert reduced.difference(4) == 0
    assert fit["first_solution_charge"] == 3
    assert fit["charge"] == 2


def test_stable_dirty_control_is_not_a_clean_lease() -> None:
    cut = _cut(selection=(0,), words=(1, 2), before=(0, 1), after=(2, 3))
    assert cut.stable_control(1)
    with pytest.raises(ValueError, match="stable dirty control"):
        cut.stable_control(1, require_clean=True)


def test_factorization_detects_missing_boolean_diagonal() -> None:
    cubic_triangle = BooleanQuadratic(4, 0, 0, ((0, 1), (0, 2), (1, 2)))
    compiled = compile_correction(cubic_triangle, 3)
    assert compiled.corrected_linear == (1 << 2)
    verify_factorization(compiled)
    with pytest.raises(ValueError, match="diagonal correction"):
        verify_factorization(replace(compiled, corrected_linear=0))


def test_vector_residual_counts_owned_work_and_shared_vector_output() -> None:
    original = _cut(
        selection=(0, 1, 2),
        words=(3, 4),
        work=(5,),
        before=(2, 1, 2, 1, 2, 1, 2, 1),
        after=(2, 1, 2, 1, 2, 1, 2, 2),
    )
    residual = VectorResidual.at_cut(original)
    assert residual.terms == ((7, 3),)
    assert residual.event_count == 5
    assert residual.charge == 3 and residual.peak_work == 1
    tape = residual.emit(original)
    assert original.replay(tape).planes == _swapped_planes(original)


def test_relative_selector_can_have_address_dependent_baseline() -> None:
    cut = _cut(selection=(0,), words=(1, 2), before=(0, 3), after=(1, 2))
    assert cut.planes[1] & cut.row_mask == 0b10
    schedule = StaticSchedule(cut, (), VectorResidual.at_cut(cut))
    assert schedule.record()["canonical_decoder_ceiling_applicable"]
    assert schedule.emit(cut) == (GateEvent("X", (1,)),)


def test_canonical_decoder_cap_does_not_transfer_to_vector_residual() -> None:
    cut = _cut(
        selection=(0, 1),
        words=(2, 3),
        before=(0, 0, 0, 0),
        after=(1, 2, 1, 3),
    )
    encoder = (GateEvent("CCX", (0, 1, 2)),)
    transformed = cut.replay(encoder)
    schedule = StaticSchedule(transformed, encoder, VectorResidual.at_cut(transformed))
    assert schedule.encoder_charge == 1 and schedule.residual.selector is None
    verdict, tape = _evaluate_schedule(cut, schedule, Fraction(20), Fraction(0))
    assert verdict == "complete_writer" and tape is not None
    verdict, tape = _evaluate_schedule(
        cut, schedule, Fraction(schedule.complete_body_charge) - Fraction(1, 1000), None
    )
    assert verdict in {"fixed_prefix_rank_bound", "registered_residual_price"} and tape is None

    canonical = _cut(
        selection=(0, 1),
        words=(2, 3),
        before=(0, 1, 0, 1),
        after=(1, 0, 1, 0),
    )
    transformed = canonical.replay(encoder)
    schedule = StaticSchedule(transformed, encoder, VectorResidual.at_cut(transformed))
    verdict, tape = _evaluate_schedule(canonical, schedule, Fraction(20), Fraction(0))
    assert verdict == "canonical_decoder_ceiling" and tape is None
    with pytest.raises(ValueError, match="unitary encoder"):
        StaticSchedule(transformed, (GateEvent("DEL_AND", (0, 1, 2)),), VectorResidual.at_cut(transformed))


@dataclass(frozen=True)
class _Slot:
    folded: tuple[int, ...]
    physical_to_folded: tuple[int, ...]
    before: tuple[int, ...]
    after: tuple[int, ...]


def _prepared(before: tuple[int, ...], after: tuple[int, ...]) -> PreparedSlot:
    addresses = tuple(range(len(before)))
    size = len(B128_WORDS)
    frame = AffineFrame(
        tuple(1 << index for index in range(size)),
        (0,) * size,
        (0,) * size,
        len(FOLDED_SELECTION),
        tuple(range(2, size)),
    )
    return prepare_slot(_Slot(addresses, addresses * 2, before, after), Encoding(frame))


def test_search_body_and_time_receipts() -> None:
    relative = _prepared((0, 3), (1, 2))
    records: list[dict[str, object]] = []
    good = search_normal_form(
        relative, work=(127,), allowance=Fraction(0), recipe="lexicographic", on_attempt=records.append
    )
    assert good.writer_events == (GateEvent("X", (B128_WORDS[0],)),)
    assert good.record()["stop_reason"] == "first_complete_writer"
    assert len(records) == 1 and records[0]["kind"] == "basis"
    end = search_normal_form(relative, work=(), allowance=0, recipe="lexicographic", deadline=0.0)
    assert end.writer_events is None and end.record()["stop_reason"] == "proposal_time_limit"
    with pytest.raises(ValueError, match="clean writer allocation"):
        search_normal_form(relative, work=(B128_WORDS[0],), allowance=0, recipe="lexicographic")


def test_search_retains_negative_current_cut_traces() -> None:
    prepared = _prepared((0, 0, 0, 0), (0, 2, 0, 3))
    traces: list[dict[str, object]] = []
    outcome = search_normal_form(
        prepared, work=(), allowance=0, recipe="sparse_difference", on_attempt=traces.append
    )
    assert outcome.writer_events is None
    attempts = len(traces) - 1
    assert outcome.record()["attempts"] == attempts
    assert attempts > 0
    assert outcome.record()["encoded_coincident_rows"] == 2
    assert any(trace.get("complete_target_free_system") is True for trace in traces)
