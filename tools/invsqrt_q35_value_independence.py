"""Prove that native Q36 cut values have no measurement dependence."""

import argparse
from functools import cache
from pathlib import Path

from qcompile.invsqrt.scratch import ScratchProof
from qcompile.io import sha256, write_json
from tools.invsqrt_q36_stage_profile import ASSEMBLY

CUTS = (12092, 12116, 12126, 12277)
INPUT_WIDTH = 22
WIRES = tuple(f"q{i}" for i in range(36))
DECLARATIONS = {"REGISTER", "APPEND_TO_REGISTER", "INFO_TAG"}


def unresolved_wires(proof: ScratchProof, wires: tuple[str, ...], input_width: int) -> list[str]:
    factors_by_atom = {atom: factors for factors, atom in proof.products.items()}

    @cache
    def depends_on_measurement(form: int) -> bool:
        while form:
            atom = form & -form
            form ^= atom
            if atom.bit_length() <= input_width + 1:
                continue
            factors = factors_by_atom.get(atom)
            # ScratchProof allocates atoms only for inputs, HMR outcomes and
            # interned products. A later atom absent from the table is an HMR.
            if factors is None or any(depends_on_measurement(factor) for factor in factors):
                return True
        return False

    return [wire for wire in wires if depends_on_measurement(proof.values[wire])]


def run(assembly: Path, output: Path) -> None:
    if sha256(assembly) != ASSEMBLY:
        raise ValueError("Unexpected Q36 assembly")
    proof = ScratchProof(INPUT_WIDTH)
    reports = []
    with assembly.open(encoding="ascii") as source:
        for line, text in enumerate(source, 1):
            parts = text.partition("#")[0].split()
            if parts and parts[0] not in DECLARATIONS:
                proof.step(parts)
            if line in CUTS:
                reports.append({"after_line": line,
                                "unresolved_wires": unresolved_wires(proof, WIRES, INPUT_WIDTH)})
            if line == CUTS[-1]:
                break
    if len(reports) != len(CUTS):
        raise ValueError("A pinned cut was not reached")
    write_json(output, {"assembly_sha256": ASSEMBLY, "driver_sha256": sha256(Path(__file__)),
                        "symbolic_model_sha256": sha256(Path(__file__).resolve().parents[1]
                                                       / "src/qcompile/invsqrt/scratch.py"),
                        "input_width": INPUT_WIDTH, "cuts": reports,
                        "scope": "all native HMR outcomes, represented quantum values only"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
