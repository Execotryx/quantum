import itertools

import numpy as np

from tools.chem_v245_omission_bound import sparse_support_cap


def test_sparse_cap_covers_every_balanced_principal_submatrix() -> None:
    rng = np.random.default_rng(42)
    factors = rng.normal(size=(8, 9))
    gram = factors.T @ factors
    cap = sparse_support_cap(np.abs(gram), 3, 2)
    for blocks in itertools.product(*(itertools.combinations(range(base, base + 3), 2)
                                      for base in (0, 3, 6))):
        support = [item for block in blocks for item in block]
        assert np.linalg.eigvalsh(gram[np.ix_(support, support)])[-1] <= cap + 1e-12
    assert cap < np.abs(gram).sum(axis=1).max()
