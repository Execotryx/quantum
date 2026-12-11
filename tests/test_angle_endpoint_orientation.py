"""Verify physical ownership, phase repayment, and endpoint labels."""

import gzip
import json
from dataclasses import replace
from pathlib import Path

import pytest

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION
from qcompile.chemistry.endpoint_cache import check_trace
from qcompile.chemistry.endpoint_composition import GateEvent, bitplanes, gate_counts
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.endpoint_orientation import (
    ACTIVE,
    FACTOR_FILE,
    FACTOR_SHA256,
    FLAG,
    OR_HELPERS,
    WIDTH,
    _archived_quadratic,
    _promised_pairs,
    _verify_encoded_pairs,
    or5_orientation,
    quadratic_orientation,
    verify_factorization,
    verify_or5,
    wrap_orientation_exchange,
)
from qcompile.chemistry.writer_composition import Encoding, PreparedSlot, prepare_slot
from qcompile.io import sha256
from tools.chem_angle_router_workspace import PairedSlot


@pytest.mark.parametrize(("measured", "charge", "branches"), [(False, 7, 0), (True, 4, 512)])
def test_or5_all_inputs_and_phase_branches(measured: bool, charge: int, branches: int) -> None:
    program = or5_orientation(measured=measured)
    observed = verify_or5(program)
    assert gate_counts(program.events)["charged"] == charge
    assert program.record()["per_compute_and_clear"] == 2 * charge
    assert observed["boolean_cases"] == 64
    assert observed["helper_erasure_outcome_cases"] == branches
    assert observed["helper_phase_coefficients_zero"]


def test_or5_rejects_bad_repayment_and_overlapping_owner() -> None:
    program = or5_orientation(measured=True)
    tasks = tuple(
        replace(event, wires=(22, 24, 12)) if event == GateEvent("DEL_AND", (22, 23, 12)) else event
        for event in program.events
    )
    with pytest.raises(ValueError, match="Invalid phase repayment operands"):
        verify_or5(replace(program, events=tasks))
    for owned in (FLAG, *OR_HELPERS):
        with pytest.raises(ValueError, match="retained writer owner"):
            or5_orientation(retained=(owned,))
        with pytest.raises(ValueError, match="writes an owned"):
            wrap_orientation_exchange(program, (GateEvent("X", (owned,)),))
    with pytest.raises(ValueError, match="distinct physical wires"):
        or5_orientation(flag=22)


def test_quadratic_checks_boolean_diagonal_and_restores_parity_anchors() -> None:
    # x0*x1 + x0*x2 + x1*x2 = (x0 + x2)*(x1 + x2) + x2.
    program, compiled = quadratic_orientation(0b1110000, (22, 23, 24))
    assert compiled.corrected_linear == 0b100
    assert compiled.charge == 1
    with pytest.raises(ValueError, match="Boolean diagonal"):
        verify_factorization(replace(compiled, corrected_linear=0))
    states = tuple(((word & 7) << 22) | ((word >> 3) << FLAG) for word in range(16))
    trace = check_trace(program.events, bitplanes(states, WIDTH), 0xFFFF)
    expected = tuple(state ^ (int((word & 7).bit_count() >= 2) << FLAG) for word, state in enumerate(states))
    assert trace.final == tuple(bitplanes(expected, WIDTH))
    with pytest.raises(ValueError, match="retained writer owner"):
        quadratic_orientation(0b1110000, (22, 23, 24), retained=(FLAG,))


def _prepared(*, offset: int = 0, after_word: int = 1 << 10) -> PreparedSlot:
    word_width = len(B128_WORDS)
    frame = AffineFrame(
        tuple(1 << bit for bit in range(word_width)),
        (0,) * word_width,
        tuple(int(index == offset) for index in range(word_width)) if offset else (0,) * word_width,
        len(FOLDED_SELECTION),
        tuple(range(10)),
    )
    return prepare_slot(PairedSlot((0,), (0,) * 129, (0,), (after_word,)), Encoding(frame))


def test_absolute_promise_keeps_alias_and_clears_flag_after_exchange() -> None:
    prepared = _prepared()
    program = or5_orientation(measured=True)
    evidence = _verify_encoded_pairs(program, prepared, _promised_pairs(prepared))
    assert evidence["folded_cases"] == 4
    assert evidence["physical_cases"] == 516
    assert evidence["clear_after_promised_exchange"]
    states = (0, 1 << 7, 1 << 22, (1 << 22) | (1 << 7))
    exact_exchange = wrap_orientation_exchange(program, (GateEvent("X", (22,)),))
    trace = check_trace(exact_exchange, bitplanes(states, WIDTH), 0xF)
    assert trace.final == tuple(bitplanes(tuple(state ^ (1 << 22) for state in states), WIDTH))


def test_absolute_promise_rejects_offset_coincidence_and_wrong_classifier() -> None:
    with pytest.raises(ValueError, match="address-affine offset premise changed"):
        _promised_pairs(_prepared(offset=10))
    with pytest.raises(ValueError, match="coincident endpoint rows"):
        _promised_pairs(_prepared(after_word=0))
    prepared = _prepared(after_word=1 << 16)
    with pytest.raises(ValueError, match="failed g"):
        _verify_encoded_pairs(or5_orientation(), prepared, _promised_pairs(prepared))


def test_archived_quadratic_factors_match_every_retained_polynomial() -> None:
    review = Path(__file__).resolve().parents[1] / "docs/evidence/angle-endpoint-budget-review-20261211"
    factor_path = review / FACTOR_FILE
    assert sha256(factor_path) == FACTOR_SHA256
    with gzip.open(factor_path, "rt", encoding="utf-8") as file:
        certificates = json.load(file)["absolute_quadratic_certificates"]
    rows = json.loads((review / "investigator-results.json").read_bytes())["results"]
    witnesses = {(row["lane"], row["slot"]): row for row in rows}
    for certificate in certificates:
        row = witnesses[certificate["lane"], certificate["slot"]]
        _, compiled = quadratic_orientation(int(row["absolute_quadratic_coefficient_mask"], 16), ACTIVE)
        archived = _archived_quadratic(certificate, compiled)
        assert gate_counts(archived.events)["charged"] == (13 if certificate["slot"] == 0 else 30)
        with pytest.raises(ValueError, match="Boolean diagonal"):
            wrong_diagonal = hex(int(certificate["linear_mask"], 16) ^ 1)
            _archived_quadratic({**certificate, "linear_mask": wrong_diagonal}, compiled)
