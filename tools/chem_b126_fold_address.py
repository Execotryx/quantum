"""Build and price the reversible nonlinear address fold for paired B126 rows."""

import argparse
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.chemistry.representation import batch_words
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_b126_paired_channels import BROT, ORBITALS, SOURCE, Words, union
from tools.invsqrt_q36_quadratic_cut import binary_relations

CHILDREN = 18
ROWS_PER_CHILD = 126
ROWS = ORBITALS + CHILDREN * ROWS_PER_CHILD
ANGLE_CAP = 128
PACKETS = (5, 7, 10, 13, 15)


def addresses() -> tuple[Words, Words]:
    raw = np.arange(ROWS, dtype=np.int64)
    body = raw >= ORBITALS
    child, row = np.divmod(raw[body] - ORBITALS, ROWS_PER_CHILD)
    parent = np.full(ROWS, 15, dtype=np.int64)
    local = (raw - 14) % 128  # Header: ((raw - 76) mod 128 + 62) mod 128.
    parent[body] = child // 2
    local[body] = row + ((row == 125) & (child % 2 == 1))
    return parent, local


def build(km: Any, *, inverse: bool) -> tuple[Any, dict[str, Any]]:
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(12, "selection")
    scratch = builder.create_quantum_register(4, "routing_scratch")
    overflow, body, carry, unique = scratch
    remainder = km.array([*selection[:7], overflow])
    high = selection[7:]

    def offset_guard() -> None:
        builder.x(body)
        builder.flip_if_equal(high, 31, target=body)

    def unique_guard() -> None:
        scratch = builder.alloc_qubits(1)[0]
        builder.ccx(body, high[0], scratch)
        builder.flip_if_equal(remainder[:7], 125, target=unique, control=scratch)
        builder.del_and(body, high[0], scratch)

    def carry_guard() -> None:
        # On the body, the shifted remainder is at most 161. Its top bit
        # therefore cannot be one when all six middle bits are one.
        builder.ccx(body, overflow, carry)
        builder.multi_controlled_x([body, *remainder[1:7]], carry)

    if not inverse:
        builder.isub(ORBITALS, target=selection)
        offset_guard()
        builder.iadd(high, target=remainder[1:])
        carry_guard()
        builder.iadd(1, target=high, control=carry)
        builder.iadd(2, target=remainder[:7], control=carry)
        unique_guard()
        builder.cx(unique, remainder[:2])
    else:
        builder.cx(unique, remainder[:2])
        unique_guard()
        builder.isub(2, target=remainder[:7], control=carry)
        builder.isub(1, target=high, control=carry)
        carry_guard()
        builder.isub(high, target=remainder[1:])
        offset_guard()
        builder.iadd(ORBITALS, target=selection)
    return builder.finish_circuit(), {"selection": selection, "remainder": remainder, "scratch": scratch}


def fold_table(words: Words, weight: np.ndarray) -> Words:
    parent, local = addresses()
    folded = np.full((16 * 128, words.shape[1]), -1, dtype=np.int64)
    folded[parent[:ORBITALS] * 128 + local[:ORBITALS]] = words[:ORBITALS]
    aligned = [words[:ORBITALS]]
    for pair in range(CHILDREN // 2):
        start = ORBITALS + 2 * pair * ROWS_PER_CHILD
        bank = words[start:start + 2 * ROWS_PER_CHILD].reshape(2, ROWS_PER_CHILD, -1)
        _, _, rows, exclusive = union(bank, weight[2 * pair:2 * pair + 2])
        common = [index for index in rows[0] if index != exclusive[0]]
        by_row = [{index: word for index, word in zip(indices, branch, strict=True)}
                  for indices, branch in zip(rows, bank, strict=True)]
        packed = np.asarray([*(by_row[0][index] for index in common), by_row[0][exclusive[0]], by_row[1][exclusive[1]]])
        folded[128 * pair:128 * pair + len(packed)] = packed
        aligned.extend(np.asarray([*(branch[index] for index in common), branch[exclusive[side]]])
                       for side, branch in enumerate(by_row))
    if not np.array_equal(folded[parent * 128 + local], np.concatenate(aligned)):
        raise ValueError("A legal address does not recover its aligned projector words")
    return folded


def binary_rank(bits: np.ndarray) -> int:
    packed = np.packbits(bits, axis=1, bitorder="little")
    return binary_relations([int.from_bytes(row.tobytes(), "little") for row in packed])[0]


def lookup_floors(folded: Words, round_trip_cost: float) -> list[dict]:
    """Use complete reachable rectangles and one- or two-term charged products."""
    used = folded[:, 0] >= 0
    cases = []
    for batch in PACKETS:
        _, deltas = batch_words(np.maximum(folded, 0), batch, BROT)
        slots = []
        for delta in deltas:
            bits = ((delta[..., None] >> np.arange(BROT)) & 1).reshape(len(delta), batch * BROT).astype(np.uint8)
            splits = []
            for low in (3, 4):
                tile = 1 << low
                highs = np.flatnonzero(used.reshape(-1, tile).all(axis=1))
                rect = bits.reshape(-1, tile, batch * BROT)[highs]
                mixed = rect[1:, 1:] ^ rect[1:, :1] ^ rect[:1, 1:] ^ rect[0, 0]
                high_matrix = mixed.reshape(len(highs) - 1, -1)
                low_matrix = mixed.transpose(1, 0, 2).reshape(tile - 1, -1)
                output_matrix = mixed.transpose(2, 0, 1).reshape(batch * BROT, -1)
                high_linear = (highs[1:, None] ^ highs[0]) >> np.arange(11 - low) & 1
                low_linear = np.arange(1, tile)[:, None] >> np.arange(low) & 1
                high_features = binary_rank(np.hstack((high_matrix, high_linear))) - binary_rank(high_linear)
                low_features = binary_rank(np.hstack((low_matrix, low_linear))) - binary_rank(low_linear)
                mixed_rank = max(map(binary_rank, (high_matrix, low_matrix, output_matrix)))
                splits.append({"low_bits": low, "complete_banks": len(highs), "mixed_rank": mixed_rank,
                               "prepared_nonlinear_sides": high_features + low_features,
                               "one_term_floor": high_features + low_features + mixed_rank,
                               "two_term_floor": high_features + low_features + (mixed_rank + 1) // 2})
            slots.append(splits)
        routing = len(slots) * round_trip_cost
        cases.append({"batch": batch, "routing_gates_per_pass": routing, "slots": slots,
                      "one_term_combined_floor": routing + sum(min(x["one_term_floor"] for x in slot) for slot in slots),
                      "two_term_combined_floor": routing + sum(min(x["two_term_floor"] for x in slot) for slot in slots)})
    return cases


def verify(km: Any, forward: Any, backward: Any, wires: dict[str, Any],
           expected: tuple[Words, Words] | None = None) -> dict:
    parent, local = addresses() if expected is None else expected
    raw = np.arange(len(parent), dtype=np.int64)
    fixture_shots = 4
    inputs = np.tile(raw, fixture_shots)
    sim = km.Simulator(batch_size=len(inputs), seed=35120610, counting_operations=True)
    largest = max((forward, backward), key=lambda circuit: circuit.num_qubits)
    sim.use_same_registers_as(largest)
    selection, remainder, scratch = (wires[name] for name in ("selection", "remainder", "scratch"))
    packed = (inputs[None, :] >> np.arange(12)[:, None] & 1).astype(bool)
    sim.write_across_shots(selection, packed)
    sim.do(forward)
    if not np.array_equal((1 << np.arange(4)) @ sim.read_across_shots(selection[8:]), np.tile(parent, fixture_shots)):
        raise ValueError("The native high address does not match the folded parent")
    if not np.array_equal((1 << np.arange(7)) @ sim.read_across_shots(remainder[:7]), np.tile(local, fixture_shots)):
        raise ValueError("The native low address does not match the folded row")
    before_inverse = sim.operation_statistics().num_toffoli_like
    sim.do(backward)
    temporary = [km.q(index) for index in range(len(selection) + len(scratch), largest.num_qubits)]
    if (not np.array_equal(sim.read_across_shots(selection), packed)
            or sim.read_across_shots(scratch).any() or sim.read_across_shots(temporary).any()
            or any(sim.read_shot_phase(i) != 0 for i in range(len(inputs)))):
        raise ValueError("The paired address round trip failed value, scratch, or phase checks")
    return {"trajectories": len(inputs), "legal_points": len(raw), "forward_mean_toffoli_like": before_inverse / len(inputs),
            "round_trip_mean_toffoli_like": sim.operation_statistics().num_toffoli_like / len(inputs),
            "maximum_native_width": largest.num_qubits}


def run(asset: Path, output: Path) -> None:
    if sha256(asset) != SOURCE:
        raise ValueError("Unexpected source B126 table")
    _, km, _, _, _ = backend()
    with np.load(asset, allow_pickle=False) as data:
        folded = fold_table(data["angle_words"], data["W"])
    forward, wires = build(km, inverse=False)
    backward, _ = build(km, inverse=True)
    evidence = verify(km, forward, backward, wires)
    write_json(output, {"source_sha256": SOURCE, "driver_sha256": sha256(Path(__file__)),
                        "reachable_folded_rows": int(np.count_nonzero(folded[:, 0] >= 0)),
                        "coalesced_duplicate_rows": ROWS - int(np.count_nonzero(folded[:, 0] >= 0)),
                        "declared_angle_cap": ANGLE_CAP, **evidence,
                        "lookup_floors": lookup_floors(folded, evidence["round_trip_mean_toffoli_like"]),
                        "scope": "native address round trip, plus separately prepared low/high lookup rank floors; no ANGLE words written"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
