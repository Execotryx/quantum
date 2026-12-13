"""Cross-check mixed-product lower bounds without running any decoder."""

import importlib
import math
from pathlib import Path

import numpy as np
import pytest

from qcompile.io import read_json, sha256


@pytest.fixture
def screen(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("dqi_mixed_patch_bound")


def test_elimination_and_walsh(screen):
    rng = np.random.default_rng(36071)
    for size in (4, 8, 10, 12):
        mats = rng.integers(1 << size, size=(256, size), dtype=np.uint16)
        mats[:16, :2] = 0
        ranks = screen.rank_profile(mats)
        assert ranks.tolist() == [len(screen.basis(map(int, m))) for m in mats]
        z = screen.walsh(ranks)
        for i in range(len(z)):
            assert z[i] == sum(int(x) * (-1) ** ((j & i).bit_count() % 2) for j, x in enumerate(ranks))


def test_never_drop_real_columns_even_with_repetition(screen):
    rng = np.random.default_rng(36073)
    for length in range(2, 20):
        columns = rng.integers(1, 32, size=length)
        columns[-1] = columns[0]
        activity = np.bitwise_count(np.arange(32)[:, None] & columns) & 1
        ranks = activity.sum(axis=1).astype(np.int64)
        assert set(columns) <= set(screen.column_candidates(ranks, length))


def test_pinned_evidence(screen):
    record = read_json(screen.SOURCE.parents[1] / "score338-20261213/triplets.json")
    assert record["templates"] == sha256(screen.SOURCE)
    assert record["driver"] == sha256(Path(screen.__file__))
    assert set(record["checks"]) == {"1308", "2187"}
    for calls, data in record["checks"].items():
        modes = {row["mode"]: row["terms"] for row in read_json(screen.SOURCE) if row["calls"] == int(calls)}
        terms = [modes[i] for i in range(3)]
        for n in range(1, 8):
            assert sum(data["counts"][str(n)].values()) == math.comb(14, n)
        for mask in data["triangles"]:
            screen.check_triangle(terms, mask)
        for proof in data["details"]:
            if "demand" in proof:
                limit = 3 * proof["mask"].bit_count() - 2
                assert proof["demand"] > limit * proof["capacity"]
