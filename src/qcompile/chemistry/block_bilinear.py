"""Reversible block-bilinear ANGLE writer with shared high truth columns."""

from collections.abc import Iterator, Mapping, Sequence
from functools import lru_cache

from qcompile.io import identity

from .endpoint_composition import GateTape, gate_counts
from .endpoint_frames import set_indices

LOW_BITS = 6
HIGH_BITS = 5
LOW_ROWS = 1 << LOW_BITS
HIGH_ROWS = 1 << HIGH_BITS
ALL_HIGH = (1 << HIGH_ROWS) - 1
HIGH_WORK_REQUIRED = 4
ORDERS = ("mask", "degree")

type RowXor = tuple[int, int, int]
type Coefficients = tuple[int, ...]
type Factor = tuple[int, int]


@lru_cache(maxsize=32)
def _coefficients(items: tuple[tuple[int, int], ...]) -> tuple[Coefficients, ...]:
    planes = [[0] * HIGH_ROWS for _ in range(LOW_ROWS)]
    for address, word in items:
        high, low = divmod(address, LOW_ROWS)
        planes[low][high] = word
    for bit in range(LOW_BITS):
        component = 1 << bit
        for mask in range(LOW_ROWS):
            if mask & component:
                planes[mask] = [
                    value ^ prior for value, prior in zip(planes[mask], planes[mask ^ component], strict=True)
                ]
    return tuple(map(tuple, planes))


def coefficient_planes(delta: Mapping[int, int]) -> tuple[Coefficients, ...]:
    """Apply the low Möbius transform after an explicit off-domain zero extension."""
    if not delta or any(
        not 0 <= address < LOW_ROWS * HIGH_ROWS or word < 0 for address, word in delta.items()
    ):
        raise ValueError("Block-bilinear synthesis needs nonnegative folded transition words")
    return _coefficients(tuple(sorted(delta.items())))


@lru_cache(maxsize=512)
def factor_columns(rows: Coefficients) -> tuple[Factor, ...]:
    """Return high truth columns and output directions of an exact GF(2) factorization."""
    if len(rows) != HIGH_ROWS or any(row < 0 for row in rows):
        raise ValueError("A high coefficient matrix must have 32 nonnegative packed rows")
    columns = [0] * max(rows).bit_length()
    for high, row in enumerate(rows):
        for output in set_indices(row):
            columns[output] |= 1 << high
    basis: list[int] = []
    directions: list[int] = []
    pivots: dict[int, tuple[int, int]] = {}
    for output, column in enumerate(columns):
        residual, combination = column, 0
        while residual:
            pivot = residual.bit_length() - 1
            previous = pivots.get(pivot)
            if previous is None:
                unit = 1 << len(basis)
                pivots[pivot] = residual, combination ^ unit
                basis.append(column)
                directions.append(0)
                combination = unit
                break
            pattern, coefficients = previous
            residual ^= pattern
            combination ^= coefficients
        for factor in set_indices(combination):
            directions[factor] |= 1 << output
    return tuple(zip(basis, directions, strict=True))


def _blocks(planes: Sequence[Coefficients], capacity: int, order: str) -> tuple[tuple[int, ...], ...]:
    if not 1 <= capacity <= 8 or order not in ORDERS:
        raise ValueError("Unknown block order or low-cache capacity outside 1–8")
    masks = [mask for mask in range(1, LOW_ROWS) if any(planes[mask])]
    if order == "degree":
        masks.sort(key=lambda mask: (mask.bit_count(), mask))
    return tuple(tuple(masks[start : start + capacity]) for start in range(0, len(masks), capacity))


def basis_proposals(delta: Mapping[int, int], capacity: int, *, order: str) -> Iterator[RowXor | None]:
    """Identity first, then each elementary row pair across the ordered blocks."""
    blocks = _blocks(coefficient_planes(delta), capacity, order)
    yield None
    for source in range(capacity):
        for target in range(capacity):
            if source != target:
                for block, masks in enumerate(blocks):
                    if max(source, target) < len(masks):
                        yield block, source, target


@lru_cache(maxsize=1024)
def _high_anf(truth: int) -> tuple[tuple[int, ...], int, int]:
    values = [(truth >> high) & 1 for high in range(HIGH_ROWS)]
    for index in range(HIGH_BITS):
        component = 1 << index
        for mask in range(HIGH_ROWS):
            if mask & component:
                values[mask] ^= values[mask ^ component]
    masks = tuple(mask for mask, value in enumerate(values) if value)
    charge = sum(_monomial_charge(mask.bit_count()) for mask in masks)
    helper_count = max((max(0, mask.bit_count() - 2) for mask in masks), default=0)
    return masks, charge, helper_count


def _monomial_charge(degree: int) -> int:
    return max(0, 2 * degree - 3)


def _xor_monomial(
    tape: GateTape, addresses: Sequence[int], mask: int, target: int, scratch: Sequence[int]
) -> None:
    controls = tuple(addresses[index] for index in set_indices(mask))
    if not controls:
        tape.x(target)
    elif len(controls) == 1:
        tape.cx(controls[0], target)
    else:
        carry = controls[0]
        chain = []
        for i, control in enumerate(controls[1:-1]):
            step = carry, control, scratch[i]
            tape.ccx(*step)
            chain.append(step)
            carry = scratch[i]
        tape.ccx(carry, controls[-1], target)
        for step in reversed(chain):
            tape.ccx(*step)


def _fanout(
    tape: GateTape, outputs: Sequence[int], direction: int, low: int | None, high: int | None
) -> None:
    targets = tuple(outputs[index] for index in set_indices(direction))
    if low is not None and high is not None:
        pivot, *others = targets
        for target in others:
            tape.cx(pivot, target)
        tape.ccx(low, high, pivot)
        for target in reversed(others):
            tape.cx(pivot, target)
        return
    control = low if high is None else high
    if control is None:
        tape.x(targets)
    else:
        tape.cx(control, targets)


def _check_choice(row_xor: RowXor | None, blocks: Sequence[Sequence[int]]) -> None:
    if row_xor is not None:
        block, source, target = row_xor
        if (
            not 0 <= block < len(blocks)
            or not 0 <= source < len(blocks[block])
            or not 0 <= target < len(blocks[block])
            or source == target
        ):
            raise ValueError("Row-XOR proposal does not address two distinct rows in one low block")


def emit_block_bilinear(
    tape: GateTape,
    addresses: Sequence[int],
    outputs: Sequence[int],
    high_work: Sequence[int],
    low_caches: Sequence[int],
    delta: Mapping[int, int],
    *,
    order: str,
    row_xor: RowXor | None = None,
    details: bool = True,
) -> dict:
    """Emit complete updates, then repay both caches in their original preparation frames."""
    physical = (*addresses, *outputs, *high_work, *low_caches)
    if (
        len(addresses) != LOW_BITS + HIGH_BITS
        or len(high_work) < HIGH_WORK_REQUIRED
        or len(set(physical)) != len(physical)
        or min(physical) < 0
        or any(word >= 1 << len(outputs) for word in delta.values())
    ):
        raise ValueError("Invalid physical block-bilinear chart or writer output")
    planes = coefficient_planes(delta)
    blocks = _blocks(planes, len(low_caches), order)
    _check_choice(row_xor, blocks)

    first = len(tape.events)
    low_addresses, high_addresses = addresses[:LOW_BITS], addresses[LOW_BITS:]
    high_flag, high_helpers = high_work[0], high_work[1:HIGH_WORK_REQUIRED]
    low_helpers = high_work[:HIGH_WORK_REQUIRED]
    seen_high: set[int] = set()
    high_lifetimes = []
    low_lifetimes = []
    emitted_terms = dict.fromkeys(("constant", "pure_low", "pure_high", "bilinear"), 0)
    high_prepares = high_recreations = high_reuses = high_charge = peak_high = 0
    low_charge = transformations = 0

    def serve(block: int | None, matrices: Sequence[Coefficients], controls: Sequence[int | None]) -> None:
        nonlocal high_prepares, high_recreations, high_reuses, high_charge, peak_high
        groups: dict[int, list[tuple[int | None, int]]] = {}
        for matrix, low in zip(matrices, controls, strict=True):
            for high, direction in factor_columns(matrix):
                groups.setdefault(high, []).append((low, direction))
        for truth, products in groups.items():
            if truth == ALL_HIGH:
                emitted_terms["constant" if block is None else "pure_low"] += len(products)
                for low, direction in products:
                    _fanout(tape, outputs, direction, low, None)
                continue
            emitted_terms["pure_high" if block is None else "bilinear"] += len(products)
            monomials, charge, helpers = _high_anf(truth)
            positions = [len(tape.events) - first]
            for mask in monomials:
                _xor_monomial(tape, high_addresses, mask, high_flag, high_helpers)
            positions.append(len(tape.events) - first)
            for low, direction in products:
                _fanout(tape, outputs, direction, low, high_flag)
            positions.append(len(tape.events) - first)
            for mask in reversed(monomials):
                _xor_monomial(tape, high_addresses, mask, high_flag, high_helpers)
            positions.append(len(tape.events) - first)
            recreation = truth in seen_high
            high_prepares += 1
            high_charge += charge
            high_recreations += recreation
            high_reuses += len(products) - 1
            peak_high = max(peak_high, 1 + helpers)
            seen_high.add(truth)
            if details:
                high_lifetimes.append(
                    {
                        "block": block,
                        "wire": high_flag,
                        "truth": f"{truth:08x}",
                        "prepare_charge": charge,
                        "cleanup_charge": charge,
                        "recreated": recreation,
                        "products": [(low, hex(direction)) for low, direction in products],
                        "prepare_write_repay_cuts": positions,
                    }
                )

    serve(None, (planes[0],), (None,))
    for block, masks in enumerate(blocks):
        low = low_caches[: len(masks)]
        matrices = [planes[mask] for mask in masks]
        positions = [len(tape.events) - first]
        for mask, target in zip(masks, low, strict=True):
            _xor_monomial(tape, low_addresses, mask, target, low_helpers)
            low_charge += _monomial_charge(mask.bit_count())
            peak_high = max(peak_high, mask.bit_count() - 2)
        positions.append(len(tape.events) - first)

        transform = row_xor[1:] if row_xor is not None and block == row_xor[0] else None
        if transform is not None:
            source, target = transform
            tape.cx(low[source], low[target])
            # b_t = m_t + m_s, so the coefficient for b_s is A_s + A_t.
            matrices[source] = tuple(a ^ b for a, b in zip(matrices[source], matrices[target], strict=True))
            transformations += 1
        serve(block, matrices, low)
        if transform is not None:
            tape.cx(low[transform[0]], low[transform[1]])
        positions.append(len(tape.events) - first)

        for mask, target in reversed(tuple(zip(masks, low, strict=True))):
            _xor_monomial(tape, low_addresses, mask, target, low_helpers)
        positions.append(len(tape.events) - first)
        if details:
            low_lifetimes.append(
                {"block": block, "natural_masks": masks, "cache_wires": tuple(low), "cuts": positions}
            )

    counts = gate_counts(tape.events[first:] if first else tape.events)
    record: dict = {
        "order": order,
        "row_xor": row_xor,
        "counts": counts,
        "rank_sum": sum(emitted_terms.values()),
        "emitted_terms": emitted_terms,
        "high_first_creations": high_prepares - high_recreations,
        "high_recreations": high_recreations,
        "high_reuses": high_reuses,
        "high_prepare_charge": high_charge,
        "high_cleanup_charge": high_charge,
        "low_prepare_charge": low_charge,
        "low_cleanup_charge": low_charge,
        "low_basis_change_cx": 2 * transformations,
        "natural_monomials_per_block": tuple(map(len, blocks)),
        "used_high_wires": tuple(high_work[:peak_high]),
        "maximum_high_live": peak_high,
        "synthesis_extension": {
            "policy": "zero_outside_supplied_folded_rows",
            "domain_size": LOW_ROWS * HIGH_ROWS,
            "supplied_rows": len(delta),
            "legal_domain_proof": False,
        },
    }
    if details:
        record.update(
            block_masks=blocks,
            high_lifetimes=high_lifetimes,
            low_lifetimes=low_lifetimes,
            transition_sha256=identity(dict(delta)),
        )
    return record
