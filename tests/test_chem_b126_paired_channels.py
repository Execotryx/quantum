import numpy as np

from tools.chem_b126_endpoint_workspace import workspace
from tools.chem_b126_paired_channels import joint_basis, split_pair


def test_paired_gauge_preserves_augmented_gram_and_both_supports():
    weight = np.array([[1.0, -2.0, 0.0, 0.0], [3.0, 1.0, 2.0, 5.0], [0.0, 0.0, 4.0, -1.0]])
    offset = np.array([3.0, 0.5, 0.7, -1.0])
    rows = [[0, 1], [1, 2]]
    exclusive = (0, 2)
    frame, protected, _ = joint_basis(weight, offset, np.eye(4)[:3], exclusive)
    child_weights, child_offsets = split_pair(weight, offset, frame, rows, exclusive, 2)
    reconstructed = np.zeros_like(weight)
    reconstructed[rows[0], :2] = child_weights[0]
    reconstructed[rows[1], 2:] = child_weights[1]
    initial = np.vstack((weight, offset))
    final = np.vstack((reconstructed, child_offsets.reshape(-1)))

    assert protected == 3
    np.testing.assert_allclose(final @ final.T, initial @ initial.T, atol=1e-12)


def test_borrowing_a_word_coordinate_requires_both_endpoint_families():
    before = np.zeros((4, 1), dtype=np.int64)
    after = np.array([0, 1, 0, 1], dtype=np.int64).reshape(-1, 1)

    assert workspace(before, before)["affine_zero_word_coordinates"] == 7
    assert workspace(before, after)["affine_zero_word_coordinates"] == 6
