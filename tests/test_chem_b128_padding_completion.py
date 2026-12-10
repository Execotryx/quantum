"""Synthetic controls for B128 padding support, algebra and declaration."""

import numpy as np
import pytest

from qcompile.chemistry.padding_completion import (
    FOLDED_ROWS,
    MASKS,
    ORBITALS,
    PHYSICAL_ROWS,
    SHAPE,
    WORD_BITS,
    WORDS,
    PaddingRejected,
    changed_cells,
    coefficient_audit,
    complete_words,
    declaration,
    declaration_audit,
    endpoint_audit,
    fold_words,
    mobius,
    support,
)
from qcompile.chemistry.representation import reconstruct
from qcompile.io import sha256, write_json
from tools.chem_b128_complete_padding import CONTROL, FORMAT, qualified_handoff, run
from tools.chem_b128_pad_address import addresses


@pytest.fixture
def b128():
    rng = np.random.default_rng(128)
    folded = rng.integers(0, 1 << WORD_BITS, size=(FOLDED_ROWS, WORDS))
    for row in range(127, SHAPE[0] * 64, 128):
        folded[row] = folded[row - 127]
    parent, local = addresses(compact_header=True)
    mapping = parent * 128 + local
    words = folded[mapping]
    vectors = np.zeros((*SHAPE[:2], ORBITALS))
    vectors[:, :, 0] = 1
    weights = np.ones(SHAPE)
    weights[:, 51] = 0
    weights[0, 0] = 0  # One-sided exclusivity does not make the pair editable.
    edges = np.stack((np.zeros(WORDS, dtype=np.int64), np.arange(1, ORBITALS)), axis=1)
    arrays = {
        "W": weights,
        "U": vectors,
        "angle_words": words,
        "tree_edges": edges,
        "H1_I": np.asarray(2.0),
        "H2_I": np.zeros((SHAPE[0], SHAPE[2])),
        "Hsym_lower": np.zeros(2926),
    }
    return arrays, mapping, folded


def _decoder(theta_over_pi, edges):
    return np.stack(
        [
            reconstruct(np.rint(values * 64), 7, edges, ORBITALS, 0, radians_per_unit=np.pi)
            for values in theta_over_pi
        ]
    )


def test_synthetic_completion_all_columns_and_rank(b128):
    arrays, mapping, table = b128
    original_words = arrays["angle_words"].copy()
    rows = support(arrays["W"], arrays["U"], arrays["angle_words"], mapping)
    assert tuple(row.folded for row in rows) == tuple(range(127, 1152, 128))
    assert all(row.group_row == 51 and row.pre_shift_row == 127 for row in rows)
    candidate = complete_words(table, rows)
    np.testing.assert_array_equal(candidate, complete_words(table, rows))
    for row in rows:
        expected = np.bitwise_xor.reduce(table[:64], axis=0)
        for value in table[row.folded - 63 : row.folded]:
            expected ^= value
        np.testing.assert_array_equal(candidate[row.folded], expected)
    np.testing.assert_array_equal(arrays["angle_words"], original_words)
    np.testing.assert_array_equal(fold_words(original_words, mapping), table)
    old = {"full_bank_ranks": [18] * 57, "legal_prefix_ranks": [19 if mask < 12 else 18 for mask in MASKS]}
    evidence = coefficient_audit(
        table,
        candidate,
        rows,
        {
            "nonlinear_low_monomials_in_rank_order": MASKS,
            "slots": [old] * 5,
        },
    )
    for slot in evidence:
        assert slot["coefficients"][-1]["candidate_full"]["rank"] == 9
        assert slot["coefficients"][-1]["control_full"]["rank"] == 18
        assert sum(entry["candidate_legal"]["rank"] for entry in slot["coefficients"]) == 1024
        assert all(entry["control_full"] == entry["candidate_full"] for entry in slot["coefficients"][:-1])
    with pytest.raises(PaddingRejected, match="archived_ranks_not_reproduced"):
        coefficient_audit(
            table,
            candidate,
            rows,
            {
                "nonlinear_low_monomials_in_rank_order": MASKS,
                "slots": [{"full_bank_ranks": [17] * 57, "legal_prefix_ranks": old["legal_prefix_ranks"]}]
                * 5,
            },
        )


def test_synthetic_mobius_matches_subset_enumeration():
    rng = np.random.default_rng(63)
    values = rng.integers(0, 128, size=(2, 64, 75))
    independent = np.empty_like(values)
    for mask in range(64):
        independent[:, mask] = np.bitwise_xor.reduce(
            values[:, [low for low in range(64) if low & mask == low]], axis=1
        )
    np.testing.assert_array_equal(mobius(values), independent)
    np.testing.assert_array_equal(mobius(mobius(values)), values)


@pytest.mark.parametrize(
    ("damage", "diagnostic"),
    [
        ("nonzero", "nonzero_sibling_weight"),
        ("near_zero", "nonzero_sibling_weight"),
        ("nan", "invalid_weights"),
        ("shift", "incorrect_folded_address"),
        ("header", "incorrect_folded_address"),
        ("word", "invalid_seven_bit_word_table"),
        ("alias", "unequal_sibling_words"),
    ],
)
def test_synthetic_support_rejects_bad_inputs(b128, damage, diagnostic):
    arrays, mapping, _ = b128
    if damage == "nonzero":
        arrays["W"][1, 51, 0] = 0.125
    elif damage == "near_zero":
        arrays["W"][1, 51, 0] = np.nextafter(0.0, 1.0)
    elif damage == "nan":
        arrays["W"][1, 51, 0] = np.nan
    elif damage == "shift":
        mapping[ORBITALS + 51] -= 1
    elif damage == "header":
        mapping[0] += 1
    elif damage == "word":
        arrays["angle_words"][0, 0] = 128
    else:
        arrays["angle_words"][ORBITALS + 51, 0] ^= 1
    with pytest.raises(PaddingRejected, match=diagnostic):
        support(arrays["W"], arrays["U"], arrays["angle_words"], mapping)


def test_synthetic_declaration_checks_vectors_immutable_fields_and_both_aliases(b128):
    arrays, mapping, table = b128
    original = arrays["angle_words"]
    rows = support(arrays["W"], arrays["U"], original, mapping)
    completed = complete_words(table, rows)[mapping]
    expected = declaration(arrays, completed, rows, _decoder)
    ledger = declaration_audit(arrays, expected, expected, rows, mapping)
    assert set(entry["column"] for entry in ledger) == set(range(WORDS))
    assert all(len(entry["physical"]) == 2 for entry in ledger)
    assert np.array_equal(expected["U"][:, 51], expected["U"][np.arange(SHAPE[0]) ^ 1, 51])
    assert np.array_equal(expected["U"][:, :51], arrays["U"][:, :51])
    assert np.array_equal(expected["U"][:, 52:], arrays["U"][:, 52:])
    for address in (0, rows[0].physical[0]):
        mutation = completed.copy()
        mutation[address, 0] ^= 1
        with pytest.raises(PaddingRejected, match="incorrect_completion"):
            changed_cells(original, mutation, rows, mapping)
    reordered = completed.reshape(PHYSICAL_ROWS, 5, 15)[:, ::-1].reshape(completed.shape)
    with pytest.raises(PaddingRejected, match="incorrect_completion"):
        changed_cells(original, reordered, rows, mapping)
    reversed_bits = np.zeros_like(completed)
    for bit in range(7):
        reversed_bits |= ((completed >> bit) & 1) << (6 - bit)
    with pytest.raises(PaddingRejected, match="incorrect_completion"):
        changed_cells(original, reversed_bits, rows, mapping)
    with pytest.raises(PaddingRejected, match="malformed_declaration_fields"):
        declaration_audit(
            arrays, {key: value for key, value in expected.items() if key != "H1_I"}, expected, rows, mapping
        )
    for field in ("U", "H1_I", "tree_edges"):
        mutation = expected[field].copy()
        mutation.flat[0] += 1
        with pytest.raises(PaddingRejected, match="declaration_mismatch") as exc:
            declaration_audit(arrays, {**expected, field: mutation}, expected, rows, mapping)
        assert exc.value.witness["field"] == field
    wrong_angles = declaration(arrays, completed, rows, lambda angles, edges: _decoder(angles / 2, edges))
    with pytest.raises(PaddingRejected, match="declaration_mismatch") as exc:
        declaration_audit(arrays, wrong_angles, expected, rows, mapping)
    assert exc.value.witness["field"] == "U"


def test_synthetic_common_affine_relation_preserves_address_terms(b128):
    arrays, mapping, table = b128
    rows = support(arrays["W"], arrays["U"], arrays["angle_words"], mapping)
    for column in range(0, 75, 15):
        table[:, column + 1] = table[:, column] ^ (np.arange(FOLDED_ROWS) & 1)
    expected = complete_words(table, rows)
    parent, low = addresses(compact_header=True)
    raw = np.arange(PHYSICAL_ROWS)
    borrowed = (low < 76) & ((raw // 128 & 1) == 0)
    routed = low | (raw & 128) | (parent << 8) | (borrowed.astype(np.int64) << 12)
    receipts = endpoint_audit(table[mapping], expected[mapping], routed)
    assert len(receipts) == 5
    assert all(
        record["physical_addresses_per_endpoint"] == 2380 and record["relations_hex"] for record in receipts
    )
    expected[127, 16] ^= 1
    with pytest.raises(PaddingRejected, match="affine_endpoint_relation_changed"):
        endpoint_audit(table[mapping], expected[mapping], routed)


@pytest.mark.parametrize(
    ("mutated", "status"),
    [
        ("wrong_asset_path", 2),
        ("missing/padded.npz", 3),
    ],
)
def test_missing_asset_and_path_diagnostics(tmp_path, mutated, status):
    asset = "../escape.npz" if mutated == "wrong_asset_path" else mutated
    plan = tmp_path / "plan.json"
    write_json(plan, {"format": FORMAT, "asset": asset, "control_sha256": CONTROL})
    assert run("inspect", plan, sha256(plan), tmp_path / "attempt") == status


def test_synthetic_or_unbound_receipts_are_ineligible(tmp_path):
    path = tmp_path / "candidate-table.npz"
    path.write_bytes(b"synthetic")
    receipt = tmp_path / "receipt.json"
    synthetic = {
        "format": FORMAT,
        "requested_stage": "complete",
        "registration_sha256": "a" * 64,
        "control_sha256": CONTROL,
        "outcome": "completed",
        "evidence_level": "decoded_pass",
        "scope": {"data_kind": "synthetic"},
    }
    write_json(receipt, synthetic)
    with pytest.raises(ValueError, match="handoff gate"):
        qualified_handoff(synthetic, path, "a" * 64, sha256(receipt), receipt)
    with pytest.raises(ValueError, match="handoff gate"):
        qualified_handoff(synthetic, path, "a" * 64, "f" * 64, receipt)
    for level in ("native_family_pass", "portable_algebra", "decoded_pass"):
        record = {**synthetic, "scope": {"data_kind": "registered_table"}, "evidence_level": level}
        write_json(receipt, record, replace=True)
        with pytest.raises(ValueError, match="handoff gate"):
            qualified_handoff(record, path, "a" * 64, sha256(receipt), receipt)
