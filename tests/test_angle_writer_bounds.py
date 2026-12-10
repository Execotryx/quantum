from dataclasses import replace
from fractions import Fraction

import pytest

from qcompile.chemistry.common_recovery import B128_WORDS, RAW_CHILD
from qcompile.chemistry.writer_bounds import (
    CODED_CACHE,
    FOLDED_SIZE,
    NONLINEAR_LOW_MASKS,
    FirstCreation,
    MemberPremises,
    directional_writer_bound,
    legal_projected_ranks,
    workspace_allocations,
)

TABLE = "a" * 64
MAP = "b" * 64
OVERHEAD = "c" * 64
OUT = B128_WORDS[:20]
HELD_ALLOWANCE = Fraction(
    "582742458555921292389229649440140519200791684070552548/"
    "233029415298307618550116011457479067038719762966125"
)


def _small_transition() -> dict[int, int]:
    return {
        addr: (
            (int((addr & 3) == 3))
            ^ (2 if addr >> 6 in (1, 2) and addr & 3 == 3 else 0)
            ^ (4 if addr >> 6 == 19 and addr & 3 == 3 else 0)
            ^ (8 if addr >> 6 == 18 and addr & 12 == 12 else 0)
        )
        for addr in range(FOLDED_SIZE)
    }


def _ranks(delta: dict[int, int]):
    return legal_projected_ranks(delta, table_sha256=TABLE, map_sha256=MAP, output_wires=OUT)


def test_legal_rows_subtract_pure_low_and_only_use_known_partial_subset_rows():
    delta = _small_transition()
    ranks = _ranks(delta)
    masks = {item.low_mask: item for item in ranks.masks}
    assert ranks.rank_sum == 3
    assert masks[3].bank_zero_coefficient == 1
    assert masks[3].high_banks == tuple(range(1, 20))
    assert masks[3].rows[:3] == (2, 2, 0)
    assert masks[3].rows[-1] == 4
    assert masks[3].independent_banks == (1, 19)
    assert masks[12].high_banks == tuple(range(1, 19))
    assert masks[12].independent_banks == (18,)
    assert _ranks({**delta, **{a: (1 << len(OUT)) - 1 for a in range(FOLDED_SIZE, 2048)}}) == ranks
    delta[1227] ^= 16
    assert _ranks(delta).transition_sha256 != ranks.transition_sha256
    del delta[1227]
    with pytest.raises(ValueError, match="Missing legal folded address"):
        _ranks(delta)


def _fixture_for_floors(completed: bool):
    # Each low coefficient's legal rows span independent basis directions,
    # except the final mask in the completed lane, which has rank nine.
    delta = {}
    for bank in range(20):
        size = 12 if bank == 19 else 64
        coefficients = [0] * size
        for mask in NONLINEAR_LOW_MASKS:
            if mask < size and bank and (not completed or mask != 63 or bank <= 9):
                coefficients[mask] = 1 << (bank - 1)
        for low in range(size):
            total = 0
            subset = low
            while subset:
                total ^= coefficients[subset]
                subset = (subset - 1) & low
            delta[(bank << 6) | low] = total
    return _ranks(delta)


@pytest.mark.parametrize(
    ("completed", "rank_sum", "selected", "retained"),
    [
        (False, 1033, 2580, (1924, 2494, 2634)),
        (True, 1024, 2560, (1904, 2474, 2614)),
    ],
)
def test_exact_assumption_floors(completed, rank_sum, selected, retained):
    ranks = _fixture_for_floors(completed)
    assert ranks.rank_sum == rank_sum
    low = FirstCreation(57, "Require 57 separate low first creations")
    high = FirstCreation(14, "Require 14 additional disjoint high first creations")

    def cases(encoding):
        models = tuple(
            MemberPremises(slot, ranks, 8, 16 + 2 * charge, OVERHEAD, low_creation=low, high_creation=high)
            for slot, charge in enumerate(encoding)
        )
        return directional_writer_bound(models, models[::-1], HELD_ALLOWANCE)

    selected_proof = cases((32, 62, 62, 62, 62))
    assert selected_proof["cases"]["all_preparation_free"]["combined"] == selected
    assert selected_proof["cases"]["all_preparation_free"]["excludes"]
    retained_proof = cases((12, 26, 26, 26, 26))
    assert tuple(case["combined"] for case in retained_proof["cases"].values()) == retained
    assert tuple(case["excludes"] for case in retained_proof["cases"].values()) == (False, False, True)
    assert retained_proof["achieved_candidate"] is False


def test_each_member_rounds_before_adding_unequal_directions():
    first = _ranks(_small_transition())
    second = _ranks(dict.fromkeys(range(FOLDED_SIZE), 0))
    forward = (MemberPremises(0, first, 2, 1247, OVERHEAD), MemberPremises(1, first, 2, 0, OVERHEAD))
    reverse = (MemberPremises(1, second, 2, 1248, OVERHEAD), MemberPremises(0, first, 3, 0, OVERHEAD))
    result = directional_writer_bound(forward, reverse, HELD_ALLOWANCE)
    assert result["cases"]["all_preparation_free"] == {
        "outcome": "conditional_lower_bound",
        "forward": 1251,
        "reverse": 1249,
        "combined": 2500,
        "excludes": False,
    }
    assert directional_writer_bound(forward, reverse, Fraction(9999, 4))["cases"]["all_preparation_free"][
        "excludes"
    ]
    assert result["cases"]["first_low_creations_only"] == {"outcome": "premise_unproved"}
    assert result["cases"]["first_low_and_high_creations"] == {"outcome": "premise_unproved"}
    with pytest.raises(ValueError, match="descending member traversals"):
        directional_writer_bound(forward, reverse[::-1], HELD_ALLOWANCE)


def test_changed_premises_reject_transfer_and_coded_blocks_need_natural_support():
    model = MemberPremises(0, _ranks(_small_transition()), 8, 16, OVERHEAD)

    def evaluate(changed, proof=None):
        return directional_writer_bound(
            (changed,),
            (changed,),
            HELD_ALLOWANCE,
            proof_forward=None if proof is None else (proof,),
        )["outcome"]

    mutations = (
        replace(model, ranks=replace(model.ranks, map_sha256="d" * 64)),
        replace(model, ranks=replace(model.ranks, chart=((0,), (1,)))),
        replace(model, capacity=7),
        replace(model, overhead_sha256="e" * 64),
        replace(model, disjoint_overhead=False),
        replace(model, cache_grammar="paired-child"),
        replace(model, fixed_output_directions=False),
    )
    for changed in mutations:
        assert evaluate(changed, model) == "not_applicable"
    assert evaluate(replace(model, ranks=replace(model.ranks, chart=((0,), (1,))))) == "not_applicable"
    assert evaluate(replace(model, mean_transfer="unknown")) == "premise_unproved"
    coded = replace(model, cache_grammar=CODED_CACHE)
    assert evaluate(coded) == "premise_unproved"
    assert evaluate(replace(coded, live_natural_monomials=((3, 5), (9,)))) == "conditional_lower_bound"
    assert evaluate(replace(coded, live_natural_monomials=(tuple(range(9)),))) == "not_applicable"


def test_workspace_uses_same_legal_rebalances_and_protects_raw_child():
    clean = B128_WORDS[:10]
    affine = workspace_allocations(B128_WORDS[10:], clean)
    recovered = B128_WORDS[55]
    recovery = workspace_allocations(
        tuple(wire for wire in B128_WORDS[10:] if wire != recovered),
        (*clean, recovered),
    )
    assert [(len(item.high), len(item.low)) for item in affine] == [(14, 7), (5, 7), (5, 8)]
    assert [(len(item.high), len(item.low)) for item in recovery] == [(14, 7), (14, 8), (5, 7), (5, 8)]
    for variants in (affine, recovery):
        assert variants[-2].high == variants[-1].high
        assert variants[-2].low == variants[-1].low[:-1]
        assert all(item.width == 128 and RAW_CHILD not in item.high + item.low for item in variants)
    assert recovered in recovery[1].low
    with pytest.raises(ValueError, match="ownership overlaps"):
        workspace_allocations(B128_WORDS[10:], (RAW_CHILD, *clean[1:]))
