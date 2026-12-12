"""Verify the live ANGLE v3 family and its original ordered Givens consumer."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from qcompile.chemistry.common_recovery import (
    B128_WORDS,
    FOLDED_SELECTION,
    RAW_CHILD,
    RAW_SELECTION,
    verify_inverse_entry,
)
from qcompile.chemistry.endpoint_cache import Trace, check_trace
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts
from qcompile.chemistry.padding_completion import array_identity
from qcompile.chemistry.representation import validate_tree
from qcompile.chemistry.writer_composition import Member
from qcompile.io import identity
from tools.chem_angle_low_cost_contract_v3 import allowance
from tools.chem_angle_router_workspace import PairedSlot, paired_slots
from tools.chem_angle_selector_successor import SELECTOR
from tools.chem_angle_successor_contract import member_rows, static_body, tape_rows
from tools.chem_angle_writer_controls import route_b128

ORIGINAL_CONSUMER_SHA256 = "c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca"
ORIGINAL_WORDS_SHA256 = "e13db9e8cf6a279de3bbcce8c4d7bd41e736d02b8d09aabc64c76712d2ac3dbb"
ORIGINAL_TREE_SHA256 = "497f9ba748f28dbb7d3d9ca645341347963afe9e9c45103b3c26180907963ada"
OFFICIAL_MATH_PATH = Path("vendor/official/verifiers/dfthcsos/scoreinfra/dfthc_math.py")
OFFICIAL_MATH_SHA256 = "ae82898d47a7a86b96378fb906e0f8a9f46003065cf19c7c09952a123b5b5af8"

_STAGES = ("route", "encode", "writer", "decode", "unroute")
_BROT = 7
_PACKET = 15
_MEMBERS = 5
_WIDTH = 128
_PHYSICAL_ROWS = 2380
_WRAPPER_CCX = 16

type IntArray = NDArray[np.int64]
type FloatArray = NDArray[np.float64]


class FamilyCompositionUnavailable(ValueError):
    """The registered original consumer or its pinned decoder was unavailable."""


def _pinned_bytes(path: Path, digest: str, label: str) -> bytes:
    try:
        data = path.read_bytes()
    except OSError as error:
        raise FamilyCompositionUnavailable(f"Original ANGLE family {label} unavailable: {path}") from error
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Original ANGLE family {label} SHA-256 differs")
    return data


def _consumer(path: Path) -> tuple[IntArray, IntArray]:
    data = _pinned_bytes(path, ORIGINAL_CONSUMER_SHA256, "consumer input")
    with np.load(BytesIO(data), allow_pickle=False) as arrays:
        words = arrays["angle_words"]
        edges = arrays["tree_edges"]
    if (
        words.shape != (_PHYSICAL_ROWS, _MEMBERS * _PACKET)
        or words.dtype.kind not in "iu"
        or np.any(words < 0)
        or np.any(words >= (1 << _BROT))
        or identity(words.tolist()) != ORIGINAL_WORDS_SHA256
        or identity(edges.tolist()) != ORIGINAL_TREE_SHA256
    ):
        raise ValueError("Original ANGLE consumer has different retained words or ordered edges")
    return np.asarray(words, dtype=np.int64), np.asarray(
        validate_tree(edges, words.shape[1] + 1, 0), dtype=np.int64
    )


def _decoder(consumer_path: Path, source: Path | None) -> Callable[[FloatArray, IntArray], FloatArray]:
    if source is None:
        source = next(
            (
                root / OFFICIAL_MATH_PATH
                for root in consumer_path.resolve().parents
                if (root / OFFICIAL_MATH_PATH).is_file()
            ),
            None,
        )
    if source is None:
        raise FamilyCompositionUnavailable("Original ANGLE family pinned Givens decoder unavailable")
    data = _pinned_bytes(source, OFFICIAL_MATH_SHA256, "decoder")
    namespace: dict[str, Any] = {"__name__": "angle_v3_pinned_dfthc_math"}
    exec(compile(data, str(source), "exec"), namespace)
    return namespace["reconstruct_u_vectors"]


def _router_tape(member: Member, *, inverse: bool) -> tuple[GateEvent, ...]:
    tape = GateTape()
    route_b128(tape, member.allocation.external, inverse)
    return tuple(tape.events)


def _member_ledger(member: Member, cost: int, selector: int = SELECTOR) -> dict:
    if (
        member.allocation.width != _WIDTH
        or len(member.prepared.active) != 95
        or len(member.prepared.leases) != 10
        or tuple(name for name, _ in member.stages) != _STAGES
    ):
        raise ValueError("Original ANGLE family member changed its fixed physical layout or stage order")
    member.allocation.validate(member.prepared)
    stages = dict(member.stages)
    writer = static_body(tape_rows(stages["writer"]))
    pivot = len(writer) // 2
    if (
        len(writer) % 2 != 1
        or selector not in member.prepared.active
        or writer[pivot] != GateEvent("X", (selector,))
        or writer[pivot + 1 :] != tuple(reversed(writer[:pivot]))
    ):
        raise ValueError("Original ANGLE family writer is missing its literal unitary inverse")
    body_wires = set(FOLDED_SELECTION + member.prepared.active)
    if any(wire not in body_wires for gate in writer for wire in gate.wires):
        raise ValueError("Original ANGLE family writer uses an unowned body wire")
    encoder = gate_counts(writer[:pivot])["charged"]
    body = gate_counts(writer)["charged"]
    wrappers = sum(gate_counts(events)["charged"] for name, events in member.stages if name != "writer")
    if (encoder, body, wrappers) != (cost, 2 * cost, _WRAPPER_CCX):
        raise ValueError(
            "Original ANGLE family literal body or fixed wrapper charge disagrees with its receipt"
        )
    if stages["route"] != _router_tape(member, inverse=False) or stages["unroute"] != _router_tape(
        member, inverse=True
    ):
        raise ValueError("Original ANGLE family member altered the fixed portable router")
    for stage in ("encode", "decode"):
        tape = GateTape()
        member.prepared.encoding.emit(tape, inverse=stage == "decode")
        if stages[stage] != tuple(tape.events):
            raise ValueError("Original ANGLE family member altered its checked encoding wrapper")
    return {
        "member_sha256": identity(member_rows(member)),
        "per_visit_wrapper_ccx": wrappers,
        "encoder_ccx": encoder,
        "per_visit_body_ccx": body,
    }


def _state_hash(state: Sequence[int]) -> str:
    return identity(tuple(hex(plane) for plane in state))


def _packet(state: Sequence[int], rows: int, bits: int, words: int) -> IntArray:
    """Read the live little-endian word registers in the official batch order."""
    result = np.zeros((rows, words), dtype=np.int64)
    for coordinate, wire in enumerate(B128_WORDS[: words * bits]):
        word, bit = divmod(coordinate, bits)
        packed = np.frombuffer(state[wire].to_bytes((rows + 7) // 8, "little"), dtype=np.uint8)
        result[:, word] |= np.unpackbits(packed, bitorder="little", count=rows).astype(np.int64) << bit
    return result


@dataclass(frozen=True)
class _Endpoint:
    raw: tuple[int, ...]
    routed: tuple[int, ...]
    encoded: tuple[int, ...]


def _expected_states(member: Member, slot: PairedSlot) -> tuple[_Endpoint, _Endpoint]:
    """Build before/after expectations independently of the actual wrapped tape."""
    raw = tuple(range(len(slot.physical_to_folded)))
    routed = tuple(
        (folded & ((1 << RAW_CHILD) - 1))
        | (selection & (1 << RAW_CHILD))
        | ((folded >> RAW_CHILD) << (RAW_CHILD + 1))
        for selection, folded in zip(raw, slot.physical_to_folded, strict=True)
    )
    width = member.allocation.width

    def pack(selections: Sequence[int], values: dict[int, int]) -> tuple[int, ...]:
        packed = tuple(
            selection | (values[address] << B128_WORDS[0])
            for selection, address in zip(selections, slot.physical_to_folded, strict=True)
        )
        return tuple(bitplanes(packed, width))

    def endpoint(words: Sequence[int]) -> _Endpoint:
        unencoded = dict(zip(slot.folded, words, strict=True))
        encoded = {
            address: member.prepared.encoding.apply(address, word) for address, word in unencoded.items()
        }
        return _Endpoint(pack(raw, unencoded), pack(routed, unencoded), pack(routed, encoded))

    return endpoint(slot.before), endpoint(slot.after)


def _trace_stage(
    member: Member, stage: str, events: tuple[GateEvent, ...], state: tuple[int, ...], ones: int
) -> Trace:
    # The fixed router creates its clean borrow flag with literal CCX and
    # later repays it by measurement on the exact live controls. Check this
    # product with the same clean-target/repayment obligations as INIT_AND.
    if stage in {"route", "unroute"}:
        borrow = member.allocation.external[0]
        checked = tuple(
            GateEvent("INIT_AND", gate.wires)
            if gate.operation == "CCX" and gate.wires[-1] == borrow
            else gate
            for gate in events
        )
    else:
        checked = events
    return check_trace(checked, state, ones)


def _live_composition(
    members: Sequence[Member], expected_slots: Sequence[PairedSlot], *, bits: int, words: int
) -> tuple[IntArray, tuple[dict, ...]]:
    if len(members) != len(expected_slots) or not members:
        raise ValueError("Original ANGLE family requires every ordered member")
    width = members[0].allocation.width
    support = expected_slots[0].physical_to_folded
    rows = len(support)
    if (
        any(expected.physical_to_folded != support for expected in expected_slots)
        or any(member.allocation.width != width for member in members)
        or not (0 < bits * words <= len(B128_WORDS))
    ):
        raise ValueError("Original ANGLE family physical support, allocation or packet size changed")
    if any(expected_slots[0].before) or any(
        left.folded != right.folded or left.after != right.before for left, right in pairwise(expected_slots)
    ):
        raise ValueError("Original ANGLE family reference handoffs are inconsistent")
    for index, (member, slot) in enumerate(zip(members, expected_slots, strict=True)):
        supplied = member.prepared.slot
        if (supplied.folded, supplied.physical_to_folded, supplied.before, supplied.after) != (
            slot.folded,
            slot.physical_to_folded,
            slot.before,
            slot.after,
        ):
            raise ValueError(f"Original ANGLE member {index} order, aliases or consumer handoff changed")
        if tuple(name for name, _ in member.stages) != _STAGES:
            raise ValueError(f"Original ANGLE member {index} public stage order changed")

    expected = tuple(
        _expected_states(member, slot) for member, slot in zip(members, expected_slots, strict=True)
    )
    initial = state = tuple(bitplanes(tuple(range(rows)), width))
    raw_selection = initial[: len(RAW_SELECTION)]
    ones = (1 << rows) - 1
    visits = []
    batches = []
    for reverse in (False, True):
        order = reversed(range(len(members))) if reverse else range(len(members))
        for index in order:
            member = members[index]
            before, after = expected[index][::-1] if reverse else expected[index]
            if state != before.raw:
                raise ValueError(f"Live ANGLE visit {index} did not receive its exact prior packet")
            entry_hash = _state_hash(state)
            phases = []
            want = (before.routed, before.encoded, after.encoded, after.routed, after.raw)
            for (stage, events), target in zip(member.stages, want, strict=True):
                trace = _trace_stage(member, stage, events, state, ones)
                state = trace.final
                if state[RAW_CHILD] != raw_selection[RAW_CHILD] or state != target:
                    raise ValueError(f"Live ANGLE visit {index} changed {stage} selection, words or scratch")
                if stage in {"encode", "writer"}:
                    leases = member.prepared.leases
                    verify_inverse_entry(
                        leases,
                        map_sha256=member.prepared.map_sha256,
                        zero_proof_sha256=member.prepared.zero_proof_sha256,
                        dirty={lease.wire for lease in leases if state[lease.wire]},
                    )
                phases.append(
                    {
                        "stage": stage,
                        "state_sha256": _state_hash(state),
                        "checked_phase_repayments": trace.checked_repayments,
                        "charge": gate_counts(events)["charged"],
                    }
                )
            if state[: len(RAW_SELECTION)] != raw_selection:
                raise ValueError("Live ANGLE visit did not restore the raw selection")
            packet = None if reverse else _packet(state, rows, bits, words)
            if packet is not None:
                batches.append(packet)
            visits.append(
                {
                    "member": index,
                    "direction": "return" if reverse else "forward",
                    "entry_sha256": entry_hash,
                    "exit_sha256": _state_hash(state),
                    "consumer_word_interval": None if reverse else (index * words, (index + 1) * words),
                    "consumer_packet_sha256": None if packet is None else array_identity(packet)["sha256"],
                    "phases": tuple(phases),
                }
            )
    if state != initial:
        raise ValueError("Live ANGLE family failed the final zero-word and scratch return")
    return np.concatenate(batches, axis=1), tuple(visits)


def verify_original_family(
    members: Sequence[Member],
    encoder_costs: Sequence[int],
    consumer_path: Path,
    policy: dict,
    *,
    official_math_path: Path | None = None,
    selector_wires: Sequence[int] | None = None,
) -> dict:
    """Prove the original family and operator handoffs from exact reopened members."""
    economy = policy["economics"]
    floors = economy["canonical_decoder_floors"]
    if (
        len(members) != _MEMBERS
        or len(encoder_costs) != _MEMBERS
        or any(
            type(cost) is not int or cost < floor for cost, floor in zip(encoder_costs, floors, strict=True)
        )
    ):
        raise ValueError(
            "Original ANGLE family needs five complete verified encoders above their exact floors"
        )

    words, edges = _consumer(consumer_path)
    decoder = _decoder(consumer_path, official_math_path)
    expected_slots = paired_slots(words)
    selectors = (SELECTOR,) * _MEMBERS if selector_wires is None else tuple(selector_wires)
    if len(selectors) != _MEMBERS:
        raise ValueError("Original ANGLE family requires one bound selector per member")
    ledgers = tuple(
        _member_ledger(member, cost, selector)
        for member, cost, selector in zip(members, encoder_costs, selectors, strict=True)
    )
    observed, visits = _live_composition(members, expected_slots, bits=_BROT, words=_PACKET)
    if not np.array_equal(observed, words):
        raise ValueError("Live ANGLE forward packets differ from the exact original consumer inputs")
    scale = 1 << (_BROT - 1)
    reconstructed = decoder(observed / scale, edges)
    expected = decoder(words / scale, edges)
    if reconstructed.shape != (_PHYSICAL_ROWS, _MEMBERS * _PACKET + 1) or not np.array_equal(
        reconstructed, expected
    ):
        raise ValueError("Live ANGLE forward word/edge pairing failed the pinned Givens decoder")

    exact_allowance = allowance(policy)
    encoder_sum = sum(encoder_costs)
    charged = sum(phase["charge"] for visit in visits for phase in visit["phases"])
    expected_charge = economy["wrapper_family_charge"] + 4 * encoder_sum
    if charged != expected_charge or charged != 2 * _MEMBERS * _WRAPPER_CCX + 4 * encoder_sum:
        raise ValueError("Original ANGLE actual ten-visit charge disagrees with its exact family ledger")
    within = encoder_sum <= economy["encoder_sum_ceiling"] and charged <= exact_allowance
    return {
        "schema": "angle-low-cost-original-family-proof-v3",
        "status": "family_verified" if within else "family_verified_over_budget",
        "complete_family_verified": True,
        "portable_boolean_verified": True,
        "coherent_phase_proved": True,
        "cost_within_allowance": within,
        "native_verified": False,
        "portfolio_certified": False,
        "release_verified": False,
        "physical_cases_each_visit": _PHYSICAL_ROWS,
        "visit_order": tuple(visit["member"] for visit in visits),
        "member_ledgers": ledgers,
        "visit_proofs": visits,
        "encoder_sum": encoder_sum,
        "encoder_sum_ceiling": economy["encoder_sum_ceiling"],
        "actual_total_ccx": charged,
        "exact_allowance": str(exact_allowance),
        "consumer": {
            "protocol": "recover_words_from_circuits, then reconstruct_u_vectors",
            "factorization_sha256": ORIGINAL_CONSUMER_SHA256,
            "angle_table_sha256": ORIGINAL_WORDS_SHA256,
            "tree_sha256": ORIGINAL_TREE_SHA256,
            "decoder_sha256": OFFICIAL_MATH_SHA256,
            "brot": _BROT,
            "batch_size": _PACKET,
            "angle_edge_pairs_per_address": len(edges),
            "observed_word_table": array_identity(observed),
            "decoded_vector_table": array_identity(reconstructed),
            "ordered_packet_edges": tuple(
                tuple(map(tuple, edges[start : start + _PACKET].tolist()))
                for start in range(0, len(edges), _PACKET)
            ),
        },
    }
