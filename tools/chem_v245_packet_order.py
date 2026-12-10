"""Screen and source-price commuting packet changes on the exact v245 table."""

import argparse
import sys
from hashlib import sha256 as sha256_bytes
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.chemistry.angle_order import search_angle_order
from qcompile.io import sha256, write_json
from tools.chem_tree_order import COMPILER_HASH, SEEDS
from tools.chem_zero_angle_words import BATCH, BROT, Words, fill, prices, zero_rotation_mask

FACTOR = "284ab474740818c1f0e0aa11437de66d06cf9b3b2f2f709732056661de13520d"
MATH = "ae82898d47a7a86b96378fb906e0f8a9f46003065cf19c7c09952a123b5b5af8"
LOW_BITS = (3, 3, 4, 4, 4, 3, 4, 3, 4, 4, 4, 3, 4, 4, 4)
SHIPPED = (245, 240, 205, 200, 205, 240, 205, 239, 205, 199, 199, 238, 205, 199, 199)
PROPOSALS, SOURCE_SEED, SOURCE_EFFORT = 1600, 534, 2
Order = tuple[int, ...]


def neighboring_orders(edges: Words) -> dict[str, Order]:
    origin = tuple(range(len(edges)))
    return {f"boundary_{right}": (*origin[:right - 1], right, right - 1, *origin[right + 1:])
            for right in range(BATCH, len(edges), BATCH)
            if set(edges[right - 1]).isdisjoint(edges[right])}


def changed_slots(words: Words, table: Words) -> list[int]:
    delta = words ^ table
    transitions = delta.copy()
    transitions[:, BATCH:] ^= delta[:, :-BATCH]
    return np.flatnonzero(np.any(transitions.reshape(len(words), -1, BATCH), axis=(0, 2))).tolist()


def price(core: Any, words: Words, slot: int) -> tuple[int, int, str]:
    result = core.compile_circuit((words, slot, 4, SOURCE_SEED, SOURCE_EFFORT, True, "auto"))
    assembly: str = result["kmx"]
    gates = sum(line.startswith("CCX ") for line in assembly.splitlines())
    if result["toffoli"] != gates:
        raise ValueError("The source stats disagree with the emitted CCX count")
    return gates, result["qubits"], assembly


def run(factorization: Path, compiler: Path, verifier_root: Path, output: Path) -> None:
    math = verifier_root / "dfthcsos/scoreinfra/dfthc_math.py"
    if (sha256(factorization), sha256(compiler), sha256(math)) != (FACTOR, COMPILER_HASH, MATH):
        raise ValueError("Unexpected v245 table, compiler, or official angle decoder")
    with np.load(factorization, allow_pickle=False) as data:
        words, edges = data["angle_words"], data["tree_edges"]
    if words.shape != (1219, 75) or edges.shape != (75, 2):
        raise ValueError("Unexpected v245 layout")
    sys.path.insert(0, str(verifier_root.resolve()))
    decode = import_module("dfthcsos.scoreinfra.dfthc_math").reconstruct_u_vectors
    spec = spec_from_file_location("thembones_packet_compiler", compiler)
    if spec is None or spec.loader is None:
        raise ValueError("Cannot load the pinned ThemBones compiler")
    core = module_from_spec(spec)
    spec.loader.exec_module(core)
    setattr(core, "BROT", BROT)
    setattr(core, "J", BATCH)

    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"factorization_sha256": FACTOR, "compiler_sha256": COMPILER_HASH,
        "official_angle_math_sha256": MATH, "analysis_driver_sha256": sha256(Path(__file__)),
        "angle_order_sha256": sha256(Path(search_angle_order.__code__.co_filename)),
        "free_cell_helpers_sha256": sha256(Path(zero_rotation_mask.__code__.co_filename)),
        "seeds": SEEDS, "proposals_per_seed": PROPOSALS, "source_seed": SOURCE_SEED,
        "source_effort": SOURCE_EFFORT, "source_engine": "auto", "source_price_candidate_cap": 2,
        "source_low_bits": 4, "published_low_bits_by_slot": LOW_BITS, "published_toffolis_by_slot": SHIPPED})

    scale = 1 << (BROT - 1)
    expected = decode(words / scale, edges)
    free = zero_rotation_mask(words, edges)
    fills = {}
    for label, table in {"original": words, "zero": np.where(free, 0, words),
                         "previous": fill(words, free, 1), "next": fill(words, free, -1)}.items():
        error = float(np.max(np.abs(decode(table / scale, edges) - expected)))
        if error > 1e-13 or np.any((table != words) & ~free):
            raise ValueError("A free-cell fill changed a nonzero rotation")
        ranks, toggles = prices(table)
        fills[label] = {"edited_words": int(np.count_nonzero(table != words)), "vector_error": error,
                        "four_low_rank": sum(ranks), "xor_toggles": toggles}

    orders = neighboring_orders(edges)
    for seed in SEEDS:
        order, _, _ = search_angle_order(words, edges, brot=BROT, batch=BATCH, low_bits=4,
                                          seed=seed, proposals=PROPOSALS, require_change=True)
        orders[f"seed_{seed}"] = order
    candidates = []
    for label, order in orders.items():
        table = np.asarray(words[:, order], dtype=np.int64)
        np.testing.assert_array_equal(decode(table / scale, edges[list(order)]), expected)
        changed = changed_slots(words, table)
        if changed:
            ranks, toggles = prices(table)
            candidates.append((sum(ranks), len(changed), label, toggles, order, changed))
    comparisons = []
    controls: dict[int, tuple[int, int, str]] = {}
    for rank, _, label, toggles, order, slots in sorted(candidates)[:2]:
        table = np.asarray(words[:, order], dtype=np.int64)
        rows = []
        emitted = []
        for slot in slots:
            if slot not in controls:
                controls[slot] = price(core, words, slot)
            base, base_width, _ = controls[slot]
            gates, width, assembly = price(core, table, slot)
            rows.append({"slot": slot, "control_gates": base, "control_width": base_width,
                         "candidate_gates": gates, "candidate_width": width, "shipped_gates": SHIPPED[slot],
                         "kmx_sha256": sha256_bytes(assembly.encode("ascii")).hexdigest()})
            emitted.append(assembly)
        saving = sum(row["shipped_gates"] - row["candidate_gates"] for row in rows)
        advance = saving > 0 and all(row["candidate_width"] <= 128 for row in rows)
        if advance:
            for slot, assembly in zip(slots, emitted, strict=True):
                (output / f"{label}-angle_k_{slot}.kmx").write_text(assembly, encoding="ascii", newline="\n")
        comparisons.append({"label": label, "rank": rank, "toggles": toggles, "order": order,
                            "saving_vs_shipped": saving, "admitted_to_full_native": advance, "affected": rows})
    write_json(output / "screen.json", {"registration_sha256": sha256(registration),
        "scope": "decoded vector checks and source-priced compiler emission on affected slots",
        "free_cells_per_packet": np.count_nonzero(free.reshape(len(free), -1, BATCH), axis=(0, 2)).tolist(),
        "fill_proxies": fills, "checked_packet_orders": len(orders), "proxy_order_candidates": candidates,
        "source_priced_orders": comparisons, "shipped_toffolis_per_pass": sum(SHIPPED)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("factorization", "compiler", "verifier_root", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
