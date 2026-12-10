"""Native arithmetic for the checkpoint curvature handoff."""

from functools import cache
from typing import Any

from .rounded_product import add_with_borrowed_carry

SQUARE_ROWS_5 = (
    ((0,), 0),
    ((1,), 2),
    ((2,), 4),
    ((0, 1), 2),
    ((0, 2), 3),
    ((1, 2), 4),
    ((0, 3), 4),
    ((1, 3), 5),
    ((2, 3), 6),
    ((0, 4), 5),
    ((3,), 6),
    ((1, 4), 6),
    ((2, 4), 7),
    ((4,), 8),
    ((3, 4), 8),
)
SQUARE_ROWS_4 = (
    ((0,), 0),
    ((1,), 2),
    ((0, 1), 2),
    ((0, 2), 3),
    ((1, 2), 4),
    ((2,), 4),
    ((0, 3), 4),
    ((1, 3), 5),
    ((3,), 6),
    ((2, 3), 6),
)


def odd_product_in_place(
    builder: Any, high: Any, low_extended: Any, carry: Any, dirty: Any, *, inverse: bool = False
) -> None:
    """Map b to (2h+1)b using eleven low/output wires and disjoint workspace."""
    top = 9 - len(high)
    if len(high) not in (4, 5) or len(low_extended) != 11 or len(carry) != 2 or len(dirty) < top + 1:
        raise ValueError("Invalid high, low, carry, or dirty register width for the odd product")
    # The top row writes into clean padding on entry, so it needs no ripple.
    if not inverse:
        builder.init_and(low_extended[top], high, low_extended[top + 1 : 10])
    # Descending rows touch only higher bits. The active low bit still
    # holds the original control, including during the reversed traversal.
    for bit in range(top) if inverse else range(top - 1, -1, -1):
        add_with_borrowed_carry(
            builder,
            high,
            low_extended[bit + 1 :],
            carry,
            control=low_extended[bit],
            subtract=inverse,
            dirty=dirty,
        )
    if inverse:
        builder.del_and(low_extended[top], high, low_extended[top + 1 : 10])


def _toggle(builder: Any, controls: list[Any], target: Any, clean: Any, dirty: Any) -> None:
    count = len(controls)
    if count == 1:
        builder.cx(controls[0], target)
    elif count == 2:
        builder.ccx(*controls, target)
    elif len(clean):
        first, second = controls[:2]
        builder.init_and(first, second, clean[0])
        _toggle(builder, [clean[0], *controls[2:]], target, clean[1:], dirty)
        builder.del_and(first, second, clean[0])
    else:
        chain = dirty[: count - 2]

        def cascade() -> None:
            for i in reversed(range(1, len(chain))):
                builder.ccx(chain[i - 1], controls[i + 1], chain[i])
            builder.ccx(controls[0], controls[1], chain[0])
            for i in range(1, len(chain)):
                builder.ccx(chain[i - 1], controls[i + 1], chain[i])

        # Two passes cancel the contribution of the original dirty word.
        for _ in range(2):
            builder.ccx(chain[-1], controls[-1], target)
            cascade()


@cache
def _increment_plan(controls: int, width: int, clean: int) -> tuple[int, str]:
    raw = 0
    for count in range(controls, controls + width):
        used = min(clean, max(0, count - 2))
        tail = count - used
        raw += used + (tail - 1 if tail <= 2 else 4 * tail - 8)
    options = [(raw, "raw")]
    if clean and controls == 2:
        options.append((1 + _increment_plan(1, width, clean - 1)[0], "combine"))
    if clean and controls == 1 and width > 1:
        options.append((1 + _increment_plan(1, width - 1, clean - 1)[0], "propagate"))
    return min(options)


def _increment(builder: Any, controls: list[Any], word: Any, clean: Any, dirty: Any) -> None:
    _, mode = _increment_plan(len(controls), len(word), len(clean))
    if mode == "raw":
        for i in reversed(range(len(word))):
            _toggle(builder, [*controls, *word[:i]], word[i], clean, dirty)
        return
    propagated = mode == "propagate"
    first, second = (controls[0], word[0]) if propagated else controls
    builder.init_and(first, second, clean[0])
    _increment(builder, [clean[0]], word[1:] if propagated else word, clean[1:], dirty)
    builder.del_and(first, second, clean[0])
    if propagated:
        builder.cx(first, word[0])


def add_curvature_square(builder: Any, high: Any, product: Any, dirty: Any, *, inverse: bool = False) -> None:
    """Add the shifted square to a padded odd product, or undo the addition."""
    high_bits = len(high)
    if high_bits not in (4, 5) or len(product) != 10 + high_bits or len(dirty) < 2 * high_bits:
        raise ValueError("Invalid register width for the shifted curvature square")
    low_bits = 10 - high_bits
    word = product[low_bits:]
    rows = SQUARE_ROWS_4 if high_bits == 4 else SQUARE_ROWS_5
    # The upper word initially holds at most floor(max((2h+1)b)/2^low_bits).
    # Each row increases this conservative ceiling, identifying the clean suffix.
    ceiling = (((1 << (high_bits + 1)) - 1) * ((1 << low_bits) - 1)) >> low_bits
    schedule = []
    for controls, shift in rows:
        ceiling += 1 << shift
        schedule.append((controls, shift, ceiling.bit_length()))
    for controls, shift, width in reversed(schedule) if inverse else schedule:
        target = word[shift:width]
        if inverse:
            builder.x(target)
        _increment(builder, [high[index] for index in controls], target, word[width:], dirty)
        if inverse:
            builder.x(target)
