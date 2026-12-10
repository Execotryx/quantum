"""Verify a complete ANGLE family and price compatible portfolio observations."""

import argparse
import math
import shutil
from dataclasses import dataclass
from fractions import Fraction
from itertools import product as combinations
from math import prod
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.chemistry.loaders import family
from qcompile.io import identity, positive_int, read_json, sha256, write_json
from qcompile.official import compare_backend_inventories
from qcompile.portfolio import cost_product_ceiling, is_digest
from tools.banked_chemistry import backend
from tools.chem_angle_research import check_stage, verify_registration
from tools.degree35_budget import (
    CURRENT_FREEZE,
    DEFAULT_MARGIN,
    ROOT,
    allowance,
    receipt_cost,
    trusted_registration,
    verify_current_freeze,
)


@dataclass(frozen=True)
class FamilyCandidate:
    factorization_sha256: str
    table_sha256: str
    tree_sha256: str
    shape: tuple[int, int, int]
    orbitals: int
    brot: int
    batch: int
    members: tuple[tuple[str, str, int], ...]

    def __post_init__(self) -> None:
        if not all(is_digest(item) for item in (self.factorization_sha256, self.table_sha256, self.tree_sha256)):
            raise ValueError("Invalid family data identity")
        if len(self.shape) != 3 or any(type(value) is not int or value < 1 for value in self.shape):
            raise ValueError("Invalid DFTHC shape")
        if self.orbitals < 2 or self.brot < 1 or self.batch < 1:
            raise ValueError("Invalid ANGLE packet layout")
        slots = math.ceil((self.orbitals - 1) / self.batch)
        if len(self.members) != slots:
            raise ValueError("Family must include every ANGLE slot")
        public = (self.legal_addresses - 1).bit_length() + self.brot * self.batch
        for index, (name, digest, width) in enumerate(self.members):
            if name != f"angle_k_{index}.kmb" or not is_digest(digest) or not public <= width <= 128:
                raise ValueError("Invalid ANGLE member name, hash or declared width")

    @property
    def legal_addresses(self) -> int:
        return self.orbitals + self.shape[0] * self.shape[1]


@dataclass(frozen=True)
class FrontierEntry:
    benchmark: str
    artifact_sha256: str
    cost: int | float | str
    evidence: str
    role: str
    compatibility: str
    receipt_sha256: str
    source_sha256: str | None = None
    builds: tuple[str, str] | None = None

    def __post_init__(self) -> None:
        if self.benchmark not in {"invsqrt", "dfthcsos", "dqi"} or not all(is_digest(item) for item in (
                self.artifact_sha256, self.compatibility, self.receipt_sha256)):
            raise ValueError("Invalid portfolio component identities")
        allowed = {"catalog_estimate", "official_component", "source_qualified"}
        if self.evidence not in allowed or self.role not in {"development", "metric", "confirmation"}:
            raise ValueError("Invalid evidence class or observation role")
        receipt_cost(self.cost)
        if self.evidence == "source_qualified" and (
                not is_digest(self.source_sha256) or not self.builds or len(set(self.builds)) != 2
                or not all(is_digest(digest) for digest in self.builds)):
            raise ValueError("Source qualification requires two independent matching build receipts")


def portfolio_row(baselines: dict, entries: tuple[FrontierEntry, ...]) -> dict:
    costs = {entry.benchmark: receipt_cost(entry.cost) for entry in entries}
    if len(entries) != 3 or set(costs) != set(baselines):
        raise ValueError("A tuple requires exactly one entry per benchmark")
    if len({(entry.role, entry.compatibility) for entry in entries}) != 1:
        raise ValueError("Incompatible observation roles or verifier protocols")
    ceiling = cost_product_ceiling(baselines, 35)
    product = prod(costs.values(), start=Fraction(1))
    budget = allowance(baselines, costs)
    return {"exact_product": str(product), "threshold_met": product <= ceiling,
            "reserve_met": product <= ceiling * (1 - DEFAULT_MARGIN),
            "source_eligible": all(entry.evidence == "source_qualified" for entry in entries),
            "remaining_reduction": str(max(Fraction(0), 1 - ceiling / product)),
            "role": entries[0].role, "projected_score": budget["projected_score"],
            "receipts": {entry.benchmark: entry.receipt_sha256 for entry in entries}}


def build_frontiers(baselines: dict, entries: tuple[FrontierEntry, ...], limit: int = 16) -> dict:
    """Rank only compatible tuples, capping each compatibility/evidence class independently."""
    positive_int(limit, "frontier entry limit")
    groups: dict[tuple[str, str, str, str], list[FrontierEntry]] = {}
    for entry in entries:
        groups.setdefault((entry.role, entry.compatibility, entry.benchmark, entry.evidence), []).append(entry)
    pool: dict[tuple[str, str, str], list[FrontierEntry]] = {}
    for (role, protocol, benchmark, _), group in groups.items():
        names = sorted(group, key=lambda entry: (receipt_cost(entry.cost), entry.receipt_sha256))
        pool.setdefault((role, protocol, benchmark), []).extend(names[:limit])
    rows = []
    for role, protocol in sorted({key[:2] for key in pool}):
        compatible = (pool.get((role, protocol, task), []) for task in sorted(baselines))
        rows.extend(portfolio_row(baselines, trio) for trio in combinations(*compatible))
    rows.sort(key=lambda row: (Fraction(row["exact_product"]), sorted(row["receipts"].items())))
    return {"exploratory": [row for row in rows if not row["source_eligible"]],
            "source_eligible": [row for row in rows if row["source_eligible"]]}


def family_charge(candidate: FamilyCandidate, official: dict, forward: int | float | str | Fraction,
                  reverse: int | float | str | Fraction) -> Fraction:
    forward_cost, reverse_cost = Fraction(forward), Fraction(reverse)
    angle = forward_cost + reverse_cost
    if (forward_cost < 0 or reverse_cost < 0 or abs(angle - Fraction(official["angles_toffoli"])) > Fraction(1, 10**9)
            or official["angles_qubits"] != max(width for _, _, width in candidate.members)):
        raise ValueError("The measured directions or serialized widths do not reconcile with the official resource model")
    width = positive_int(official["qubits"], "whole-task width")
    if (width != official["persistent_qubits"] + official["temporary_qubits"]
            or official["toffoli"] != official["heuristic_toffoli"] + official["angles_toffoli"]):
        raise ValueError("The official whole-task resource ledger is incomplete")
    return width * (angle + Fraction(official["heuristic_toffoli"]))


def measured_family(directory: Path, expected_sha256: str, compatibility: str) -> FrontierEntry:
    record = trusted_registration(directory / "family-receipt.json", expected_sha256)
    official = trusted_registration(directory / "official-verification.json", record["official_receipt_sha256"])
    if (record["role"] != "development" or record["status"] != "PASS" or official["status"] != "PASS"
            or record.get("backend_inventory_sha256") != compatibility
            or official["score"] != record["chemistry_observation"]
            or any(record[key] is not True for key in ("paired_visits", "phase_ok", "scratch_ok",
                                                       "selection_ok", "clean_return"))
            or record["legal_addresses"] * 64 != record["address_shots"]
            or record["address_shots"] != official["verified_shots"]
            or len(record["members"]) != official["num_circuits"]
            or sha256(directory / "submission.npz") != record["factorization_sha256"]):
        raise ValueError("Incomplete native family observation")
    for index, (member, digest, width) in enumerate(record["members"]):
        if member != f"angle_k_{index}.kmb" or not 1 <= width <= 128 or sha256(directory / member) != digest:
            raise ValueError("Native family member changed or exceeds its width cap")
    return FrontierEntry("dfthcsos", official["submission_sha256"], official["score"], "official_component",
                         "development", compatibility, expected_sha256)


def measured_control(directory: Path, expected_sha256: str, registration: dict, plan_sha256: str) -> FrontierEntry:
    wrapper = trusted_registration(directory / "result.json", expected_sha256)
    result = trusted_registration(directory / "raw-verifier.json", wrapper["result_sha256"])
    task = wrapper["component"]
    frozen = registration["components"][task]
    if (task not in {"dqi", "invsqrt"} or wrapper["role"] != "development" or result["status"] != "PASS"
            or wrapper["registration_sha256"] != plan_sha256
            or wrapper["backend_inventory_sha256"] != registration["backend_inventory_sha256"]
            or wrapper["circuit_sha256"] != frozen["circuit_sha256"]
            or result["circuit_sha256"] != wrapper["circuit_sha256"] or result["num_qubits"] != frozen["qubits"]
            or result["verified_shots"] != frozen["shots"]):
        raise ValueError("Incomplete or incompatible development component observation")
    return FrontierEntry(task, wrapper["circuit_sha256"], result["score"], "official_component", "development",
                         registration["backend_inventory_sha256"], expected_sha256)


def count_directions(km: Any, circuit_api: Any, circuits: tuple[Any, ...], words: Any,
                     brot: int, batch: int, seed: int) -> tuple[Fraction, Fraction]:
    """Replay the same registered addresses and both program visits, retaining direction counts."""
    layout = circuit_api.register_layout(circuits)
    slots = len(circuits)
    pads = np.pad(words, ((0, 0), (0, slots * batch - words.shape[1])))
    packets = tuple(np.split(pads, slots, axis=1))
    repeats = circuit_api.SHOTS_PER_ADDRESS
    shots = repeats * len(words)
    addresses = np.tile(np.arange(len(words), dtype=np.int64), repeats)
    selection = ((addresses[None, :] >> np.arange(len(layout.selection))[:, None]) & 1).astype(bool)
    place_values = np.int64(1) << np.arange(brot, dtype=np.int64)
    sim_seed = int.from_bytes(np.random.SeedSequence(seed, pool_size=8).generate_state(4, dtype=np.uint64), "little")
    sim = km.Simulator(batch_size=shots, debug_print=False, seed=sim_seed, counting_operations=True)
    sim.use_same_registers_as(circuits[0])
    empty = np.zeros_like(packets[0])
    packet = empty
    totals = []
    for reverse in (False, True):
        starting = sim.operation_statistics().num_toffoli_like
        for index in reversed(range(slots)) if reverse else range(slots):
            sim.clear_for_shot()
            sim.write_across_shots(layout.selection, selection)
            tiled = np.tile(packet, (repeats, 1))
            for column, register in enumerate(layout.words):
                sim.write_across_shots(register, ((tiled[:, column][None, :] >> np.arange(brot)[:, None]) & 1) != 0)
            circuit = circuits[index]
            sim.do(circuit)
            circuit_api._check_state(sim, circuit, layout, selection, f"ANGLE_{index} reverse={reverse}")
            packet = (packets[index - 1] if index else empty) if reverse else packets[index]
            for column, register in enumerate(layout.words):
                expected = np.tile(packet[:, column], repeats)
                if not np.array_equal(place_values @ sim.read_across_shots(register), expected):
                    raise ValueError(f"Paired endpoint words differ at ANGLE_{index}, reverse={reverse}")
        totals.append(Fraction(sim.operation_statistics().num_toffoli_like - starting, shots))
    return totals[0], totals[1]


def run_reference(path: Path, expected_sha256: str, asset: Path, output: Path, *, salt: str,
                  existing_family: Path | None = None) -> dict:
    registration = verify_registration(ROOT, path, expected_sha256)
    readiness = check_stage(ROOT, registration, "native_family")
    if readiness["blockers"]:
        raise FileNotFoundError(f"ANGLE native prerequisites: {readiness['blockers']}")
    name = asset.resolve().relative_to(ROOT).as_posix()
    if name not in registration["execution_inputs"]["table"]:
        raise ValueError("Family must use the exact registered factorization")
    if salt != registration.get("development_salt") or not salt:
        raise ValueError("A preregistered development salt is required")
    output.mkdir(parents=True, exist_ok=False)
    settings, km, circuit_api, _, api = backend()
    protocol = compare_backend_inventories(settings, settings)["inventory_sha256"]
    with np.load(asset, allow_pickle=False) as data:
        words, edges = data["angle_words"], data["tree_edges"]
        shape = tuple(data["W"].shape)
        orbitals = data["U"].shape[-1]
    brot, batch, low_bits = (registration["layout"][key] for key in ("brot", "batch", "low_bits"))
    if existing_family is None:
        source = family(km, circuit_api, words, brot, batch, low_bits)
    else:
        for member in existing_family.glob("angle_k_*.kmb"):
            relative = member.resolve().relative_to(ROOT).as_posix()
            if registration["execution_inputs"]["native"].get(relative) != sha256(member):
                raise ValueError(f"Unregistered ANGLE member: {relative}")
        source = circuit_api.read_circuit_family(existing_family, format="kmb")
    shutil.copyfile(asset, output / "submission.npz")
    entries = []
    for index, circuit in enumerate(source):
        member = output / f"angle_k_{index}.kmb"
        if circuit.num_qubits > 128:
            raise ValueError(f"ANGLE_{index} exceeds the declared width cap")
        circuit.to_file(member, format="kmb")
        reopened = circuit_api.read_circuit(member, format="kmb")
        if reopened.num_qubits != circuit.num_qubits:
            raise ValueError(f"ANGLE_{index} serialized width changed")
        entries.append((member.name, sha256(member), reopened.num_qubits))
    candidate = FamilyCandidate(sha256(asset), identity(words.tolist()), identity(edges.tolist()),
                                shape, orbitals, brot, batch, tuple(entries))
    circuits = circuit_api.read_circuit_family(output, format="kmb")
    layout = circuit_api.register_layout(circuits)
    if (layout.brot != brot or layout.batch_size != batch
            or len(layout.selection) != (candidate.legal_addresses - 1).bit_length()):
        raise ValueError("Serialized word and selection registers differ from the preregistered layout")
    result = api.verify(output, shots_per_address=64, salt=salt)
    write_json(output / "official-verification.json", result)
    if result["verified_shots"] != candidate.legal_addresses * 64:
        raise ValueError("Official family coverage does not match the candidate")
    seed = circuit_api.initial_seed(result["submission_sha256"], salt)
    forward, reverse = count_directions(km, circuit_api, circuits, words, brot, batch, seed)
    total = family_charge(candidate, result["resources"], forward, reverse)
    science = verify_current_freeze(ROOT, CURRENT_FREEZE)
    controls = science["components"]
    companions = {controls[key]["task"]: receipt_cost(controls[key]["exact_cost"]) for key in registration["companions"]}
    if set(companions) != {"invsqrt", "dqi"}:
        raise ValueError("Chemistry frontier expects one bound DQI and one inverse-square-root observation")
    budget = allowance(science["baseline_costs"], {**companions, "dfthcsos": receipt_cost(result["score"])})
    report = {
        "registration_sha256": expected_sha256, "protocol": "angle-native-family-development-v1",
        "backend_inventory_sha256": protocol,
        "status": result["status"], "role": "development", "table_sha256": candidate.table_sha256,
        "factorization_sha256": candidate.factorization_sha256, "tree_sha256": candidate.tree_sha256,
        "parent_observations": registration["companions"], "legal_addresses": candidate.legal_addresses,
        "address_shots": result["verified_shots"], "paired_visits": True, "phase_ok": True,
        "scratch_ok": True, "selection_ok": True, "clean_return": True, "members": candidate.members,
        "forward_charge": str(forward), "reverse_charge": str(reverse), "exact_total_t_times_q": str(total),
        "official_receipt_sha256": sha256(output / "official-verification.json"),
        "measurement": "banked XOR reference" if existing_family is None else "composed family verification",
        "chemistry_observation": result["score"], "budget": budget, "source_eligible": False,
        "reference_comparison": "absolute only",
    }
    write_json(output / "family-receipt.json", report)
    return report


def screen_measured_frontier(family_path: Path, family_sha: str, plan_path: Path, plan_sha: str,
                             companions: tuple[tuple[Path, str], tuple[Path, str]], output: Path) -> None:
    plan = trusted_registration(plan_path, plan_sha)
    official = read_json(ROOT / "vendor/backend.json")
    protocol = compare_backend_inventories(official, official)["inventory_sha256"]
    if protocol != plan["backend_inventory_sha256"]:
        raise ValueError("Companion protocol differs from the native chemistry backend")
    observations = (measured_family(family_path, family_sha, protocol),
                    *(measured_control(path, digest, plan, plan_sha) for path, digest in companions))
    baseline = verify_current_freeze(ROOT, CURRENT_FREEZE)["baseline_costs"]
    fronts = build_frontiers(baseline, observations)
    write_json(output, {"registration_sha256": plan_sha, "protocol_inventory_sha256": protocol,
                        "evidence": "complete individual component development observations",
                        "candidate_observations": {entry.benchmark: {"cost": entry.cost,
                            "artifact": entry.artifact_sha256, "receipt": entry.receipt_sha256} for entry in observations},
                        "source_blockers": {"invsqrt": "fresh frozen candidate qualification remains open",
                                            "dqi": "candidate pooled pricing and independent confirmation remain open",
                                            "dfthcsos": "no budget-admitted complete candidate"},
                        **fronts})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    measure = commands.add_parser("measure")
    for name in ("registration", "factorization", "output"):
        measure.add_argument(name, type=Path)
    measure.add_argument("--expected-sha256", required=True)
    measure.add_argument("--salt", required=True)
    measure.add_argument("--existing-family", type=Path)
    frontier = commands.add_parser("frontier")
    for role in ("family", "plan", "dqi", "invsqrt"):
        frontier.add_argument(role, type=Path)
        frontier.add_argument(f"{role}_sha256")
    frontier.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "measure":
        run_reference(args.registration, args.expected_sha256, args.factorization, args.output, salt=args.salt,
                      existing_family=args.existing_family)
    else:
        screen_measured_frontier(args.family, args.family_sha256, args.plan, args.plan_sha256,
                                 ((args.dqi, args.dqi_sha256), (args.invsqrt, args.invsqrt_sha256)), args.output)


if __name__ == "__main__":
    main()
