"""Regression tests for the shared comparison and circuit source trust boundaries."""

from copy import deepcopy
from pathlib import Path

import pytest

from qcompile.chemistry.circuit_attribution import catalog_index, make_sidecar, validate_sidecar
from tools import chem_angle_comparison as comparison
from tools.chem_angle_comparison import CATALOG_SHA, SCIENTIFIC_BASELINE, _verify_intake

DIGEST = "d" * 64


def _record() -> dict:
    return make_sidecar(
        circuit_sha256=DIGEST,
        catalog_sha256=CATALOG_SHA,
        project_commit=SCIENTIFIC_BASELINE,
        sources={"xag-oracle-2019": "method_adapted"},
        adaptation="Independently implemented graph fixture",
    )


def _check(record: dict, catalog: dict, root: Path) -> None:
    validate_sidecar(record, catalog, circuit_sha256=DIGEST, catalog_sha256=CATALOG_SHA, root=root)


def test_frozen_plan_archive_and_attribution(tmp_path: Path) -> None:
    catalog = _verify_intake()
    _check(_record(), catalog, tmp_path)
    edited = deepcopy(catalog)
    edited["sources"][0]["authors"] = []
    with pytest.raises(ValueError, match="lacks authors"):
        catalog_index(edited)


def test_unavailable_pilot_is_hidden_and_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(comparison.OPTIONS, "absent", "tools.nonexistent_angle_pilot_fixture")
    assert "endpoint_cache" in comparison.available_options()
    assert "absent" not in comparison.available_options()
    with pytest.raises(ValueError, match="unavailable in this checkout: absent"):
        comparison._load_option("absent")


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("circuit_sha256", "0" * 64, "byte binding changed"),
        ("sources", {"xag-oracle-2019": "invented"}, "Unknown source"),
        ("source_ids", ["unknown"], "classified sources"),
        ("reused_files", [{"source_id": "unclassified"}], "source classification"),
    ],
)
def test_rejects_mutated_circuit_sidecars(tmp_path: Path, field: str, value: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _check({**_record(), field: value}, _verify_intake(), tmp_path)


def test_rejects_wrong_pinned_tool_revision(tmp_path: Path) -> None:
    record = _record()
    record["sources"]["mockturtle"] = "research_tool_used"
    record["source_ids"].insert(0, "mockturtle")
    record["research_tools"]["mockturtle"] = {
        "revision": "0" * 40,
        "build_sha256": DIGEST,
        "patch_sha256": DIGEST,
    }
    with pytest.raises(ValueError, match="Stale tool revision"):
        _check(record, _verify_intake(), tmp_path)


def test_rejects_reused_code_without_notice(tmp_path: Path) -> None:
    catalog = _verify_intake()
    qualtran = next(row for row in catalog["software"] if row["id"] == "qualtran-qroam")
    qualtran["source_authors"] = ["Fixture author"]
    record = _record()
    record["sources"]["qualtran-qroam"] = "code_adapted"
    record["source_ids"].insert(0, "qualtran-qroam")
    record["reused_files"] = [
        {"source_id": "qualtran-qroam", "revision": qualtran["revision"], "path": "void.py"}
    ]
    (tmp_path / "void.py").touch()
    with pytest.raises(ValueError, match="license or notice"):
        _check(record, catalog, tmp_path)
