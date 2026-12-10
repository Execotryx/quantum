"""Check a rank-lowering Givens move and its decoded vectors."""

import numpy as np

from qcompile.chemistry.angle_order import search_angle_order
from qcompile.chemistry.representation import reconstruct
from tools.chem_v245_packet_order import changed_slots


def test_commuting_givens_move_lowers_mixed_rank():
    addresses = np.arange(16)
    first = ((addresses & 1) != 0) & ((addresses & 4) != 0)
    second = ((addresses & 2) != 0) & ((addresses & 4) != 0)
    angles = np.column_stack((first, first, second, second)).astype(np.int64)
    edges = np.array([[0, 1], [0, 2], [1, 3], [2, 4]])
    order, before, after = search_angle_order(angles, edges, brot=2, batch=2, low_bits=2,
                                              seed=71, proposals=100)
    assert before == 3 and after == 2
    assert order == (0, 2, 1, 3)
    for row in angles:
        original = reconstruct(row, 2, edges, 5, 0, radians_per_unit=np.pi)
        reordered = reconstruct(row[list(order)], 2, edges[list(order)], 5, 0, radians_per_unit=np.pi)
        np.testing.assert_array_equal(original, reordered)


def test_packet_changes_use_both_neighboring_xor_transitions() -> None:
    original = np.zeros((2, 15), dtype=np.int64)
    edited = original.copy()
    edited[0, 5] = 3
    assert changed_slots(original, edited) == [1, 2]
    edited[0, 10] = 3
    assert changed_slots(original, edited) == [1]
