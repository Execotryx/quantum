"""Exact support and Boolean evidence for completing the B128 padding rows."""

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.chemistry.representation import batch_words, validate_tree

ORBITALS = 76
SHAPE = (18, 128, 23)
WORDS = ORBITALS - 1
WORD_BITS = 7
PACKET = 15
LOW_BANK = 64
PHYSICAL_ROWS = ORBITALS + SHAPE[0] * SHAPE[1]
FOLDED_ROWS = ORBITALS + SHAPE[0] // 2 * SHAPE[1]
PADDING_INDEX = SHAPE[1] - 1
MASKS = tuple(mask for mask in range(LOW_BANK) if mask.bit_count() > 1)

Array = NDArray[Any]
Decoder = Callable[[Array, Array], Array]


class PaddingRejected(ValueError):
    """A checked actual-table or declaration counterexample."""

    def __init__(self, code: str, **witness: Any):
        super().__init__(code)
        self.code = code
        self.witness = witness


@dataclass(frozen=True)
class EditableRow:
    folded: int
    physical: tuple[int, int]
    children: tuple[int, int]
    group_row: int
    pre_shift_row: int
    zero_weights: tuple[list[float], list[float]]


def array_identity(array: Array) -> dict[str, Any]:
    canonical = np.asarray(array, dtype=array.dtype.newbyteorder("<"), order="C")
    return {
        "sha256": hashlib.sha256(canonical.tobytes()).hexdigest(),
        "shape": list(canonical.shape),
        "dtype": canonical.dtype.str,
    }


def _validate_words(words: Array, rows: int) -> None:
    if (
        words.shape != (rows, WORDS)
        or words.dtype.kind not in "iu"
        or np.any((words < 0) | (words >= 1 << WORD_BITS))
    ):
        raise PaddingRejected("invalid_seven_bit_word_table", actual_shape=words.shape)


def support(weights: Array, vectors: Array, words: Array, folded_map: Array) -> tuple[EditableRow, ...]:
    """Check the routing independently from the body/header index convention."""
    _validate_words(words, PHYSICAL_ROWS)
    if weights.shape != SHAPE or weights.dtype.kind not in "fiu" or not np.isfinite(weights).all():
        raise PaddingRejected("invalid_weights")
    if vectors.shape != (*SHAPE[:2], ORBITALS) or vectors.dtype.kind != "f" or not np.isfinite(vectors).all():
        raise PaddingRejected("invalid_vectors")
    if folded_map.shape != (PHYSICAL_ROWS,) or folded_map.dtype.kind not in "iu":
        raise PaddingRejected("invalid_folded_map")
    raw_body = np.arange(PHYSICAL_ROWS - ORBITALS, dtype=np.int64)
    children, group_rows = np.divmod(raw_body, SHAPE[1])
    pairs = children // 2
    local = (group_rows + ORBITALS) % SHAPE[1]
    compact_parents = pairs ^ ((pairs & 1) * 6)
    expected = np.concatenate((9 * SHAPE[1] + np.arange(ORBITALS), SHAPE[1] * compact_parents + local))
    mismatches = np.flatnonzero(folded_map != expected)
    if mismatches.size:
        physical = mismatches[0]
        raise PaddingRejected(
            "incorrect_folded_address",
            physical=int(physical),
            expected=int(expected[physical]),
            actual=int(folded_map[physical]),
        )
    folded = fold_words(words, folded_map)
    expected_rows = tuple(range(2 * LOW_BANK - 1, SHAPE[0] * LOW_BANK, 2 * LOW_BANK))

    if not np.array_equal(vectors[::2], vectors[1::2]):
        difference = np.argwhere(vectors[::2] != vectors[1::2])[0]
        raise PaddingRejected(
            "unequal_sibling_vectors", pair=int(difference[0]), group_row=int(difference[1])
        )
    editable = []
    for folded_row in expected_rows:
        physical = np.flatnonzero(folded_map == folded_row)
        child, group_row = np.divmod(physical - ORBITALS, SHAPE[1])
        pre_shift = (group_row + ORBITALS) % SHAPE[1]
        if (
            physical.size != 2
            or child[0] % 2 != 0
            or child[1] != child[0] + 1
            or not np.all(pre_shift == PADDING_INDEX)
        ):
            raise PaddingRejected(
                "incorrect_padding_aliases", folded_row=folded_row, physical=physical.tolist()
            )
        coefficients = weights[child, group_row]
        if np.any(coefficients != 0):
            raise PaddingRejected(
                "nonzero_sibling_weight",
                folded_row=folded_row,
                physical=physical.tolist(),
                weights=coefficients.tolist(),
            )
        if not np.array_equal(folded[folded_row], folded[folded_row - PADDING_INDEX]):
            raise PaddingRejected("padding_control_row_is_not_the_original_duplicate", folded_row=folded_row)
        editable.append(
            EditableRow(
                folded_row,
                (int(physical[0]), int(physical[1])),
                (int(child[0]), int(child[1])),
                int(group_row[0]),
                int(pre_shift[0]),
                (coefficients[0].tolist(), coefficients[1].tolist()),
            )
        )
    both_zero = np.all(weights[::2] == 0, axis=-1) & np.all(weights[1::2] == 0, axis=-1)
    if np.count_nonzero(both_zero) != len(editable):
        raise PaddingRejected("unexpected_jointly_zero_rows", rows=np.argwhere(both_zero).tolist())
    return tuple(editable)


def fold_words(words: Array, folded_map: Array) -> Array:
    _validate_words(words, PHYSICAL_ROWS)
    if not np.array_equal(np.unique(folded_map), np.arange(FOLDED_ROWS)):
        raise PaddingRejected("invalid_folded_domain")
    folded = np.empty((FOLDED_ROWS, WORDS), dtype=words.dtype)
    folded[folded_map] = words
    unequal = np.flatnonzero(np.any(folded[folded_map] != words, axis=1))
    if unequal.size:
        raise PaddingRejected("unequal_sibling_words", physical=unequal.tolist())
    return folded


def complete_words(table: Array, editable: tuple[EditableRow, ...]) -> Array:
    """Replace each editable bank's last row using only original operands."""
    _validate_words(table, FOLDED_ROWS)
    indices = np.array([row.folded for row in editable], dtype=np.int64)
    if not np.array_equal(indices, np.arange(2 * LOW_BANK - 1, SHAPE[0] * LOW_BANK, 2 * LOW_BANK)):
        raise PaddingRejected("invalid_completion_support", rows=indices.tolist())
    reference = np.bitwise_xor.reduce(table[:LOW_BANK], axis=0)
    completed = table.copy()
    for index in indices:
        completed[index] = reference ^ np.bitwise_xor.reduce(table[index - (LOW_BANK - 1) : index], axis=0)
    return completed


def changed_cells(
    before: Array, after: Array, rows: tuple[EditableRow, ...], folded_map: Array
) -> list[dict[str, Any]]:
    _validate_words(after, PHYSICAL_ROWS)
    expected = complete_words(fold_words(before, folded_map), rows)[folded_map]
    wrong = np.argwhere(after != expected) if expected.shape == after.shape else None
    if wrong is None or wrong.size:
        raise PaddingRejected(
            "incorrect_completion", mismatching_cells=None if wrong is None else wrong.tolist()
        )
    return [
        {
            "folded": row.folded,
            "physical": row.physical,
            "column": int(column),
            "before": int(before[row.physical[0], column]),
            "after": int(after[row.physical[0], column]),
        }
        for row in rows
        for column in np.flatnonzero(before[row.physical[0]] != after[row.physical[0]])
    ]


def mobius(banks: Array) -> Array:
    """Transform disjoint, complete low-six banks along the low coordinate."""
    transformed = banks.copy()
    for bit in (1, 2, 4, 8, 16, 32):
        indices = np.flatnonzero(np.arange(LOW_BANK) & bit)
        transformed[:, indices] ^= transformed[:, indices ^ bit]
    return transformed


def relation_basis(values: list[int]) -> tuple[list[int], list[int]]:
    """Return original independent indices and kernel masks over GF(2)."""
    pivots: dict[int, tuple[int, int]] = {}
    independent, kernel = [], []
    for index, value in enumerate(values):
        mask = 1 << index
        while value:
            pivot = value.bit_length()
            if pivot not in pivots:
                pivots[pivot] = value, mask
                independent.append(index)
                break
            other, terms = pivots[pivot]
            value ^= other
            mask ^= terms
        if not value:
            kernel.append(mask)
    return independent, kernel


def truth_planes(words: Array, width: int) -> list[int]:
    return [
        int.from_bytes(np.packbits((column >> bit) & 1, bitorder="little").tobytes(), "little")
        for column in words.T
        for bit in range(width)
    ]


def _rank_witness(matrix: Array) -> dict[str, Any]:
    packed = [sum(int(word) << (WORD_BITS * column) for column, word in enumerate(row)) for row in matrix]
    independent, kernel = relation_basis(packed)
    return {
        "matrix": array_identity(matrix),
        "rank": len(independent),
        "independent_rows_zero_based": independent,
        "row_relations_hex": [hex(item) for item in kernel],
    }


def _differences(delta: Array) -> Array:
    padded = np.pad(delta, ((0, -len(delta) % LOW_BANK), (0, 0))).reshape(-1, LOW_BANK, PACKET)
    coefficients = mobius(padded)
    return coefficients[1:] ^ coefficients[:1]


def coefficient_audit(
    control: Array, candidate: Array, rows: tuple[EditableRow, ...], historical: Mapping[str, Any]
) -> list[dict[str, Any]]:
    """Reproduce the full and legal-prefix matrices, retaining exact witnesses."""
    if tuple(historical["nonlinear_low_monomials_in_rank_order"]) != MASKS:
        raise PaddingRejected("unexpected_archived_mask_order")
    _, parent_deltas = batch_words(control, PACKET, WORD_BITS)
    _, candidate_deltas = batch_words(candidate, PACKET, WORD_BITS)
    full_banks, remainder = divmod(FOLDED_ROWS, LOW_BANK)
    mutable_banks = np.array([row.folded // LOW_BANK - 1 for row in rows], dtype=np.int64)
    slots = []
    for slot, (parent, updated) in enumerate(zip(parent_deltas, candidate_deltas, strict=True)):
        before, after = _differences(parent), _differences(updated)
        if not np.array_equal(after[:, :-1], before[:, :-1]):
            raise PaddingRejected(
                "unexpected_coefficient_change",
                slot=slot,
                mismatches=np.argwhere(after[:, :-1] != before[:, :-1]).tolist(),
            )
        if np.any(after[mutable_banks, -1]):
            raise PaddingRejected("mutable_full_degree_rows_survive", slot=slot, banks=mutable_banks.tolist())
        immutable = np.delete(np.arange(full_banks - 1), mutable_banks)
        if not np.array_equal(after[immutable, -1], before[immutable, -1]):
            raise PaddingRejected("unchanged_full_degree_rows_differ", slot=slot, banks=immutable.tolist())
        records = []
        for mask in MASKS:
            count = full_banks - 1 + int(mask < remainder)
            before_full = _rank_witness(before[: full_banks - 1, mask])
            after_full = _rank_witness(after[: full_banks - 1, mask])
            records.append(
                {
                    "mask": mask,
                    "control_full": before_full,
                    "candidate_full": after_full,
                    "control_legal": before_full
                    if count == full_banks - 1
                    else _rank_witness(before[:count, mask]),
                    "candidate_legal": after_full
                    if count == full_banks - 1
                    else _rank_witness(after[:count, mask]),
                }
            )
        old = historical["slots"][slot]
        for archived, current in (
            ("full_bank_ranks", "control_full"),
            ("legal_prefix_ranks", "control_legal"),
        ):
            observed = [record[current]["rank"] for record in records]
            if observed != old[archived]:
                raise PaddingRejected(
                    "archived_ranks_not_reproduced",
                    slot=slot,
                    archived=archived,
                    expected=old[archived],
                    observed=observed,
                )
        if records[-1]["control_full"]["rank"] != 18 or records[-1]["candidate_full"]["rank"] != 9:
            raise PaddingRejected("unexpected_full_degree_rank", slot=slot, result=records[-1])
        slots.append(
            {
                "slot": slot,
                "changed_mask": LOW_BANK - 1,
                "vanished_difference_rows": mutable_banks.tolist(),
                "coefficients": records,
            }
        )
    return slots


def endpoint_audit(control: Array, candidate: Array, routed: Array) -> list[dict[str, Any]]:
    """Replay the entire original common affine kernel on both physical endpoints."""
    physical = len(routed)
    address = truth_planes(routed.reshape(-1, 1), 13)
    fixed = [(1 << (2 * physical)) - 1, *(item | (item << physical) for item in address)]
    parent, _ = batch_words(control, PACKET, WORD_BITS)
    updated, _ = batch_words(candidate, PACKET, WORD_BITS)
    recorded = []
    before = after = [0] * (PACKET * WORD_BITS)
    for slot, (original, completed) in enumerate(zip(parent, updated, strict=True)):
        old, new = truth_planes(original, WORD_BITS), truth_planes(completed, WORD_BITS)
        original_planes = [*fixed, *(a | (b << physical) for a, b in zip(before, old, strict=True))]
        _, kernel = relation_basis(original_planes)
        new_planes = [*fixed, *(a | (b << physical) for a, b in zip(after, new, strict=True))]
        for relation in kernel:
            residual = 0
            for column, plane in enumerate(new_planes):
                if relation & (1 << column):
                    residual ^= plane
            if residual:
                first = (residual & -residual).bit_length() - 1
                raise PaddingRejected(
                    "affine_endpoint_relation_changed",
                    slot=slot,
                    physical=first % physical,
                    endpoint=first // physical,
                    relation=hex(relation),
                )
        recorded.append(
            {
                "slot": slot,
                "physical_addresses_per_endpoint": physical,
                "relations_hex": [hex(item) for item in kernel],
            }
        )
        before, after = old, new
    return recorded


def declaration(
    original: Mapping[str, Array], physical_words: Array, rows: tuple[EditableRow, ...], decode: Decoder
) -> dict[str, Array]:
    edges = validate_tree(original["tree_edges"], ORBITALS, 0)
    physical = [address for row in rows for address in row.physical]
    decoded = np.asarray(decode(physical_words[physical] / (1 << (WORD_BITS - 1)), edges))
    if (
        decoded.shape != (len(physical), ORBITALS)
        or not np.isfinite(decoded).all()
        or not np.allclose(np.linalg.norm(decoded, axis=1), 1.0, atol=1e-12, rtol=0)
    ):
        raise PaddingRejected("invalid_normalized_decoder_output")
    vectors = original["U"].copy().reshape(-1, ORBITALS)
    vectors[np.asarray(physical) - ORBITALS] = decoded
    return {**original, "angle_words": physical_words.copy(), "U": vectors.reshape(original["U"].shape)}


def declaration_audit(
    original: Mapping[str, Array],
    candidate: Mapping[str, Array],
    expected: Mapping[str, Array],
    rows: tuple[EditableRow, ...],
    folded_map: Array,
) -> list[dict[str, Any]]:
    if set(candidate) != set(original):
        raise PaddingRejected(
            "malformed_declaration_fields", expected=sorted(original), actual=sorted(candidate)
        )
    ledger = changed_cells(original["angle_words"], candidate["angle_words"], rows, folded_map)
    for field in sorted(candidate):
        if array_identity(candidate[field]) != array_identity(expected[field]):
            raise PaddingRejected(
                "declaration_mismatch",
                field=field,
                expected=array_identity(expected[field]),
                actual=array_identity(candidate[field]),
            )
    return ledger
