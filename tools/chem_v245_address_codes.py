"""Measure row-order freedom when preserving the compiler's cheap output forms."""

import argparse
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from qcompile.io import sha256, write_json
from tools.chem_tree_order import COMPILER_HASH, LOW
from tools.chem_v245_packet_order import FACTOR, SHIPPED
from tools.chem_zero_angle_words import BATCH, BROT
from tools.invsqrt_q36_quadratic_cut import binary_relations

Words = npt.NDArray[np.int64]
ORBITALS = 76


def protected_planes(core: Any, words: Words, slot: int, maximum_level: int) -> list[int]:
    analysis = core.analyze(words, slot, LOW)
    high_levels = sum(1 << i for i, level in enumerate(analysis.out_level) if level > maximum_level)
    _, relations = binary_relations([form & high_levels for form in analysis.G])
    result = []
    for relation in relations:
        value = 0
        while relation:
            bit = relation & -relation
            value ^= analysis.delta_int[bit.bit_length() - 1]
            relation ^= bit
        if value:
            result.append(value)
    # Protect any nonconstant available carrier, including the sign pair.
    previous = words[:, (slot - 1) * BATCH:slot * BATCH]
    for carrier in analysis.carriers:
        if carrier["anf"] <= 1:
            continue
        column, bit = carrier["wire"]
        value = (previous[:, column] >> bit) & 1
        if carrier["conj"]:
            value ^= (previous[:, column] >> (bit - 1)) & 1
        result.append(int.from_bytes(np.packbits(value, bitorder="little").tobytes(), "little"))
    return result


def permutation_capacity(planes: list[int], blocks: list[tuple[int, int]], residue: int) -> list[dict[str, int]]:
    result = []
    for start, stop in blocks:
        counts = Counter((row % residue, tuple(value >> row & 1 for value in planes)) for row in range(start, stop))
        result.append({"start": start, "end_exclusive": stop, "classes": len(counts),
                       "movable_rows": sum(size for size in counts.values() if size > 1),
                       "maximum_class": max(counts.values()), "pairs": sum(size * (size - 1) // 2 for size in counts.values())})
    return result


def run(asset: Path, compiler: Path, output: Path) -> None:
    if sha256(asset) != FACTOR or sha256(compiler) != COMPILER_HASH:
        raise ValueError("Unexpected v245 asset or ThemBones compiler")
    with np.load(asset, allow_pickle=False) as data:
        words = np.asarray(data["angle_words"], dtype=np.int64)
        r, b, _ = data["W"].shape
    blocks = [(0, ORBITALS), *((ORBITALS + i * b, ORBITALS + (i + 1) * b) for i in range(r))]
    spec = spec_from_file_location("thembones_address_code_compiler", compiler)
    if spec is None or spec.loader is None:
        raise ValueError("Cannot load the pinned ThemBones compiler")
    core = module_from_spec(spec)
    spec.loader.exec_module(core)
    setattr(core, "BROT", BROT)
    setattr(core, "J", BATCH)
    cases = []
    full = (1 << len(words)) - 1
    for level in range(3):
        slots = [protected_planes(core, words, slot, level) for slot in range(len(SHIPPED))]
        flattened = sorted({value for planes in slots for value in planes} - {full, 0})
        rank, _ = binary_relations(flattened)
        for residue in (1, 1 << LOW):
            inventory = permutation_capacity(flattened, blocks, residue)
            cases.append({"protected_max_level": level, "preserve_residue_width": residue,
                          "protected_plane_counts_by_slot": [len(x) for x in slots], "protected_rank": rank,
                          "movable_rows": sum(row["movable_rows"] for row in inventory), "groups": inventory})
    write_json(output, {"driver_sha256": sha256(Path(__file__)), "factorization_sha256": FACTOR,
                        "compiler_sha256": COMPILER_HASH, "source_split": LOW, "cases": cases,
                        "scope": "within-group permutations preserving the value of every selected output form at every address"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("asset", "compiler", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
