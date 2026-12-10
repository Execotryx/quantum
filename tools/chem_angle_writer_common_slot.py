"""Reopen the verified common slot-zero maps without extending their support."""

from pathlib import Path

from qcompile.chemistry.common_recovery import CommonRecovery
from qcompile.chemistry.endpoint_frames import AffineFrame, set_indices
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, CompiledQuadratic, compile_correction
from qcompile.chemistry.writer_composition import Encoding, SlotEndpoints
from qcompile.io import identity, sha256
from tools.chem_angle_writer_execution import PARENT
from tools.degree35_budget import trusted_registration

ROOT = Path(__file__).resolve().parents[1]
ADDITIONAL_COORDINATES = {"original": 2, "completed": 3}


def reopen_correction(record: dict) -> CompiledQuadratic:
    """Reconstruct the Boolean ring polynomial from the ordered parity products."""
    linear = int(record["corrected_linear"], 16)
    support: set[tuple[int, int]] = set()
    for pivot_left, pivot_right, a, b in record["factors"]:
        left = (1 << pivot_left) | int(b, 16)
        right = (1 << pivot_right) | int(a, 16)
        overlap = left & right
        linear ^= overlap
        support.symmetric_difference_update(
            (min(i, j), max(i, j))
            for i in set_indices(left)
            for j in set_indices(right)
            if i != j and not (overlap >> i & overlap >> j & 1)
        )
    polynomial = BooleanQuadratic(record["width"], record["constant"], linear, tuple(sorted(support)))
    compiled = compile_correction(polynomial, record["target"])
    if identity(compiled.record(compact=True)) != identity(record):
        raise ValueError("Archived common-map correction does not reproduce its compiled tape")
    return compiled


def common_slot0_encoding(
    lane: str,
    slot: SlotEndpoints,
    *,
    receipt_sha256: str,
    root: Path = ROOT,
) -> Encoding:
    """Use only the original full-support common-map witness for this table's first slot."""
    rank = ADDITIONAL_COORDINATES[lane]
    receipt = trusted_registration(root / PARENT / "common-slot0" / f"{lane}.json", receipt_sha256)
    endpoints = dict(zip(slot.folded, zip(slot.before, slot.after, strict=True), strict=True))
    support = tuple(
        (address, endpoints[address][visit]) for visit in (0, 1) for address in slot.physical_to_folded
    )
    ledger = root / PARENT / f"recovery-{lane}-folded-compact/slot-0.json.gz"
    if (
        receipt["lane"] != lane
        or receipt["slot"] != 0
        or receipt["support_sha256"] != identity(support)
        or receipt["raw_ledger_sha256"] != sha256(ledger)
    ):
        raise ValueError("Archived common-map evidence differs from the current slot-zero support or ledger")
    qualified = [
        item
        for item in receipt["results"]
        if item["outcome"] == "verified_common_portable_map" and item["joint_derivative_rank"] == rank
    ]
    if len(qualified) != 1:
        raise ValueError("Expected exactly one full-rank archived common slot-zero map")

    row = qualified[0]
    portable = row["physical_map"]
    raw_frame = portable["frame"]
    frame = AffineFrame(
        tuple(raw_frame["word_rows"]),
        tuple(raw_frame["address_rows"]),
        tuple(raw_frame["constants"]),
        raw_frame["address_bits"],
        tuple(raw_frame["clean_indices"]),
    )
    common = CommonRecovery(frame, tuple(reopen_correction(record) for record in portable["corrections"]))
    if (
        common.map_sha256 != row["map_sha256"]
        or common.qualify(support) != row["zero_proof_sha256"]
        or len(common.omitted) - len(frame.clean_indices) != rank
        or len(slot.physical_to_folded) != row["number_of_occupied_addresses_per_visit"]
    ):
        raise ValueError("Reopened common slot-zero map differs from its lease proof")
    return Encoding(common)
