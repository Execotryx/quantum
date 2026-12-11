"""Calibrate the pinned ANGLE counter and Gidney/Jones known-product phase repayment."""

from base64 import b64encode
from fractions import Fraction
from hashlib import sha256 as sha_bytes
from io import BytesIO
from pathlib import Path
from typing import Any

from qcompile.io import sha256

from .chem_angle_frontier import _native_backend

BATCH_SIZE = 64
SEED = 127
MASK_ALL = (1 << BATCH_SIZE) - 1
MASK_ALTERNATING = MASK_ALL & 0x5555555555555555
GUARDS = (("false", 0), ("true", MASK_ALL), ("alternating", MASK_ALTERNATING))
OPERATIONS = ("ccx", "init_and")


def _serialize(km: Any, circuit: Any, operation: str) -> tuple[Any, dict]:
    packed = BytesIO()
    circuit.to_file(packed, format="kmb")
    data = packed.getvalue()
    reopened = km.Circuit.from_file(BytesIO(data), format="kmb")
    if reopened != circuit:
        raise ValueError(f"Native {operation} calibration changed during serialization")
    text = BytesIO()
    reopened.to_file(text, format="kmx")
    return reopened, {
        "operation": operation,
        "kmb_sha256": sha_bytes(data).hexdigest(),
        "kmb_base64": b64encode(data).decode("ascii"),
        "kmb_bytes": len(data),
        "reopened_kmx": text.getvalue().decode(),
        "exact_round_trip": True,
    }


def _reset_calibration(km: Any) -> dict:
    # Reset of this isolated |1> can contribute a branch-global phase in Kickmix.
    # Keep it separate from the guarded phase checks, which must be exactly zero.
    builder = km.CircuitBuilder()
    target, spectator = builder.alloc_qubits(2)
    builder.x((target, spectator))
    builder.reset(target)
    circuit, artifact = _serialize(km, builder.finish_circuit(), "dirty_reset")
    sim = km.Simulator(batch_size=BATCH_SIZE, seed=SEED, counting_operations=True)
    sim.do(circuit)
    if (
        sim.read_across_shots((target, spectator), out=int) != [0, MASK_ALL]
        or sim.operation_statistics().num_toffoli_like != 0
    ):
        raise ValueError("Dirty reset did not clear its target and preserve the spectator")
    phases = tuple(sim.read_shot_phase(shot) for shot in range(BATCH_SIZE))
    if set(phases) != {0, 1}:
        raise ValueError("Dirty reset did not reproduce both branch-global phases for the isolated input")
    return {
        **artifact,
        "shots": BATCH_SIZE,
        "target_clean": True,
        "spectator_preserved": True,
        "observed_charge": 0,
        "phase_half_turn_counts": (phases.count(0), phases.count(1)),
        "phase_scope": "branch-global on the fixed, unentangled reset probe",
    }


def _counter_calibration(km: Any, operation: str) -> dict:
    if operation not in OPERATIONS:
        raise ValueError(f"Unknown calibration operation: {operation}")
    builder = km.CircuitBuilder()
    left, right, target, scratch, measured, spectator, reset_probe = builder.alloc_qubits(7)
    guard, sign, reader = builder.alloc_bits(3)

    builder.x((left, right, measured, spectator))
    # Measure |1> so the two X outcomes have opposite phases on this basis path.
    # A separate copied classical reader conditions the independent Z repayment.
    builder.hmr(measured, sign)
    builder.cx(sign, reader)
    builder.push_condition(reader)
    builder.z(spectator)
    builder.pop_condition()
    builder.reset(reset_probe)

    builder.push_condition(guard)
    if operation == "init_and":
        builder.init_and(left, right, scratch)
        builder.cx(scratch, target)
        builder.del_and(left, right, scratch)
    else:
        builder.ccx(left, right, target)
    builder.pop_condition()
    reopened, artifact = _serialize(km, builder.finish_circuit(), operation)

    cases = []
    for label, mask in GUARDS:
        sim = km.Simulator(batch_size=BATCH_SIZE, seed=SEED, counting_operations=True)
        sim.use_same_registers_as(reopened)
        sim.write_across_shots(guard, mask)
        sim.do(reopened)
        totals = sim.operation_statistics()
        observed = int(totals.num_toffoli_like)
        by_shot = tuple(int(sim.operation_statistics(i).num_toffoli_like) for i in range(BATCH_SIZE))
        expected = tuple((mask >> shot) & 1 for shot in range(BATCH_SIZE))
        if by_shot != expected or observed != sum(expected):
            raise ValueError(f"Pinned counter disagrees with executed {operation} under guard {label}")
        values = sim.read_across_shots(
            (left, right, target, scratch, measured, spectator, reset_probe), out=int
        )
        if list(values) != [MASK_ALL, MASK_ALL, mask, 0, 0, MASK_ALL, 0]:
            raise ValueError(
                f"Unexpected controlled action, reset or repayment for {operation} under {label}"
            )
        original_sign = int(sim.read_across_shots(sign, out=int))
        if not 0 < original_sign < MASK_ALL or sim.read_across_shots(reader, out=int) != original_sign:
            raise ValueError(f"Both HMR signs and the copied reader were not verified for {operation}")
        if any(sim.read_shot_phase(i) != 0 for i in range(BATCH_SIZE)):
            raise ValueError(f"Measurement-dependent phase remained for {operation} under {label}")
        cases.append(
            {
                "guard": label,
                "guard_mask": hex(mask),
                "shots": BATCH_SIZE,
                "expected_charge": sum(expected),
                "observed_charge": observed,
                "observed_by_shot": by_shot,
                "exact_mean_charge": str(Fraction(observed, BATCH_SIZE)),
                "hmr_outcome_counts": (BATCH_SIZE - original_sign.bit_count(), original_sign.bit_count()),
                "classical_reader_matches": True,
                "clean_hmr_and_reset_targets": True,
                "zero_phase_all_shots": True,
            }
        )
    return {**artifact, "cases": cases}


def calibrate(config: Path) -> dict:
    """Execute every registered calibration case with the validated official backend."""
    settings, km, circuits, _ = _native_backend(config)
    return {
        "schema": "angle-endpoint-budget-native-calibration-v1",
        "passed": True,
        "outcome": "executed_conditional_counter_calibrated",
        "configuration_sha256": sha256(config),
        "kickmix_sha256": settings["kickmix_files"]["kickmix.so"],
        "verifier_circuits_sha256": sha256(Path(circuits.__file__)),
        "official_counter": "Simulator.operation_statistics().num_toffoli_like",
        "official_mean": "total executed Toffoli-like operations divided by trajectory count",
        "seed": SEED,
        "circuits": [
            *(_counter_calibration(km, operation) for operation in OPERATIONS),
            _reset_calibration(km),
        ],
        "source_ids": ["temporary-and-2018", "toffoli-jones-2013"],
        "scope": "native guard, reset, HMR, classical reader, phase repayment and counter calibration",
        "candidate_simulated": False,
    }
