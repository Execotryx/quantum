"""Certify a zero-CCX exclusion on a registered window's full paired support."""

import argparse
from pathlib import Path

from qcompile.chemistry.endpoint_windows import WindowContract
from qcompile.io import identity, sha256, write_json
from tools.chem_angle_window import ROOT, SOLVER_SOURCES, _bound_reference, window_contract
from tools.degree35_budget import trusted_registration


def affine_witness(contract: WindowContract) -> dict:
    """Find a parity of legal rows that annihilates input affines but sees an output."""
    active = sum(1 << wire for wire in contract.active)
    unit = 1 << contract.width
    basis: dict[int, tuple[int, int, int]] = {}
    for index, row in enumerate(contract.support):
        value, goal, rows = (row.before & active) | unit, row.after & active, 1 << index
        while value:
            pivot = value.bit_length() - 1
            previous = basis.get(pivot)
            if previous is None:
                basis[pivot] = value, goal, rows
                break
            value ^= previous[0]
            goal ^= previous[1]
            rows ^= previous[2]
        else:
            if goal:
                selected = [index for index in range(len(contract.support)) if rows >> index & 1]
                wire = (goal & -goal).bit_length() - 1
                return {"input_parity_zero": True, "output_parity_one_wire": wire, "support_indexes": selected}
    raise ValueError("Every output lies in the registered affine input span")


def run(plan: Path, digest: str, output: Path) -> None:
    registration = trusted_registration(plan, digest)
    if (registration["format"] != "angle-endpoint-window-v1" or registration["limits"]["charge"] != 0
            or sha256(Path(__file__).with_name("chem_angle_window.py")) != registration["driver_sha256"]
            or {name: sha256(ROOT / name) for name in SOLVER_SOURCES} != registration["solver_sources"]):
        raise ValueError("An unchanged registered zero-charge window is required")
    archive = registration["archived_source"]
    circuit, frame, states, _ = _bound_reference(
        Path(registration["parent"]), registration["parent_sha256"], Path(registration["control_receipt"]),
        registration["control_receipt_sha256"], registration["slot"], Path(archive) if archive else None,
        registration["archive_sha256"],
    )
    output.mkdir(parents=True, exist_ok=False)
    source = output / "control-replay.kmx"
    circuit.to_file(source, format="kmx")
    if sha256(source) != registration["source_sha256"]:
        raise ValueError("Reference rendering changed")
    window = registration["window"]
    contract, derived = window_contract(source.read_bytes(), window["start_line_zero_based"],
                                        window["stop_line_exclusive"], circuit.num_qubits, frame, states,
                                        tuple(window["leased_wires"]))
    if identity(derived) != identity(window):
        raise ValueError("Reference window or support changed")
    certificate = affine_witness(contract)
    active = sum(1 << wire for wire in contract.active)
    wire = certificate["output_parity_one_wire"]
    selected = certificate["support_indexes"]
    before_parity = after_parity = 0
    rows = []
    for index in selected:
        row = contract.support[index]
        before_parity ^= row.before & active
        after_parity ^= row.after >> wire & 1
        rows.append((index, row.address, row.returning, row.before, row.after))
    if len(selected) % 2 or before_parity or after_parity != 1:
        raise ValueError("Independent scalar affine witness check failed")
    write_json(output / "proof.json", {
        "diagnostic_code": "unsat_scoped", "outcome": "rejected", "evidence_level": "portable_algebra",
        "registration_sha256": digest, "driver_sha256": sha256(Path(__file__)),
        "support_sha256": contract.support_sha256, "support_rows": len(contract.support),
        "scope": "any affine X/CX schedule in the frozen active interface on both endpoint visits",
        "witness": certificate, "selected_rows": rows, "verification": {"valid": True},
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("digest")
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
