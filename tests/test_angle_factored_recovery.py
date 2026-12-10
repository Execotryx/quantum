"""Transport, price and replay the compiled endpoint recovery representation."""

import json
import zlib
from base64 import b64encode
from copy import deepcopy
from itertools import combinations, islice
from pathlib import Path
from time import monotonic_ns

import pytest

from qcompile.chemistry.endpoint_frames import FrameWires
from qcompile.chemistry.endpoint_recovery import (
    RelationSpace,
    WordRecovery,
    quadratic_relations,
    recovery,
    screen_recovery,
)
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from qcompile.chemistry.recovery_quotient import AffineReduction, FramedRecovery, ideal_dimension
from qcompile.chemistry.recovery_search import (
    COMPACT_POLICY,
    POLICY,
    QuotientBasis,
    SearchLimits,
    combination_masks,
    decode_compact_attempt,
    replay,
    search,
)
from qcompile.io import identity, sha256, write_json
from tools import chem_angle_quadratic_recovery as runner


class Gates:
    def __init__(self) -> None:
        self.ops: list[tuple[int, ...]] = []

    def x(self, target: int) -> None:
        self.ops.append((target,))

    def cx(self, control: int, target: int) -> None:
        self.ops.append((control, target))

    def ccx(self, left: int, right: int, target: int) -> None:
        self.ops.append((left, right, target))

    def run(self, state: int) -> int:
        for *controls, target in self.ops:
            if all(state >> control & 1 for control in controls):
                state ^= 1 << target
        return state


def truth_planes(states: tuple[int, ...], width: int) -> tuple[int, ...]:
    return tuple(
        sum((state >> bit & 1) << index for index, state in enumerate(states)) for bit in range(width)
    )


def polynomial_mask(polynomial: BooleanQuadratic) -> int:
    pairs = tuple(combinations(range(polynomial.width), 2))
    products = sum(1 << (polynomial.width + 1 + pairs.index(pair)) for pair in polynomial.products)
    return polynomial.constant | polynomial.linear << 1 | products


def test_dense_recovery_production_admission_restores_all_512_states():
    pairs = tuple((left, right) for left in range(4) for right in range(4, 8))
    relation = BooleanQuadratic(9, 0, 1 << 8, pairs)
    support = tuple(state for state in range(512) if not relation.evaluate(state))
    space = quadratic_relations(truth_planes(support, 9), len(support), tuple(range(len(support))))
    declared = RelationSpace(space.pairs, space.affine_rank, 1, (polynomial_mask(relation),))
    _, capped, witnesses = screen_recovery(declared, 0, 9, 1, 5, admit=lambda proof: proof.charge <= 12)
    assert not capped
    (witness,) = witnesses
    section = AffineReduction.from_support(tuple((0, word) for word in support), 0, 9, ())
    result, production_witnesses = search(
        QuotientBasis.build(declared, section), section, SearchLimits(1, 5, 1 << 14)
    )
    assert result["dispositions"]["admitted"] == 1
    assert production_witnesses == tuple(witnesses)
    schedule = witness.compiled.record()
    assert (schedule["expanded_ccx"], schedule["ccx"], schedule["cx"], schedule["polar_rank"]) == (
        16,
        1,
        12,
        2,
    )
    assert witness.compiled.gate_counts == tuple(
        sum(len(gate) == size for gate in witness.compiled.gates) for size in (1, 2, 3)
    )

    wires = FrameWires((), tuple(range(9)))
    forward, inverse = Gates(), Gates()
    witness.emit(forward, wires)
    witness.emit(inverse, wires, inverse=True)
    for state in range(512):
        mapped = forward.run(state)
        assert mapped == witness.apply(0, state)
        assert mapped == (state & 255) | (relation.evaluate(state) << 8)
        assert inverse.run(mapped) == state
    del forward.ops[-1]
    assert any(forward.run(state) != witness.apply(0, state) for state in range(512))


def test_triangle_diagonal_correction_and_affine_only_boundary():
    triangle = BooleanQuadratic(4, 0, 0, ((0, 1), (0, 2), (1, 2)))
    proof = compile_correction(triangle, 3)
    assert proof.charge == 1
    assert proof.corrected_linear == 1 << 2
    gates = Gates()
    proof.emit(gates, tuple(range(4)))
    assert all(gates.run(state) == proof.apply(state) for state in range(16))
    assert gates.ops.pop() == (2, 3)
    assert any(gates.run(state) != proof.apply(state) for state in range(16))
    affine = compile_correction(BooleanQuadratic(3, 1, 0b010, ()), 0)
    assert affine.charge == 0
    assert affine.gates == ((0,), (1, 0))


@pytest.mark.parametrize(
    "constant,linear,products",
    [
        (0, 0, ((0, 1), (0, 1))),
        (0, 0, ((0, 0),)),
        (0, 0, ((1, 0),)),
        (0, 0, ((0, 3),)),
        (0, -1, ()),
        (0, 1 << 3, ()),
        (2, 0, ()),
        (True, 0, ()),
    ],
)
def test_invalid_boolean_polynomial_is_rejected(constant, linear, products):
    with pytest.raises(ValueError):
        BooleanQuadratic(3, constant, linear, products)


def test_physical_aliases_and_target_controls_are_rejected():
    with pytest.raises(ValueError, match="non-control"):
        compile_correction(BooleanQuadratic(3, 0, 0, ((0, 1),)), 1)
    with pytest.raises(ValueError, match="non-control"):
        compile_correction(BooleanQuadratic(3, 0, 1 << 1, ()), 1)
    proof = compile_correction(BooleanQuadratic(3, 0, 0, ((0, 1),)), 2)
    with pytest.raises(ValueError, match="distinct"):
        proof.emit(Gates(), (0, 2, 2))


def test_multi_bit_direction_nonterminal_target():
    # e1+e3 is word-only and x1+x1*x4+x3*x4 changes by exactly one.
    proof = WordRecovery(1, 4, 0b01010, 0, 0b00010, ((1, 4), (3, 4)))
    assert (proof.target, proof.word_target, proof.charge) == (1, 0, 1)
    forward, inverse = Gates(), Gates()
    wires = FrameWires((0,), (1, 2, 3, 4))
    proof.emit(forward, wires)
    proof.emit(inverse, wires, inverse=True)
    for state in range(32):
        mapped = forward.run(state)
        assert mapped == (state & 1) | (proof.apply(state & 1, state >> 1) << 1)
        assert mapped >> 1 & 1 == proof.polynomial.evaluate(state)
        assert inverse.run(mapped) == state


def test_quotient_representatives_keep_distinct_ambient_scope():
    # Variables are a,b (address), c,z,t (word), with z=0 throughout support.
    support = tuple((ab, c | ((ab == 3) << 2)) for ab in range(4) for c in range(2))
    section = AffineReduction.from_support(support, 2, 3, (1 << 4,), required_clean=1)
    polynomials = (
        BooleanQuadratic(5, 0, 1 << 4, ((0, 1),)),
        BooleanQuadratic(5, 0, 1 << 4, ((0, 1), (3, 4))),
        BooleanQuadratic(5, 0, 1 << 4, ((0, 1), (2, 3))),
    )
    masks = tuple(map(polynomial_mask, polynomials))
    selected = tuple(section.reduce(mask) for mask in masks)
    assert len(set(selected)) == 1
    ambient = tuple(
        recovery(mask, 2, 3, tuple(combinations(range(5), 2)), affine=(1 << 4,)) for mask in masks
    )
    assert tuple(None if proof is None else proof.charge for proof in ambient) == (1, None, 2)
    witness = recovery(selected[0], 2, 2, section.reduced_pairs)
    assert witness is not None
    composed = FramedRecovery(section, witness)
    assert composed.charge == 1
    for address, word in support:
        encoded = composed.apply(address, word)
        assert not encoded & (1 << (composed.target - 2))
        assert composed.apply(address, encoded, inverse=True) == word


def test_address_dependent_affine_transport_and_deficient_word_rank():
    # The affine frame clears z=1+a+c even when address and retained word bits move.
    support = tuple(
        (ab, c | ((1 ^ (ab & 1) ^ c) << 1) | ((ab == 3) << 2)) for ab in range(4) for c in range(2)
    )
    section = AffineReduction.from_support(support, 2, 3, (0b11011,), required_clean=1)
    identity = BooleanQuadratic(5, 0, 1 << 4, ((0, 1),))
    alternate = BooleanQuadratic(5, 0, 0, ((0, 1), (0, 4), (2, 4), (3, 4)))
    assert section.reduce(polynomial_mask(identity)) == section.reduce(polynomial_mask(alternate))
    witness = recovery(section.reduce(polynomial_mask(alternate)), 2, 2, section.reduced_pairs)
    assert witness is not None
    composed = FramedRecovery(section, witness)
    wires = FrameWires((0, 1), (2, 3, 4))
    forward, inverse = Gates(), Gates()
    composed.emit(forward, wires)
    composed.emit(inverse, wires, inverse=True)
    assert section.lift_direction(witness.direction) & 3 == 0
    for address, word in support:
        state = address | (word << 2)
        result = forward.run(state)
        assert result == address | (composed.apply(address, word) << 2)
        assert inverse.run(result) == state
    assert (ideal_dimension(117, 10), ideal_dimension(116, 10)) == (1125, 1115)

    dependent = ((0, 0), (1, 1))
    with pytest.raises(ValueError, match="Word coefficient rank"):
        AffineReduction.from_support(dependent, 2, 1, (0b1010, 0b1110), required_clean=2)
    actual = AffineReduction.from_support(dependent, 2, 1, (0b1010, 0b1110))
    assert actual.address_equations == (0b100,)


def test_raw_and_folded_witnesses_share_physical_target_and_direction():
    results = []
    for mode, physical_addresses in (
        ("raw-routed", tuple(range(12))),
        ("folded", (*range(7), *range(8, 12))),
    ):
        width = runner.ADDRESS_MODES[mode]
        high = physical_addresses.index(8)
        witness = WordRecovery(width, 2, 3 << width, 0, 1 << width, ((0, high),))
        support = tuple(
            ((raw if mode == "raw-routed" else 0) << 7 | (a << high) | b, (a & b) | (other << 1))
            for a in range(2)
            for b in range(2)
            for raw in range(2)
            for other in range(2)
        )
        assert runner.verify_witnesses(support, (witness,))[0]["physical_target"] == width
        gates, inverse = Gates(), Gates()
        wires = FrameWires(physical_addresses, (12, 13))
        witness.emit(gates, wires)
        witness.emit(inverse, wires, inverse=True)
        for state in range(1 << 14):
            coded = gates.run(state)
            assert (coded ^ state) & ((1 << 12) - 1) == 0
            assert inverse.run(coded) == state
        results.append(gates.ops)
    assert results[0] == results[1]


def test_new_policy_spreads_combinations_and_retains_or_replays_caps():
    selected = tuple(islice(combination_masks(5504, 4096), 4097))
    assert len(set(selected)) == len(selected) == 4097
    assert max(mask.bit_length() for mask in selected if mask.bit_count() > 1) == 5504
    assert len(set(combination_masks(4, 14))) == 15
    combined = ((0, 0), (1, 0), (2, 0), (3, 1))
    columns = truth_planes(tuple(address | (word << 2) for address, word in combined), 3)
    reduction = AffineReduction.from_support(combined, 2, 1, ())
    based = quadratic_relations(columns, len(combined), (0,))
    basis = QuotientBasis.build(based, reduction)
    for limits, reason in (
        (SearchLimits(40, 5, 1 << 15), "exhausted"),
        (SearchLimits(1, 5, 1 << 15), "combination_limit"),
        (SearchLimits(40, 5, 1), "recording_limit"),
    ):
        record, witnesses = search(basis, reduction, limits)
        assert record["stop_reason"] == reason
        assert replay(basis, reduction, limits, record) == witnesses
        assert sum(record["dispositions"].values()) == record["attempted"]
        if witnesses and reason != "exhausted":
            assert record["outcome"] == "budget_limited"
    limits = SearchLimits(40, 1, 1 << 15)
    timed, witnesses = search(basis, reduction, limits, started=monotonic_ns() - 2_000_000_000)
    assert not witnesses and timed["stop_reason"] == "time_limit"
    assert not replay(basis, reduction, limits, timed)


def test_compact_policy_covers_distant_pairs_at_the_start_and_replays_exact_factors():
    leading = tuple(islice(combination_masks(5504, 4096, policy=COMPACT_POLICY), 20))
    assert len(set(leading)) == 20
    assert max(mask.bit_length() for mask in leading if mask.bit_count() > 1) == 5504
    assert any(2000 < mask.bit_length() < 3500 for mask in leading if mask.bit_count() > 1)
    support = ((0, 0), (1, 0), (2, 0), (3, 1))
    reduction = AffineReduction.from_support(support, 2, 1, ())
    columns = truth_planes(tuple(address | (word << 2) for address, word in support), 3)
    basis = QuotientBasis.build(quadratic_relations(columns, len(support), (0,)), reduction)
    limits = SearchLimits(40, 5, 1 << 15)
    record, winners = search(basis, reduction, limits, policy=COMPACT_POLICY)
    assert record["stop_reason"] == "exhausted"
    assert replay(basis, reduction, limits, record, policy=COMPACT_POLICY) == winners
    assert winners
    decoded = tuple(map(decode_compact_attempt, record["attempts"]))
    witness_row = next(row for row in decoded if row["disposition"] == "admitted")
    schedule = witness_row["witness"]["correction"]
    schedule_sha = schedule.pop("schedule_sha256")
    assert identity(schedule) == schedule_sha
    assert (
        tuple(tuple([left, right, int(a, 16), int(b, 16)]) for left, right, a, b in schedule["factors"])
        == winners[0].compiled.factors
    )
    schedule["corrected_linear"] = "0x1"
    schedule["schedule_sha256"] = identity(schedule)
    packed = json.dumps(witness_row, sort_keys=True, separators=(",", ":")).encode()
    record["attempts"][decoded.index(witness_row)] = b64encode(zlib.compress(packed, 1)).decode("ascii")
    with pytest.raises(ValueError, match="schedule differs from replay"):
        replay(basis, reduction, limits, record, policy=COMPACT_POLICY)
    with pytest.raises(ValueError, match="trailing input"):
        decode_compact_attempt(b64encode(zlib.compress(packed, 1) + b"tail").decode("ascii"))


@pytest.mark.parametrize("mutated", ["mask", "class", "price", "stop"])
def test_semantic_ledger_replay_rejects_rehashed_tampering(mutated):
    support = ((0, 0), (1, 0), (2, 0), (3, 1))
    reduction = AffineReduction.from_support(support, 2, 1, ())
    columns = truth_planes(tuple(address | (word << 2) for address, word in support), 3)
    space = quadratic_relations(columns, len(support), (0,))
    basis = QuotientBasis.build(space, reduction)
    limits = SearchLimits(2, 5, 1 << 15)
    original, found = search(basis, reduction, limits)
    assert found and original["stop_reason"] == "combination_limit"
    forgery = deepcopy(original)
    if mutated == "stop":
        forgery["stop_reason"] = "exhausted"
    else:
        first = next(row for row in forgery["attempts"] if row["disposition"] == "admitted")
        if mutated == "price":
            first["witness"]["total_ccx"] = 0
        else:
            first["combination" if mutated == "mask" else "canonical"] = "0x0"
    with pytest.raises(ValueError, match="differs from replay"):
        replay(basis, reduction, limits, forgery)


@pytest.mark.parametrize("mutated", ["basis", "missing"])
@pytest.mark.parametrize("policy", [POLICY, COMPACT_POLICY])
def test_verify_result_checks_rehashed_basis_and_requires_ledger_bytes(
    tmp_path, monkeypatch, mutated, policy
):
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "PACKET_SIZE", 1)
    monkeypatch.setattr(runner, "WORD_SIZE", 1)
    mode = "folded"
    width = runner.ADDRESS_MODES[mode]
    support = ((0, 0), (1, 0), (2, 0), (3, 1))
    columns = truth_planes(tuple(address | (word << width) for address, word in support), width + 1)
    table = runner.Table(
        "fixture-asset",
        "fixture-table",
        "fixture-tree",
        mode,
        tuple(range(4)),
        (0,),
        (runner.Packet(0, support, columns),),
    )
    limits = SearchLimits(4, 5, 1 << 15)
    registration = {
        "recovery": {
            "policy": policy,
            "limits": {"combos": 4, "seconds": 5, "ledger_bytes": 1 << 15, "witnesses": 4},
        }
    }

    def binding(plan: Path, expected_sha: str, asset: Path):
        assert (expected_sha, asset) == ("trusted-plan", tmp_path / "test.npz")
        return registration, table, limits

    monkeypatch.setattr(runner, "_binding", binding)
    plan, asset, output = tmp_path / "plan.json", tmp_path / "test.npz", tmp_path / "result"
    response = runner.discover(plan, "trusted-plan", asset, output)
    assert response["format"] == runner.SCHEMAS[policy]
    result_path = output / "result.json"
    runner.verify_result(plan, "trusted-plan", result_path, sha256(result_path))
    slot = response["slots"][0]["ledger"]
    ledger_path = output / slot["path"]
    if mutated == "basis":
        details = runner._read_record(ledger_path, slot["sha256"])
        details["basis"]["affine_basis"][0] = "0x0"
        ledger_path.unlink()
        slot["sha256"] = runner._record(details, ledger_path)
        result_path.unlink()
        write_json(result_path, response)
        with pytest.raises(ValueError, match="basis differs from full support"):
            runner.verify_result(plan, "trusted-plan", result_path, sha256(result_path))
    else:
        ledger_path.unlink()
        with pytest.raises(FileNotFoundError):
            runner.verify_result(plan, "trusted-plan", result_path, sha256(result_path))
