"""Synthetic controls for exact centered global ANGLE decompositions."""

from dataclasses import replace

import pytest

from qcompile.chemistry.global_tensor_writer import (
    ZERO_SLICES,
    GlobalTensor,
    GlobalTerm,
    complete_tensor,
    crossed_blocks,
    probe_shared_dyad,
    reconstruct_words,
    verify_shared_dyad,
)
from qcompile.chemistry.writer_tensor_bounds import TensorInputs
from qcompile.io import identity


def _input(terms: tuple[tuple[int, int, int], ...]) -> TensorInputs:
    words = []
    for high in range(32):
        for low in range(64):
            word = 0
            for mask, truth, direction in terms:
                if low & mask == mask and truth >> high & 1:
                    word ^= direction
            words.append(word)
    return TensorInputs(tuple(words), (12, 13), identity("synthetic affine map"))


def test_centering_keeps_pure_terms_and_repeated_off_domain_residual_slices():
    source = _input(((0, 0b1111, 2), (1, 0b101, 1)))
    tensor = GlobalTensor.from_input(source)
    assert tensor.pure_high[:5] == (2, 2, 2, 2, 0)
    assert tensor.pure_low[0] == 1
    assert len(set(tensor.slices[20:32])) == 1
    assert tensor.slices[20][0] == 1
    plain = complete_tensor(tensor, "independent_slices")
    shared = complete_tensor(tensor, "coalesced_slices")
    assert plain.mixed_terms == 30
    assert shared.mixed_terms == 1
    assert plain.sha256 != shared.sha256
    assert reconstruct_words(tensor, slices=ZERO_SLICES, terms=shared.terms) == source.words
    for missing in (
        replace(tensor, pure_low=(0,) * 63),
        replace(tensor, pure_high=(0,) * 32),
    ):
        with pytest.raises(ValueError, match="all source words"):
            complete_tensor(missing, "coalesced_slices")
    with pytest.raises(ValueError, match="zero extension"):
        GlobalTensor.from_input(replace(source, words=(*source.words[:-1], 1)))


def test_canonical_recipe_has_its_own_exact_shared_factors_and_identity():
    # Slices 1 and 3 differ but both contain the factor on monomial 1/direction 1.
    tensor = GlobalTensor.from_input(_input(((1, 0b1010, 1), (2, 0b0010, 2))))
    plain = complete_tensor(tensor, "independent_slices")
    coalesced = complete_tensor(tensor, "coalesced_slices")
    canonical = complete_tensor(tensor, "canonical_triples")
    assert (plain.mixed_terms, coalesced.mixed_terms, canonical.mixed_terms) == (3, 3, 2)
    assert len({plain.sha256, coalesced.sha256, canonical.sha256}) == 3
    assert GlobalTerm(1, 0b1010, 1) in canonical.terms
    with pytest.raises(ValueError, match="centered global mixed term"):
        GlobalTerm(1, 0b0011, 1)


def test_first_cross_block_dyad_is_exact_and_row_representation_is_nonunique():
    tensor = GlobalTensor.from_input(_input(tuple((m, 0b1010, 3) for m in range(1, 10))))
    seen = []
    started = []
    result = probe_shared_dyad(tensor, record_attempt=seen.append, begin_attempt=started.append)
    assert result.pairs_examined == result.directions_examined == result.attempts == 1
    assert result.disposition == seen[0]["outcome"] == "first_verified_witness"
    assert len(started) == len(seen) == 1
    witness = result.witness
    assert witness is not None
    assert witness.banks == (1, 3)
    assert witness.term.low_masks == tuple(range(1, 10))
    assert all(blocks == (0, 1) for blocks in crossed_blocks(tensor, witness.term).values())
    assert verify_shared_dyad(tensor, witness) == ZERO_SLICES
    a, b = witness.slice_evidence
    alternate = replace(witness, slice_evidence=(replace(a, row_coordinates=a.row_coordinates ^ 3), b))
    assert alternate != witness
    assert verify_shared_dyad(tensor, alternate) == ZERO_SLICES
    assert complete_tensor(tensor, "coalesced_slices", witness).mixed_terms == 1
    for invalid in (
        replace(witness, slice_evidence=(replace(a, row_coordinates=0), b)),
        replace(witness, slice_evidence=(replace(a, column_coordinates=0), b)),
    ):
        with pytest.raises(ValueError, match="membership or its scalar"):
            verify_shared_dyad(tensor, invalid)
    with pytest.raises(ValueError, match="does not bind"):
        verify_shared_dyad(tensor, replace(witness, tensor_sha256=identity("different tensor")))


def test_probe_exhaustion_accounts_for_non_crossing_witness_attempt():
    tensor = GlobalTensor.from_input(_input(((1, 0b1010, 1),)))
    seen = []
    result = probe_shared_dyad(tensor, record_attempt=seen.append)
    assert result.witness is None
    assert result.disposition == "heuristic_probe_exhausted"
    assert result.pairs_examined == 32
    assert result.attempts == len(seen) == 1
    assert seen[0]["outcome"] == "does_not_cross_all_frozen_partitions"
