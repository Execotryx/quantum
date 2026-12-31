"""Checks for the pinned comparison and the restricted free-gate pass."""

import importlib.util
import json
import math
from pathlib import Path

import pytest

DIR = Path(__file__).resolve().parents[1] / "docs/evidence/dqi99-20261231"


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, DIR / (name + ".py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compare = load_module("compare")
shorten = load_module("shorten")


@pytest.mark.parametrize(
    "middle",
    [
        "CX q1 q2",
        "CX q2 q0",
        "HMR q2 b0",
        "Z q1",
        "CZ q1 q2",
        "SWAP q0 q2",
        "BIT_INVERT b0",
        "PUSH_CONDITION if b1\nPOP_CONDITION",
    ],
)
def test_dependencies_block_cancellation(middle):
    text = f"CX q0 q1 if b0\n{middle}\nCX q0 q1 if b0\n"
    assert shorten.compact(text) == (text, {})


def test_commuting_and_charged_gates():
    text = "CX q0 q1\nCCX q2 q3 q1\nCX q0 q1\nCCX q2 q3 q1\nX q2\nX q2\n"
    assert shorten.compact(text) == ("CCX q2 q3 q1\nCCX q2 q3 q1\n", {"CX": 2, "X": 2})
    assert shorten.compact("Z q1 if b0\nZ q1 if b1\n")[1] == {}


def test_receipts_match(capsys):
    compare.main()
    result = json.loads(capsys.readouterr().out)
    expected = compare.read("comparison.json")
    for role in ("development", "confirmation"):
        # Only the three-error projections varied across platforms, by up to two ULPs.
        for row in expected[role]["combinations"].values():
            value = row["at_three_errors"]
            row["at_three_errors"] = pytest.approx(value, rel=0, abs=2 * math.ulp(value))
        rows = result[role]["combinations"]
        assert not rows["original_alternate"]["above_33_7"]
        assert rows["alternate_original"]["errors_passing"] == list(range(6))
        assert rows["alternate_alternate"]["errors_passing"] == list(range(8))
        assert result[role]["refit"]["chemistry_saving"] > 0
    assert result == expected
    assert result["public_fixtures"] == {"batches": 6, "mask_changes": 1536, "scored_failures": 0}


@pytest.mark.parametrize("field", ["circuit_sha256", "verified_shots", "value_errors", "toffoli_count"])
def test_mismatched_decoder_fails(field):
    row = compare.read("confirmation.json")["dqi"]
    expected = row["circuit_sha256"]
    row[field] = "stale" if field == "circuit_sha256" else row[field] + 1
    with pytest.raises(AssertionError):
        compare.check_dqi(row, expected)
