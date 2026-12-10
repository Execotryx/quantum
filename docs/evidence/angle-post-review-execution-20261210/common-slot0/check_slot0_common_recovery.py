"""Replay all admitted compact slot-zero combinations on the original physical tables."""

import gzip
import json
import sys
from dataclasses import asdict
from functools import reduce
from itertools import combinations
from operator import xor
from pathlib import Path

import numpy as np
from qcompile.chemistry.common_recovery import (
    B128_WORDS,
    FOLDED,
    FOLDED_SELECTION,
    CommonRecovery,
    verify_inverse_entry,
)
from qcompile.chemistry.endpoint_composition import GateTape, bitplanes, gate_counts, replay
from qcompile.chemistry.quadratic_compiler import BooleanQuadratic, compile_correction
from qcompile.chemistry.recovery_quotient import AffineReduction
from qcompile.chemistry.recovery_search import decode_compact_attempt

from qcompile.chemistry.endpoint_frames import AffineFrame, FrameWires, column_relations, set_indices
from qcompile.chemistry.endpoint_recovery import recovery
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_quadratic_recovery import open_table
from tools.chem_angle_router_workspace import emit_reference_xor, emit_route, paired_slots

EXPECTED = {
    "original": "bc7d806daee36adc1cd65646829b38d18cdc34434a625b376ab7d6111857caf5",
    "completed": "8b8d12ccfb631623dd1aaab05893e6fafea62da8d108c59d23bc53dac2777635",
}
WIRES = FrameWires(FOLDED_SELECTION, B128_WORDS)


def vectors_with_labels(pairs):
    independent = []
    rank = 0
    for coord, label in pairs:
        new, _ = column_relations([v for _, v in independent] + [label])
        if new > rank:
            independent.append((coord, label))
            rank = new
    return independent


def dual(independent, n):
    answers = {}
    for mask in range(1, 1 << n):
        value = reduce(xor, (independent[i][1] for i in set_indices(mask)), 0)
        coord = reduce(xor, (independent[i][0] for i in set_indices(mask)), 0)
        answers[value] = coord
    return [answers[1 << i] for i in range(n)]


def xor_rows(mask, rows):
    return reduce(xor, (rows[j] for j in set_indices(mask)), 0)


def make_map(reduction, directions, masks):
    ab = reduction.address_bits
    width = reduction.word_bits + ab
    dimension = len(reduction.retained) - ab
    n = len(masks)
    columns = [sum((d >> (ab + j) & 1) << i for i, d in enumerate(directions)) for j in range(dimension)]
    independent = vectors_with_labels((1 << j, column) for j, column in enumerate(columns))
    assert len(independent) == n
    pivots = [coord.bit_length() - 1 for coord, _ in independent]
    duals = dual(independent, n)
    chart_rows = [1 << j ^ xor_rows(columns[j], duals) for j in range(dimension)]
    for pivot, row in zip(pivots, duals, strict=True):
        chart_rows[pivot] = row
    stage = AffineReduction(AffineFrame(tuple(chart_rows), (0,) * dimension, (0,) * dimension, ab), (), ())
    old = reduction.frame
    component = [j - ab for j in reduction.retained[ab:]]
    rows = (list(old.word_rows), list(old.address_rows), list(old.constants))
    for destination, row in zip(component, chart_rows, strict=True):
        for out, before in zip(rows, (old.word_rows, old.address_rows, old.constants), strict=True):
            out[destination] = xor_rows(row, tuple(before[j] for j in component))
    combined = AffineFrame(tuple(rows[0]), tuple(rows[1]), tuple(rows[2]), ab, old.clean_indices)
    corrections = []
    rb = len(reduction.retained)
    targets = []
    for j, input_mask in enumerate(masks):
        reduced = stage.reduce(input_mask)
        target = reduction.retained[ab + pivots[j]]
        assert all((reduced >> (1 + ab + p)) & 1 == (j == i) for i, p in enumerate(pivots))
        linear = sum(1 << reduction.retained[k] for k in set_indices(reduced >> 1 & ((1 << rb) - 1)))
        products = tuple(
            tuple(reduction.retained[i] for i in stage.reduced_pairs[index])
            for index in set_indices(reduced >> (1 + rb))
        )
        corrections.append(
            compile_correction(BooleanQuadratic(width, reduced & 1, linear ^ (1 << target), products), target)
        )
        targets.append(target)
    return CommonRecovery(combined, tuple(corrections)), targets


def support_proof(mapping, packet, slot):
    support = packet.support
    proof = mapping.qualify(support)
    leases = mapping.leases(support, WIRES, 1, 2)
    forward, backward = GateTape(), GateTape()
    mapping.emit(forward, WIRES)
    mapping.emit(backward, WIRES, inverse=True)
    half = len(support) // 2

    def full(a, w, row):
        return FOLDED.restore(a | w << 11, (row % half) & 128)

    inputs = tuple(full(a, w, row) for row, (a, w) in enumerate(support))
    encoded_words = [mapping.apply(a, w) for a, w in support]
    converted = tuple(
        full(a, w, row) for row, ((a, _), w) in enumerate(zip(support, encoded_words, strict=True))
    )
    before = bitplanes(inputs, 117)
    ones = (1 << len(inputs)) - 1
    route, unroute = GateTape(), GateTape()
    for tape, inverse in ((route, False), (unroute, True)):
        emit_route(
            tape,
            tuple(range(12)),
            117,
            inverse=inverse,
            compact_header=True,
            clean_boundary=True,
            work=tuple(range(118, 124)),
        )
    raw_states = tuple((row % half) | (word << 12) for row, (_, word) in enumerate(support))
    raw = bitplanes(raw_states, 128)
    routed = replay(route.events, raw, ones)
    assert routed == before + [0] * 11
    coded = replay(forward.events, before, ones)
    assert coded == bitplanes(converted, 117) and coded[7] == before[7]
    assert replay(backward.events, coded, ones) == before
    verify_inverse_entry(
        leases,
        map_sha256=mapping.map_sha256,
        zero_proof_sha256=proof,
        dirty={p for p, v in enumerate(coded) if v},
    )
    assert all(coded[lease.wire] == 0 for lease in leases)
    active = tuple(j for j in range(105) if j not in mapping.omitted)
    lookup = {}
    for address, left, right in zip(slot.folded, slot.before, slot.after, strict=True):
        delta = mapping.apply(address, left) ^ mapping.apply(address, right)
        lookup[address] = sum((delta >> j & 1) << i for i, j in enumerate(active))
    writer = GateTape()
    caches = (*range(117, 128), *(lease.wire for lease in leases))
    emit_reference_xor(writer, WIRES.addresses, tuple(WIRES.words[j] for j in active), caches, lookup)
    full_coded = coded + [0] * 11
    after = replay(writer.events, full_coded, ones)
    after_destroy = replay(backward.events, after, ones)
    assert after_destroy == bitplanes(inputs[half:] + inputs[:half], 128)
    verify_inverse_entry(
        leases,
        map_sha256=mapping.map_sha256,
        zero_proof_sha256=proof,
        dirty={p for p, v in enumerate(after) if v},
    )
    assert not any(after[c] for c in caches)
    assert replay(unroute.events, after_destroy, ones) == bitplanes(
        raw_states[half:] + raw_states[:half], 128
    )
    stages = (
        ("route", route),
        ("forward", forward),
        ("writer", writer),
        ("inverse", backward),
        ("unroute", unroute),
    )
    routing_charge = gate_counts(route.events)["charged"] + gate_counts(unroute.events)["charged"]
    return {
        "map_sha256": mapping.map_sha256,
        "zero_proof_sha256": proof,
        "leases": [asdict(lease) for lease in leases],
        "number_of_occupied_addresses_per_visit": len(inputs) // 2,
        "replayed_both_visits_and_raw_child": True,
        "forward_counts": gate_counts(forward.events),
        "inverse_counts": gate_counts(backward.events),
        "writer_counts": gate_counts(writer.events),
        "routing_charge": routing_charge,
        "width": 128,
        "stage_tape_identities": {
            label: identity([asdict(gate) for gate in tape.events]) for label, tape in stages
        },
        "complete_slot_charge_single_traversal": sum(
            gate_counts(tape.events)["charged"] for _, tape in stages
        ),
        "writer_address_chart": list(WIRES.addresses),
        "writer_lookup_sha256": identity(lookup),
        "active_writer_words": len(active),
        "physical_map": {
            "frame": asdict(mapping.frame),
            "corrections": [c.record(compact=True) for c in mapping.corrections],
        },
    }


def analyze(lane, expected):
    prefix = Path(f"runs/recovery-{lane}-folded-compact")
    ledger = prefix / "slot-0.json.gz"
    assert sha256(ledger) == expected
    details = json.loads(gzip.decompress(ledger.read_bytes()))
    r = details["basis"]["affine_reduction"]
    f = AffineFrame(
        tuple(int(i, 16) for i in r["word_rows"]),
        tuple(int(i, 16) for i in r["address_rows"]),
        tuple(r["constants"]),
        r["address_bits"],
        tuple(r["clean_indices"]),
    )
    reduction = AffineReduction(
        f, tuple(int(i, 16) for i in r["clean_equations"]), tuple(int(i, 16) for i in r["address_equations"])
    )
    registration_file = prefix.with_name(prefix.name + "-registration.json")
    plan = read_json(registration_file)
    asset = Path(next(iter(plan["execution_inputs"]["table"])))
    table = open_table(plan, asset.resolve())
    packet = table.packets[0]
    assert packet.index == 0
    with np.load(asset, allow_pickle=False) as data:
        slot = paired_slots(np.asarray(data["angle_words"], dtype=np.int64))[0]
    witnesses = []
    for position, payload in enumerate(details["search"]["attempts"]):
        row = decode_compact_attempt(payload)
        if row["disposition"] == "admitted":
            mask = int(row["canonical"], 16)
            witness = recovery(
                mask,
                reduction.address_bits,
                len(reduction.retained) - reduction.address_bits,
                reduction.reduced_pairs,
                reduction.address_equations,
            )
            assert witness is not None and witness.charge == row["witness"]["total_ccx"]
            witnesses.append((position, mask, witness))
    ab = reduction.address_bits
    m = len(reduction.retained)
    states = [a | reduction.project(a, w) << ab for a, w in packet.support]
    results = []
    for size in range(1, len(witnesses) + 1):
        for case in combinations(witnesses, size):
            positions, masks, proofs = zip(*case, strict=True)
            polynomials = [w.polynomial for w in proofs]
            assert all(p.evaluate(s) == 0 for p in polynomials for s in states)
            polars = [p.polar_rows() for p in polynomials]
            cols = [sum(polar[j] << (i * m) for i, polar in enumerate(polars)) for j in range(ab, m)]
            _, kernel = column_relations(cols)
            packed_kernel = [d << ab for d in kernel]

            def deriv(d):
                return sum((p.evaluate(d) ^ p.constant) << i for i, p in enumerate(polynomials))

            independent = vectors_with_labels((d, deriv(d)) for d in packed_kernel)
            fixed = [
                {
                    "direction": hex(w.direction),
                    "in_shared_radical": xor_rows(w.direction >> ab, cols) == 0,
                    "derivative_at_zero": deriv(w.direction),
                }
                for w in proofs
            ]
            record = {
                "attempt_positions_zero_based": positions,
                "shared_word_radical_dimension": len(kernel),
                "joint_derivative_rank": len(independent),
                "fixed_individual_directions": fixed,
            }
            if len(independent) != size:
                results.append({**record, "outcome": "incompatible_shared_retained_polynomials"})
                continue
            directions = dual(independent, size)
            mapping, targets = make_map(reduction, directions, masks)
            results.append(
                {
                    **record,
                    "outcome": "verified_common_portable_map",
                    "packed_reduced_directions": [hex(d) for d in directions],
                    "packed_folded_targets": targets,
                    **support_proof(mapping, packet, slot),
                }
            )
    return {
        "lane": lane,
        "slot": 0,
        "raw_ledger_sha256": expected,
        "parent_registration_sha256": sha256(registration_file),
        "replay_source_sha256": sha256(Path(__file__)),
        "table_sha256": table.npz_sha,
        "support_sha256": identity(packet.support),
        "admitted_attempt_count": len(witnesses),
        "results": results,
        "scope": "complete portable slot0 common-map replay and matched XOR writer; no native or multi-slot promotion",
    }


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=False)
    for lane in sys.argv[2:] or EXPECTED:
        result = analyze(lane, EXPECTED[lane])
        write_json(output / f"{lane}.json", result)
        print(
            lane,
            [
                (
                    row["attempt_positions_zero_based"],
                    row["joint_derivative_rank"],
                    row.get("packed_folded_targets"),
                    row.get("complete_slot_charge_single_traversal"),
                )
                for row in result["results"]
            ],
            flush=True,
        )
