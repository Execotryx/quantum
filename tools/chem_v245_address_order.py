"""Reorder v245 addresses while preserving every weighted decoded projector."""

import argparse
from dataclasses import replace
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.representation import batch_words
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_tree_order import COMPILER_HASH, LOW
from tools.chem_v245_packet_order import FACTOR, SHIPPED, SOURCE_EFFORT, SOURCE_SEED
from tools.chem_zero_angle_words import BATCH, BROT, prices

Words = npt.NDArray[np.int64]
ORBITALS = 76
METRICS = ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")
PROBE_SLOTS = (0, 3, 5, 11, 14)


def bank_order(distance: Words, start: int, low_bits: int, preserve_residue: bool) -> Words:
    span = 1 << low_bits
    rows = len(distance)
    reserved = np.ones(rows, dtype=bool)
    addresses = start + np.arange(rows, dtype=np.int64)
    residues = addresses % span
    banks = addresses // span
    chosen: list[int] = []
    for bank in np.unique(banks):
        count = np.count_nonzero(banks == bank)
        cluster: list[int] = []
        for _ in range(count):
            eligible = residues == residues[len(chosen)] if preserve_residue else reserved
            options = np.flatnonzero(reserved & eligible)
            relevant = np.asarray(cluster, dtype=np.intp) if cluster else np.flatnonzero(reserved)
            score = distance[np.ix_(options, relevant)].sum(axis=1)
            selected = int(options[int(np.argmin(score))])
            chosen.append(selected)
            cluster.append(selected)
            reserved[selected] = False
    return np.asarray(chosen, dtype=np.int64)


def transition_distances(words: Words) -> Words:
    _, deltas = batch_words(words, BATCH, BROT)
    packed = np.concatenate(deltas, axis=1)
    return np.asarray(np.bitwise_count(packed[:, None, :] ^ packed[None, :, :]).sum(axis=2), dtype=np.int64)


def reorder(arrays: dict[str, Any], order: Words) -> dict[str, Any]:
    r, b, _ = arrays["W"].shape
    words = arrays["angle_words"]
    if not np.array_equal(np.sort(order), np.arange(len(words))):
        raise ValueError("Address map must be a whole-table bijection")
    if np.any(order[:ORBITALS] >= ORBITALS):
        raise ValueError("An address permutation crossed the one-body partition")
    body = (order[ORBITALS:] - ORBITALS).reshape(r, b)
    groups = np.arange(r, dtype=np.int64)[:, None]
    if not np.array_equal(body // b, np.broadcast_to(groups, body.shape)):
        raise ValueError("An address permutation moved a projector into a different factor group")
    return {**arrays, "angle_words": words[order], "W": arrays["W"][groups, body % b],
            "U": arrays["U"][groups, body % b]}


def address_cost(order: Words, distances: list[Words], blocks: list[tuple[int, int]], low_bits: int) -> int:
    total = 0
    for distance, (first, last) in zip(distances, blocks, strict=True):
        addresses = np.arange(first, last)
        upper = np.triu((addresses[:, None] >> low_bits) == (addresses[None, :] >> low_bits), 1)
        rows = (order[first:last] - first).astype(np.intp)
        total += int(distance[np.ix_(rows, rows)][upper].sum())
    return total


def compile_prices(core: Any, words: Words, slots: tuple[int, ...], output: Path | None = None) -> list[dict]:
    rows = []
    for slot in slots:
        result = core.compile_circuit((words, slot, LOW, SOURCE_SEED, SOURCE_EFFORT, True, "auto"))
        assembly: str = result["kmx"]
        gates = sum(line.startswith("CCX ") for line in assembly.splitlines())
        if gates != result["toffoli"] or result["qubits"] > 128:
            raise ValueError("Source pricing disagrees with the serialized ANGLE circuit")
        if output is not None:
            (output / f"angle_k_{slot}.kmx").write_text(assembly, encoding="ascii", newline="\n")
        rows.append({"slot": slot, "toffoli": gates, "width": result["qubits"], "infra": result["infra"],
                     "carriers": result["carriers"], "clean_wires": result["clean_wires"], "published_gates": SHIPPED[slot]})
    return rows


def run(factorization: Path, compiler: Path, output: Path) -> None:
    if sha256(factorization) != FACTOR or sha256(compiler) != COMPILER_HASH:
        raise ValueError("Unexpected v245 factorization or ThemBones compiler")
    settings, _, _, _, api = backend()
    with np.load(factorization, allow_pickle=False) as data:
        arrays = {name: data[name] for name in data.files}
    words = np.asarray(arrays["angle_words"], dtype=np.int64)
    r, b, _ = arrays["W"].shape
    if words.shape != (ORBITALS + r * b, 75) or (r, b) != (9, 127):
        raise ValueError("Unexpected v245 address space")
    blocks = [(0, ORBITALS), *((ORBITALS + i * b, ORBITALS + (i + 1) * b) for i in range(r))]
    distances = [transition_distances(words[first:last]) for first, last in blocks]
    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"factorization_sha256": FACTOR, "compiler_sha256": COMPILER_HASH,
        "driver_sha256": sha256(Path(__file__)), "loader_low_bits": LOW, "source_seed": SOURCE_SEED,
        "source_effort": SOURCE_EFFORT, "probe_slots": PROBE_SLOTS, "variants": "two bank widths, both residue and one-body policies",
        "native_metrics_salt": "score35-chem-v245-address-order-1210", "official_backend_sha256": sha256(Path("vendor/backend.json"))})

    inputs = api.load_inputs(factorization)
    base = api.evaluate_words(inputs, words, arrays["tree_edges"], BROT)
    if not api.passes_accuracy(base):
        raise ValueError("The pinned control does not pass decoded accuracy")
    identity = np.arange(len(words), dtype=np.int64)
    ranks, toggles = prices(words)
    records: list[dict[str, Any]] = []
    for low_bits in (3, 4):
        for preserve in (False, True):
            for one_body in (False, True):
                order = identity.copy()
                for i, (first, last) in enumerate(blocks):
                    if i or one_body:
                        order[first:last] = first + bank_order(distances[i], first, low_bits, preserve)
                data = reorder(arrays, order)
                candidate_words = np.asarray(data["angle_words"], dtype=np.int64)
                params = {**inputs.params, **{name: data[name] for name in ("U", "W", "angle_words")}}
                w, offsets, shift, beta = api.native_inputs(params)
                adjusted = replace(inputs, params=params, w=w, W=offsets, S=shift, beta_1=beta)
                metrics = api.evaluate_words(adjusted, candidate_words, data["tree_edges"], BROT)
                if not api.passes_accuracy(metrics) or any(abs(base[name] - metrics[name]) > 1e-10 for name in METRICS):
                    raise ValueError(f"Address permutation changed decoded metrics: {low_bits}, {preserve}, {one_body}")
                sums, changes = prices(candidate_words)
                if changes != toggles:
                    raise ValueError("A permutation changed the multiset of XOR transitions")
                records.append({"bank_low_bits": low_bits, "preserve_low_residue": preserve, "one_body_reordered": one_body,
                                "order": order.tolist(), "metrics": metrics, "mixed_ranks": sums, "mixed_rank": sum(sums),
                                "bank_hamming": address_cost(order, distances, blocks, low_bits),
                                "control_bank_hamming": address_cost(identity, distances, blocks, low_bits)})
    decoded = {"registration_sha256": sha256(registration), "reference_metrics": base, "reference_rank": sum(ranks),
               "control_xor_toggles": toggles, "variants": records}
    write_json(output / "decoded-screen.json", decoded)

    spec = spec_from_file_location("thembones_address_order_compiler", compiler)
    if spec is None or spec.loader is None:
        raise ValueError("Cannot load the pinned ThemBones compiler")
    core = module_from_spec(spec)
    spec.loader.exec_module(core)
    setattr(core, "BROT", BROT)
    setattr(core, "J", BATCH)
    selected = min(records, key=lambda lane: (lane["mixed_rank"], not lane["preserve_low_residue"]))
    data = reorder(arrays, np.asarray(selected["order"], dtype=np.int64))
    candidate_words = np.asarray(data["angle_words"], dtype=np.int64)
    # These matched probes cover the first load, the last transition, and three interior slots.
    controls = compile_prices(core, words, PROBE_SLOTS)
    probes = compile_prices(core, candidate_words, PROBE_SLOTS)
    advanced = sum(row["toffoli"] for row in probes) < sum(row["toffoli"] for row in controls)
    complete = None
    verification = None
    if advanced:
        family = output / "family"
        family.mkdir()
        deterministic_npz(family / "submission.npz", data)
        complete = compile_prices(core, candidate_words, tuple(range(len(SHIPPED))), family)
        if sum(row["toffoli"] for row in complete) < sum(SHIPPED):
            verification = api.verify(family, format="kmx", salt="score35-chem-v245-address-order-1210")
    write_json(output / "screen.json", {**decoded, "reference_probes": controls,
        "candidate_probes": probes, "selected_variant": {key: selected[key] for key in selected if key != "order"},
        "advanced_to_complete_compiler": advanced, "complete_source_pricing": complete,
        "official_component_verification": verification, "backend": settings["metric_sha256"],
        "scope": "permutation only, all decoded metrics, paired native price probes; conditional full component verification"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("factorization", "compiler", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
