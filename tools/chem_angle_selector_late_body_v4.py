"""Literal-inverse body generation and independent endpoint exchange verification."""

from collections.abc import Sequence

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts, replay
from qcompile.chemistry.relative_selector import physical_cut
from qcompile.chemistry.writer_composition import Member, PreparedSlot
from qcompile.io import identity
from tools.chem_angle_selector_run import _attribution
from tools.chem_angle_successor_contract import (
    _wrapped,
    member_rows,
    static_body,
    tape_rows,
    verify_wrapped_member,
)

BODY = "angle-v4-serialized-selector-late-body"


def attribution(source: dict, rows: list, role: str, *, wrapped: bool = False) -> dict:
    return {
        **_attribution(source, identity(rows), wrapped=wrapped),
        "adaptation": "Project-derived selector-late ANGLE and shared-direction quadratic blocks",
        "implementation_version": "angle-selector-late-v4",
        "proof_role": role,
    }


def build_body(
    prepared: PreparedSlot, source: dict, encoder: Sequence[GateEvent], selector: int, event_limit: int
) -> dict:
    if selector not in prepared.active or not 0 < 2 * len(encoder) + 1 <= event_limit <= 250_000:
        raise ValueError("Invalid v4 selector or complete body event count")
    encoded = static_body(tape_rows(encoder))
    body = (*encoded, GateEvent("X", (selector,)), *reversed(encoded))
    body_rows = tape_rows(body)
    member = _wrapped(prepared, body)
    wrapped = member_rows(member)
    wrappers = [(name, rows) for name, rows in wrapped if name != "writer"]
    return {
        "schema": BODY,
        "selector": selector,
        "event_limit": event_limit,
        "encoder": tape_rows(encoded),
        "body": body_rows,
        "member": wrapped,
        "wrapper_sha256": identity(wrappers),
        "encoder_cost": gate_counts(encoded)["charged"],
        "complete_body_cost": gate_counts(body)["charged"],
        "attribution": attribution(source, wrapped, "wrapped_canonical_member", wrapped=True),
    }


def reopen_body(
    prepared: PreparedSlot, source: dict, record: dict, *, wrapper_sha256: str | None = None
) -> tuple[Member, dict]:
    encoder = static_body(record["encoder"])
    selector = record["selector"]
    expected = build_body(prepared, source, encoder, selector, record["event_limit"])
    if identity(expected) != identity(record) or (
        wrapper_sha256 is not None and expected["wrapper_sha256"] != wrapper_sha256
    ):
        raise ValueError("Saved v4 body changed its selector, literal inverse, wrapper or charge")
    cut = physical_cut(prepared)
    ones = (1 << (2 * cut.pairs)) - 1
    raw = cut.planes
    encoded = replay(encoder, list(raw), ones)
    paired = tuple(cut.difference(plane) for plane in encoded)
    if paired != tuple(cut.pair_mask if wire == selector else 0 for wire in range(len(raw))):
        raise ValueError("V4 encoder did not reach an exact canonical pair")
    fixed = set(range(len(raw))) - set(cut.targets)
    if any(encoded[wire] != raw[wire] for wire in fixed):
        raise ValueError("V4 encoder changed an address, raw child or clean work bit")
    swapped = tuple(((plane & cut.pair_mask) << cut.pairs) | (plane >> cut.pairs) for plane in raw)
    if tuple(replay(static_body(record["body"]), list(raw), ones)) != swapped:
        raise ValueError("V4 literal body did not exchange both endpoints on all physical rows")
    member = verify_wrapped_member(
        prepared, record["body"], record["wrapper_sha256"], saved_member=record["member"]
    )
    return member, {
        "schema": "angle-v4-independent-canonical-body",
        "selector": selector,
        "endpoint_cases": 2 * cut.pairs,
        "encoder_cost": record["encoder_cost"],
        "complete_body_cost": record["complete_body_cost"],
        "member_sha256": identity(record["member"]),
        "nonconstant_selector_baseline": (encoded[selector] & cut.pair_mask) not in (0, cut.pair_mask),
        "phase_scope": "static X/CX/CCX encoder and literal inverse; independently replayed fixed wrapper",
        "source_qualified": True,
        "native_verified": False,
        "portfolio_certified": False,
        "release_verified": False,
    }
