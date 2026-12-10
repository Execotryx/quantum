"""Price the fixed Q36 circuit and its prefix, phasing, and return exactly."""

import argparse
import sys
from collections import defaultdict
from fractions import Fraction
from importlib import import_module
from math import isqrt
from pathlib import Path

from qcompile.invsqrt.direct_screen import complete_cost
from qcompile.io import read_json, sha256, write_json

ASSEMBLY = "d2b2322d6499ba2ff77d94581c5336a66f946eda66e65ba73c87436b42d449af"
SYED = (Path(__file__).resolve().parents[1] / "third_party/invsqrt-syed-v12/src/src/work/c10/narrow/"
        "checkpoint002/cleanroom/baseline_stage97")
SOURCE_PINS = {
    "engine/branch_prover.py": "3d009334f8d4f37e10368ea5d46b21fa67eace7c3076f476a0b83f166cc769c2",
    "tests/fourier_resource_expectation.py": "5a1b70a4a3153becf0013a42fbecdc1b442a0924cc4d971be2cc96fbfb0c1134",
}


def reference_interval(x: int) -> tuple[int, int]:
    """Use the pinned beta=1, 24-bit relative tolerance in exact phase units."""
    root = isqrt((1 << 130) // x)
    target, radius = (root + 1) >> 1, root >> 25
    return target - radius, target + radius


def run(assembly: Path, phase_receipt: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY or any(sha256(SYED / path) != digest for path, digest in SOURCE_PINS.items()):
        raise ValueError("Unexpected Q36 assembly or exact counter source")
    phase = read_json(phase_receipt)
    phase_digest = sha256(phase_receipt)
    if phase_digest != "930f0d0f5bc7d5d1d171b79e6ba69385ea25a292bcc95f28ffcd1373001d7085":
        raise ValueError("Unexpected Q36 phase-cardinality receipt")
    sys.path[:0] = [str(SYED / "engine"), str(SYED / "tests")]
    expectation = import_module("fourier_resource_expectation")
    source = assembly.read_text(encoding="ascii")
    exact = expectation.exact_expectation(source, include_gates=True)
    gates = exact.pop("charged_gates")
    rotation_sites = [gate["instruction"] for gate in gates if gate["category"] == "generic_rotations"]
    first, last = rotation_sites[0], rotation_sites[-1]
    stages: dict[str, dict[str, Fraction]] = defaultdict(lambda: defaultdict(Fraction))
    for gate in gates:
        index = gate["instruction"]
        stage = "prefix" if index < first else "return" if index > last else "phase"
        stages[stage][gate["category"]] += Fraction(gate["probability"])
    width = phase["width"]
    max_margin = round(phase["max_margin_turns"] * 2**64)
    arithmetic = Fraction(exact["mean_Toffoli_plus_T_quarter"])
    band_start = 65
    band_count = phase["legal_inputs"] - band_start + 1
    band_lower = reference_interval(phase["legal_inputs"])[0]
    band_upper = reference_interval(band_start)[1]
    if not 0 < band_lower < band_upper < 1 << 61:
        raise ValueError("The target band crosses an eighth-turn boundary")
    # Each fine-rotation pattern can reach this band with only one exact phase offset.
    band_minimum = (band_count - 1).bit_length()
    floors = {}
    for rotations in (phase["minimum_unconditional_fine_rotations"], band_minimum, len(rotation_sites)):
        charge = complete_cost(width, (0, 0, rotations), max_margin)["rotation_t"] / 4
        floors[str(rotations)] = width * (float(arithmetic) + charge)
    write_json(output, {"assembly_sha256": ASSEMBLY, "phase_receipt_sha256": phase_digest,
                        "driver_sha256": sha256(Path(__file__)), "vendor_source_pins": SOURCE_PINS,
                        "native_counter_selftests": expectation.unit_cases(), "exact_expectation": exact,
                        "first_last_fine_rotation_instruction": [first, last],
                        "single_eighth_turn_band": {"first_input": band_start, "legal_inputs": band_count,
                                                    "enclosing_interval_phase64": [band_lower, band_upper],
                                                    "minimum_fine_rotations": band_minimum},
                        "stages": {name: {kind: str(count) for kind, count in row.items()}
                                   for name, row in stages.items()},
                        "ideal_margin_score_floors_by_fine_rotation_count": floors})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("assembly", "phase_receipt", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
