"""Physical support and affine closure for budget-directed ANGLE payloads."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cached_property

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION, RAW_CHILD
from qcompile.chemistry.endpoint_composition import GateEvent, replay
from qcompile.chemistry.endpoint_frames import AffineFrame, set_indices
from qcompile.chemistry.relative_selector import RelativeCut, physical_cut
from qcompile.chemistry.writer_composition import WRITER_WIDTH, Encoding, PreparedSlot, prepare_slot
from qcompile.io import identity
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_selector_successor import SELECTOR, PackedCut
from tools.chem_angle_successor_contract import static_body, tape_rows
from tools.chem_b128_pad_address import PADDED_ROWS, addresses

CUT_SCHEMA = "angle-low-cost-current-cut-v3"
AFFINE_SCHEMA = "angle-low-cost-affine-exposure-v3"
_IDENTITY_FRAME = tuple(1 << wire for wire in range(WRITER_WIDTH))


def _wire_mask(wires: Sequence[int]) -> int:
    return sum(1 << wire for wire in wires)


def _difference_basis(columns: Sequence[tuple[int, int]]) -> tuple[int, tuple[tuple[int, int], ...]]:
    """Use increasing physical columns and the highest remaining row as pivot."""
    pivots: dict[int, tuple[int, int]] = {}
    dependencies = []
    for wire, vector in columns:
        relation = 1 << wire
        while vector:
            pivot = vector.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = vector, relation
                break
            previous, previous_relation = pivots[pivot]
            vector ^= previous
            relation ^= previous_relation
        if not vector:
            dependencies.append((wire, relation))
    return len(pivots), tuple(dependencies)


@dataclass(frozen=True)
class V3Cut:
    """Bind current full values, the tracked affine basis and original physical rows."""

    reference: RelativeCut
    planes: tuple[int, ...]
    mutable: tuple[int, ...]
    frame: tuple[int, ...] = _IDENTITY_FRAME
    _charge: Callable[[], None] | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if (
            SELECTOR not in self.reference.targets
            or self.mutable != tuple(sorted(set(self.mutable)))
            or not set(self.mutable) <= set(self.reference.targets) - {SELECTOR}
            or len(self.planes) != WRITER_WIDTH
            or any(type(plane) is not int or not 0 <= plane <= self.ones for plane in self.planes)
        ):
            raise ValueError("Invalid v3 payload ownership, plane width or physical row mask")
        if (
            self.planes[: B128_WORDS[0]] != self.reference.planes[: B128_WORDS[0]]
            or any(self.planes[wire] for wire in self.reference.work)
            or self.wire_difference(SELECTOR) != self.pair_mask
            or any(self.wire_difference(wire) for wire in self.protected if wire != SELECTOR)
        ):
            raise ValueError("V3 cut lost its address, work, selector or protected invariant")
        payload = set(self.reference.targets) - {SELECTOR}
        mask = _wire_mask(tuple(payload | {SELECTOR}))
        if (
            len(self.frame) != WRITER_WIDTH
            or any(type(row) is not int or row <= 0 for row in self.frame)
            or any(row != _IDENTITY_FRAME[wire] for wire, row in enumerate(self.frame) if wire not in payload)
            or any(self.frame[wire] & ~mask for wire in payload)
        ):
            raise ValueError("Invalid v3 affine frame or protected wire ownership")

    @classmethod
    def from_packed(cls, packed: PackedCut) -> "V3Cut":
        mutable = tuple(sorted(wire for wire in packed.reference.targets if wire != SELECTOR))
        return cls(packed.reference, packed.planes, mutable)

    @classmethod
    def from_record(
        cls, reference: RelativeCut, record: Mapping[str, object], *, count: Callable[[], None] | None = None
    ) -> "V3Cut":
        """Reopen saved bytes against a separately acquired physical reference."""
        try:
            planes = _hex_tuple(record["planes"])
            frame = _hex_tuple(record["affine_frame"])
            raw_mutable = record["mutable"]
            if not isinstance(raw_mutable, (list, tuple)) or any(
                type(item) is not int for item in raw_mutable
            ):
                raise ValueError("Expected integer list in v3 cut proof")
            mutable = tuple(raw_mutable)
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError("Malformed v3 physical cut record") from error
        cut = cls(reference, planes, mutable, frame, count)
        if count is not None:
            count()
        if _difference_basis(tuple(enumerate(frame)))[0] != WRITER_WIDTH:
            raise ValueError("Saved v3 affine frame is singular")
        if identity(dict(record)) != identity(cut.record()):
            raise ValueError("Saved v3 support, aliases, frame or parameters changed")
        return cut

    def tracked(self, charge: Callable[[], None]) -> "V3Cut":
        """Count a rank/dependency elimination once when each descendant uses it."""
        return replace(self, _charge=charge)

    @property
    def selector(self) -> int:
        return SELECTOR

    @property
    def pairs(self) -> int:
        return self.reference.pairs

    @property
    def pair_mask(self) -> int:
        return self.reference.pair_mask

    @cached_property
    def ones(self) -> int:
        return (1 << (2 * self.pairs)) - 1

    @cached_property
    def controls(self) -> tuple[int, ...]:
        return FOLDED_SELECTION + self.reference.targets

    @cached_property
    def protected(self) -> tuple[int, ...]:
        return tuple(wire for wire in self.reference.targets if wire not in self.mutable)

    def difference(self, column: int) -> int:
        return self.reference.difference(column)

    def quotient(self, difference: int) -> int:
        if type(difference) is not int or not 0 <= difference <= self.pair_mask:
            raise ValueError("Physical discrepancy exceeds the registered pair rows")
        return difference ^ (self.pair_mask if difference & 1 else 0)

    def wire_difference(self, wire: int) -> int:
        return self.difference(self.planes[wire])

    @cached_property
    def columns(self) -> tuple[int, ...]:
        return tuple(self.quotient(self.wire_difference(wire)) for wire in self.mutable)

    @cached_property
    def _basis(self) -> tuple[int, tuple[tuple[int, int], ...]]:
        if self._charge is not None:
            self._charge()
        return _difference_basis(tuple(zip(self.mutable, self.columns, strict=True)))

    @property
    def rank(self) -> int:
        return self._basis[0]

    @cached_property
    def support_sha256(self) -> str:
        return PackedCut(self.reference, self.planes).sha256

    @cached_property
    def frame_sha256(self) -> str:
        return identity(tuple(hex(row) for row in self.frame))

    def record(self) -> dict:
        return {
            "schema": CUT_SCHEMA,
            "reference_sha256": self.reference.points_sha256,
            "physical_to_folded": self.reference.physical_to_folded,
            "controls": self.controls,
            "mutable": self.mutable,
            "protected_payload": self.protected,
            "work": self.reference.work,
            "raw_child": RAW_CHILD,
            "selector": SELECTOR,
            "planes": tuple(hex(plane) for plane in self.planes),
            "affine_frame": tuple(hex(row) for row in self.frame),
            "support_sha256": self.support_sha256,
            "frame_sha256": self.frame_sha256,
            "quotient_anchor_row": 0,
            "quotient_columns": tuple(hex(column) for column in self.columns),
            "rank": self.rank,
        }

    def advance(self, events: Sequence[GateEvent]) -> "V3Cut":
        """Replay static gates and prove all previously protected controls restored."""
        if not events:
            return self
        allowed = set(self.controls)
        tape = static_body(tape_rows(events))
        if any(wire not in allowed for event in tape for wire in event.wires):
            raise ValueError("V3 parity tape uses an unregistered wire")
        observed = tuple(replay(tape, list(self.planes), self.ones))
        if any(observed[wire] != self.planes[wire] for wire in (*FOLDED_SELECTION, *self.protected)):
            raise ValueError("V3 parity tape failed to restore a protected control")
        return replace(self, planes=observed)


def _hex_tuple(value: object) -> tuple[int, ...]:
    if not isinstance(value, (list, tuple)):
        raise ValueError("Expected hex list in v3 cut proof")
    result = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError("Expected hexadecimal integer in v3 cut proof")
        integer = int(item, 16)
        if hex(integer) != item:
            raise ValueError("Noncanonical hexadecimal integer in v3 cut proof")
        result.append(integer)
    return tuple(result)


def _affine_tape(
    cut: V3Cut, relations: Sequence[tuple[int, int]]
) -> tuple[tuple[GateEvent, ...], tuple[tuple[int, str, int], ...]]:
    events: list[GateEvent] = []
    lifts = []
    mutable_mask = _wire_mask(cut.mutable)
    for target, mask in relations:
        if target not in cut.mutable or mask & ~mutable_mask or not (mask >> target & 1):
            raise ValueError("V3 invariant parity does not belong to the mutable basis")
        difference = 0
        for wire in set_indices(mask):
            difference ^= cut.wire_difference(wire)
            if wire != target:
                events.append(GateEvent("CX", (wire, target)))
        if difference not in (0, cut.pair_mask):
            raise ValueError("V3 invariant relation did not lift to a constant full discrepancy")
        correction = difference & 1
        if correction:
            events.append(GateEvent("CX", (SELECTOR, target)))
        lifts.append((target, hex(mask), correction))
    return tuple(events), tuple(lifts)


def _affine_result(
    cut: V3Cut, mode: str, relations: Sequence[tuple[int, int]], saved: Sequence[GateEvent] | None = None
) -> tuple[V3Cut, tuple[GateEvent, ...], dict]:
    expected, lifts = _affine_tape(cut, relations)
    if saved is not None and tuple(saved) != expected:
        raise ValueError("Saved v3 affine exposure disagrees with its exact physical gathers")
    events = expected if saved is None else tuple(saved)
    observed = cut.advance(events)
    exposed = {target for target, _ in relations}
    if any(observed.wire_difference(target) for target in exposed):
        raise ValueError("V3 affine exposure did not clear the full physical discrepancy")
    frame = list(cut.frame)
    for event in events:
        control, target = event.wires
        frame[target] ^= frame[control]
    result = observed
    if exposed:
        result = replace(
            observed,
            mutable=tuple(wire for wire in cut.mutable if wire not in exposed),
            frame=tuple(frame),
        )
    if result.rank != cut.rank or (mode == "closure" and result.rank != len(result.mutable)):
        raise ValueError("V3 affine exposure did not preserve exact quotient rank")
    rows = tape_rows(events)
    proof = {
        "schema": AFFINE_SCHEMA,
        "mode": mode,
        "input_support_sha256": cut.support_sha256,
        "input_frame_sha256": cut.frame_sha256,
        "input_mutable": cut.mutable,
        "input_rank": cut.rank,
        "output_support_sha256": result.support_sha256,
        "output_frame_sha256": result.frame_sha256,
        "output_mutable": result.mutable,
        "output_rank": result.rank,
        "physical_pairs": cut.pairs,
        "quotient_anchor_row": 0,
        "lifts": lifts,
        "events": rows,
        "tape_sha256": identity(rows),
        "ccx": 0,
        "cx": len(events),
    }
    return result, events, proof


def expose_affine(cut: V3Cut) -> tuple[V3Cut, tuple[GateEvent, ...], dict]:
    """Materialize every existing affine invariant on its dependent physical column."""
    return _affine_result(cut, "closure", cut._basis[1])


def _invariant(mask: int) -> tuple[tuple[int, int], ...]:
    if type(mask) is not int or mask <= 0:
        raise ValueError("V3 invariant relation must be a nonempty physical wire mask")
    return ((mask.bit_length() - 1, mask),)


def expose_invariant(cut: V3Cut, parity_physical_mask: int) -> tuple[V3Cut, tuple[GateEvent, ...], dict]:
    """Materialize a new invariant on the largest wire in the supplied relation."""
    return _affine_result(cut, "invariant", _invariant(parity_physical_mask))


def verify_affine_proof(cut: V3Cut, proof: dict) -> V3Cut:
    """Independently reopen a saved tape and bind its full-row quotient lifts."""
    mode = proof.get("mode")
    try:
        if mode == "closure":
            relations = cut._basis[1]
        elif mode == "invariant" and len(proof["lifts"]) == 1:
            relations = _invariant(int(proof["lifts"][0][1], 16))
        else:
            raise ValueError("Unknown v3 affine proof mode")
        saved = static_body(proof["events"])
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("Malformed v3 affine exposure proof") from error
    observed, _, recomputed = _affine_result(cut, mode, relations, saved)
    if identity(proof) != identity(recomputed):
        raise ValueError("Saved v3 affine exposure proof changed")
    return observed


def reduced_cut(
    before: Sequence[int],
    after: Sequence[int],
    targets: tuple[int, ...],
    folded: Sequence[int] | None = None,
) -> V3Cut:
    """Build small geometric controls from words in registered target order."""
    physical = tuple(range(len(before))) if folded is None else tuple(folded)
    words = tuple(before) + tuple(after)
    if (
        len(before) != len(after)
        or len(before) != len(physical)
        or any(not 0 <= word < 1 << len(targets) for word in words)
        or any(not 0 <= address < 1 << len(FOLDED_SELECTION) for address in physical)
    ):
        raise ValueError("Invalid v3 reduced fixture words or row order")
    states = []
    for index, word in enumerate(words):
        raw = index % len(physical)
        value = raw & (1 << RAW_CHILD)
        value |= _wire_mask(tuple(FOLDED_SELECTION[bit] for bit in set_indices(physical[raw])))
        value |= _wire_mask(tuple(targets[bit] for bit in set_indices(word)))
        states.append(value)
    reference = RelativeCut(physical, tuple(states), targets, (), {"fixture": "reduced-v3"})
    return V3Cut.from_packed(PackedCut(reference, reference.planes))


@dataclass(frozen=True)
class PlantedReduction:
    """A known physical-mask witness for one synthetic rank reduction."""

    left: int
    right: int
    direction: int
    relation: int


@dataclass(frozen=True)
class SyntheticFixture:
    prepared: PreparedSlot
    cut: V3Cut
    steps: tuple[PlantedReduction, ...]
    independent_columns: tuple[int, ...]


@dataclass(frozen=True)
class TwoProductFixture:
    prepared: PreparedSlot
    cut: V3Cut
    target: int
    left_pair: tuple[int, int]


def _production_rows() -> tuple[tuple[int, ...], tuple[int, ...]]:
    parent, local = addresses(compact_header=True)
    physical = tuple(map(int, parent * PADDED_ROWS + local))
    folded = tuple(sorted(set(physical)))
    if len(physical) != 2380 or len(folded) != 1228:
        raise ValueError("V3 fixture lost its production B128 alias geometry")
    return physical, folded


def _production_slot(
    physical: tuple[int, ...], folded: tuple[int, ...], before: Sequence[int], after: Sequence[int]
) -> tuple[PreparedSlot, V3Cut]:
    width = len(B128_WORDS)
    frame = AffineFrame(
        tuple(1 << bit for bit in range(width)),
        (0,) * width,
        (0,) * width,
        len(FOLDED_SELECTION),
        tuple(range(10)),
    )
    slot = PairedSlot(
        folded, physical, tuple(word << 10 for word in before), tuple(word << 10 for word in after)
    )
    prepared = prepare_slot(slot, Encoding(frame))
    reference = physical_cut(prepared)
    return prepared, V3Cut.from_packed(PackedCut(reference, reference.planes))


def synthetic_fixture() -> SyntheticFixture:
    """Build the appendix's 94 independent nonliteral-left decoder reductions."""
    physical, folded = _production_rows()
    # f2..f94 are the first 93 folded-address indicator functions. Their
    # complement contains both a0 values, making {f2..f94,a0,1} independent.
    indicators = {address: 1 << bit for bit, address in enumerate(folded[:93], start=2)}
    anchor = FOLDED_SELECTION[0]
    left = (1 << SELECTOR) | (1 << FOLDED_SELECTION[1])
    targets = tuple(range(SELECTOR + 1, B128_WORDS[-1] + 1))
    if len(targets) != 94:
        raise ValueError("Invalid v3 payload width")
    before = []
    after = []
    for address in folded:
        payload = indicators.get(address, 0)
        baseline = address >> 1 & 1
        before.append(payload | baseline)
        after.append(payload ^ (baseline ^ 1) ^ (payload >> 1) ^ ((address & 1) << 94))
    prepared, cut = _production_slot(physical, folded, before, after)
    # Reconstruct independent columns directly from their physical alias
    # incidence instead of assuming all payload coordinates are independent.
    columns = tuple(
        cut.quotient(sum((address == indicator) << row for row, address in enumerate(physical)))
        for indicator in folded[:93]
    ) + (cut.quotient(sum((address & 1) << row for row, address in enumerate(physical))),)
    if cut.columns != columns or cut.rank != 94:
        raise ValueError("Planted v3 initial quotient rank or physical alias columns changed")
    rights = targets[1:] + (anchor,)
    steps = tuple(
        PlantedReduction(left, 1 << right, 1 << target, 1 << target)
        for target, right in reversed(tuple(zip(targets, rights, strict=True)))
    )
    return SyntheticFixture(prepared, cut, steps, columns)


def _two_product_words(addresses_: Sequence[int]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    before = []
    after = []
    for address in addresses_:
        a0, a1, a2 = (address >> bit & 1 for bit in range(3))
        baseline = address >> 4 & 1
        before.append(baseline)
        after.append((baseline ^ 1) | ((a0 ^ (a1 & a2)) << 1) | (a2 << 2))
    return tuple(before), tuple(after)


def synthetic_two_product_fixture() -> TwoProductFixture:
    """Plant two products whose discrepancies escape the useful span individually."""
    physical, folded = _production_rows()
    prepared, cut = _production_slot(physical, folded, *_two_product_words(folded))
    if cut.rank != 2:
        raise ValueError("Planted v3 G2 fixture did not have rank two")
    return TwoProductFixture(prepared, cut, SELECTOR + 1, (FOLDED_SELECTION[1], SELECTOR))


def reduced_two_product_fixture() -> tuple[V3Cut, int, tuple[int, int]]:
    """Keep the same planted G2 equation on one small complete five-bit cube."""
    before, after = _two_product_words(tuple(range(32)))
    cut = reduced_cut(before, after, (SELECTOR, SELECTOR + 1, SELECTOR + 2))
    return cut, SELECTOR + 1, (FOLDED_SELECTION[1], SELECTOR)
