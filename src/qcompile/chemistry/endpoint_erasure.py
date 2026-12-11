"""Screen selective ANGLE erasure using Berry et al.'s known-word phase identity."""

from collections.abc import Sequence
from itertools import chain

from qcompile.io import identity

from .common_recovery import FOLDED_SELECTION
from .endpoint_cache import _solve_truth, writer_endpoints
from .endpoint_frames import set_indices
from .writer_composition import EXTERNAL, WRITER_WIDTH, PreparedSlot

ERASED_SIZES = (1, 2, 4)


def verify_phase_coefficients(
    before: Sequence[int],
    after: Sequence[int],
    base_repair: Sequence[int],
    difference_repair: Sequence[int],
    address_count: int,
) -> None:
    """Check each independent measurement reader on both coherent orientations."""
    if address_count <= 0 or not len(before) == len(after) == len(base_repair) == len(difference_repair):
        raise ValueError("Phase coefficients must cover every erased bit and legal address")
    half = (1 << address_count) - 1
    for index, (b, a, base, conditional) in enumerate(
        zip(before, after, base_repair, difference_repair, strict=True)
    ):
        if not (0 <= b <= half and 0 <= a <= half):
            raise ValueError("Known word lies outside the registered address support")
        known_base = b | (b << address_count)
        known_conditional = (a ^ b) << address_count
        if base != known_base:
            raise ValueError(f"Measurement reader {index} has an incorrect before-word phase coefficient")
        if conditional != known_conditional:
            raise ValueError(
                f"Measurement reader {index} has an incorrect orientation-dependent phase coefficient"
            )


def _wire_score(before: int, after: int, half: int, count: int, wire: int) -> tuple[int, int, int]:
    base = before & half
    delta = base ^ (before >> count)
    reload = after & half
    return base.bit_count() + delta.bit_count(), max(reload.bit_count(), (after >> count).bit_count()), wire


def _expression(names: tuple[int | str, ...], columns: Sequence[int], target: int) -> list[int | str] | None:
    mask = _solve_truth(columns, target)
    if mask is None:
        return None
    return [names[index] for index in set_indices(mask)]


def _evaluate_expression(
    names: tuple[int | str, ...], columns: Sequence[int], expression: list[int | str]
) -> int:
    result = 0
    for name in expression:
        result ^= columns[names.index(name)]
    return result


def sketch_slot_erasure(prepared: PreparedSlot, size: int, orientation_flag: int, width: int) -> dict:
    """Give independently priced affine phase/reload sketches and explicit missing operations."""
    if size not in ERASED_SIZES or size >= len(prepared.active):
        raise ValueError("Erased subset is outside the registered size or active payload")
    stable = {lease.wire for lease in prepared.leases}
    if not EXTERNAL <= width <= WRITER_WIDTH:
        raise ValueError("Erasure sketch exceeds the held local allocation")
    external = set(range(EXTERNAL, width))
    if orientation_flag not in external | stable:
        raise ValueError("Coherent orientation flag has no separate clean owner")
    entry, exit_, ones = writer_endpoints(prepared, width)
    count = len(prepared.slot.folded)
    half = (1 << count) - 1
    noncoincident = 0
    for wire in prepared.active:
        noncoincident |= (entry[wire] & half) ^ (entry[wire] >> count)
    if noncoincident != half:
        raise ValueError("The fixed coherent orientation needs distinct endpoint rows")
    ordering = sorted(
        prepared.active, key=lambda wire: _wire_score(entry[wire], exit_[wire], half, count, wire)
    )
    erased = tuple(ordering[:size])
    retained = tuple(wire for wire in prepared.active if wire not in erased)
    controls = FOLDED_SELECTION + retained
    orientation = half << count
    names: tuple[int | str, ...] = ("one", *controls, orientation_flag)
    before_span = tuple(chain((ones,), (entry[wire] for wire in controls), (orientation,)))
    after_span = tuple(chain((ones,), (exit_[wire] for wire in controls), (orientation,)))
    b = tuple(entry[wire] & half for wire in erased)
    a = tuple(entry[wire] >> count for wire in erased)
    base = [_expression(names, before_span, word | (word << count)) for word in b]
    conditional = [
        _expression(names, before_span, (before ^ after) << count) for before, after in zip(b, a, strict=True)
    ]
    reload = [_expression(names, after_span, exit_[wire]) for wire in erased]
    if all(expression is not None for expression in (*base, *conditional)):
        base_truth = [_evaluate_expression(names, before_span, expr) for expr in base if expr is not None]
        conditional_truth = [
            _evaluate_expression(names, before_span, expr) for expr in conditional if expr is not None
        ]
        verify_phase_coefficients(b, a, base_truth, conditional_truth, count)
    else:
        base_truth = conditional_truth = []
    for wire, expr in zip(erased, reload, strict=True):
        if expr is not None and _evaluate_expression(names, after_span, expr) != exit_[wire]:
            raise ValueError("Reload expression did not replay the swapped retained state")
    changed = [wire for wire in retained if entry[wire] != exit_[wire]]
    phase_complete = len(base_truth) == len(erased)
    reload_complete = all(expr is not None for expr in reload)
    return {
        "erased": list(erased),
        "retained": list(retained),
        "orientation_flag": orientation_flag,
        "same_frame_sha256": prepared.map_sha256,
        "support_sha256": prepared.support_sha256,
        "phase_coefficient_sha256": identity([b, a]),
        "rank_policy": "least base/difference support then least reload support then physical wire",
        "folded_rows_per_orientation": count,
        "base_phase_affine_controls": base,
        "orientation_delta_phase_affine_controls": conditional,
        "reload_affine_controls": reload,
        "proved_phase_coefficients": len(base_truth),
        "phase_guarded_cliffords": sum(len(expr) for expr in [*base, *conditional] if expr is not None)
        if phase_complete
        else None,
        "reload_cliffords": sum(len(expr) for expr in reload if expr is not None)
        if reload_complete
        else None,
        "measurement_bits": size,
        "measurement_readers_last_use": "after both phase coefficients, before retained-word update",
        "retained_wires_requiring_update": changed,
        "complete_affine_resource_sketch": phase_complete and reload_complete and not changed,
        "adaptive_candidate_admitted": False,
    }
