"""Run the registered largest-member native paired-child control for each B128 lane."""

import argparse
import resource
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.io import identity, sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_angle_router_workspace import measured_products, paired_slots, verify_slot
from tools.chem_angle_selected_screen import saved_lanes
from tools.chem_angle_writer_execution import verify_execution

ROOT = Path(__file__).resolve().parents[1]
LANES = ("original", "completed")
SMOKE_SHOTS = 1
SMOKE_MEMORY = 4 << 30
SMOKE_POLICY = {
    "scope": "largest-only native paired-child control",
    "encoding": "affine",
    "writer": "paired-child",
    "allocation": [14, 7],
    "width": 128,
    "shots_per_physical_address": SMOKE_SHOTS,
    "worker_ceiling_bytes": SMOKE_MEMORY,
    "maximum_seconds": 600,
}

TABLES = {
    "original": (
        "runs/aggregate36-public-v245/chemistry/b128-compact-header-wsl/b128-padded.npz",
        "c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca",
    ),
    "completed": (
        "runs/angle-research-2026-12-10/b128-completion-attempt-01/candidate-table.npz",
        "8135499808c04fd940b2a5663581d1d6e8f4872d5a93e6d1bc984d953e0a9004",
    ),
}


def largest_control(
    km: Any,
    api: Any,
    lane: str,
    table: Path,
    destination: Path,
) -> dict:
    from qcompile.chemistry.writer_composition import Allocation
    from tools.chem_angle_writer_controls import Encoding, build_native_slot, emit_paired_child, prepare_slot

    with np.load(table, allow_pickle=False) as data:
        slots = paired_slots(np.asarray(data["angle_words"], dtype=np.int64))
    frames = saved_lanes()[lane]
    with TemporaryDirectory(prefix="native-sort-", dir=destination) as directory:
        raw = Path(directory)
        variants = []
        for slot_index, (slot, (frame, _, _)) in enumerate(zip(slots, frames, strict=True)):
            prepared = prepare_slot(slot, Encoding(frame))
            pool = (*range(117, 128), *(lease.wire for lease in prepared.leases))
            allocation = Allocation(128, pool[:14], pool[14:])
            circuit, wires = build_native_slot(km, api, prepared, allocation, writer=emit_paired_child)
            member = raw / f"angle_k_{slot_index}.kmb"
            with member.open("xb") as stream:
                circuit.to_file(stream, format="kmb")
            variants.append((member.stat().st_size, slot_index, member, wires, prepared, circuit.num_qubits))
        _, selected, member, wires, prepared, width = max(variants, key=lambda row: (row[0], -row[1]))
        frozen = destination / f"{lane}-angle_k_{selected}.kmb"
        member.rename(frozen)
        circuit = km.Circuit.from_file(frozen, format="kmb")
        if circuit.num_qubits != width:
            raise ValueError("Reopened native control changed its declared width")
        serialized = BytesIO()
        circuit.to_file(serialized, format="kmx")
        repayment = measured_products(serialized.getvalue().decode())
        portable = gate_counts(wires["member"].events)
        if len(repayment) != portable["DEL_AND"]:
            raise ValueError(
                "Reopened paired-child control differs from its complete portable repayment count"
            )
        result = verify_slot(km, circuit, prepared.slot, wires, SMOKE_SHOTS)
        portable_charge = portable["charged"]
        if any(
            result[f"{direction}_mean_toffoli_like"] != portable_charge
            for direction in ("forward", "reverse")
        ):
            raise ValueError("Native directional charges disagree with the complete portable tape")
    return {
        "lane": lane,
        "artifact": frozen.name,
        "sha256": sha256(frozen),
        "bytes_by_member": [row[0] for row in variants],
        "selected_member": selected,
        "serialized_repayments": len(repayment),
        "expected_portable_repayments": portable["DEL_AND"],
        "portable_charge": portable_charge,
        "portable_allocation_width": SMOKE_POLICY["width"],
        "repayment_trace_sha256": identity(repayment),
        "map_sha256": prepared.map_sha256,
        "transition_sha256": prepared.transition_sha256,
        **result,
    }


def run(registration: Path, expected_sha: str, fixtures: Path, assets: Path, output: Path) -> None:
    plan = verify_execution(
        ROOT, registration, expected_sha, fixture_root=fixtures, asset_root=assets, stage="native"
    )
    if plan["methods"].get("native_smoke") != SMOKE_POLICY:
        raise ValueError("Native smoke differs from its registered procedure")
    limit, _ = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < limit <= SMOKE_MEMORY:
        raise ValueError("Native smoke requires a 4 GiB or smaller worker address-space cap")
    paths = {lane: assets / relative for lane, (relative, _) in TABLES.items()}
    for lane, asset in paths.items():
        if sha256(asset) != TABLES[lane][1]:
            raise ValueError(f"{lane} native control table differs from its registered NPZ")
    backend_sha = sha256(ROOT / "vendor/backend.json")
    if backend_sha != plan["backend"]["configuration_sha256"]:
        raise ValueError("Native build backend differs from the frozen inventory")
    settings, km, api, _, _ = backend()
    output.mkdir(parents=True, exist_ok=False)
    for lane in LANES:
        observation = largest_control(km, api, lane, paths[lane], output)
        write_json(
            output / f"{lane}.json",
            {
                **observation,
                "registration_sha256": expected_sha,
                "metric_sha256": settings["metric_sha256"],
                "backend_config_sha256": backend_sha,
                "factorization_sha256": TABLES[lane][1],
                "peak_process_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "scope": SMOKE_POLICY["scope"],
                "outcome": "passed",
                "candidate_native_verified": False,
            },
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registration", type=Path)
    parser.add_argument("registration_sha256")
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.registration, args.registration_sha256, args.fixtures, args.assets, args.output)


if __name__ == "__main__":
    main()
