"""Verify a complete ANGLE family and price compatible portfolio observations."""

import argparse
import math
import shutil
import sys
from dataclasses import dataclass, replace
from fractions import Fraction
from importlib import import_module
from itertools import product as combinations
from math import prod
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.chemistry.loaders import family
from qcompile.errors import BlockedError
from qcompile.io import identity, positive_int, read_json, sha256, write_json
from qcompile.official import compare_backend_inventories, validate_backend
from qcompile.portfolio import bind_lineage, cost_product_ceiling, is_digest
from tools.chem_angle_research import BACKEND_CONFIG, FORMAT, check_stage, verify_registration
from tools.degree35_budget import (
    CURRENT_FREEZE,
    DEFAULT_MARGIN,
    ROOT,
    allowance,
    check_input_paths,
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
    qualification: "VerifiedSource | None" = None
    member_inventory: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if self.benchmark not in {"invsqrt", "dfthcsos", "dqi"} or not all(is_digest(item) for item in (
                self.artifact_sha256, self.compatibility, self.receipt_sha256)):
            raise ValueError("Invalid portfolio component identities")
        allowed = {"catalog_estimate", "official_component", "source_qualified"}
        if self.evidence not in allowed or self.role not in {"development", "metric", "confirmation"}:
            raise ValueError("Invalid evidence class or observation role")
        receipt_cost(self.cost)
        if self.evidence == "source_qualified":
            proof = self.qualification
            if (
                not isinstance(proof, VerifiedSource)
                or getattr(proof, "binding", None) != _source_binding(self)
                or self.source_sha256 != proof.source_sha256
                or self.builds != proof.builds
            ):
                raise ValueError("Source qualification requires two independent matching build receipts validated by the lineage gate")

@dataclass(frozen=True, init=False)
class VerifiedSource:
    binding: tuple[str, str, str, str, str, Fraction, tuple[tuple[str, str], ...]]
    source_sha256: str
    builds: tuple[str, str]


def qualified_source(entry: FrontierEntry, root: Path, path: Path, expected_sha256: str) -> FrontierEntry:
    """Bind the existing portfolio lineage to audited independent build evidence."""
    record = trusted_registration(path, expected_sha256)
    if entry.evidence != "official_component" or (
        record.get("format") != "angle-audited-source-builds-v1"
        or record.get("outcome") != "completed"
        or record.get("observation") != {
            "benchmark": entry.benchmark,
            "artifact_sha256": entry.artifact_sha256,
            "receipt_sha256": entry.receipt_sha256,
            "backend_inventory_sha256": entry.compatibility,
            "role": entry.role,
            "exact_cost": str(receipt_cost(entry.cost)),
        }
    ):
        raise ValueError("Source qualification does not bind the measured component")
    refs = record["build_evidence"]
    if len(refs) != 2 or len({ref["path"] for ref in refs}) != 2 or len({ref["sha256"] for ref in refs}) != 2:
        raise ValueError("Source qualification requires two independent matching build receipts")
    lineage = record["lineage"]
    check_input_paths(
        root, {lineage["path"]: lineage["sha256"], **{ref["path"]: ref["sha256"] for ref in refs}}
    )
    lineage_path = root / lineage["path"]
    declarations = trusted_registration(lineage_path, lineage["sha256"])
    # The previously trusted owner accepts these same complete member and receipt records.
    for declaration in declarations.values():
        for name in (declaration["source"], *declaration["builds"]):
            if not (lineage_path.parent / name).resolve().is_relative_to(root.resolve()):
                raise ValueError("Source lineage escapes the registered root")
    members = record["members"]
    bound = bind_lineage(lineage_path, members, minimum_score=35, inclusive=True)["components"][entry.benchmark]
    if entry.benchmark in {"dqi", "invsqrt"} and bound["members"][f"{entry.benchmark}.kmb"] != entry.artifact_sha256:
        raise ValueError("Source build members differ from the measured artifact")
    if entry.benchmark == "dfthcsos" and dict(entry.member_inventory) != bound["members"]:
        raise ValueError("Source build members differ from the measured chemistry submission")
    if bound["build_receipt_sha256"] != [ref["sha256"] for ref in refs]:
        raise ValueError("Build receipts differ from the reviewed portfolio lineage")
    invocations = []
    directories = []
    for ref in refs:
        build = trusted_registration(root / ref["path"], ref["sha256"])
        directory = (root / build["output_directory"]).resolve()
        invocation = build.get("invocation_sha256")
        if (
            build.get("build_mode") != "clean_source"
            or build.get("outcome") != "completed"
            or not is_digest(invocation)
            or not directory.is_relative_to(root.resolve())
            or not directory.is_dir()
        ):
            raise ValueError("A build lacks independent clean source execution evidence")
        for name, digest in bound["members"].items():
            artifact = directory / name
            if not artifact.is_file() or sha256(artifact) != digest:
                raise ValueError("Independent source build artifact differs from the declared member")
            if directories and artifact.samefile(directories[0] / name):
                raise ValueError("Independent source builds share a physical output file")
        invocations.append(invocation)
        directories.append(directory)
    if len(set(directories)) != 2 or len(set(invocations)) != 2:
        raise ValueError("A copied or renamed receipt is not an independent source build")
    proof = object.__new__(VerifiedSource)
    object.__setattr__(proof, "binding", _source_binding(entry))
    object.__setattr__(proof, "source_sha256", bound["source_sha256"])
    builds = tuple(bound["build_receipt_sha256"])
    object.__setattr__(proof, "builds", builds)
    return replace(entry, evidence="source_qualified", source_sha256=proof.source_sha256, builds=proof.builds,
                   qualification=proof)


def _source_binding(entry: FrontierEntry) -> tuple:
    return (entry.benchmark, entry.artifact_sha256, entry.receipt_sha256, entry.compatibility,
            entry.role, receipt_cost(entry.cost), entry.member_inventory)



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
    if (forward_cost < 0 or reverse_cost < 0 or float(angle) != official["angles_toffoli"]
            or official["angles_qubits"] != max(width for _, _, width in candidate.members)):
        raise ValueError("The measured directions or serialized widths do not reconcile with the official resource model")
    width = positive_int(official["qubits"], "whole-task width")
    if (width != official["persistent_qubits"] + official["temporary_qubits"]
            or official["toffoli"] != official["heuristic_toffoli"] + official["angles_toffoli"]):
        raise ValueError("The official whole-task resource ledger is incomplete")
    return width * (angle + Fraction(official["heuristic_toffoli"]))


def _family_table(path: Path) -> tuple[Any, Any, tuple[int, int, int], int]:
    if not path.is_file():
        raise BlockedError(f"Exact ANGLE factorization is unavailable: {path}")
    try:
        with np.load(path, allow_pickle=False) as data:
            words, edges = data["angle_words"], data["tree_edges"]
            weights, vectors = data["W"], data["U"]
            if weights.ndim != 3 or vectors.ndim != 3 or vectors.shape[:2] != weights.shape[:2]:
                raise ValueError("Invalid W and U dimensions")
            shape = tuple(int(axis) for axis in weights.shape)
            orbitals = int(vectors.shape[-1])
            rows = orbitals + shape[0] * shape[1]
            if (
                words.shape != (rows, orbitals - 1)
                or edges.shape != (orbitals - 1, 2)
                or words.dtype.kind not in "iu"
                or edges.dtype.kind not in "iu"
            ):
                raise ValueError("Word table or ordered tree dimensions differ from W and U")
    except (KeyError, OSError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid ANGLE NPZ {path}: {error}") from error
    return words, edges, (shape[0], shape[1], shape[2]), orbitals


def _native_backend(config_path: Path) -> tuple[dict, Any, Any, Any]:
    source = read_json(ROOT / "contracts/sources.lock.json")["sources"]
    expected = next(value["sha256"] for value in source.values() if value.get("path") == BACKEND_CONFIG)
    if not config_path.is_file() or sys.platform != "linux" or sys.version_info[:2] != (3, 13):
        raise BlockedError(f"Pinned Linux Python 3.13 ANGLE parser needs {config_path} with SHA256 {expected}")
    settings = trusted_registration(config_path, expected)
    validate_backend(settings)

    def import_pinned(name: str, root: Path) -> Any:
        sys.path.insert(0, str(root))
        try:
            module = import_module(name)
        except (ImportError, OSError) as error:
            raise BlockedError(f"Pinned ANGLE parser {name} is unavailable at {root}: {error}") from error
        finally:
            sys.path.pop(0)
        origin = getattr(module, "__file__", None)
        if origin is None or not Path(origin).resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Loaded ANGLE parser is outside the pinned backend: {name}")
        return module

    kickmix_root = Path(settings["kickmix_root"])
    verifiers_root = Path(settings["verifiers_root"])
    km = import_pinned("kickmix", kickmix_root)
    circuits = import_pinned("dfthcsos.scoreinfra.circuits", verifiers_root)
    api = import_pinned("dfthcsos.verify", verifiers_root)
    return settings, km, circuits, api


def _family_artifacts(directory: Path, circuit_api: Any, words: Any, edges: Any, shape: tuple[int, int, int],
                      orbitals: int, expected: dict[str, str] | None = None) -> tuple[FamilyCandidate, tuple[Any, ...]]:
    if expected is not None:
        for name, digest in expected.items():
            path = directory / name
            if not path.is_file():
                raise BlockedError(f"Exact ANGLE member is unavailable: {path} (SHA256 {digest})")
            if sha256(path) != digest:
                raise ValueError(f"Native family member changed: {name}")
    circuits = circuit_api.read_circuit_family(directory, format="kmb")
    circuit_api._reject_rotations(circuits)
    layout = circuit_api.register_layout(circuits)
    names = tuple(f"angle_k_{index}.kmb" for index in range(len(circuits)))
    if expected is not None and set(expected) != set(names):
        raise ValueError("Native family inventory differs from the reopened members")
    members = tuple(
        (name, expected[name] if expected is not None else sha256(directory / name), int(circuit.num_qubits))
        for name, circuit in zip(names, circuits, strict=True)
    )
    candidate = FamilyCandidate(
        sha256(directory / "submission.npz"), identity(words.tolist()), identity(edges.tolist()),
        shape, orbitals, layout.brot, layout.batch_size, members,
    )
    if len(layout.selection) != (candidate.legal_addresses - 1).bit_length():
        raise ValueError("Native selection register does not encode the physical address domain")
    return candidate, circuits


# The archived producer predates embedding its registration alongside the family.
HISTORICAL_FAMILY_REGISTRATION = ROOT / "docs/evidence/angle-research-20261210/reference-registration-bound.json"
HISTORICAL_FAMILY_REGISTRATION_SHA = "098c50440e9e7d08923c459a5bac4f90c673443702572a0982799124bbf74574"


def _family_registration(directory: Path, record: dict) -> dict:
    key = record["registration_sha256"]
    path = directory / "family-registration.json"
    if not path.is_file() and key == HISTORICAL_FAMILY_REGISTRATION_SHA:
        path = HISTORICAL_FAMILY_REGISTRATION
    if not path.is_file():
        raise BlockedError(f"ANGLE family registration is unavailable: {path} (SHA256 {key})")
    registration = trusted_registration(path, key)
    if (
        registration["format"] != FORMAT
        or registration["requested_stage"] != "native_family"
        or not is_digest(registration["development_salt"])
        or record["factorization_sha256"] not in registration["execution_inputs"]["table"].values()
    ):
        raise ValueError("Native family differs from its development registration")
    return registration


def measured_family(directory: Path, expected_sha256: str, compatibility: str, *,
                    backend_config: Path = ROOT / BACKEND_CONFIG) -> FrontierEntry:
    record = trusted_registration(directory / "family-receipt.json", expected_sha256)
    official = trusted_registration(directory / "official-verification.json", record["official_receipt_sha256"])
    if (
        record.get("protocol") != "angle-native-family-development-v1"
        or record["role"] != "development"
        or record["status"] != "PASS"
        or official["status"] != "PASS"
        or record.get("backend_inventory_sha256") != compatibility
        or official["score"] != record["chemistry_observation"]
        or any(record[key] is not True for key in ("paired_visits", "phase_ok", "scratch_ok", "selection_ok", "clean_return"))
    ):
        raise ValueError("Incomplete native family observation")
    asset = directory / "submission.npz"
    words, edges, shape, orbitals = _family_table(asset)
    registration = _family_registration(directory, record)
    settings, km, circuit_api, api = _native_backend(backend_config)
    if compare_backend_inventories(settings, settings)["inventory_sha256"] != compatibility:
        raise ValueError("Native parser backend differs from the family receipt")
    rows = record["members"]
    expected = {}
    for index, (member, digest, width) in enumerate(rows):
        if member != f"angle_k_{index}.kmb" or not is_digest(digest) or not 1 <= width <= 128:
            raise ValueError("Invalid recorded ANGLE member")
        expected[member] = digest
    candidate, circuits = _family_artifacts(directory, circuit_api, words, edges, shape, orbitals, expected)
    layout = registration["layout"]
    coverage = candidate.legal_addresses * circuit_api.SHOTS_PER_ADDRESS
    submission = circuit_api.submission_sha256(circuits, asset, edges)
    if (
        candidate.members != tuple(tuple(row) for row in rows)
        or candidate.factorization_sha256 != record["factorization_sha256"]
        or candidate.table_sha256 != record["table_sha256"]
        or candidate.tree_sha256 != record["tree_sha256"]
        or candidate.legal_addresses != record["legal_addresses"]
        or record["address_shots"] != coverage
        or official["verified_shots"] != coverage
        or official["num_circuits"] != len(circuits)
        or (candidate.brot, candidate.batch) != (layout["brot"], layout["batch"])
        or (official["brot"], official["batch_size"]) != (candidate.brot, candidate.batch)
        or official["submission_sha256"] != submission
    ):
        raise ValueError("Reopened ANGLE artifacts do not match the official family identity or coverage")

    inputs = api.load_inputs(asset)
    metrics = api.evaluate_words(inputs, words, edges, candidate.brot)
    if metrics != official["metrics"] or inputs.num_vectors != candidate.legal_addresses:
        raise ValueError("Decoded ANGLE data do not reproduce the official family observation")
    claimed = Fraction(record["forward_charge"]), Fraction(record["reverse_charge"])
    resources = api.resource_costs(inputs, circuits, candidate.brot, float(sum(claimed)))
    total = family_charge(candidate, official["resources"], *claimed)
    if (
        resources != official["resources"]
        or official["num_qubits"] != resources["qubits"]
        or official["toffoli_count"] != resources["toffoli"]
        or official["lambda_eff"] != metrics["lambda_eff"]
        or official["score"] != api.score_from_metrics(metrics, resources)
        or total != Fraction(record["exact_total_t_times_q"])
        or not api.passes_accuracy(metrics)
    ):
        raise ValueError("Complete official ANGLE resource or cost ledger differs")
    seed = circuit_api.initial_seed(submission, registration["development_salt"])
    directions = count_directions(km, circuit_api, circuits, words, candidate.brot, candidate.batch, seed)
    if directions != claimed:
        raise ValueError("Same-member native replay disagrees with directional charges")
    member_inventory = (
        ("dfthcsos/submission.npz", candidate.factorization_sha256),
        *((f"dfthcsos/{name}", digest) for name, digest, _ in candidate.members),
    )
    return FrontierEntry("dfthcsos", submission, official["score"], "official_component",
                         "development", compatibility, expected_sha256, member_inventory=member_inventory)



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
    if registration['requested_stage'] != 'native_family' or salt != registration.get('development_salt') or not salt:
        raise ValueError("A preregistered development salt is required")
    output.mkdir(parents=True, exist_ok=False)
    settings, km, circuit_api, api = _native_backend(ROOT / BACKEND_CONFIG)
    protocol = compare_backend_inventories(settings, settings)["inventory_sha256"]
    words, edges, shape, orbitals = _family_table(asset)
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
    for index, circuit in enumerate(source):
        if circuit.num_qubits > 128:
            raise ValueError(f"ANGLE_{index} exceeds the declared width cap")
        circuit.to_file(output / f"angle_k_{index}.kmb", format="kmb")
    candidate, circuits = _family_artifacts(output, circuit_api, words, edges, shape, orbitals)
    if (candidate.brot, candidate.batch) != (brot, batch) or (
        tuple(width for _, _, width in candidate.members) != tuple(circuit.num_qubits for circuit in source)
    ):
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
    shutil.copyfile(path, output / 'family-registration.json')
    write_json(output / 'family-receipt.json', report)
    return report


def screen_measured_frontier(family_path: Path, family_sha: str, plan_path: Path, plan_sha: str,
                             companions: tuple[tuple[Path, str], tuple[Path, str]], output: Path, *,
                             backend_config: Path = ROOT / BACKEND_CONFIG) -> None:
    plan = trusted_registration(plan_path, plan_sha)
    if not backend_config.is_file():
        raise BlockedError(f'Native ANGLE backend is unavailable: {backend_config}')
    official = read_json(backend_config)
    protocol = compare_backend_inventories(official, official)["inventory_sha256"]
    if protocol != plan["backend_inventory_sha256"]:
        raise ValueError("Companion protocol differs from the native chemistry backend")
    observations = (measured_family(family_path, family_sha, protocol, backend_config=backend_config),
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
    frontier.add_argument('output', type=Path)
    frontier.add_argument('--backend-config', type=Path, default=ROOT / BACKEND_CONFIG)
    args = parser.parse_args()
    if args.action == "measure":
        run_reference(args.registration, args.expected_sha256, args.factorization, args.output, salt=args.salt,
                      existing_family=args.existing_family)
    else:
        try:
            screen_measured_frontier(args.family, args.family_sha256, args.plan, args.plan_sha256,
                                 ((args.dqi, args.dqi_sha256), (args.invsqrt, args.invsqrt_sha256)), args.output,
                                     backend_config=args.backend_config)
        except BlockedError as error:
            parser.exit(3, f'{error}\n')


if __name__ == "__main__":
    main()
