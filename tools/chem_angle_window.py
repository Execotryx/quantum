"""Register and screen one pure-value window of a pinned native ANGLE control."""

import argparse
import json
import re
from collections import Counter
from dataclasses import asdict
from hashlib import sha256 as sha256_bytes
from pathlib import Path
from tarfile import open as open_tar
from typing import Any

import numpy as np

from qcompile.chemistry.endpoint_frames import FrameWires, column_relations
from qcompile.chemistry.endpoint_windows import (
    CutState,
    Gate,
    Limits,
    Schedule,
    WindowContract,
    columns,
    gate_grammar,
    support_identity,
    synthesize_window,
)
from qcompile.chemistry.representation import batch_words
from qcompile.io import identity, sha256, write_json
from tools.banked_chemistry import ROOT, backend
from tools.chem_angle_research import check_stage, verify_registration
from tools.degree35_budget import trusted_registration

COMMANDS = {b"X": 0, b"CX": 1, b"CCX": 2}
QUBIT = re.compile(rb"\bq([0-9]+)\b")
CLASSICAL = re.compile(rb"\bb([0-9]+)\b")
SOLVER_SOURCES = (
    "src/qcompile/chemistry/endpoint_windows.py", "src/qcompile/chemistry/endpoint_frames.py",
    "src/qcompile/chemistry/representation.py", "tools/chem_angle_research.py", "uv.lock",
)


def value_gate(line: bytes) -> Gate:
    parts = line.split()
    controls = COMMANDS.get(parts[0]) if parts else None
    if controls is None or len(parts) != controls + 2 or any(QUBIT.fullmatch(arg) is None for arg in parts[1:]):
        raise ValueError(f"Window requires unguarded X/CX/CCX, found {line.decode().strip()}")
    wires = tuple(int(arg[1:]) for arg in parts[1:])
    return Gate(tuple(sorted(wires[:-1])), wires[-1])


def _update(wires: list[int], gate: Gate, full: int) -> None:
    product = full
    for control in gate.controls:
        product &= wires[control]
    wires[gate.target] ^= product


def prefix_states(prefix: list[bytes], start: tuple[int, ...], rows: int) -> tuple[list[int], dict[str, int]]:
    """Replay branch-independent values while retaining all original phase instructions."""
    wires = list(start)
    full = (1 << rows) - 1
    counted: Counter[str] = Counter()
    for line in prefix:
        parts = line.split()
        if not parts or parts[0] in {b"REGISTER", b"APPEND_TO_REGISTER"}:
            continue
        opcode = parts[0]
        counted[opcode.decode()] += 1
        if opcode in COMMANDS:
            _update(wires, value_gate(line), full)
        elif opcode in {b"R", b"HMR"}:
            expected = 2 if opcode == b"R" else 3
            if (len(parts) != expected or QUBIT.fullmatch(parts[1]) is None
                    or (expected == 3 and CLASSICAL.fullmatch(parts[2]) is None)):
                raise ValueError(f"A guarded or malformed reset prevents outcome-independent support: {line!r}")
            wires[int(parts[1][1:])] = 0
        elif opcode not in {b"Z", b"CZ", b"CCZ", b"NEG"}:
            raise ValueError(f"Unsupported retained prefix instruction: {line!r}")
    return wires, dict(counted)


def _packed_states(values: list[int], width: int, count: int) -> tuple[int, ...]:
    # Convert each truth column once. Individual extraction then touches one byte.
    packed = [value.to_bytes((count + 7) // 8, "little") for value in values]
    return tuple(sum((packed[wire][index >> 3] >> (index & 7) & 1) << wire for wire in range(width))
                 for index in range(count))


def _slot_inputs(words: Any, layout: Any, slot: int) -> tuple[FrameWires[int], tuple[int, ...]]:
    batches, _ = batch_words(words, layout.batch_size, layout.brot)
    before = np.zeros_like(batches[slot]) if slot == 0 else batches[slot - 1]
    after = batches[slot]
    selection = tuple(wire.id for wire in layout.selection)
    packets = tuple(tuple(wire.id for wire in register) for register in layout.words)
    frame = FrameWires(selection, tuple(wire for packet in packets for wire in packet))
    address_words = [sum((address >> bit & 1) << wire for bit, wire in enumerate(selection))
                     for address in range(len(words))]
    states = []
    for index, address in enumerate(address_words):
        for batch in (before, after):
            states.append(address | sum((int(value) >> bit & 1) << wire
                                       for value, packet in zip(batch[index], packets, strict=True)
                                       for bit, wire in enumerate(packet)))
    return frame, tuple(states)


def window_contract(source: bytes, start: int, stop: int, width: int, frame: FrameWires[int],
                    initial: tuple[int, ...], leased: tuple[int, ...] = ()) -> tuple[WindowContract, dict]:
    lines = source.splitlines(keepends=True)
    if not 0 <= start < stop <= len(lines) or len(initial) % 2:
        raise ValueError("Invalid source window or paired support")
    original = tuple(map(value_gate, lines[start:stop]))
    all_wires = tuple(range(width))
    active = tuple(sorted({wire for gate in original for wire in (*gate.controls, gate.target)} | set(leased)))
    writable = tuple(sorted({gate.target for gate in original} | set(leased)))
    if not set(active) <= set(all_wires):
        raise ValueError("An active or leased wire exceeds the registered physical width")
    cut, counts = prefix_states(lines[:start], columns(initial, all_wires), len(initial))
    start_states = _packed_states(cut, width, len(initial))
    affine_rank = column_relations(iter(((1 << len(initial)) - 1, *(cut[wire] for wire in active))))[0] - 1
    for gate in original:
        _update(cut, gate, (1 << len(initial)) - 1)
    final_states = _packed_states(cut, width, len(initial))
    support = tuple(CutState(index // 2, bool(index % 2), before, after)
                    for index, (before, after) in enumerate(zip(start_states, final_states, strict=True)))
    suffix = b"".join(lines[stop:])
    observers = tuple(sorted({int(bit) for bit in QUBIT.findall(suffix)} | set(frame.addresses + frame.words)))
    observed_classical = sorted({int(bit) for bit in CLASSICAL.findall(suffix)})
    source_identity = sha256_bytes(source).hexdigest()
    proof = {
        "mode": "unconditional_value_operations_and_branch_independent_HMR_reset",
        "prefix_operations": counts,
        "retained_classical_wires": observed_classical,
        "phase_boundary": "local grammar neither measures nor changes phase or classical state",
    }
    contract = WindowContract(width, frame, len(initial) // 2, active, writable, observers, observers, leased,
                              source_identity, identity(proof), support_identity(support), support)
    return contract, {
        "source_identity": source_identity,
        "start_line_zero_based": start,
        "stop_line_exclusive": stop,
        "prefix_sha256": sha256_bytes(b"".join(lines[:start])).hexdigest(),
        "slice_sha256": sha256_bytes(b"".join(lines[start:stop])).hexdigest(),
        "suffix_sha256": sha256_bytes(suffix).hexdigest(),
        "width": width,
        "frame": {"addresses": frame.addresses, "words": frame.words},
        "active_wires": active,
        "writable_wires": writable,
        "leased_wires": leased,
        "observers": observers,
        "independent_affine_input_functions": affine_rank,
        "outcome_proof": proof,
        "original": [gate.kmx().strip() for gate in original],
        "original_charge": sum(len(gate.controls) == 2 for gate in original),
        "original_gate_count": len(original),
        "support_sha256": contract.support_sha256,
        "support_rows": len(support),
        "legal_addresses": contract.address_count,
    }


def _archived_sources(archive: Path, expected: str) -> dict[str, str]:
    if sha256(archive) != expected:
        raise ValueError("Reference source archive differs from its pin")
    fingerprints = {}
    with open_tar(archive, "r:gz") as bundle:
        for item in bundle:
            if not item.isfile() or item.name in fingerprints:
                raise ValueError("Expected distinct regular members in the reference source archive")
            stream = bundle.extractfile(item)
            if stream is None:
                raise ValueError("Unreadable reference source archive member")
            with stream:
                fingerprints[item.name] = sha256_bytes(stream.read()).hexdigest()
    return fingerprints


def _bound_reference(parent: Path, parent_sha: str, receipt: Path, receipt_sha: str, slot: int,
                     archived_source: Path | None, archive_sha: str | None) -> tuple:
    parent_data = verify_registration(ROOT, parent, parent_sha)
    stage = check_stage(ROOT, parent_data, "native_family")
    if (archived_source is None) != (archive_sha is None):
        raise ValueError("An archived reference source needs both its path and independent archive SHA-256")
    archived = _archived_sources(archived_source, archive_sha) if archived_source and archive_sha else {}
    historical_source = parent_data["execution_inputs"]["source"]
    blockers = [issue for issue in stage["blockers"] if not (
        (path := issue.get("path")) in historical_source and archived.get(path) == historical_source[path]
    )]
    if blockers:
        raise FileNotFoundError(f"Unverified reference prerequisites: {blockers}")
    record = trusted_registration(receipt, receipt_sha)
    directory = receipt.parent
    asset = directory / "submission.npz"
    filename, digest, width = record["members"][slot]
    circuit_file = directory / filename
    if (record["registration_sha256"] != parent_sha or record["status"] != "PASS"
            or filename != f"angle_k_{slot}.kmb" or not 1 <= width <= 128
            or sha256(asset) != record["factorization_sha256"] or sha256(circuit_file) != digest
            or sha256(directory / "official-verification.json") != record["official_receipt_sha256"]):
        raise ValueError("Reference family differs from its passing parent registration")
    _, km, api, _, _ = backend()
    circuit = api.read_circuit(circuit_file)
    if circuit.num_qubits != width:
        raise ValueError("Reference ANGLE width changed")
    layout = api.register_layout([circuit])
    with np.load(asset, allow_pickle=False) as arrays:
        frame, initial = _slot_inputs(arrays["angle_words"], layout, slot)
    if len(initial) != 2 * record["legal_addresses"]:
        raise ValueError("Reference table does not cover every physical legal address")
    return circuit, frame, initial, record


def register(parent: Path, parent_sha: str, receipt: Path, receipt_sha: str, output: Path, *,
             slot: int, start: int, stop: int, limits: Limits, leases: list[int],
             archived_source: Path | None, archive_sha: str | None) -> Path:
    circuit, frame, states, reference = _bound_reference(parent, parent_sha, receipt, receipt_sha, slot,
                                                        archived_source, archive_sha)
    output.mkdir(parents=True, exist_ok=False)
    source = output / "original.kmx"
    circuit.to_file(source, format="kmx")
    contract, window = window_contract(source.read_bytes(), start, stop, circuit.num_qubits, frame, states,
                                        tuple(sorted(leases)))
    if not (window["independent_affine_input_functions"] in (5, 6) and limits.charge < window["original_charge"]):
        raise ValueError("Initial window needs five or six independent inputs and a strict charged budget")
    plan = output / "registration.json"
    write_json(plan, {
        "format": "angle-endpoint-window-v1", "parent": str(parent.resolve()), "parent_sha256": parent_sha,
        "control_receipt": str(receipt.resolve()), "control_receipt_sha256": receipt_sha,
        "archived_source": str(archived_source.resolve()) if archived_source else None,
        "archive_sha256": archive_sha,
        "data_kind": "registered_table", "role": "development", "slot": slot,
        "member": reference["members"][slot], "source_sha256": sha256(source),
        "table_sha256": reference["table_sha256"], "tree_sha256": reference["tree_sha256"],
        "factorization_sha256": reference["factorization_sha256"],
        "driver_sha256": sha256(Path(__file__)),
        "solver_sources": {name: sha256(ROOT / name) for name in SOLVER_SOURCES},
        "window": window, "limits": asdict(limits),
        "grammar": [gate.kmx().strip() for gate in gate_grammar(contract, include_ccx=limits.charge > 0)],
        "solver": "deterministic finite X/CX/CCX physical schedule search",
        "native_limits": {"candidates": 1, "shots_per_visit": 4, "measurement_seed": 0x1210},
    })
    return plan


def _slot_replay(km, api, circuit, states: tuple[int, ...], samples: int, seed: int) -> dict:
    layout = api.register_layout([circuit])
    shots = len(states) * samples
    simulator = km.Simulator(batch_size=shots, seed=seed, counting_operations=True)
    simulator.use_same_registers_as(circuit)

    def values(register, *, returning=False):
        return np.asarray([[bool(states[index ^ int(returning)] >> wire.id & 1)
                            for index in range(len(states))] * samples for wire in register])

    addresses = values(layout.selection)
    simulator.write_across_shots(layout.selection, addresses)
    for register in layout.words:
        simulator.write_across_shots(register, values(register))
    simulator.do(circuit)
    api._check_state(simulator, circuit, layout, addresses, "paired ANGLE slot")
    if any(not np.array_equal(simulator.read_across_shots(register), values(register, returning=True))
           for register in layout.words):
        raise ValueError("Serialized slot mismatches the forward or return endpoint")
    return {"width": circuit.num_qubits, "paired_visit_shots": shots,
            "charged": int(simulator.operation_statistics().num_toffoli_like),
            "selection": True, "scratch": True, "phase": True, "paired_values": True}


def compose_candidate(km, api, circuit, source: bytes, window: dict, schedule: Schedule, output: Path,
                      states: tuple[int, ...], limits: dict) -> dict:
    start, stop = window["start_line_zero_based"], window["stop_line_exclusive"]
    lines = source.splitlines(keepends=True)
    instructions = b"".join(gate.kmx().encode() for gate in schedule.gates)
    replacement = output / "replacement.kmx"
    with replacement.open("xb") as stream:
        stream.write(b"".join(lines[:start]) + instructions + b"".join(lines[stop:]))
    emitted = api.read_circuit(replacement, format="kmx")
    member = output / "replacement.kmb"
    emitted.to_file(member, format="kmb")
    actual = api.read_circuit(member)
    api.register_layout([circuit, actual])
    if actual.num_qubits > 128:
        raise ValueError("Serialized replacement exceeds the 128-qubit ANGLE cap")
    samples, seed = limits["shots_per_visit"], limits["measurement_seed"]
    original = _slot_replay(km, api, circuit, states, samples, seed)
    candidate = _slot_replay(km, api, actual, states, samples, seed)
    return {"original": original, "candidate": candidate, "member_sha256": sha256(member),
            "source_sha256": sha256(replacement), "charge_savings": original["charged"] - candidate["charged"],
            "scope": "same serialized slot, full physical addresses and registered measurement samples"}


def search(plan: Path, digest: str, output: Path, *, emit_native: bool = False) -> dict:
    registration = trusted_registration(plan, digest)
    archived = registration["archived_source"]
    circuit, frame, states, _ = _bound_reference(
        Path(registration["parent"]), registration["parent_sha256"], Path(registration["control_receipt"]),
        registration["control_receipt_sha256"], registration["slot"], Path(archived) if archived else None,
        registration["archive_sha256"],
    )
    source = plan.with_name("original.kmx")
    if (registration["format"] != "angle-endpoint-window-v1" or sha256(source) != registration["source_sha256"]
            or sha256(Path(__file__)) != registration["driver_sha256"]
            or {name: sha256(ROOT / name) for name in SOLVER_SOURCES} != registration["solver_sources"]):
        raise ValueError("Registered source or solver changed")
    # Re-export the exact pinned KMB to independently check the extracted source bytes.
    output.mkdir(parents=True, exist_ok=False)
    replay_source = output / "control-replay.kmx"
    circuit.to_file(replay_source, format="kmx")
    if sha256(replay_source) != registration["source_sha256"]:
        raise ValueError("Window source is not an exact rendering of the registered KMB")
    window = registration["window"]
    contract, derived = window_contract(replay_source.read_bytes(), window["start_line_zero_based"],
                                        window["stop_line_exclusive"], circuit.num_qubits, frame, states,
                                        tuple(window["leased_wires"]))
    limits = Limits(**registration["limits"])
    grammar = [gate.kmx().strip() for gate in gate_grammar(contract, include_ccx=limits.charge > 0)]
    if identity(derived) != identity(window) or grammar != registration["grammar"]:
        raise ValueError("Paired support, grammar or physical source interval changed")
    result = synthesize_window(contract, limits)
    record = {
        "registration_sha256": digest, "evidence_level": "portable_algebra", "role": "development",
        "scope": {"data_kind": "registered_table", "slot": registration["slot"], "window": window,
                  "control": "banked XOR reference", "both_visits": True},
        "limits": registration["limits"], "grammar": grammar,
        **asdict(result), "counterexample_rows": [asdict(contract.support[index]) for index in result.counterexamples],
    }
    if result.witness is not None:
        record["candidate_cost"] = {"charge": result.witness.charge, "gate_count": len(result.witness.gates),
                                    "peak_leases": result.witness.peak_leases}
        if emit_native:
            _, km, api, _, _ = backend()
            try:
                measured = compose_candidate(km, api, circuit, replay_source.read_bytes(), window, result.witness,
                                             output, states, registration["native_limits"])
            except ValueError as error:
                record.update(outcome="rejected", diagnostic_code="rejected_semantics", native_error=str(error))
            except OSError as error:
                record.update(outcome="blocked", diagnostic_code="native_storage", native_error=str(error))
            else:
                record.update(native_slot=measured, evidence_level="native_slot_pass")
                if measured["charge_savings"] <= 0:
                    record.update(outcome="rejected", diagnostic_code="rejected_resources")
    write_json(output / "result.json", record)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    create = actions.add_parser("register")
    for name in ("parent", "receipt", "output"):
        create.add_argument(name, type=Path)
    for name in ("parent-sha", "receipt-sha"):
        create.add_argument("--" + name, required=True)
    create.add_argument("--archived-source", type=Path, help="preserved original sources for a prior reference")
    create.add_argument("--archive-sha", help="independent SHA-256 of archived reference sources")
    for name in ("slot", "start", "stop", "gates", "charge"):
        create.add_argument("--" + name, type=int, required=True)
    for name, count in (("nodes", 250_000), ("refinements", 256), ("wall-seconds", 60), ("memory-bytes", 1 << 28)):
        create.add_argument("--" + name, type=int, default=count)
    create.add_argument("--leases", type=int, nargs="*", default=[], help="already allocated clean boundary wires")
    run = actions.add_parser("search")
    run.add_argument("plan", type=Path)
    run.add_argument("digest")
    run.add_argument("output", type=Path)
    run.add_argument("--emit-native", action="store_true", help="compose and verify one passing window witness")
    args = vars(parser.parse_args(argv))
    try:
        if args.pop("action") == "register":
            limits = Limits(**{name: args.pop(name) for name in Limits.__dataclass_fields__})
            plan = register(**args, limits=limits)
            print(sha256(plan))
        else:
            result = search(**args)
            print(json.dumps({key: value for key, value in result.items() if key != "scope"}, indent=2))
            return 3 if result["outcome"] == "blocked" else 0
    except FileNotFoundError as error:
        print(error)
        return 3
    except (ValueError, KeyError) as error:
        print(error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
