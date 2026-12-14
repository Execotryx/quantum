"""Regression checks for the finite axis proof and frozen-archive comparison."""

import csv
import hashlib
import importlib
import math
import zipfile
from fractions import Fraction

import pytest

from qcompile.io import read_json, sha256


@pytest.fixture
def modules(project_root, monkeypatch):
    monkeypatch.syspath_prepend(str(project_root / "tools"))
    return importlib.import_module("dqi_five_to_three"), importlib.import_module("dqi_337_release")


def test_private_activation_requires_a_fixed_span(modules):
    check, _ = modules
    # One AND fixes 00,01,10 and moves 11. Duplicates can cancel.
    assert check.obstruction(check.image([1, 2])) == (True, False)
    assert check.obstruction(check.image([1, 2, 1, 2])) == (False, False)
    assert check.obstruction(check.image([1, 1])) == (False, False)
    assert check.obstruction(check.image([1, 2, 4, 8, 16, 32])) == (True, True)


def test_hyperplane_lift(modules):
    check, _ = modules
    # Six controls on seven input bits. Test every extra linear control directly.
    for forms in ([1, 2, 4, 8, 16, 32], [1, 2, 4, 8, 16, 7], [1, 2, 1, 2, 1, 4]):
        weights = [
            sum(
                (a & x).bit_count() & (b & x).bit_count() & 1
                for a, b in zip(forms[::2], forms[1::2], strict=True)
            )
            for x in range(128)
        ]

        def witness(h):
            fixed = check.span(x for x, v in enumerate(weights) if not v and (h & x).bit_count() % 2 == 0)
            return any(weights[x] == 1 for x in fixed)

        assert check.obstruction(check.image(forms)) == (witness(0), all(witness(h) for h in range(128)))


def test_ledger_controls(tmp_path, modules, monkeypatch):
    check, _ = modules
    work = tmp_path / "fresh"
    check.generate(work)
    assert sha256(work / "data") == check.DATA_HASH
    with pytest.raises(FileExistsError):
        check.generate(work)
    monkeypatch.setattr(check, "LEDGER", work / "data")
    with pytest.raises(ValueError, match="ledger"):
        check.register()


def test_decision_coverage(modules):
    check, _ = modules
    report = read_json(check.EVIDENCE.parent / "dqi-337-20261214/physical.json")
    assert check.screen() == report
    for layout in report["layouts"].values():
        assert layout["registered_direct"] == layout["registered_with_extra"] == 29376

    def rows(path):
        with path.open(encoding="ascii") as file:
            return list(csv.DictReader(file, delimiter="\t"))

    before = rows(check.LEDGER)
    for name, expected in [("depth3-new.tsv", 4236), ("deep-cut.tsv", 19122)]:
        after = rows(check.EVIDENCE / name)
        assert len(after) == expected
        deeper = name == "deep-cut.tsv"
        assert {r["id"] for r in after} == {
            r["id"]
            for r in before
            if (check.partition(r) == "deeper") == deeper and check.partition(r) != "prior"
        }
        if deeper:
            assert sum(r["status"] == "excluded" for r in after) == 684
        else:
            assert all(r["depth3"] == "excluded" for r in after)


def test_exact_product_and_fallback(modules):
    _, release = modules
    base = dict(invsqrt=337, dqi=337, dfthcsos=337)
    costs = dict.fromkeys(base, 10.0)
    assert release.compare(base, costs)["passes"]
    costs["dqi"] = math.nextafter(10.0, math.inf)
    assert not release.compare(base, costs)["passes"]
    receipt = read_json(release.BUDGET)
    for role in receipt["roles"].values():
        record = role["verified"]
        result = release.compare(receipt["base"], record["costs"])
        assert not result["passes"]
        assert Fraction(result["product"]) == Fraction(record["product"])


def test_zip_identity(tmp_path, modules):
    _, release = modules
    file = tmp_path / "package.zip"
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr("member", b"original")
    members = {"member": hashlib.sha256(b"original").hexdigest()}
    release.check_zip(file, sha256(file), members)
    for digest, expected in [("different", members), (sha256(file), {}), (sha256(file), {"member": "x"})]:
        with pytest.raises(ValueError):
            release.check_zip(file, digest, expected)
    with pytest.warns(UserWarning, match="Duplicate"), zipfile.ZipFile(file, "a") as archive:
        archive.writestr("member", b"original")
    with pytest.raises(ValueError, match="duplicate"):
        release.check_zip(file, sha256(file), members)
