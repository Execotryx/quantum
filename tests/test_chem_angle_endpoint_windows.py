"""Independent portable checks for prescribed, physically scheduled ANGLE windows."""

from dataclasses import replace
from pathlib import Path

import pytest

from qcompile.chemistry.endpoint_frames import FrameWires
from qcompile.chemistry.endpoint_windows import (
    CutState,
    Gate,
    Limits,
    Schedule,
    WindowContract,
    check_schedule,
    planned_schedule,
    support_identity,
    synthesize_window,
)
from tools.banked_chemistry import backend
from tools.chem_angle_affine_witness import affine_witness
from tools.chem_angle_window import compose_candidate, prefix_states, value_gate, window_contract


def _cubic_window() -> WindowContract:
    rows = tuple(
        CutState(
            address,
            returning,
            address | (8 if returning and address == 7 else 0),
            address | (8 if not returning and address == 7 else 0),
        )
        for address in range(8)
        for returning in (False, True)
    )
    return WindowContract(
        5,
        FrameWires((0, 1, 2), (3,)),
        8,
        (0, 1, 2, 3, 4),
        (3, 4),
        (0, 1, 2, 3),
        (0, 1, 2, 3),
        (4,),
        "a" * 64,
        "b" * 64,
        support_identity(rows),
        rows,
    )


def test_finite_cegis_checks_held_out_paired_rows_and_finds_cubic_composition():
    contract = _cubic_window()
    outcome = synthesize_window(contract, Limits(3, 3, 750_000, 32, 20, 1 << 26))
    assert outcome.diagnostic_code == "verified_window"
    assert outcome.counterexamples
    assert outcome.witness is not None
    assert outcome.witness.charge == 3
    assert outcome.witness.peak_leases == 1
    assert check_schedule(contract, outcome.witness) is None
    assert any(gate.target == 3 and 4 in gate.controls for gate in outcome.witness.gates)


def test_affine_exclusion_and_caps_are_distinct():
    contract = _cubic_window()
    unsat = synthesize_window(contract, Limits(4, 0, 750_000, 16, 20, 1 << 26))
    assert (unsat.outcome, unsat.diagnostic_code, unsat.reason) == (
        "rejected",
        "unsat_scoped",
        "output_outside_affine_span",
    )
    assert unsat.counterexamples
    capped = synthesize_window(contract, Limits(3, 3, 1, 16, 20, 1 << 26))
    assert (capped.outcome, capped.diagnostic_code, capped.reason) == (
        "budget_limited",
        "search_cap",
        "node_cap",
    )
    mem = synthesize_window(contract, Limits(3, 3, 1000, 16, 20, 1))
    assert (mem.outcome, mem.reason) == ("budget_limited", "memo_memory_cap")
    refinements = synthesize_window(contract, Limits(3, 3, 1000, 0, 20, 1 << 26))
    assert (refinements.outcome, refinements.reason) == ("budget_limited", "refinement_cap")


def test_finite_exhaustion_can_be_proved_without_affine_exclusion():
    contract = _cubic_window()
    result = synthesize_window(contract, Limits(1, 1, 100_000, 16, 20, 1 << 26))
    assert (result.outcome, result.reason) == ("rejected", "exhausted_finite_schedule_space")


def test_wall_time_cap_and_affine_row_witness(monkeypatch):
    contract = _cubic_window()
    moments = iter((0.0, 3.0))
    monkeypatch.setattr("qcompile.chemistry.endpoint_windows.monotonic", lambda: next(moments))
    result = synthesize_window(contract, Limits(3, 3, 1000, 16, 1, 1 << 26))
    assert (result.outcome, result.reason) == ("budget_limited", "wall_time")
    witness = affine_witness(contract)
    wire = witness["output_parity_one_wire"]
    before = after = 0
    for index in witness["support_indexes"]:
        row = contract.support[index]
        before ^= row.before
        after ^= row.after >> wire & 1
    assert (len(witness["support_indexes"]) % 2, before, after) == (0, 0, 1)


def test_support_identity_return_observers_and_lease_rejection():
    contract = _cubic_window()
    rows = list(contract.support)
    rows[15] = replace(rows[15], after=15)
    with pytest.raises(ValueError, match="support differs"):
        replace(contract, support=tuple(rows))
    with pytest.raises(ValueError, match="retained observer"):
        replace(contract, observers=(0, 1, 2))
    complete = (Gate((0, 1), 4), Gate((2, 4), 3), Gate((0, 1), 4))
    with pytest.raises(ValueError, match="lease intervals"):
        check_schedule(contract, Schedule(complete, ((4, 0, 2),)))
    no_return = (Gate((0, 1), 4), Gate((2, 4), 3))
    assert check_schedule(contract, planned_schedule(contract, no_return)) is not None
    # Exact on the outward visit for the changed support's fixture but incorrect on return.
    altered = replace(contract, support=tuple(rows), support_sha256=support_identity(rows))
    assert check_schedule(altered, planned_schedule(altered, complete)) == 15


@pytest.mark.parametrize("instruction", [b"HMR q4 b0", b"R q4", b"Z q3", b"CX q0 q3 if b0"])
def test_value_grammar_rejects_measurement_reset_phase_and_guards(instruction):
    with pytest.raises(ValueError, match="unguarded X/CX/CCX"):
        value_gate(instruction)


def test_prefix_replay_covers_value_independence_or_rejects_guarded_value():
    initial = (0b01, 0b10, 0b01)
    result, counts = prefix_states([b"HMR q2 b0", b"Z q0 if b0", b"CX q0 q2"], initial, 2)
    assert result == [0b01, 0b10, 0b01]
    assert counts == {"HMR": 1, "Z": 1, "CX": 1}
    with pytest.raises(ValueError, match="unguarded X/CX/CCX"):
        prefix_states([b"HMR q2 b0", b"X q0 if b0"], initial, 2)


def test_extraction_binds_exact_slice_and_later_measurement_observer():
    frame = FrameWires((0,), (1,))
    contract, report = window_contract(
        b"R q2\nCX q0 q1\nHMR q2 b0\nCZ q0 q1 if b0\n", 1, 2, 3, frame, (0, 0, 1, 3)
    )
    assert contract.observers == (0, 1, 2)
    assert report["outcome_proof"]["retained_classical_wires"] == [0]
    assert [(row.before, row.after) for row in contract.support] == [(0, 0), (0, 0), (1, 3), (3, 1)]
    with pytest.raises(ValueError, match="unguarded X/CX/CCX"):
        window_contract(b"R q2\nCX q0 q1 if b0\n", 1, 2, 3, frame, (0, 0, 1, 3))


@pytest.mark.official
def test_native_composition_reads_serialized_width_and_prices_paired_visits(
    project_root: Path, tmp_path: Path
):
    if not (project_root / "vendor/backend.json").is_file():
        pytest.skip("pinned native backend required")
    _, km, api, _, _ = backend()
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(2, api.SELECTION_REGISTER)
    word = builder.create_quantum_register(1, api.word_register(0))
    for _ in range(3):
        builder.ccx(selection[0], selection[1], word[0])
    circuit = builder.finish_circuit()
    source = str(circuit).encode()
    lines = source.splitlines(keepends=True)
    states = tuple(
        address | (4 if returning and address == 3 else 0)
        for address in range(4)
        for returning in (False, True)
    )
    contract, window = window_contract(
        source, len(lines) - 3, len(lines), 3, FrameWires((0, 1), (2,)), states
    )
    witness = planned_schedule(contract, (Gate((0, 1), 2),))
    assert check_schedule(contract, witness) is None
    result = compose_candidate(
        km,
        api,
        circuit,
        source,
        window,
        witness,
        tmp_path,
        states,
        {"shots_per_visit": 2, "measurement_seed": 1210},
    )
    assert result["candidate"]["width"] == 3
    assert result["candidate"]["paired_visit_shots"] == 16
    assert result["charge_savings"] == 32
