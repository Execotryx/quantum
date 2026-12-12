"""Build the reversible fixed-history DQI restoration reference."""

import argparse
from pathlib import Path
from typing import Any

from dqi_history_depth import runtime
from dqi_triple_replay import EVIDENCE

from qcompile.dqi.bm_full_round import full_round
from qcompile.dqi.direct_forney import inplace_evaluator_and_scan
from qcompile.io import read_json, sha256, write_json


def restore(builder: Any, field: Any, syndromes: list[Any], masks: list[Any], *, repay: bool = False) -> None:
    """Retain every branch and discrepancy until the reverse visit.

    The untruncated history has no tags, move network or overflow chart.
    This replaces the entire decoder. It does not patch the Q900 assembly.
    """
    n = len(syndromes)
    if not 2 <= n <= 70 or n % 2 or not n < len(masks) <= 4095:
        raise ValueError("Expected even syndrome count and full scan domain")
    width = n // 2 + 1
    locator = [builder.alloc_qubits(12) for _ in range(width)]
    template = [builder.alloc_qubits(12) for _ in range(width)]
    counter = builder.alloc_qubits(8)
    branches = builder.alloc_qubits(n)
    tape = [builder.alloc_qubits(12) for _ in range(n)]

    def visit(r: int, reverse: bool) -> None:
        full_round(
            builder, locator, template, syndromes, r, counter, branches[r - 1], tape[r - 1], adjoint=reverse
        )

    builder.x(locator[0][0])
    builder.x(template[0][0])
    for r in range(1, n + 1):
        visit(r, False)
    inplace_evaluator_and_scan(builder, field, locator, syndromes, masks, repay=repay)
    for r in range(n, 0, -1):
        visit(r, True)
    builder.x(template[0][0])
    builder.x(locator[0][0])
    # The register validator sees every remaining work qubit as scratch.


def build(backend: Path, output: Path, repay: bool = False) -> None:
    digest = sha256(backend)
    if digest != read_json(EVIDENCE / "registration.json")["backend"]:
        raise ValueError("Unexpected backend")
    _, km, api, field = runtime(backend)
    spec = api.ProblemSpecDQI.benchmark_instance()
    output.mkdir(parents=True, exist_ok=False)
    builder = km.CircuitBuilder()
    syndrome = [builder.create_quantum_register(12, f"S{i}") for i in range(spec.n)]
    masks = [builder.create_classical_register(12, f"E{i}") for i in range(spec.m)]
    restore(builder, field, syndrome, masks, repay=repay)
    circuit = builder.finish_circuit()
    api.validate_registers(circuit, spec)
    path = output / "dqi.kmb"
    with path.open("xb") as stream:
        circuit.to_file(stream, format="kmb")
    write_json(
        output / "build.json",
        {
            "scope": "independent fixed-history BM restoration reference",
            "backend": digest,
            **({"measured_reciprocal": True} if repay else {}),
            "candidate": sha256(path),
            "width": circuit.num_qubits,
            "bits": circuit.num_bits,
            "instructions": len(circuit),
            "bytes": path.stat().st_size,
            "operations": dict(circuit.operation_statistics()),
            "static": int(circuit.operation_statistics().num_toffoli_like),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repay", action="store_true")
    build(**vars(parser.parse_args()))
