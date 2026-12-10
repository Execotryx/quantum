import pytest

from tools.invsqrt_q37_transvection_screen import count_neutral_guards, joint_floor, search


def test_conditional_swap_attains_rank_floor():
    identity = (1, 2)
    swap = (2, 1)

    model = joint_floor([list(identity), list(swap)])
    assert model["rank_floor"] == 1
    assert model["rank_floor_possible"] is True
    assert search((identity, swap))["steps"] == [(3, 3, 2)]


def test_prefix_guards_preserve_payload_after_phase():
    prefix = ["PUSH_CONDITION if b0", "CX q0 q1", "X q1", "Z q1", "CX q0 q1", "X q1", "POP_CONDITION"]

    assert count_neutral_guards(prefix) == 1
    with pytest.raises(ValueError, match="changes quantum values"):
        count_neutral_guards(prefix[:5] + prefix[6:])
