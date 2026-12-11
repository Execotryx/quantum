"""Verify exact real ANGLE table identities and independent full-table tape proofs."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest

from qcompile.chemistry.completion_factorial import (
    LEGAL_FOLDED_ROWS,
    FullTable,
    WriterLayout,
    completion_tables,
    verify_full_table,
    verify_reference_diagnostics,
    wrapper_record,
    writer_layout,
)
from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.io import read_json
from tools.chem_angle_endpoint_budget_intake import ROOT, prepared_lanes, recover_intake
from tools.chem_angle_writer_controls import route_b128

LAYOUT = WriterLayout((0, 1), (4, 5), (3,), (), raw_child=2, width=6)
TABLE = FullTable(LAYOUT.address_wires, LAYOUT.output_wires, (2, 0, 2, 1))
EVENTS = (
    GateEvent("CCX", (0, 1, 3)),
    GateEvent("CX", (3, 4)),
    GateEvent("CCX", (0, 1, 3)),
    GateEvent("X", (5,)),
    GateEvent("CX", (0, 5)),
)


def test_frozen_real_completion_matches_reference_diagnostics(tmp_path: Path) -> None:
    recover_intake(ROOT, tmp_path)
    lanes = {lane: slots[0] for lane, slots in prepared_lanes(tmp_path).items()}
    tables = {lane: completion_tables(slot) for lane, slot in lanes.items()}
    findings = read_json(ROOT / "docs/evidence/angle-completion-factorial-review-20261211/findings.json")
    report = verify_reference_diagnostics(tables, findings)
    for lane, pair in tables.items():
        slot = lanes[lane]
        layout = writer_layout(slot)
        assert len(layout.work_wires) == 21 and len(layout.lease_wires) == 10
        assert layout.output_wires == slot.active and layout.raw_child == 7
        assert pair.zero.sha256 != pair.alternate.sha256
        assert pair.zero.values[:LEGAL_FOLDED_ROWS] == pair.alternate.values[:LEGAL_FOLDED_ROWS]
        assert not any(pair.alternate.anf[LEGAL_FOLDED_ROWS:])
        assert len(pair.alternate.values) == 2048
        assert report[lane]["alternate"]["cofactors"]["difference"]["essential_bits"] == list(range(8))
        assert wrapper_record(slot, route_b128)["charge"] == 16


def test_full_table_hash_binds_off_support_and_wire_order() -> None:
    assert TABLE.sha256 == sha256(TABLE.canonical_bytes).hexdigest()
    assert TABLE.sha256 != replace(TABLE, values=(2, 0, 2, 0)).sha256
    assert TABLE.sha256 != replace(TABLE, output_wires=(5, 4)).sha256
    with pytest.raises(ValueError, match="registered full table"):
        verify_full_table(replace(TABLE, values=(2, 0, 2, 0)), LAYOUT, EVENTS)
    with pytest.raises(ValueError, match="wire order"):
        verify_full_table(replace(TABLE, output_wires=(5, 4)), LAYOUT, EVENTS)


def test_tape_proves_arbitrary_output_and_rejects_output_controls() -> None:
    proof = verify_full_table(TABLE, LAYOUT, EVENTS)
    assert proof["arbitrary_dirty_output_verified"]
    assert proof["static_body_phase_proved"]
    assert proof["full_table_rows_verified"] == 4
    assert proof["full_table_sha256"] == TABLE.sha256
    canceling_output_controls = (GateEvent("CX", (4, 5)),) * 2
    with pytest.raises(ValueError, match="write-only"):
        verify_full_table(TABLE, LAYOUT, (*EVENTS, *canceling_output_controls))


@pytest.mark.parametrize(
    ("extra", "reason"),
    (
        (GateEvent("X", (3,)), "dirty work"),
        (GateEvent("CX", (2, 3)), "address-only"),
        (GateEvent("CCX", (0, 1, 2)), "write-only"),
        (GateEvent("INIT_AND", (0, 1, 3)), "invalid static gate"),
        (GateEvent("CCX", (0, 0, 3)), "aliased operands"),
    ),
)
def test_tape_rejects_unrestored_or_unowned_work(extra: GateEvent, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        verify_full_table(TABLE, LAYOUT, (*EVENTS, extra))
