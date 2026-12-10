"""Exact recovery and two-endpoint inversion fixtures."""

from itertools import combinations

import pytest

from qcompile.chemistry.endpoint_frames import FrameWires
from qcompile.chemistry.endpoint_recovery import (
    WordRecovery,
    projection_is_injective,
    quadratic_relations,
    recovery,
    screen_recovery,
)


def planes(states: tuple[int, ...], width: int) -> tuple[int, ...]:
    return tuple(
        sum((value >> bit & 1) << index for index, value in enumerate(states)) for bit in range(width)
    )


def test_refinement_combines_sample_relations_that_fail_individually():
    # x and y both disappear from the sample, then only x XOR y survives linearly.
    space = quadratic_relations(planes((0, 3), 2), 2, (0,))
    assert space.sampled_nullity == 3
    assert space.affine_rank == 2
    assert 0b110 in space.basis
    assert 0b010 not in space.basis and 0b100 not in space.basis


class BasisProgram:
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


def test_recovery_emission_keeps_address_and_reuses_word_across_both_visits():
    pairs = tuple(combinations(range(3), 2))
    relation = (1 << 3) | (1 << 4)  # z XOR x*y
    proof = recovery(relation, 1, 2, pairs)
    assert proof is not None
    assert proof.target == 2 and proof.charge == 1
    enter, leave = BasisProgram(), BasisProgram()
    wires = FrameWires((0,), (1, 2))
    proof.emit(enter, wires)
    proof.emit(leave, wires, inverse=True)
    for physical in range(8):
        address, word = physical & 1, physical >> 1
        transformed = enter.run(physical)
        assert transformed & 1 == address and transformed >> 1 == proof.apply(address, word)
        assert leave.run(transformed) == physical
    states = ((0, 0), (0, 1), (1, 0), (1, 3))
    assert all(proof.apply(address, word) < 2 for address, word in states)
    # Excluding the pivot from the radical prevents trying an already affine loan.
    assert recovery(relation, 1, 2, pairs, affine=(1 << 3,)) is None
    with pytest.raises(ValueError, match="constant unit derivative"):
        WordRecovery(1, 2, 0b010, 0, 0b100, ((0, 1),))


def test_joint_omissions_and_finite_search_caps():
    assert projection_is_injective(((0, 0), (0, 3), (0, 3)), 1)
    assert projection_is_injective(((0, 0), (0, 3)), 2)
    assert not projection_is_injective(((0, 0), (0, 3)), 3)
    support = (0, 1, 2, 7)
    space = quadratic_relations(planes(support, 3), len(support), (0, 2))
    tried, capped, witnesses = screen_recovery(space, 1, 2, 4096, 2)
    assert tried == (1 << len(space.basis)) - 1 and not capped
    assert any(item.charge == 1 for item in witnesses)
    tried, capped, _ = screen_recovery(space, 1, 2, 1, 2)
    assert tried == 1 and capped
