from importlib import import_module

import pytest


@pytest.fixture
def bridge(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return import_module("dqi_field3_bridge")


def simulate_swaps(state, instructions):
    for line in instructions:
        _, left, right = line.split()
        a, b = int(left[1:]), int(right[1:])
        state[a], state[b] = state[b], state[a]
    return state


def test_field3_placement_keeps_live_owners_at_both_cuts(bridge):
    layout = bridge.placement()
    assert set(layout.gap) == set(range(900)) - set(bridge.U)
    assert set(layout.gap.values()) == set(range(888))
    assert len(layout.entry) == len(layout.exit) == 888
    assert set(layout.exit.values()) <= set(range(894))
    assert [layout.entry[q] for q in bridge.U] == [layout.gap[q] for q in bridge.LEFT_ZERO]
    assert not set(layout.exit.values()).intersection(layout.gap[q] for q in bridge.RIGHT_ZERO[:6])

    for mapping, zeroes in ((layout.entry, bridge.LEFT_ZERO), (layout.exit, bridge.RIGHT_ZERO)):
        logical = [None if q in zeroes else q for q in range(900)]
        physical = simulate_swaps(logical.copy(), bridge.swaps(mapping))
        assert all(physical[i] == q for q, i in mapping.items())
        assert simulate_swaps(physical, reversed(bridge.swaps(mapping))) == logical


def test_cut_rejects_dirty_or_conditional_loans(bridge, tmp_path):
    path, before, after = (tmp_path / filename for filename in ("source", "head", "tail"))
    path.write_bytes(b"HMR q4 b0\nCX q4 q5\n")
    bridge.split_cut(path, before, after, 1, (4,), 1)
    assert before.read_bytes() + after.read_bytes() == path.read_bytes()

    for invalid in (b"HMR q4 b0 if b1\n", b"HMR q4 b0\nX q4\n", b"PUSH_CONDITION if b1\nHMR q4 b0\n"):
        path.write_bytes(invalid)
        with pytest.raises(ValueError, match="unconditional zero loans"):
            bridge.split_cut(path, before, after, len(invalid.splitlines()), (4,), 1)


def test_middle_fences_the_erased_word_and_keeps_phase_readers(bridge):
    phase = f"CZ q0 q{bridge.X[0]} if b0\n".encode()
    middle = phase * 144
    bridge.validate_middle(middle)
    with pytest.raises(ValueError, match="Erased word"):
        bridge.validate_middle(middle + f"Z q{bridge.U[0]}\n".encode())
    with pytest.raises(ValueError, match="unexpected observer"):
        bridge.validate_middle(middle + f"X q{bridge.X[0]}\n".encode())
    with pytest.raises(ValueError, match="144 phase readers"):
        bridge.validate_middle(phase * 143)
