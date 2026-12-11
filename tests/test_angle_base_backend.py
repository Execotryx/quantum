from pathlib import Path

import pytest

from tools import chem_angle_base_backend as backend


def test_production_axes_and_64_bit_limb_round_trip() -> None:
    low, high, _ = backend.DIMENSIONS
    rows = tuple(
        tuple((1 << 94) | (1 << 64) | (1 << 63) if i == 62 and j == 30 else i ^ j for j in range(high))
        for i in range(low)
    )
    raw = backend.encode_mixed(rows)
    assert backend.decode_mixed(raw) == rows
    assert backend.WORD.unpack_from(raw, len(raw) - backend.WORD.size) == (1 << 63, (1 << 30) | 1)
    terms = (
        (1 << 62, 1 << 30, (1 << 94) | (1 << 64) | (1 << 63)),
        (1, 2, 1 << 63),
        (1, 2, 1 << 64),
    )
    factor = backend.encode_factors(terms)
    assert backend.decode_factors(factor) == tuple(sorted(terms))
    assert backend.FACTOR.unpack_from(factor, backend.HEADER.size + backend.FACTOR.size) == (1, 2, 0, 1)


def test_axes_and_field_are_independent_abi_checks() -> None:
    factors = backend.encode_factors(((1, 1, 1 << 94),))
    for offset in (0, 8, 10, 12, 14):
        changed = bytearray(factors)
        changed[offset] ^= 1
        with pytest.raises(ValueError, match="axis order, or GF"):
            backend.decode_factors(bytes(changed))


def test_padding_and_capacity_refuse_even_cancelled_effects() -> None:
    factor = backend.encode_factors(((1, 1, 1),))
    for offset, bit in ((7, 0x80), (11, 0x80), (27, 0x80)):
        changed = bytearray(factor)
        changed[backend.HEADER.size + offset] |= bit
        with pytest.raises(ValueError, match="nonzero padding"):
            backend.decode_factors(bytes(changed))
    with pytest.raises(ValueError, match="capacity exceeded"):
        backend.encode_factors(((1, 1, 1),) * (backend.TERM_CAP + 1))
    changed = bytearray(factor)
    changed[16:20] = (backend.TERM_CAP + 1).to_bytes(4, "little")
    with pytest.raises(ValueError, match="capacity"):
        backend.decode_factors(bytes(changed))

    mixed = bytearray(backend.encode_mixed(((0,) * 31,) * 63))
    mixed[backend.HEADER.size + 11] |= 0x80
    with pytest.raises(ValueError, match="padding"):
        backend.decode_mixed(bytes(mixed))


def test_canonical_factor_order_and_xor_cancellation_are_exact() -> None:
    a, b = (1, 2, 1 << 63), (1, 2, 1 << 64)
    assert backend.decode_factors(backend.encode_factors((a, b, a))) == (b,)
    encoded = backend.encode_factors((a, b))
    start = backend.HEADER.size
    second = start + backend.FACTOR.size
    wrong_order = encoded[:start] + encoded[second:] + encoded[start:second]
    with pytest.raises(ValueError, match="not canonical"):
        backend.decode_factors(wrong_order)
    appended_duplicate = backend.HEADER.pack(backend.FACTOR_MAGIC, *backend.DIMENSIONS, 2, 2)
    two_identical = appended_duplicate + encoded[start:second] * 2
    with pytest.raises(ValueError, match="cancelled"):
        backend.decode_factors(two_identical)


def _motions(epochs: int) -> bytes:
    base = backend.MOVE_HEADER.pack(backend.MOVES_MAGIC, backend.SEED, epochs)
    return base + b"".join(
        backend.MOVE.pack(backend._operation(epoch), 0, 13) for epoch in range(1, epochs + 1)
    )


def test_registered_checkpoint_schedule_and_move_trace() -> None:
    points = backend.snapshot_epochs(100_000)
    assert len(set(points)) == 64 and points[:3] == (0, 1588, 3175) and points[-1] == 100_000
    assert backend.snapshot_epochs(1008) == tuple(range(0, 1009, 16))
    trace = _motions(1008)
    moves = backend.decode_moves(trace, 1008)
    assert moves[98:100] == ((backend.FLIP, 0, 13), (backend.REDUCE, 0, 13))
    assert moves[999] == (backend.PLUS, 0, 13)
    with pytest.raises(ValueError, match="epochs"):
        backend.decode_moves(trace[:-1], 1008)
    prefix = backend.MOVE_HEADER.size + 999 * backend.MOVE.size
    good = backend.MOVE.pack(backend.PLUS, backend.CAPACITY_REFUSED, backend.TERM_CAP)
    invalid = backend.MOVE.pack(backend.PLUS, backend.CAPACITY_REFUSED, backend.TERM_CAP - 1)
    assert backend.decode_moves(trace[:prefix] + good + trace[prefix + 4 :], 1008)[999] == (
        backend.PLUS,
        backend.CAPACITY_REFUSED,
        backend.TERM_CAP,
    )
    with pytest.raises(ValueError, match="capacity"):
        backend.decode_moves(trace[:prefix] + invalid + trace[prefix + 4 :], 1008)


def test_optimizer_command_binds_seed_and_epoch_limits(tmp_path: Path) -> None:
    executable = tmp_path / "angle-base-v2"
    tensor, initial, results = (tmp_path / name for name in ("tensor", "initial", "data"))
    assert backend.optimizer_command(executable, 1008, tensor, initial, results) == [
        str(executable),
        "run",
        str(backend.SEED),
        "1008",
        str(tensor),
        str(initial),
        str(results),
    ]
    assert backend.capacity_command(executable, initial) == [
        str(executable),
        "--probe-capacity",
        str(initial),
    ]
    with pytest.raises(ValueError, match="100000"):
        backend.optimizer_command(executable, 100001, tensor, initial, results)
