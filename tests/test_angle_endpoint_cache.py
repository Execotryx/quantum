"""Check protected endpoint support, cache costs, and measurement-phase identities."""

import time
from math import sqrt

import pytest

from qcompile.chemistry.endpoint_cache import (
    Predicate,
    check_trace,
    lower_stable_cache,
    orientation_screen,
    require_erasure_phase,
    stable_predicates,
)
from qcompile.chemistry.endpoint_composition import GateTape, bitplanes, gate_counts


def _writer(repeats: int) -> GateTape:
    tape = GateTape()
    for _ in range(repeats):
        tape.init_and(0, 1, 2)
        tape.cx(2, 3)
        tape.del_and(0, 1, 2)
    return tape


def test_stable_product_cache_prices_preparation_and_removes_only_owned_pairs() -> None:
    # Both values of the dirty output are in the support.
    entry = bitplanes(tuple(address | (dirty << 3) for dirty in range(2) for address in range(4)), 5)
    ones = 0xFF
    tape = _writer(3)
    reference = check_trace(tape.events, entry, ones)
    predicates = stable_predicates(entry, reference.final, ones, (0, 1), (3,), deadline=time.monotonic() + 1)
    uncached = lower_stable_cache(tuple(tape.events), entry, ones, (2, 4), predicates.predicates, 0)
    cached = lower_stable_cache(tuple(tape.events), entry, ones, (2, 4), predicates.predicates, 1)
    assert uncached.events == tuple(tape.events)
    assert gate_counts(cached.events)["charged"] == 1
    assert cached.charge_saved == 2
    assert cached.cache_charge == 1
    assert cached.replaced_products == 3
    assert cached.peak_clean_work == 1
    assert cached.lifetimes[0]["wire"] == 4
    assert cached.lifetimes[0]["last_consumer"] < cached.lifetimes[0]["repay"][0]
    assert check_trace(cached.events, entry, ones).final == reference.final


def test_repayment_requires_the_actual_current_factor_product() -> None:
    tape = GateTape()
    tape.init_and(0, 1, 2)
    tape.x(0)
    tape.del_and(0, 1, 2)
    with pytest.raises(ValueError, match="Invalid phase repayment operands"):
        check_trace(tape.events, bitplanes(tuple(range(4)), 3), 0xF)


def test_wrong_endpoint_predicate_and_dirty_lease_fail_closed() -> None:
    tape = _writer(3)
    entry = bitplanes(tuple(range(4)), 5)
    with pytest.raises(ValueError, match="same endpoint truth"):
        lower_stable_cache(tuple(tape.events), entry, 0xF, (2, 4), (Predicate(((3,),), 8),), 1)
    entry[4] = 0xF
    with pytest.raises(ValueError, match="idle clean wires"):
        lower_stable_cache(tuple(tape.events), entry, 0xF, (2, 4), (), 1)


def test_affine_orientation_maps_coincident_words_consistently() -> None:
    # In the upper address half the two words coincide, so orientation is zero on both visits.
    entry = bitplanes((0b10, 0b01, 0b00, 0b01), 2)
    exit = bitplanes((0b00, 0b01, 0b10, 0b01), 2)
    result = orientation_screen(entry, exit, 0b1111, (0,), (1,))
    assert result["orientation_proved"]
    assert result["terms"] == ((1,),)
    assert result["offset_before"] == "0x1"
    assert result["noncoincidence"] == "0x1"


def test_fixed_quadratic_can_complete_an_unsolved_affine_orientation() -> None:
    # Nonzero word differences 01, 10 and 11 make an affine orientation
    # inconsistent. Here the conjunction flips on only the third pair.
    entry = bitplanes((0, 0, 0, 1, 2, 3), 2)
    exit = bitplanes((1, 2, 3, 0, 0, 0), 2)
    result = orientation_screen(entry, exit, 0x3F, (), (0, 1))
    assert result["orientation_proved"]
    assert not result["affine_witness"]
    assert result["quadratic_forms"] == 1


def test_failed_orientation_stays_within_the_declared_feature_grammar() -> None:
    entry = bitplanes((0, 1, 2, 1, 2, 0), 2)
    exit = bitplanes((1, 2, 0, 0, 1, 2), 2)
    result = orientation_screen(entry, exit, 0x3F, (), (0, 1))
    assert result["outcome"] == "no_orientation_witness"
    assert not result["orientation_proved"]
    assert result["quadratic_attempts"] == 1


def test_orientation_rejects_misaligned_return_support() -> None:
    entry = bitplanes((0b10, 0b01, 0b00, 0b01), 2)
    with pytest.raises(ValueError, match="disagree between visits"):
        orientation_screen(entry, entry, 0b1111, (0,), (1,))


def test_erasure_phase_cancels_every_outcome_on_entangled_spectator() -> None:
    # The two basis inputs are tagged by orthogonal spectator values. Opposite
    # signs in a branch genuinely change their coherent relative phase.
    known_words = (0b01, 0b10)
    wrong_repair = (0b01, 0b00)
    require_erasure_phase(known_words, known_words)
    with pytest.raises(ValueError, match="outcome-dependent phase"):
        require_erasure_phase(known_words, wrong_repair)
    expected_amplitude = 1 / (2 * sqrt(2))
    for outcome in range(4):
        actual = tuple(
            (-1) ** ((outcome & (word ^ fix)).bit_count() % 2) * expected_amplitude
            for word, fix in zip(known_words, known_words, strict=True)
        )
        assert actual == (expected_amplitude, expected_amplitude)
    assert ((0b10 & (known_words[1] ^ wrong_repair[1])).bit_count() % 2) == 1
