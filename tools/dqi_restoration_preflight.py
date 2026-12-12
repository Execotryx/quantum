"""Check the serialized charged-gate floor and native matched samples before full scoring."""

import argparse
import tempfile
from pathlib import Path
from typing import Iterable

import numpy as np
from dqi_executed_stages import SEEDS
from dqi_history_depth import runtime
from dqi_restoration_cost import gate_limit
from dqi_triple_compare import ROLES
from dqi_triple_replay import EVIDENCE, observe

from qcompile.contract import load_contract
from qcompile.io import read_json, sha256, write_json

ROOT = Path(__file__).resolve().parents[1]


def mandatory(lines: Iterable[bytes]) -> int:
    """Drop all guarded charges, including nested conditions, for a lower bound."""
    depth = count = 0
    for line in lines:
        if line.startswith(b"PUSH_CONDITION"):
            depth += 1
        elif line.startswith(b"POP_CONDITION"):
            depth -= 1
            if depth < 0:
                raise ValueError("Unmatched POP")
        elif not depth and line.startswith((b"CCX ", b"CCZ ", b"CSWAP ")) and b" if " not in line:
            count += 1
    if depth:
        raise ValueError("Unclosed condition")
    return count


def preflight(assets: Path, member: Path, output: Path, repay: bool = False) -> None:
    backend = assets / "vendor/backend.json"
    contract = load_contract(ROOT / "contracts/contract.json")
    contract.require_ready(assets)
    evidence = EVIDENCE.parent / "dqi-restoration-20261212"
    if repay:
        evidence = evidence / "repayment"
    build = read_json(evidence / "build.json")
    if sha256(member) != build["candidate"] or sha256(backend) != build["backend"]:
        raise ValueError("Unexpected KMB or backend")
    _, km, api, _ = runtime(backend)
    circuit = km.Circuit.from_file(member, format="kmb")
    spec = api.ProblemSpecDQI.benchmark_instance()
    api.validate_registers(circuit, spec)
    if (
        circuit.num_qubits != build["width"]
        or len(circuit) != build["instructions"]
        or dict(circuit.operation_statistics()) != build["operations"]
    ):
        raise ValueError("Unrecognized circuit")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "reopened.kmx"
        circuit.to_file(path, format="kmx")
        with path.open("rb") as stream:
            floor = mandatory(stream)
        source = sha256(path)
    baseline = read_json(EVIDENCE.parent / "aggregate34-20261126/public-cloud-registration.json")
    bound = {}
    penalty = api.repetition_overhead(api.clopper_pearson_upper_bound(0, 102400, log2_delta=-128))
    for role in ROLES:
        prices = read_json(EVIDENCE / f"{role}-comparison.json")["costs"]
        cap = gate_limit(baseline["baseline_costs"], prices, circuit.num_qubits, penalty)
        bound[role] = {"zero_error_ceiling": float(cap), "excluded_at_fixed_prices": floor > cap}
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    tables = api.FieldTables(km.GF2Field(spec.degree))
    rows = []
    for seed in SEEDS:
        batch = api.sample_shots(spec, tables, np.random.default_rng(seed), 256, weights)
        result = observe(km, api, spec, circuit, batch, seed)
        rows.append({"seed": seed, "shots": 256, "errors": {k: len(v) for k, v in result.items()}})
    write_json(
        output,
        {
            "scope": "cost exclusion with prior companion prices and native smoke tests",
            "kmb": build["candidate"],
            "backend": build["backend"],
            "kmx": source,
            "width": circuit.num_qubits,
            "mandatory": floor,
            "bounds": bound,
            "native": rows,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("assets", "member", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--repay", action="store_true")
    preflight(**vars(parser.parse_args()))
