"""Load audited writer encodings and verify a chosen complete portable control family."""

import argparse
import gzip
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.chemistry.common_recovery import B128_WORDS
from qcompile.chemistry.endpoint_composition import GateTape
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.endpoint_recovery import recovery
from qcompile.chemistry.padding_completion import array_identity
from qcompile.chemistry.recovery_quotient import AffineReduction, FramedRecovery
from qcompile.chemistry.recovery_search import decode_compact_attempt
from qcompile.chemistry.writer_composition import (
    EXTERNAL,
    Allocation,
    Encoding,
    Member,
    PreparedSlot,
    RetainedWitness,
    Writer,
    compose_member,
    default_allocation,
    emit_paired_child,
    lift_common,
    prepare_slot,
    verify_family,
    verify_member,
)
from qcompile.io import identity, read_json, sha256
from tools.chem_angle_quadratic_recovery import MAX_SLOT_BYTES
from tools.chem_angle_router_workspace import PairedSlot, emit_reference_xor, paired_slots
from tools.chem_angle_selected_screen import saved_lanes
from tools.chem_angle_writer_execution import verify_execution
from tools.chem_b128_endpoint_controls import BATCH
from tools.chem_b128_pad_address import BROT, PADDED_ROWS, addresses

ROOT = Path(__file__).resolve().parents[1]
PARENT_EVIDENCE = ROOT / "docs/evidence/angle-post-review-execution-20261210"
PARENT_TABLE = PARENT_EVIDENCE / "post-review-table-final.json"
PARENT_TABLE_SHA256 = "f13a0774e34eb561d26f02d65b6bfb67e595f752458947b199c85082f533f452"
REVIEW = ROOT / "docs/evidence/angle-writer-review-20261210/research-audit.manifest.json"
REVIEW_SHA256 = "cc9aa1c13e1ec33333b075dc697b304564019470c182d9363c1a97565a72f626"
ENCODINGS = ("affine", "selected560", "retained232")
LANES = ("original", "completed")
CHARGE = (12, 26, 26, 26, 26)


def emit_prefix(
    builder: GateTape,
    address: Sequence[int],
    words: Sequence[int],
    work: Sequence[int],
    delta: Mapping[int, int],
) -> None:
    emit_reference_xor(builder, address, words, work, dict(delta))


WRITERS: dict[str, Writer] = {"prefix": emit_prefix, "paired-child": emit_paired_child}


def route_b128(builder: GateTape, external: tuple[int, ...], inverse: bool) -> None:
    from tools.chem_b128_pad_address import emit_route

    emit_route(
        builder,
        tuple(range(12)),
        external[0],
        work=external[1:7],
        inverse=inverse,
        compact_header=True,
        clean_boundary=True,
    )


def build_native_slot(
    km: Any, api: Any, prepared: PreparedSlot, allocation: Allocation, writer: Writer = emit_paired_child
) -> tuple[Any, dict[str, Any]]:
    """Lower the same owned portable stages into the pinned native builder."""
    member = compose_member(prepared, allocation, writer, route_b128)
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(12, api.SELECTION_REGISTER)
    words = [builder.create_quantum_register(BROT, api.word_register(j)) for j in range(BATCH)]
    work = tuple(builder.alloc_qubits(len(allocation.external)))
    physical = (*selection, *(wire for word in words for wire in word), *work)
    for event in member.events:
        getattr(builder, event.operation.lower())(*(physical[wire] for wire in event.wires))
    circuit = builder.finish_circuit()
    # KickMix omits trailing unnamed qubits that the tape never touches.
    used_width = max(EXTERNAL, 1 + max(wire for event in member.events for wire in event.wires))
    if circuit.num_qubits != used_width or used_width > allocation.width:
        raise ValueError("Native serialized member width differs from its named and used wires")
    live_work = tuple(wire for wire in work if wire.id < used_width)
    return circuit, {"selection": selection, "words": words, "work": live_work, "member": member}


def _review_payload(review_root: Path, relative: str, pins: Mapping[str, str]) -> Any:
    path = review_root / relative
    if sha256(path) != pins[relative]:
        raise ValueError(f"Extracted writer review payload differs from its archive identity: {relative}")
    return read_json(path)


def _reconstruct(
    records: Sequence[dict[str, Any]],
    frames: Sequence[AffineFrame],
    physical_map: tuple[int, ...],
) -> NDArray[np.int64]:
    count = max(physical_map) + 1
    before: tuple[int, ...] = (0,) * count
    packets = []
    for frame, record in zip(frames, records, strict=True):
        if frame.clean_indices != tuple(range(10)):
            raise ValueError("Bundled affine transition needs its ten omitted safety coordinates")
        packed = tuple(int(value, 16) for value in record["control"]["delta_hex"][:count])
        delta = (frame.apply(address, value << 10, inverse=True) for address, value in enumerate(packed))
        before = tuple(left ^ change for left, change in zip(before, delta, strict=True))
        packets.append(before)
    return np.array(
        [
            [(packet[folded] >> (BROT * j)) & ((1 << BROT) - 1) for packet in packets for j in range(BATCH)]
            for folded in physical_map
        ],
        dtype=np.int64,
    )


def _retained_encoding(
    lane: str, slot: int, summary: Mapping[str, Any], receipt: Mapping[str, Any]
) -> Encoding:
    path = PARENT_EVIDENCE / f"recovery-{lane}-folded-compact" / f"slot-{slot}.json.gz"
    ledger_sha256 = summary["ledger_sha256"]
    if sha256(path) != ledger_sha256:
        raise ValueError("Retained witness ledger differs from its reviewed bytes")
    with gzip.open(path, "rb") as stream:
        raw = stream.read(MAX_SLOT_BYTES + 1)
    if len(raw) > MAX_SLOT_BYTES:
        raise ValueError("Retained witness ledger exceeds its recorded decompression limit")
    data = json.loads(raw)
    position = summary["attempt_position_zero_based"]
    attempt = decode_compact_attempt(data["search"]["attempts"][position])
    if attempt != summary["retained_attempt"] or attempt["disposition"] != receipt["historical_disposition"]:
        raise ValueError("Retained witness no longer identifies its exact historical attempt and disposition")

    record = data["basis"]["affine_reduction"]
    frame = AffineFrame(
        tuple(int(value, 16) for value in record["word_rows"]),
        tuple(int(value, 16) for value in record["address_rows"]),
        tuple(record["constants"]),
        record["address_bits"],
        tuple(record["clean_indices"]),
    )
    reduction = AffineReduction(
        frame,
        tuple(int(value, 16) for value in record["clean_equations"]),
        tuple(int(value, 16) for value in record["address_equations"]),
    )
    if identity(reduction.record()) != identity(record):
        raise ValueError("Retained witness affine quotient identity differs")
    witness = recovery(
        int(attempt["canonical"], 16),
        reduction.address_bits,
        len(reduction.retained) - reduction.address_bits,
        reduction.reduced_pairs,
        reduction.address_equations,
    )
    if (
        witness is None
        or witness.charge != CHARGE[slot]
        or hex(witness.direction) != summary["reduced_direction"]
        or identity(witness.compiled.record(compact=True)) != identity(attempt["witness"]["correction"])
    ):
        raise ValueError("Rebuilt retained witness differs from its compact evidence")
    framed = FramedRecovery(reduction, witness)
    common = lift_common(framed)
    if common.map_sha256 != receipt["map_sha256"] or framed.target != receipt["target_folded_index"]:
        raise ValueError("Lifted common map differs from the verified physical composition")
    history = RetainedWitness(
        ledger_sha256,
        position,
        attempt["disposition"],
        witness.charge,
        B128_WORDS[framed.target - frame.address_bits],
    )
    return Encoding(common, history=history)


def load_lane(
    lane: str, review_root: Path, *, table: Path | None = None
) -> tuple[tuple[PairedSlot, ...], dict[str, tuple[Encoding, ...]]]:
    """Bind the exact reviewed angle arrays and instantiate every supported encoding."""
    if lane not in LANES or sha256(REVIEW) != REVIEW_SHA256 or sha256(PARENT_TABLE) != PARENT_TABLE_SHA256:
        raise ValueError("Unknown lane or altered writer planning evidence")
    old_table = read_json(PARENT_TABLE)
    pins = {row["path"]: row["sha256"] for row in read_json(REVIEW)["files"]}
    selected = saved_lanes()[lane]
    frames = tuple(item[0] for item in selected)
    if table is None:
        deltas = _review_payload(review_root, "emission/all-writer-deltas.json", pins)
        parent, local = addresses(compact_header=True)
        physical = parent * PADDED_ROWS + local
        if array_identity(physical) != old_table["folded_address_map"]:
            raise ValueError("Folded address table differs from the reviewed routing")
        words = _reconstruct(deltas[lane], frames, tuple(map(int, physical)))
    else:
        if sha256(table) != old_table[f"{lane}_table_sha256"]:
            raise ValueError("NPZ table differs from the exact previously recovered asset")
        with np.load(table, allow_pickle=False) as data:
            words = np.asarray(data["angle_words"], dtype=np.int64)
    if (
        array_identity(words)
        != old_table["before_packet_words" if lane == "original" else "after_packet_words"]
    ):
        raise ValueError("Physical ANGLE words differ from the independently pinned array identity")
    slots = paired_slots(words)

    attempts = _review_payload(review_root, "evidence/cheapest-witnesses.json", pins)["lanes"][lane]["slots"]
    maps = _review_payload(review_root, "focused-232/composition/composition-232-results.json", pins)[
        "lanes"
    ][lane]["slots"]

    encodings = {
        "affine": tuple(Encoding(frame) for frame in frames),
        "selected560": tuple(Encoding(frame, shear) for frame, shear, _ in selected),
        "retained232": tuple(
            _retained_encoding(lane, i, attempt, receipt)
            for i, (attempt, receipt) in enumerate(zip(attempts, maps, strict=True))
        ),
    }
    return slots, encodings


def family(
    lane: str, review: Path, encoding: str, writer: str, *, table: Path | None = None
) -> tuple[Member, ...]:
    slots, encodings = load_lane(lane, review, table=table)
    prepared = tuple(
        prepare_slot(slot, mapping) for slot, mapping in zip(slots, encodings[encoding], strict=True)
    )
    members = tuple(
        compose_member(item, default_allocation(item), WRITERS[writer], route_b128) for item in prepared
    )
    for member in members:
        verify_member(member)
    verify_family(members)
    return members


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", choices=LANES, required=True)
    parser.add_argument("--review", type=Path, required=True, help="directory with exact review fixtures")
    parser.add_argument(
        "--table", type=Path, help="optional exact NPZ instead of the reconstructed word array"
    )
    parser.add_argument("--encoding", choices=ENCODINGS, default="affine")
    parser.add_argument("--writer", choices=WRITERS, default="prefix")
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--registration-sha256", required=True)
    parser.add_argument("--asset-root", type=Path, required=True)
    opts = parser.parse_args()
    registration = verify_execution(
        ROOT,
        opts.registration,
        opts.registration_sha256,
        fixture_root=opts.review,
        asset_root=opts.asset_root,
    )
    method = registration["methods"].get("controls", {})
    if any(
        option not in method.get(field, ())
        for field, option in (("lanes", opts.lane), ("encodings", opts.encoding), ("writers", opts.writer))
    ):
        parser.error("Selected lane, encoding or writer is outside the frozen control method")
    lane = registration["angle_lanes"][opts.lane]
    table_sha = lane["reviewed_reconstructed_words"]["sha256"]
    if opts.table is not None:
        table_sha = sha256(opts.table)
        if table_sha != registration["assets"][lane["role"]]["observed_sha256"]:
            parser.error("Selected NPZ differs from the frozen control asset")
    members = family(opts.lane, opts.review, opts.encoding, opts.writer, table=opts.table)
    print(
        json.dumps(
            {
                "lane": opts.lane,
                "encoding": opts.encoding,
                "writer": opts.writer,
                "portable_only": True,
                "registration_sha256": opts.registration_sha256,
                "table_sha256": table_sha,
                "table_kind": "exact_npz" if opts.table is not None else "reconstructed_angle_words",
                "per_traversal": sum(event.charge for member in members for event in member.events),
                "slots": [member.report() for member in members],
            }
        )
    )


if __name__ == "__main__":
    main()
