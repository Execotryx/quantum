"""Screen and lower coherent bank-local ANGLE endpoint frames."""

import argparse
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction
from functools import cached_property
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.chemistry.endpoint_frames import AffineFrame, FrameWires, derive_frame, paired_relations
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_angle_router_workspace import (
    ADDRESS_BITS,
    ROUTER_SEED,
    WORD_BITS,
    PairedSlot,
    _input_bits,
    _phase_zero,
    _serialize,
    bound_research_inputs,
    paired_slots,
)
from tools.chem_b128_endpoint_controls import BATCH, PADDED
from tools.chem_b128_pad_address import BROT, emit_route

BANK_BITS = 5


@dataclass(frozen=True)
class Bank:
    label: int
    rows: tuple[int, ...]
    before: tuple[int, ...]
    after: tuple[int, ...]
    address_rank: int
    joint_rank: int
    word_nullity: int


def analyze_banks(slot: PairedSlot, *, low_bits: int, word_bits: int) -> tuple[Bank, ...]:
    if low_bits < 1:
        raise ValueError("Bank partitions require a positive low-address width")
    grouped: dict[int, list[tuple[int, int, int]]] = {}
    for address, before, after in zip(slot.folded, slot.before, slot.after, strict=True):
        label, offset = divmod(address, 1 << low_bits)
        grouped.setdefault(label, []).append((offset, before, after))
    banks = []
    for label, rows in sorted(grouped.items()):
        offsets, before, after = zip(*rows, strict=True)
        if len(set(offsets)) != len(offsets):
            raise ValueError("A folded bank must contain distinct legal addresses")
        result = paired_relations(offsets, before, after, address_bits=low_bits, word_bits=word_bits)
        nullity = word_bits + result.address_rank - result.joint_rank
        if nullity != len(result.relations):
            raise ValueError("Bank relation count includes a non-word dependency")
        banks.append(Bank(label, offsets, before, after, result.address_rank, result.joint_rank, nullity))
    if not banks:
        raise ValueError("No bank has legal endpoint support")
    return tuple(banks)


@dataclass(frozen=True)
class BankFrame:
    high_bits: int
    low_bits: int
    banks: tuple[tuple[int, AffineFrame], ...]
    global_frame: AffineFrame | None = None

    def __post_init__(self) -> None:
        labels = sorted(label for label, _ in self.banks)
        if (self.high_bits < 1 or self.low_bits < 1 or not labels or labels[0] < 0
                or labels[-1] >= 1 << self.high_bits or len(set(labels)) != len(labels)):
            raise ValueError("Invalid coherent bank selector layout")
        common_frame = self.banks[0][1]
        if any(frame.clean_indices != common_frame.clean_indices or frame.address_bits != self.low_bits
               or len(frame.word_rows) != len(common_frame.word_rows) for _, frame in self.banks):
            raise ValueError("Bank frames must clear the same physical word coordinates")
        if self.global_frame is not None and (len(self.global_frame.word_rows) != len(common_frame.word_rows)
                or self.global_frame.address_bits != self.high_bits + self.low_bits):
            raise ValueError("Global and local frame dimensions differ")

    @property
    def clean_indices(self) -> tuple[int, ...]:
        return self.banks[0][1].clean_indices

    @property
    def scratch_count(self) -> int:
        return max(1, self.high_bits - 1)

    def apply(self, address: int, word: int, *, inverse: bool = False) -> int:
        if not 0 <= address < 1 << (self.high_bits + self.low_bits):
            raise ValueError("Address does not fit the coherent bank frame")
        label, low = divmod(address, 1 << self.low_bits)
        local_frame = self._by_bank.get(label)
        if inverse and local_frame is not None:
            word = local_frame.apply(low, word, inverse=True)
        if self.global_frame is not None:
            word = self.global_frame.apply(address, word, inverse=inverse)
        if not inverse and local_frame is not None:
            word = local_frame.apply(low, word)
        return word

    @cached_property
    def _by_bank(self) -> dict[int, AffineFrame]:
        return dict(self.banks)

    def charge(self) -> tuple[int, int]:
        """Charged selector and row gates per application from the emitted grammar."""
        return (2 * (self.high_bits - 1) * len(self.banks),
                sum(frame.controlled_charge() for _, frame in self.banks))

    def emit(self, builder: Any, wires: FrameWires[Any], scratch: Sequence[Any], *, inverse: bool = False) -> None:
        if (len(wires.addresses) != self.low_bits + self.high_bits
                or len(wires.words) != len(self.banks[0][1].word_rows) or len(scratch) < self.scratch_count):
            raise ValueError("Coherent frame needs its physical address, word and selector wires")
        work = tuple(scratch[:self.scratch_count])
        all_wires = wires.addresses + wires.words + work
        if any(wire in all_wires[:i] for i, wire in enumerate(all_wires)):
            raise ValueError("Bank selectors cannot borrow live address or word wires")
        low = FrameWires(wires.addresses[:self.low_bits], wires.words)
        high = wires.addresses[self.low_bits:]
        high_head, *high_tail = high
        pairs = tuple(zip((high_head, *work[:-1]), high_tail, work, strict=True)) if high_tail else ()
        if not inverse and self.global_frame is not None:
            self.global_frame.emit(builder, wires)
        for label, frame in self.banks:
            negated = tuple(wire for bit, wire in enumerate(high) if not label >> bit & 1)
            for wire in negated:
                builder.x(wire)
            if pairs:
                for left, right, child in pairs:
                    builder.ccx(left, right, child)
            else:
                builder.cx(high_head, work[-1])
            frame.emit(builder, low, inverse=inverse, control=work[-1])
            if pairs:
                for left, right, child in reversed(pairs):
                    builder.ccx(left, right, child)
            else:
                builder.cx(high_head, work[-1])
            for wire in negated:
                builder.x(wire)
        if inverse and self.global_frame is not None:
            self.global_frame.emit(builder, wires, inverse=True)


def plan_bank_frame(slot: PairedSlot, banks: Sequence[Bank], *, address_bits: int, low_bits: int,
                    word_bits: int, clean_count: int, common_first: bool = False,
                    word_orders: Sequence[tuple[int, ...]] = ()) -> BankFrame:
    if not banks or not 0 <= clean_count <= min(bank.word_nullity for bank in banks):
        raise ValueError("The common clean count exceeds at least one bank's word nullity")
    common = derive_frame(slot.folded, slot.before, slot.after, address_bits=address_bits, word_bits=word_bits,
                          clear_count=None) if common_first else None
    selected = []
    for bank in banks:
        old, new = bank.before, bank.after
        if common is not None:
            folded = tuple((bank.label << low_bits) + low for low in bank.rows)
            old = tuple(common.apply(a, w) for a, w in zip(folded, old, strict=True))
            new = tuple(common.apply(a, w) for a, w in zip(folded, new, strict=True))
        candidates = [derive_frame(bank.rows, old, new, address_bits=low_bits, word_bits=word_bits,
                                   clear_count=clean_count, word_order=order)
                      for order in (word_orders or (tuple(range(word_bits)),))]
        selected.append((bank.label, min(candidates, key=AffineFrame.controlled_charge)))
    plan = BankFrame(address_bits - low_bits, low_bits, tuple(selected), common)
    clear_mask = (1 << clean_count) - 1
    for a, left, right in zip(slot.folded, slot.before, slot.after, strict=True):
        if (plan.apply(a, left) | plan.apply(a, right)) & clear_mask:
            raise ValueError(f"Coherent bank frame lacks an aligned clean pool at folded address {a}")
    return plan


def _pareto(points: list[dict[str, Any]]) -> list[dict[str, Any]]:
    best: list[dict[str, Any]] = []
    for point in sorted(points, key=lambda x: (x["pair_charge"], x["selector_scratch"], -x["clean_count"], x["strategy"])):
        if not any(other["pair_charge"] <= point["pair_charge"] and other["selector_scratch"] <= point["selector_scratch"]
                   and other["clean_count"] >= point["clean_count"] for other in best):
            best.append(point)
    return best


def build_fragment(km: Any, api: Any, plan: BankFrame, *, inverse: bool) -> tuple[Any, dict[str, Any]]:
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(12, api.SELECTION_REGISTER)
    registered_words = [builder.create_quantum_register(BROT, api.word_register(j)) for j in range(BATCH)]
    words = tuple(bit for register in registered_words for bit in register)
    physical = FrameWires(tuple([*selection[:7], *selection[8:]]), words)
    work = tuple(builder.alloc_qubits(7))
    if not inverse:
        emit_route(builder, selection, work[0], inverse=False, compact_header=True, clean_boundary=True, work=work[1:])
    plan.emit(builder, physical, work, inverse=inverse)
    if inverse:
        emit_route(builder, selection, work[0], inverse=True, compact_header=True, clean_boundary=True, work=work[1:])
    return builder.finish_circuit(), {"selection": selection, "words": registered_words, "work": work, "physical": physical}


def verify_fragment(km: Any, api: Any, plan: BankFrame, slot: PairedSlot, output: Path) -> dict[str, Any]:
    """Check one complete routed encoding pair, prior to any expensive writer work."""
    before, wires = build_fragment(km, api, plan, inverse=False)
    after, _ = build_fragment(km, api, plan, inverse=True)
    members = tuple(output / f"bf-{direction}.kmb" for direction in ("encode", "decode"))
    forward = _serialize(km, before, members[0])
    backward = _serialize(km, after, members[1])
    width = max(forward.num_qubits, backward.num_qubits)
    if width > 128:
        raise ValueError("Coherent bank frame exceeded the ANGLE width limit")
    legal_count = len(slot.physical_to_folded)
    shots = 4
    raw = tuple(range(legal_count)) * shots
    folded = slot.physical_to_folded * shots
    initial_address = _input_bits(raw, 12)
    folded_address = _input_bits(tuple((a & 127) | ((a & ~127) << 1) | (b & 128)
                                      for a, b in zip(folded, raw, strict=True)), 12)
    word_pairs = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    expected_mean = sum(plan.charge()) + 8
    directions = []

    def check_boundary(sim: Any, rows: tuple[int, ...], expected_selection: Any) -> None:
        if (not np.array_equal(sim.read_across_shots(wires["selection"]), expected_selection)
                or sim.read_across_shots(wires["work"]).any() or not _phase_zero(sim, len(raw))):
            raise ValueError("Native bank frame failed selection, phase or scratch checks")
        for col, register in enumerate(wires["words"]):
            expected_words = _input_bits(tuple(word >> (col * BROT) for word in rows), BROT)
            if not np.array_equal(sim.read_across_shots(register), expected_words):
                raise ValueError("Native bank frame disagreed with the complete paired endpoint")

    for role in (0, 1):
        values = tuple(word_pairs[a][role] for a in folded)
        encoded = tuple(plan.apply(a, w) for a, w in zip(folded, values, strict=True))
        sim = km.Simulator(batch_size=len(raw), seed=ROUTER_SEED + role, counting_operations=True)
        sim.use_same_registers_as(forward)
        sim.write_across_shots(wires["selection"], initial_address)
        for col, register in enumerate(wires["words"]):
            sim.write_across_shots(register, _input_bits(tuple(word >> (col * BROT) for word in values), BROT))
        sim.do(forward)
        check_boundary(sim, encoded, folded_address)
        forward_mean = sim.operation_statistics().num_toffoli_like / len(raw)
        sim.do(backward)
        check_boundary(sim, values, initial_address)
        total_mean = sim.operation_statistics().num_toffoli_like / len(raw)
        if forward_mean != expected_mean or total_mean - forward_mean != expected_mean:
            raise ValueError("The lowered bank frame differs from the native measured charge")
        directions.append({"endpoint": role, "forward_mean_toffoli_like": forward_mean,
                           "reverse_mean_toffoli_like": total_mean - forward_mean})
    return {"width": width, "trajectory_count_per_endpoint": len(raw), "directions": directions,
            "clean_frame_wires": [wires["physical"].words[i].id for i in plan.clean_indices],
            "members": {p.name: sha256(p) for p in members}}


def run(asset: Path, expected_sha256: str, output: Path, allowance: Fraction, routing_charge: Fraction, *,
        verify_native: bool = False, research_plan: Path | None = None, research_sha256: str | None = None) -> None:
    if sha256(asset) != expected_sha256:
        raise ValueError("B128 table differs from its expected identity")
    if routing_charge < 0 or allowance <= 0:
        raise ValueError("Invalid bank-frame pricing inputs")
    sources = (Path(__file__), Path(emit_route.__code__.co_filename), Path(derive_frame.__code__.co_filename),
               Path(paired_slots.__code__.co_filename))
    bound_research_inputs(asset, expected_sha256, "native_slot" if verify_native else "table",
                          research_plan, research_sha256, sources)
    with np.load(asset, allow_pickle=False) as data:
        slots = paired_slots(np.asarray(data["angle_words"], dtype=np.int64))
    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    strategies = ("direct", "global-first", "global-first-small-extension")
    runtime = backend() if verify_native else None
    write_json(registration, {"table_sha256": expected_sha256, "driver_sha256": sha256(Path(__file__)),
               "research_registration_sha256": research_sha256,
               "frame_source_sha256": sha256(Path(derive_frame.__code__.co_filename)),
               "bank_bits": BANK_BITS, "strategies": strategies, "basis_attempts_per_bank": [1, 2, 2],
               "maximum_slots": len(slots), "family_allowance": str(allowance),
               "per_slot_routing_charge": str(routing_charge), "max_native_prototypes": int(verify_native),
               "backend_sha256": sha256(Path(__file__).resolve().parents[1] / "vendor/backend.json") if verify_native else None})
    all_points = []
    best_plan: tuple[int, str, BankFrame, int] | None = None
    ascending = tuple(range(WORD_BITS))
    for slot_index, slot in enumerate(slots):
        banks = analyze_banks(slot, low_bits=BANK_BITS, word_bits=WORD_BITS)
        if set(slot.folded) != set(slot.physical_to_folded):
            raise ValueError("Bank support does not cover the complete physical-to-folded map")
        maximum = min(bank.word_nullity for bank in banks)
        global_nullity = len(paired_relations(slot.folded, slot.before, slot.after, address_bits=ADDRESS_BITS,
                                              word_bits=WORD_BITS).relations)
        points = []
        for strategy in strategies:
            local = strategy != "direct"
            plan = plan_bank_frame(slot, banks, address_bits=ADDRESS_BITS, low_bits=BANK_BITS, word_bits=WORD_BITS,
                                   clean_count=min(maximum, global_nullity + 1)
                                   if strategy == "global-first-small-extension" else maximum,
                                   common_first=local, word_orders=(ascending, ascending[::-1]) if local else ())
            selector, gates = plan.charge()
            charges = 2 * (selector + gates)
            if best_plan is None or charges < best_plan[-1]:
                best_plan = slot_index, strategy, plan, charges
            points.append({"strategy": strategy, "pair_charge": charges, "controlled_affine_charge": gates,
                           "selector_charge": selector, "selector_scratch": plan.scratch_count,
                           "clean_count": len(plan.clean_indices), "frame": asdict(plan),
                           "fits_with_other_slots_free": routing_charge * len(slots) + charges <= allowance})
        all_points.append({"banks": [{"label": bank.label, "rows": len(bank.rows), "address_rank": bank.address_rank,
                                      "joint_rank": bank.joint_rank, "word_nullity": bank.word_nullity} for bank in banks],
                           "global_nullity": global_nullity, "plans": points,
                           "pareto": [p["strategy"] for p in _pareto(points)]})
    best = sum(min(plan["pair_charge"] for plan in result["plans"]) for result in all_points)
    native = None
    if runtime is not None and best_plan is not None:
        _, km, api, _, _ = runtime
        slot_index, strategy, plan, _ = best_plan
        native = {"slot": slot_index, "strategy": strategy, **verify_fragment(km, api, plan, slots[slot_index], output)}
    write_json(output / "bank-frame-screen.json", {"registration_sha256": sha256(registration), "slots": all_points,
               "best_searched_pair_charge": best, "best_with_router_and_zero_writer_fits":
               best + routing_charge * len(slots) <= allowance, "native_fragment": native,
               "scope": "exact paired-table algebra and phase-free lowered selector/frame charges, zero writer bound"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-sha256", default=PADDED)
    parser.add_argument("--allowance", type=Fraction, required=True)
    parser.add_argument("--routing-charge", type=Fraction, required=True)
    parser.add_argument("--verify-native", action="store_true", help="Emit and verify the cheapest encoding fragment only")
    parser.add_argument("--research-plan", type=Path)
    parser.add_argument("--research-sha256")
    args = parser.parse_args()
    run(args.asset, args.expected_sha256, args.output, args.allowance, args.routing_charge,
        verify_native=args.verify_native, research_plan=args.research_plan, research_sha256=args.research_sha256)


if __name__ == "__main__":
    main()
