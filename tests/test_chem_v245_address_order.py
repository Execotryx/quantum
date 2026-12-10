import numpy as np
import pytest

from tools.chem_v245_address_order import ORBITALS, bank_order, reorder


def test_bank_order_keeps_each_residue_pool_at_unaligned_group_boundary():
    n = 11
    distances = np.asarray(np.abs(np.arange(n)[:, None] - np.arange(n)), dtype=np.int64)
    order = bank_order(distances, start=3, low_bits=2, preserve_residue=True)
    np.testing.assert_array_equal(np.sort(order), np.arange(n))
    np.testing.assert_array_equal((order + 3) % 4, (np.arange(n) + 3) % 4)


def test_address_reorder_carries_both_factor_rows_and_excludes_cross_group_moves():
    arrays = {
        "W": np.arange(4).reshape(2, 2, 1),
        "U": np.arange(8).reshape(2, 2, 2),
        "angle_words": np.arange(ORBITALS + 4).reshape(-1, 1),
    }
    order = np.arange(ORBITALS + 4, dtype=np.int64)
    order[0], order[1] = order[1], order[0]
    order[ORBITALS], order[ORBITALS + 1] = order[ORBITALS + 1], order[ORBITALS]
    result = reorder(arrays, order)
    np.testing.assert_array_equal(result["W"][0], arrays["W"][0, ::-1])
    np.testing.assert_array_equal(result["U"][0], arrays["U"][0, ::-1])
    np.testing.assert_array_equal(result["angle_words"], arrays["angle_words"][order])

    order[ORBITALS], order[ORBITALS + 2] = order[ORBITALS + 2], order[ORBITALS]
    with pytest.raises(ValueError, match="different factor group"):
        reorder(arrays, order)
