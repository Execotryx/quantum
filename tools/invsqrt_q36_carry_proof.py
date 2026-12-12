"""Exact carry scheduling and exhaustive differential row checks for Q36."""

from fractions import Fraction
from functools import cache


def schedule(slots: int) -> Fraction:
    """Seven carries, at most nine replays. The final high update costs one more."""

    @cache
    def visit(frontier, live, debts, left):
        if frontier == 7 and not live and not debts:
            return Fraction(0)
        choices = []
        available = (live << 1) | 1
        for i in range(min(frontier + 1, 7)):
            bit = 1 << i
            if live & bit:
                if i == frontier - 1 and frontier < 7:
                    continue
                cleared = visit(frontier, live ^ bit, debts, left)
                if not available & bit:
                    # With probability one half, the measured sign is owed.
                    cleared = (cleared + visit(frontier, live ^ bit, debts | bit, left)) / 2
                choices.append(cleared)
            elif available & bit and live.bit_count() < slots:
                replay = i < frontier
                if replay and (not left or not debts >> (i + 1)):
                    continue
                remaining = debts & ~(bit | bit << 1)
                choices.append(1 + visit(max(frontier, i + 1), live | bit, remaining, left - replay))
        return min(choices, default=Fraction(1 << 32))

    return 1 + visit(0, 0, 0, 9)


@cache
def planes(width):
    """Bit-parallel truth tables of all independent data inputs."""
    count = 1 << width
    ones = (1 << count) - 1
    return ones, [ones // ((1 << (1 << j)) + 1) << (1 << j) for j in range(width)]


def endpoints(lines, inputs, incoming, *, dirty_only=False):
    """Split on outcomes controlling computation. Keep phase-only signs symbolic."""
    ones, vectors = planes(len(inputs))
    initial = dict.fromkeys((f"q{i}" for i in range(36)), 0)
    initial.update(zip(inputs, vectors, strict=True))
    masks = {b: 2 << i for i, b in enumerate(incoming)}
    split = set()
    program = []
    for line in lines:
        body, _, guard = line.partition(" if ")
        op, *args = body.split()
        if dirty_only and op in ("Z", "CZ", "CCZ"):
            continue
        program.append((op, args, guard))
        if guard and op not in ("Z", "CZ"):
            split.add(guard)

    written = {args[-1] for op, args, _ in program if op in ("HMR", "BIT_INVERT")}
    if any(guard and guard not in written | set(incoming) for _, _, guard in program):
        raise ValueError("Undeclared incoming mask")

    def walk(start, q, bits, stack, phase):
        def sign(mask, value):
            while mask:
                bit = mask & -mask
                mask ^= bit
                phase[bit] = phase.get(bit, 0) ^ value
                if not phase[bit]:
                    del phase[bit]

        for pc in range(start, len(program)):
            op, args, guard = program[pc]
            if op == "POP_CONDITION":
                stack.pop()
                continue
            active = stack[-1]
            if guard:
                flag = bits.get(guard, 0)
                if active > 1 and flag > 1:
                    raise ValueError("Nonlinear classical condition")
                active *= flag
            if op == "PUSH_CONDITION":
                stack.append(active)
            elif not active:
                continue
            elif op == "BIT_INVERT":
                bits[args[0]] = bits.get(args[0], 0) ^ active
            elif op in ("Z", "CZ"):
                sign(active, q[args[0]] & q[args[-1]])
            elif active != 1:
                raise ValueError("Unresolved value guard")
            elif op == "HMR":
                wire, bit = args
                old = q[wire]
                q[wire] = 0
                if bit in split:
                    yield from walk(pc + 1, q.copy(), bits | {bit: 0}, stack.copy(), phase.copy())
                    outcome = 1
                else:
                    outcome = 1 << (pc + len(incoming) + 1)
                bits[bit] = outcome
                sign(outcome, old)
            elif op in ("X", "CX", "CCX"):
                if dirty_only:
                    q[args[-1]] = 1
                    continue
                control = ones
                for wire in args[:-1]:
                    control &= q[wire]
                q[args[-1]] ^= control
            else:
                raise ValueError("Unexpected row operation")
        if stack != [1]:
            raise ValueError("Unbalanced row")
        yield q, phase

    yield from walk(0, initial, masks, [1], {})


def compare(index, original, candidate):
    data = [24, 29, 25, 31, *range(15), 26, 23]
    inputs = [f"q{i}" for i in [*range(15, 22), *data[index : index + 9], data[index - 1] if index else 5]]
    masks = [f"b{438 - 7 * index + i}" for i in range(7)]
    expected = None
    totals = []
    for lines in (original, candidate):
        count = 0
        for result in endpoints(lines, inputs, masks):
            count += 1
            if expected is None:
                expected = result
            if any(result[0][f"q{i}"] for i in (22, 27, 34, 35)) or result != expected:
                raise ValueError(f"Row {index} changed values, phase or scratch")
        totals.append(count)
    return totals
