"""Checked common-basis and block-local tensor bounds for ANGLE writers."""

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import chain
from pathlib import Path
from typing import Literal

from qcompile.io import identity, sha256
from qcompile.portfolio import is_digest

from .block_bilinear import HIGH_ROWS, LOW_ROWS, RowXor, coefficient_planes, emit_block_bilinear
from .common_recovery import B128_WORDS, FOLDED_SELECTION, WRITER_SPLIT
from .endpoint_composition import GateEvent, GateTape
from .writer_bounds import COMPLETE_BANKS, FOLDED_SIZE
from .writer_composition import Member, verify_family, verify_member

type Domain = Literal["zero_extension", "complete_legal_banks"]
type Model = Literal["fixed_common_basis", "block_local"]
type Blocks = tuple[tuple[int, ...], ...]
type Stages = tuple[tuple[str, tuple[GateEvent, ...]], ...]

CHARGED = frozenset({"CCX", "INIT_AND"})
MEAN_TRANSFER = "each disjoint CCX or INIT_AND executed unconditionally once per visit"
WRAPPER_ORDER = ("route", "encode", "writer", "decode", "unroute")
ARITY = {"X": 1, "CX": 2, "CCX": 3, "INIT_AND": 3, "DEL_AND": 3}


@dataclass(frozen=True)
class TensorInputs:
    """The actual packed writer word table in physical low/high and output order."""

    words: tuple[int, ...]
    outputs: tuple[int, ...]
    map_sha256: str
    chart: tuple[tuple[int, ...], tuple[int, ...]] = WRITER_SPLIT

    def __post_init__(self) -> None:
        if (
            self.chart != WRITER_SPLIT
            or not self.outputs
            or len(self.outputs) != len(set(self.outputs))
            or not set(self.outputs) <= set(B128_WORDS)
            or not is_digest(self.map_sha256)
            or len(self.words) != HIGH_ROWS * LOW_ROWS
            or any(type(word) is not int or not 0 <= word < 1 << len(self.outputs) for word in self.words)
        ):
            raise ValueError("Invalid ANGLE tensor inputs, chart or physical output order")

    def matrix_words(self, domain: Domain) -> tuple[int, ...]:
        if domain == "complete_legal_banks":
            return self.words[: COMPLETE_BANKS * LOW_ROWS]
        if domain != "zero_extension" or any(self.words[FOLDED_SIZE:]):
            raise ValueError("Tensor words do not have the declared zero extension")
        return self.words


@dataclass(frozen=True)
class Wrapper:
    stage_sha256: str
    charge: int

    def __post_init__(self) -> None:
        if not is_digest(self.stage_sha256) or type(self.charge) is not int or self.charge < 0:
            raise ValueError("Wrapper requires a checked event identity and nonnegative charge")


def wrapper(stages: Stages, width: int) -> Wrapper:
    """Validate linear tape syntax and independently count disjoint wrapper events."""
    if tuple(label for label, _ in stages) != WRAPPER_ORDER:
        raise ValueError("Missing or unordered ANGLE wrapper stages")
    for _, events in stages:
        if any(
            ARITY.get(event.operation) != len(event.wires)
            or len(set(event.wires)) != len(event.wires)
            or any(type(wire) is not int or not 0 <= wire < width for wire in event.wires)
            for event in events
        ):
            raise ValueError("Unproved gate grammar or invalid physical wire")
    owned = tuple(
        (label, tuple((event.operation, event.wires) for event in events))
        for label, events in stages
        if label != "writer"
    )
    return Wrapper(identity(owned), sum(op in CHARGED for _, events in owned for op, _ in events))


def partition(masks: Sequence[int], capacity: int, order: str) -> Blocks:
    """Construct one of the registered contiguous mask/degree partitions."""
    if not 1 <= capacity < LOW_ROWS or order not in {"mask", "degree"}:
        raise ValueError("Invalid ANGLE tensor partition policy")
    ordered = sorted(masks) if order == "mask" else sorted(masks, key=lambda x: (x.bit_count(), x))
    return tuple(tuple(ordered[i : i + capacity]) for i in range(0, len(ordered), capacity))


def active_low_masks(words: Sequence[int]) -> tuple[int, ...]:
    coefficients = coefficient_planes(dict(enumerate(words)))
    return tuple(mask for mask in range(1, LOW_ROWS) if any(coefficients[mask]))


def _insert(row: int, pivots: dict[int, int]) -> bool:
    while row:
        pivot = row.bit_length() - 1
        if pivot not in pivots:
            pivots[pivot] = row
            return True
        row ^= pivots[pivot]
    return False


def _independent_rows(rows: Sequence[int]) -> tuple[int, ...]:
    pivots: dict[int, int] = {}
    return tuple(i for i, row in enumerate(rows) if _insert(row, pivots))


def _low_pivot_rank(rows: Sequence[int]) -> int:
    pivots: dict[int, int] = {}
    for row in rows:
        while row:
            bit = row & -row
            if bit not in pivots:
                pivots[bit] = row
                break
            row ^= pivots[bit]
    return len(pivots)


def _transpose(rows: Sequence[int]) -> tuple[int, ...]:
    columns = [0] * max(rows, default=0).bit_length()
    for position, row in enumerate(rows):
        while row:
            bit = row & -row
            columns[bit.bit_length() - 1] |= 1 << position
            row ^= bit
    return tuple(columns)


def _subset_coefficients(words: Sequence[int]) -> tuple[tuple[int, ...], ...]:
    """Independent coefficient extraction by direct subset parity."""
    coefficients = []
    for mask in range(LOW_ROWS):
        values = [0] * (len(words) // LOW_ROWS)
        subset = mask
        while True:
            for high, value in enumerate(words[subset::LOW_ROWS]):
                values[high] ^= value
            if subset == 0:
                break
            subset = (subset - 1) & mask
        coefficients.append(tuple(values))
    return tuple(coefficients)


def _mixed_rows(coefficients: Sequence[Sequence[int]]) -> tuple[tuple[int, ...], ...]:
    return tuple(tuple(value ^ bank[0] for value in bank[1:]) for bank in coefficients)


def _vector_rows(matrices: Sequence[tuple[int, ...]]) -> list[tuple[int, ...]]:
    rows = [(0,) * len(matrices[0])]
    for vector in range(1, 1 << len(matrices)):
        bit = vector & -vector
        rows.append(
            tuple(a ^ b for a, b in zip(rows[vector ^ bit], matrices[bit.bit_length() - 1], strict=True))
        )
    return rows[1:]


def _span_add(span: set[int], vector: int) -> None:
    if vector not in span:
        span.update({value ^ vector for value in span})


def _threshold_spans(weights: tuple[int, ...]) -> tuple[int, ...]:
    # Any independent full basis needs at least d-rank(S_t) vectors above threshold t.
    by_weight: dict[int, list[int]] = {}
    for vector, weight in enumerate(weights, 1):
        by_weight.setdefault(weight, []).append(vector)
    span = {0}
    ranks = []
    for threshold in range(max(weights)):
        for vector in by_weight.get(threshold, ()):
            _span_add(span, vector)
        ranks.append(len(span).bit_length() - 1)
    return tuple(ranks)


@dataclass(frozen=True)
class BasisBlock:
    weights: tuple[int, ...]
    attaining_vectors: tuple[int, ...]
    threshold_ranks: tuple[int, ...]

    @property
    def rank(self) -> int:
        return sum(self.weights[vector - 1] for vector in self.attaining_vectors)


@dataclass(frozen=True)
class FlatBlock:
    independent_rows: tuple[int, ...]

    @property
    def rank(self) -> int:
        return len(self.independent_rows)


@dataclass(frozen=True)
class TensorCertificate:
    model: Model
    domain: Domain
    projection_sha256: str
    map_sha256: str
    outputs: tuple[int, ...]
    chart: tuple[tuple[int, ...], tuple[int, ...]]
    blocks: Blocks
    wrapper: Wrapper
    witnesses: tuple[BasisBlock | FlatBlock, ...]

    @property
    def mixed_floor(self) -> int:
        return sum(block.rank for block in self.witnesses)

    @property
    def floor(self) -> int:
        return self.wrapper.charge + self.mixed_floor

    def record(self) -> dict:
        return {
            "schema": "angle-writer-tensor-certificate-v1",
            **asdict(self),
            "event_ownership": "each mixed product serves one natural-low block and one fixed output XOR",
            "low_form_grammar": (
                "one common invertible low basis per block"
                if self.model == "fixed_common_basis"
                else "arbitrary product-specific low forms confined to one block"
            ),
            "free": ["pure_terms", "preparation", "cleanup", "basis_changes"],
            "mean_transfer": MEAN_TRANSFER,
            "mixed_floor": self.mixed_floor,
            "floor": self.floor,
        }


def _check_blocks(blocks: Blocks, coefficients: Sequence[Sequence[int]], model: Model) -> None:
    active = {mask for mask in range(1, LOW_ROWS) if any(coefficients[mask])}
    masks = tuple(chain.from_iterable(blocks))
    if (
        any(not block or (len(block) > 8 and model == "fixed_common_basis") for block in blocks)
        or len(masks) != len(set(masks))
        or not active <= set(masks) <= set(range(1, LOW_ROWS))
    ):
        raise ValueError("Blocks must cover the active low support with disjoint ownership")


def _basis_witness(matrices: Sequence[tuple[int, ...]]) -> BasisBlock:
    weights = tuple(len(_independent_rows(rows)) for rows in _vector_rows(matrices))
    pivots: dict[int, int] = {}
    order = sorted(range(1, len(weights) + 1), key=lambda vector: (weights[vector - 1], vector))
    selected = tuple(vector for vector in order if _insert(vector, pivots))
    return BasisBlock(weights, selected, _threshold_spans(weights))


def tensor_certificate(
    source: TensorInputs, wrapper_proof: Wrapper, blocks: Blocks, *, model: Model, domain: Domain
) -> TensorCertificate:
    if model not in {"fixed_common_basis", "block_local"} or (
        model == "block_local" and domain != "complete_legal_banks"
    ):
        raise ValueError("Unsupported ANGLE tensor certificate model or domain")
    words = source.matrix_words(domain)
    coefficients = tuple(row[: len(words) // LOW_ROWS] for row in coefficient_planes(dict(enumerate(words))))
    _check_blocks(blocks, coefficients, model)
    mixed = _mixed_rows(coefficients)
    witnesses: tuple[BasisBlock | FlatBlock, ...]
    if model == "fixed_common_basis":
        witnesses = tuple(_basis_witness(tuple(mixed[mask] for mask in block)) for block in blocks)
    else:
        witnesses = tuple(
            FlatBlock(_independent_rows(tuple(chain.from_iterable(mixed[mask] for mask in block))))
            for block in blocks
        )
    return TensorCertificate(
        model,
        domain,
        identity(words),
        source.map_sha256,
        source.outputs,
        source.chart,
        blocks,
        wrapper_proof,
        witnesses,
    )


def verify_tensor_certificate(proof: TensorCertificate, source: TensorInputs, wrapper_proof: Wrapper) -> None:
    """Check all ranks, threshold optima and wrapper binding independently."""
    if proof.model not in {"fixed_common_basis", "block_local"} or (
        proof.model == "block_local" and proof.domain != "complete_legal_banks"
    ):
        raise ValueError("Unknown tensor certificate scope")
    words = source.matrix_words(proof.domain)
    if (
        proof.projection_sha256 != identity(words)
        or proof.map_sha256 != source.map_sha256
        or proof.outputs != source.outputs
        or proof.chart != source.chart
        or proof.wrapper != wrapper_proof
    ):
        raise ValueError("Tensor certificate scientific projection or wrapper differs")
    coefficients = _subset_coefficients(words)
    _check_blocks(proof.blocks, coefficients, proof.model)
    mixed = _mixed_rows(coefficients)
    for block, witness in zip(proof.blocks, proof.witnesses, strict=True):
        matrices = tuple(mixed[mask] for mask in block)
        if proof.model == "fixed_common_basis" and isinstance(witness, BasisBlock):
            _check_basis(matrices, witness)
        elif proof.model == "block_local" and isinstance(witness, FlatBlock):
            rows = tuple(chain.from_iterable(matrices))
            independent = witness.independent_rows
            if (
                any(type(i) is not int or not 0 <= i < len(rows) for i in independent)
                or _low_pivot_rank(tuple(rows[i] for i in independent)) != len(independent)
                or _low_pivot_rank(_transpose(rows)) != len(independent)
            ):
                raise ValueError("Transposed-rank check rejected block-local witness")
        else:
            raise ValueError("Incorrect witness model")


def _check_basis(matrices: tuple[tuple[int, ...], ...], witness: BasisBlock) -> None:
    dimension = len(matrices)
    weights = []
    for vector in range(1, 1 << dimension):
        rows = [0] * len(matrices[0])
        for i, matrix in enumerate(matrices):
            if vector >> i & 1:
                for bank, value in enumerate(matrix):
                    rows[bank] ^= value
        weights.append(_low_pivot_rank(rows))
    selected = witness.attaining_vectors
    if len(selected) != dimension or any(
        type(vector) is not int or not 0 < vector <= len(weights) for vector in selected
    ):
        raise ValueError("Common-basis witness selects out-of-range or incomplete vectors")
    span = {0}
    for vector in selected:
        _span_add(span, vector)
    thresholds = _threshold_spans(tuple(weights))
    if (
        witness.weights != tuple(weights)
        or len(span) != 1 << dimension
        or witness.threshold_ranks != thresholds
        or witness.rank != sum(dimension - rank for rank in thresholds)
    ):
        raise ValueError("Independent threshold/rank check rejected common-basis witness")


@dataclass(frozen=True)
class DirectionalFloor:
    slot: int
    certificate_sha256: str
    mixed_floor: int
    wrapped_floor: int


def ordered_floors(
    forward: Sequence[DirectionalFloor], reverse: Sequence[DirectionalFloor], allowance: Fraction
) -> dict:
    """Sum the verified members in traversal order without inferring the return schedule."""
    slots = tuple(range(len(forward)))
    if (
        not slots
        or tuple(row.slot for row in forward) != slots
        or tuple(row.slot for row in reverse) != slots[::-1]
        or type(allowance) is not Fraction
        or allowance < 0
        or any(
            not is_digest(row.certificate_sha256) or not 0 <= row.mixed_floor <= row.wrapped_floor
            for row in chain(forward, reverse)
        )
    ):
        raise ValueError("Invalid exact allowance or incomplete directional floors")
    forward_floor = sum(member.wrapped_floor for member in forward)
    reverse_floor = sum(member.wrapped_floor for member in reverse)
    combined = forward_floor + reverse_floor
    return {
        "outcome": "scoped_exclusion" if combined > allowance else "inconclusive",
        "forward": forward_floor,
        "reverse": reverse_floor,
        "combined": combined,
        "ordered_forward": [asdict(member) for member in forward],
        "ordered_reverse": [asdict(member) for member in reverse],
        "allowance": str(allowance),
        "achieved_candidate": False,
        "budget_admitted": False,
    }


def _source_identity(root: Path, pins: Mapping[str, str]) -> str:
    required = {
        "src/qcompile/chemistry/block_bilinear.py",
        "src/qcompile/chemistry/writer_composition.py",
        "src/qcompile/chemistry/writer_tensor_bounds.py",
        "src/qcompile/chemistry/endpoint_composition.py",
    }
    if not required <= pins.keys():
        raise ValueError("Required emitter, replay or certificate source is unpinned")
    resolved_root = root.resolve()
    for name, digest in pins.items():
        path = (root / name).resolve()
        if not path.is_relative_to(resolved_root) or not path.is_file() or sha256(path) != digest:
            raise ValueError("Source closure differs from the registered dependency identities")
    return identity(dict(pins))


def check_member_applicability(
    proof: TensorCertificate,
    member: Member,
    *,
    root: Path,
    source_pins: Mapping[str, str],
    order: str | None,
    row_xor: RowXor | None = None,
    require_receipt: Mapping[str, object] | None = None,
) -> dict:
    """Establish ownership by exact re-emission and replay of the supported block writer."""
    if order is None or not source_pins:
        return {"outcome": "premise_unproved", "reason": "No verified typed schedule/source premise"}
    try:
        source_id = _source_identity(root, source_pins)
        wrapped = wrapper(member.stages, member.allocation.width)
        member.allocation.validate(member.prepared)
        table = member.prepared.delta
        source = TensorInputs(
            tuple(table.get(address, 0) for address in range(LOW_ROWS * HIGH_ROWS)),
            member.prepared.active,
            member.prepared.map_sha256,
        )
        tape = GateTape()
        ledger = emit_block_bilinear(
            tape,
            FOLDED_SELECTION,
            source.outputs,
            member.allocation.high,
            member.allocation.low,
            table,
            order=order,
            row_xor=row_xor,
        )
        if tuple(tape.events) != dict(member.stages)["writer"] or ledger["block_masks"] != proof.blocks:
            raise ValueError("Actual writer uses a different product or block grammar")
        verify_member(member)
        verify_tensor_certificate(proof, source, wrapped)
        receipt = {
            "schema": "angle-writer-tensor-applicability-v1",
            "certificate_sha256": identity(proof.record()),
            "full_table_sha256": identity(source.words),
            "support_sha256": member.prepared.support_sha256,
            "encoding_sha256": source.map_sha256,
            "extension": "zero_outside_supplied_folded_rows",
            "source_sha256": source_id,
            "allocation": asdict(member.allocation),
            "schedule_sha256": identity(
                [
                    (label, [(event.operation, event.wires) for event in events])
                    for label, events in member.stages
                ]
            ),
            "mean_transfer": MEAN_TRANSFER,
            "directional_floor": proof.floor,
        }
        if require_receipt is not None and identity(receipt) != identity(dict(require_receipt)):
            raise ValueError("Stored applicability receipt does not bind this candidate")
    except ValueError as error:
        return {"outcome": "not_applicable", "reason": str(error)}
    return {"outcome": "applicable", "receipt": receipt}


@dataclass(frozen=True)
class ObservedTensorMember:
    """One actually emitted member in one directional traversal."""

    slot: int
    proof: TensorCertificate
    member: Member
    order: str | None
    row_xor: RowXor | None = None


def scoped_tensor_gate(
    forward: Sequence[ObservedTensorMember],
    reverse: Sequence[ObservedTensorMember],
    allowance: Fraction,
    *,
    root: Path,
    source_pins: Mapping[str, str],
) -> dict:
    """Stop only a proved excluded schedule under the caller's registered cost tuple."""
    slots = tuple(range(5))
    if (
        tuple(observed.slot for observed in forward) != slots
        or tuple(observed.slot for observed in reverse) != slots[::-1]
        or any(
            left.member.prepared.support_sha256 != right.member.prepared.support_sha256
            for left, right in zip(forward, reversed(reverse), strict=True)
        )
    ):
        return {
            "outcome": "not_applicable",
            "reason": "Incomplete or different directional endpoint compositions",
            "budget_admitted": False,
            "achieved_candidate": False,
        }
    directions: list[list[DirectionalFloor]] = []
    receipts: list[dict] = []
    for traversal in (forward, reverse):
        floors = []
        for observed in traversal:
            application = check_member_applicability(
                observed.proof,
                observed.member,
                root=root,
                source_pins=source_pins,
                order=observed.order,
                row_xor=observed.row_xor,
            )
            if application["outcome"] != "applicable":
                return {**application, "achieved_candidate": False, "budget_admitted": False}
            receipt = application["receipt"]
            receipts.append(receipt)
            floors.append(
                DirectionalFloor(
                    observed.slot,
                    receipt["certificate_sha256"],
                    observed.proof.mixed_floor,
                    observed.proof.floor,
                )
            )
        directions.append(floors)
    try:
        verify_family(tuple(observed.member for observed in forward))
        verify_family(tuple(observed.member for observed in reversed(reverse)))
    except ValueError as error:
        return {
            "outcome": "not_applicable",
            "reason": str(error),
            "budget_admitted": False,
            "achieved_candidate": False,
        }
    return {
        **ordered_floors(directions[0], directions[1], allowance),
        "applicability_receipts": receipts,
    }
