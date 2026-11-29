"""Replay the saved weighted-word model on every legal input in the pinned simulator."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

from invsqrt_checkpoint_phase import CUT
from invsqrt_phase_margin import CONTROL, MAX_X, SIMULATOR, verify_rotation_prefix
from qcompile.invsqrt.checkpoint_model import WeightedWordCheckpoint
from qcompile.invsqrt.direct_screen import beta_one_targets, scan_phase
from qcompile.io import read_json, sha256, write_json


def run(assembly: Path, simulator: Path, coefficients: Path, scan_receipt: Path, output: Path) -> None:
    if sha256(assembly) != CONTROL or sha256(simulator) != SIMULATOR:
        raise ValueError("Unexpected checkpoint assembly or simulator")
    old, = [row for row in read_json(scan_receipt)["lanes"] if row["mode"] == "word"
            and row["degree"] == 2 and row["remainder_bits"] == 10]
    if sha256(coefficients) != old["coefficient_sha256"]:
        raise ValueError("Checkpoint table does not match its saved receipt")
    model = WeightedWordCheckpoint(tuple(tuple(row) for row in read_json(coefficients)), 10)
    spec = spec_from_file_location("checkpoint_replay_simulator", simulator)
    if spec is None or spec.loader is None:
        raise ValueError("Unavailable checkpoint simulator")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    ops, register = module.parse_kmx(assembly)
    verify_rotation_prefix(ops, {CUT})
    machine = module.Sim(39, "zero")
    machine.load_x(register)
    machine.run([op for op in ops if op.line <= CUT])
    states = np.zeros(MAX_X, dtype=np.uint64)
    for wire in range(39):
        states |= module.unpack(machine.Q[wire])[:MAX_X].astype(np.uint64) << np.uint64(wire)
    phase = model.phase64(states)
    result = scan_phase(lambda chunk: phase[chunk - 1], MAX_X, beta_one_targets)
    for key in ("failed_inputs", "worst_x", "minimum_margin_phase64", "worst_tolerance_fraction"):
        if result[key] != old[key]:
            raise ValueError(f"Checkpoint replay differs: {key}")
    write_json(output, {"scope": "pinned numerical checkpoint replay with zero measurement outcomes",
                        "assembly_sha256": CONTROL, "simulator_sha256": SIMULATOR,
                        "coefficient_sha256": sha256(coefficients), "previous_receipt_sha256": sha256(scan_receipt),
                        "driver_sha256": sha256(Path(__file__)), "legal_inputs": MAX_X, **result})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "simulator", "coefficients", "scan_receipt", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
