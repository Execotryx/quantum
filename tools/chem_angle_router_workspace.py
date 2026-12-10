"""Exercise the B128 clean router and compose a physical paired ANGLE writer."""

import argparse
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.chemistry.common_recovery import RAW_CHILD, require_injective_projection
from qcompile.chemistry.endpoint_composition import EightCacheLayout, WriterBoundPremises
from qcompile.chemistry.endpoint_frames import AffineFrame, FrameWires, derive_frame, set_indices
from qcompile.chemistry.endpoint_shear import TARGET, SelectedShear
from qcompile.chemistry.representation import batch_words
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_angle_research import check_stage, verify_registration
from tools.chem_b128_endpoint_controls import BATCH, PADDED
from tools.chem_b128_pad_address import BROT, ORBITALS, PADDED_ROWS, RAW_ROWS, addresses, build, emit_route

ANGLE_WIDTH = 128
ADDRESS_BITS = 11
WORD_BITS = BROT * BATCH
ROUTER_SEED = 35120610
FAMILY_SHOTS = 64


@dataclass(frozen=True)
class PairedSlot:
    folded: tuple[int, ...]
    physical_to_folded: tuple[int, ...]
    before: tuple[int, ...]
    after: tuple[int, ...]


def paired_slots(words: NDArray[np.int64]) -> tuple[PairedSlot, ...]:
    if words.shape != (RAW_ROWS, ORBITALS - 1):
        raise ValueError("The B128 ANGLE table does not cover its physical domain")
    parent, local = addresses(compact_header=True)
    mapping = parent * PADDED_ROWS + local
    support, representative = np.unique(mapping, return_index=True)
    if not np.array_equal(words, words[representative[np.searchsorted(support, mapping)]]):
        raise ValueError("Physical copies of a folded address disagree on their angle words")
    packets, _ = batch_words(words[representative], BATCH, BROT)
    folded = tuple(int(value) for value in support)
    physical_map = tuple(int(value) for value in mapping)
    old = (0,) * len(folded)
    slots = []
    for packet in packets:
        new = tuple(sum(int(word) << (BROT * j) for j, word in enumerate(row)) for row in packet)
        slots.append(PairedSlot(folded, physical_map, old, new))
        old = new
    return tuple(slots)


@dataclass(frozen=True)
class BoundIdentity:
    table_sha256: str
    frame_sha256: str
    construction: str
    route_charge: Fraction
    writer_premises: WriterBoundPremises | None = None


def fits_remaining(
    allowance: Fraction,
    completed: Sequence[Fraction],
    remaining: Sequence[Fraction],
    *,
    actual: BoundIdentity,
    proof: BoundIdentity,
) -> bool:
    """Apply a bound only to the same table, frame, route and construction."""
    if actual != proof:
        raise ValueError("Partial-family bound does not match the candidate construction")
    if allowance < 0 or any(cost < 0 for cost in (*completed, *remaining)):
        raise ValueError("ANGLE resource terms must be nonnegative")
    return sum(completed) + sum(remaining) <= allowance


def _input_bits(values: Sequence[int], width: int) -> NDArray[np.bool_]:
    return np.asarray([[bool(value >> bit & 1) for value in values] for bit in range(width)], dtype=np.bool_)


def _phase_zero(sim: Any, count: int) -> bool:
    return all(sim.read_shot_phase(i) == 0 for i in range(count))


def measured_products(assembly: str) -> list[dict[str, Any]]:
    """Bind every serialized route measurement to its original CCX and guarded CZ."""
    lines = [line.split() for line in assembly.splitlines() if line.strip()]
    last_product: dict[str, tuple[str, str, int]] = {}
    checked = []
    cursor = 0
    while cursor < len(lines):
        op, *args = lines[cursor]
        if op == "CCX" and len(args) == 3:
            left, right, target = args
            last_product[target] = (left, right, cursor)
        if op == "HMR" and len(args) == 2:
            target, outcome = args
            if target not in last_product:
                raise ValueError(f"Measured target {target} lacks its original CCX")
            left, right, creation = last_product.pop(target)
            if cursor + 1 >= len(lines) or lines[cursor + 1] != ["CZ", left, right, "if", outcome]:
                raise ValueError(f"Measured target {target} lacks its original factor/guard repayment")
            checked.append(
                {
                    "target": target,
                    "factors": [left, right],
                    "outcome": outcome,
                    "creation": creation,
                    "measurement": cursor,
                    "repayment": cursor + 1,
                }
            )
            cursor += 2
            continue
        if "if" in args or op == "HMR":
            raise ValueError("An unexpected route outcome reader is outside the matched repayment")
        cursor += 1
    return checked


def _serialized_phase_proof(circuit: Any, expected_count: int) -> list[dict[str, Any]]:
    code = BytesIO()
    circuit.to_file(code, format="kmx")
    evidence = measured_products(code.getvalue().decode())
    if len(evidence) != expected_count:
        raise ValueError("Unexpected serialized router measurement count")
    return evidence


def verify_router(
    km: Any,
    forward: Any,
    backward: Any,
    wires: dict[str, Any],
    *,
    compact_header: bool,
    clean_boundary: bool,
    shots: int,
) -> dict[str, Any]:
    if not 1 <= shots <= 64:
        raise ValueError("Router trajectories per address must be in [1,64]")
    raw = tuple(range(RAW_ROWS))
    parent, local = addresses(compact_header)
    physical = local | (np.arange(RAW_ROWS, dtype=np.int64) & PADDED_ROWS) | (parent << 8)
    expected_borrow = (local < ORBITALS) & ((np.arange(RAW_ROWS) & PADDED_ROWS) == 0)
    sample_count = shots * RAW_ROWS
    sim = km.Simulator(batch_size=sample_count, seed=ROUTER_SEED, counting_operations=True)
    largest = max((forward, backward), key=lambda circuit: circuit.num_qubits)
    sim.use_same_registers_as(largest)
    selection, scratch = wires["selection"], wires["scratch"]
    temporary = [km.q(index) for index in range(len(selection) + len(scratch), largest.num_qubits)]
    initial = _input_bits(raw * shots, 12)
    sim.write_across_shots(selection, initial)
    sim.do(forward)
    encoded = _input_bits(tuple(int(value) for value in physical) * shots, 12)
    if (
        not np.array_equal(sim.read_across_shots(selection), encoded)
        or not np.array_equal(
            sim.read_across_shots(scratch)[0], np.tile(expected_borrow & (not clean_boundary), shots)
        )
        or sim.read_across_shots(temporary).any()
        or not _phase_zero(sim, sample_count)
    ):
        raise ValueError("Native router failed its writer-boundary contract")
    forward_charge = sim.operation_statistics().num_toffoli_like
    sim.do(backward)
    if (
        not np.array_equal(sim.read_across_shots(selection), initial)
        or sim.read_across_shots(scratch).any()
        or sim.read_across_shots(temporary).any()
        or not _phase_zero(sim, sample_count)
    ):
        raise ValueError("Native router failed its final restoration contract")
    cost = sim.operation_statistics().num_toffoli_like
    forward_proof, backward_proof = (
        _serialized_phase_proof(circuit, 6 + int(clean_boundary)) for circuit in (forward, backward)
    )
    return {
        "forward_mean_toffoli_like": forward_charge / sample_count,
        "reverse_mean_toffoli_like": (cost - forward_charge) / sample_count,
        "round_trip_mean_toffoli_like": cost / sample_count,
        "maximum_native_width": largest.num_qubits,
        "legal_points": len(raw),
        "trajectories": sample_count,
        "clean_midpoint_borrow": clean_boundary,
        "forward_measured_products": forward_proof,
        "reverse_measured_products": backward_proof,
    }


def emit_reference_xor(
    builder: Any, addresses: Sequence[Any], words: Sequence[Any], work: Sequence[Any], delta: dict[int, int]
) -> None:
    """Traverse the legal folded address trie with reversible prefix products."""
    width = len(addresses)
    if (
        width < 1
        or len(work) < width - 1
        or not delta
        or any(
            not 0 <= address < 1 << width or not 0 <= word < 1 << len(words)
            for address, word in delta.items()
        )
    ):
        raise ValueError("Invalid address trie or physical writer workspace")
    mapped = [*addresses, *words, *work]
    if any(wire in mapped[:i] for i, wire in enumerate(mapped)):
        raise ValueError("Writer scratch cannot alias address or live word wires")
    prefix_tables: list[set[int]] = [set() for _ in range(width + 1)]
    for row, value in delta.items():
        if value:
            for index in range(width + 1):
                prefix_tables[index].add(row >> (width - index))

    def visit(flag: Any, depth: int, prefix: int) -> None:
        if depth == width:
            for word_bit in set_indices(delta[prefix]):
                builder.cx(flag, words[word_bit])
            return
        address = addresses[width - depth - 1]
        child = work[depth - 1] if depth else address
        for value in (0, 1):
            branch = (prefix << 1) | value
            if branch not in prefix_tables[depth + 1]:
                continue
            if value == 0:
                builder.x(address)
            if depth:
                builder.ccx(flag, address, child)
            visit(child, depth + 1, branch)
            if depth:
                builder.ccx(flag, address, child)
            if value == 0:
                builder.x(address)

    visit(None, 0, 0)


def encoded_delta(
    slot: PairedSlot, frame: AffineFrame, shear: SelectedShear | None
) -> tuple[tuple[int, ...], dict[int, int]]:
    """Verify exact paired support and derive word updates in the chosen frame."""
    frame.verify_endpoints(slot.folded, slot.before, slot.after)
    before = tuple(frame.apply(a, word) for a, word in zip(slot.folded, slot.before, strict=True))
    after = tuple(frame.apply(a, word) for a, word in zip(slot.folded, slot.after, strict=True))
    clean_indices = frame.clean_indices
    if shear is not None:
        if frame.address_bits != 11 or len(frame.word_rows) != 105 or clean_indices != tuple(range(10)):
            raise ValueError("Selected recovery requires the ten common affine-clean word coordinates")
        clean_indices = (*clean_indices, TARGET)
        support = tuple(zip(slot.folded * 2, before + after, strict=True))
        require_injective_projection(support, clean_indices)
        recoded = tuple(shear.apply(address, word) for address, word in support)
        if any(word >> TARGET & 1 for word in recoded):
            raise ValueError("Selected recovery does not clear both registered endpoints")
        before, after = recoded[: len(before)], recoded[len(before) :]
    active = tuple(index for index in range(len(frame.word_rows)) if index not in clean_indices)
    delta = {a: left ^ right for a, left, right in zip(slot.folded, before, after, strict=True)}
    return active, {
        a: sum((value >> index & 1) << j for j, index in enumerate(active)) for a, value in delta.items()
    }


def emit_mapped_slot(
    builder: Any,
    selection: Sequence[Any],
    words: tuple[Any, ...],
    work: tuple[Any, ...],
    frame: AffineFrame,
    active_indices: tuple[int, ...],
    delta: dict[int, int],
    writer: Callable[..., None] = emit_reference_xor,
    *,
    shear: SelectedShear | None = None,
    boundary: Callable[[str], None] | None = None,
) -> None:
    """Use the same gate path for circuit emission and exact comparison accounting."""
    observe = boundary or (lambda _: None)
    mapped = FrameWires(tuple([*selection[:RAW_CHILD], *selection[RAW_CHILD + 1 :]]), words)
    if shear is None:
        if len(work) != 7:
            raise ValueError("Reference router needs seven external wires")
        writer_work = (*work, *(lease.wire for lease in frame.leases(mapped)))
    else:
        layout = EightCacheLayout()
        layout.roles(shear.temporaries)
        if len(work) != len(layout.external) or len(words) != 105 or len(selection) != 12:
            raise ValueError("Selected 128-wire mode must allocate all physical roles")
        full = (*selection, *words, *work)
        writer_work = tuple(full[wire] for wire in layout.high + layout.low)
    raw_child = selection[RAW_CHILD]
    active_words = tuple(words[index] for index in active_indices)
    if raw_child in (*writer_work, *active_words):
        raise ValueError("Raw-child wire cannot be leased or written")
    emit_route(
        builder, selection, work[0], inverse=False, compact_header=True, clean_boundary=True, work=work[1:7]
    )
    observe("affine_entry")
    frame.emit(builder, mapped)
    observe("shear_entry")
    if shear is not None:
        shear.emit(builder, words + mapped.addresses)
    observe("writer_entry")
    writer(builder, mapped.addresses, active_words, writer_work, delta)
    observe("shear_inverse_entry")
    if shear is not None:
        shear.emit(builder, words + mapped.addresses, inverse=True)
    observe("frame_inverse_entry")
    frame.emit(builder, mapped, inverse=True)
    observe("route_inverse_entry")
    emit_route(
        builder, selection, work[0], inverse=True, compact_header=True, clean_boundary=True, work=work[1:7]
    )


def build_slot(
    km: Any,
    api: Any,
    slot: PairedSlot,
    frame: AffineFrame,
    writer: Callable[..., None] = emit_reference_xor,
    *,
    shear: SelectedShear | None = None,
) -> tuple[Any, dict[str, Any]]:
    """Build the width-124 control or the explicit selected eight-cache mode."""
    active_indices, delta = encoded_delta(slot, frame, shear)
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(12, api.SELECTION_REGISTER)
    registered_words = [builder.create_quantum_register(BROT, api.word_register(j)) for j in range(BATCH)]
    words = tuple(bit for register in registered_words for bit in register)
    work = tuple(builder.alloc_qubits(7 if shear is None else 11))
    mapped = FrameWires(tuple([*selection[:RAW_CHILD], *selection[RAW_CHILD + 1 :]]), words)
    leases = frame.leases(mapped)
    emit_mapped_slot(builder, selection, words, work, frame, active_indices, delta, writer, shear=shear)
    circuit = builder.finish_circuit()
    if circuit.num_qubits > ANGLE_WIDTH:
        raise ValueError("Serialized ANGLE slot exceeds its 128-qubit limit")
    return circuit, {
        "selection": selection,
        "words": registered_words,
        "work": work,
        "leases": leases,
        "retained_raw_child": selection[RAW_CHILD],
    }


def verify_slot(km: Any, circuit: Any, slot: PairedSlot, wires: dict[str, Any], shots: int) -> dict[str, Any]:
    if not 1 <= shots <= 64:
        raise ValueError("Slot trajectories per address must be in [1,64]")
    inputs = tuple(range(len(slot.physical_to_folded))) * shots
    initial_address = _input_bits(inputs, 12)
    by_address = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    raw_endpoints = tuple(by_address[slot.physical_to_folded[index]] for index in inputs)
    results = []
    for endpoint in (0, 1):
        sim = km.Simulator(batch_size=len(inputs), seed=ROUTER_SEED + endpoint, counting_operations=True)
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(wires["selection"], initial_address)
        for j, register in enumerate(wires["words"]):
            sim.write_across_shots(
                register, _input_bits(tuple(pair[endpoint] >> (j * BROT) for pair in raw_endpoints), BROT)
            )
        sim.do(circuit)
        if (
            not np.array_equal(sim.read_across_shots(wires["selection"]), initial_address)
            or sim.read_across_shots(wires["work"]).any()
            or not _phase_zero(sim, len(inputs))
        ):
            raise ValueError("Native slot did not restore address, scratch or phase")
        for j, register in enumerate(wires["words"]):
            expected = _input_bits(tuple(pair[1 - endpoint] >> (j * BROT) for pair in raw_endpoints), BROT)
            if not np.array_equal(sim.read_across_shots(register), expected):
                raise ValueError(f"Native slot failed the same-program endpoint {endpoint}")
        results.append(sim.operation_statistics().num_toffoli_like / len(inputs))
    return {
        "native_width": circuit.num_qubits,
        "trajectories_per_endpoint": len(inputs),
        "forward_mean_toffoli_like": results[0],
        "reverse_mean_toffoli_like": results[1],
    }


def _serialize(km: Any, circuit: Any, path: Path) -> Any:
    with path.open("xb") as stream:
        circuit.to_file(stream, format="kmb")
    return km.Circuit.from_file(path, format="kmb")


def bound_research_inputs(
    asset: Path,
    expected_sha256: str,
    stage: str,
    plan: Path | None,
    trusted_hash: str | None,
    source_paths: Sequence[Path],
) -> dict[str, Any] | None:
    """Use the shared execution freeze when running an admitted research lane."""
    if plan is None and trusted_hash is None:
        return None
    if plan is None or trusted_hash is None:
        raise ValueError("An ANGLE research registration and its independent SHA-256 are both required")
    root = Path(__file__).resolve().parents[1]
    record = verify_registration(root, plan, trusted_hash)
    execution = record["execution_inputs"]
    asset_key = asset.resolve().relative_to(root).as_posix()
    if execution["table"].get(asset_key) != expected_sha256:
        raise ValueError("The table and selected ANGLE research lane do not match")
    missing = [
        source.resolve().relative_to(root).as_posix()
        for source in source_paths
        if source.resolve().relative_to(root).as_posix() not in execution["source"]
    ]
    if missing:
        raise ValueError(f"The ANGLE research lane lacks execution source pins for {missing}")
    checks = check_stage(root, record, stage)
    if checks["blockers"]:
        raise FileNotFoundError(f"ANGLE stage prerequisites are blocked: {checks['blockers']}")
    return record


def run(
    asset: Path,
    expected_sha256: str,
    output: Path,
    shots: int,
    *,
    router_only: bool = False,
    family_salt: str | None = None,
    research_plan: Path | None = None,
    research_sha256: str | None = None,
) -> None:
    if sha256(asset) != expected_sha256:
        raise ValueError("B128 table differs from its expected identity")
    if not 1 <= shots <= 64:
        raise ValueError("Native trajectories per address must be in [1,64]")
    if family_salt is not None and (router_only or not family_salt.strip()):
        raise ValueError("The complete development family requires a nonempty salt and all slots")
    sources = (Path(__file__), Path(emit_route.__code__.co_filename), Path(derive_frame.__code__.co_filename))
    research = bound_research_inputs(
        asset,
        expected_sha256,
        "native_family" if family_salt else "native_slot",
        research_plan,
        research_sha256,
        sources,
    )
    if family_salt is not None and research is not None and family_salt != research["development_salt"]:
        raise ValueError("The full family salt differs from its ANGLE research registration")
    settings, km, api, _, verification = backend()
    backend_path = Path(__file__).resolve().parents[1] / "vendor/backend.json"
    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(
        registration,
        {
            "table_sha256": expected_sha256,
            "backend_sha256": sha256(backend_path),
            "research_registration_sha256": research_sha256,
            "metric_sha256": settings["metric_sha256"],
            "driver_sha256": sha256(Path(__file__)),
            "router_source_sha256": sha256(Path(emit_route.__code__.co_filename)),
            "frame_source_sha256": sha256(Path(derive_frame.__code__.co_filename)),
            "shots_per_address": shots,
            "seed": ROUTER_SEED,
            "reference_slots": 0 if router_only else 5,
            "full_family_development_salt": family_salt,
            "full_family_shots_per_address": FAMILY_SHOTS,
        },
    )
    mappings = []
    for clean in (False, True):
        for compact in (False, True):
            label = f"{'clean' if clean else 'control'}-{'compact' if compact else 'noncompact'}"
            forward, wires = build(km, inverse=False, compact_header=compact, clean_boundary=clean)
            backward, _ = build(km, inverse=True, compact_header=compact, clean_boundary=clean)
            members = [output / f"{label}-{direction}.kmb" for direction in ("forward", "backward")]
            tested_forward = _serialize(km, forward, members[0])
            tested_backward = _serialize(km, backward, members[1])
            result = verify_router(
                km,
                tested_forward,
                tested_backward,
                wires,
                compact_header=compact,
                clean_boundary=clean,
                shots=shots,
            )
            mappings.append({"mode": label, **result, "members": {p.name: sha256(p) for p in members}})
    records = []
    family_paths = []
    family = None
    if not router_only:
        with np.load(asset, allow_pickle=False) as data:
            table = np.asarray(data["angle_words"], dtype=np.int64)
            edges = data["tree_edges"]
        slots = paired_slots(table)
        for slot_index, slot in enumerate(slots):
            frame = derive_frame(
                slot.folded,
                slot.before,
                slot.after,
                address_bits=ADDRESS_BITS,
                word_bits=WORD_BITS,
                clear_count=10,
            )
            main, wires = build_slot(km, api, slot, frame)
            member = output / f"angle_k_{slot_index}.kmb"
            circuit = _serialize(km, main, member)
            result = verify_slot(km, circuit, slot, wires, shots)
            records.append(
                {
                    "member": member.name,
                    "sha256": sha256(member),
                    "frame": asdict(frame),
                    "physical_router_scratch": [wire.id for wire in wires["work"]],
                    "clean_frame_wires": [lease.wire.id for lease in wires["leases"]],
                    "retained_raw_child": wires["retained_raw_child"].id,
                    **result,
                }
            )
            family_paths.append(member)
        if family_salt is not None:
            family = verification.evaluate_circuits(
                verification.load_inputs(asset),
                family_paths,
                edges,
                shots_per_address=FAMILY_SHOTS,
                salt=family_salt,
            )
            words = family.pop("angle_words")
            if not np.array_equal(words, table) or family["verified_shots"] != RAW_ROWS * FAMILY_SHOTS:
                raise ValueError("Full reference family did not recover every registered word")
            rejection = verification.rejection_reason(family["metrics"], family["resources"])
            if rejection is not None:
                raise ValueError(f"Full reference family failed official chemistry checks: {rejection}")
            family["status"] = "PASS"
    write_json(
        output / "router-workspace.json",
        {
            "registration_sha256": sha256(registration),
            "router_modes": mappings,
            "reference_slots": records,
            "full_reference_family": family,
            "scope": "native router, same-program reference slots and opt-in official development family",
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-sha256", default=PADDED)
    parser.add_argument("--shots", type=int, default=4)
    parser.add_argument("--router-only", action="store_true")
    parser.add_argument(
        "--family-salt", help="Run all 64 official shots per address with a registered development salt"
    )
    parser.add_argument("--research-plan", type=Path)
    parser.add_argument("--research-sha256")
    args = parser.parse_args()
    run(
        args.asset,
        args.expected_sha256,
        args.output,
        args.shots,
        router_only=args.router_only,
        family_salt=args.family_salt,
        research_plan=args.research_plan,
        research_sha256=args.research_sha256,
    )


if __name__ == "__main__":
    main()
