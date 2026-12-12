"""Two-endpoint product and delayed-write screens for the v259 XOR loaders."""

import argparse
from importlib import import_module
from itertools import product
from pathlib import Path

import numpy as np
from dqi_history_depth import runtime
from invsqrt_q36_quadratic_cut import binary_relations
from v259_control import LEGACY, LOCK

from qcompile.io import read_json, sha256, write_json

SLOTS = (0, 1, 5, 7, 11)
N = 1219
ALL = (1 << (2 * N)) - 1
TWO = ALL ^ ((1 << 76) - 1) * (1 + (1 << N))


def transitions(words):
    blocks = words.reshape(N, 15, 5)
    return blocks ^ np.pad(blocks[:, :-1], ((0, 0), (1, 0), (0, 0)))


def paired(words, slot):
    left = words[:, 5 * slot : 5 * slot + 5]
    right = words[:, 5 * slot - 5 : 5 * slot] if slot else np.zeros_like(left)
    values = np.vstack([right, left])
    addresses = np.arange(2 * N) % N

    def bits(word, i):
        return int.from_bytes(np.packbits((word >> i) & 1, bitorder="little"), "little")

    return (
        [bits(addresses, i) for i in range(11)] + [bits(w, i) for w in values.T for i in range(7)] + [0] * 82
    )


def affine(wires, direction, value, mask=TWO):
    """Only parity controls invariant under the proposed vector update are allowed."""
    pivot = (direction & -direction).bit_length() - 1
    if pivot < 0:
        raise ValueError("Empty direction")
    basis = [mask] + [
        (v ^ (wires[pivot] if direction >> i & 1 else 0)) & mask for i, v in enumerate(wires) if i != pivot
    ]
    _, relations = binary_relations(basis + [value & mask])
    return bool(relations and relations[-1] >> len(basis))


def basis_window(lines, states, events, i, j):
    """Any replacement with k ANDs adds at most k directions to the input span."""
    start = events[i][0]
    stop, product_value, dest = events[j]
    if any(op not in ("X", "CX", "CCX") for op, _ in lines[start:stop]):
        return "observer"
    bases = [TWO] + [v & TWO for v in states[i]]
    final = states[j].copy()
    final[dest] ^= product_value
    initial_rank = binary_relations(bases)[0]
    final_rank = binary_relations(bases + [v & TWO for v in final])[0]
    return "rank" if final_rank - initial_rank >= j - i + 1 else "needs-lowering"


def move(lines, states, events, i, j):
    """Commute the omitted XOR through an affine window and independent products.

    At the destination synthesize the affine correction from live coordinates.
    """
    start, value, target = events[i]
    stop, _, dest = events[j]
    direction = 1 << target
    for op, args in lines[start + 1 : stop]:
        if op == "CX":
            direction ^= ((direction >> args[0]) & 1) << args[1]
        elif op == "CCX":
            if any(direction >> q & 1 for q in args[:2]):
                return "control"
        elif op != "X":
            return "observer"
    wires = states[j]
    if direction >> dest & 1:
        return "alias"
    if any(direction >> q & 1 for q in lines[stop][1][:2]):
        return "control"
    prior = [v ^ (value if direction >> q & 1 else 0) for q, v in enumerate(wires)]
    residual = value
    if not affine(prior, direction, residual):
        return "rank"
    return "needs-lowering"


def scan(source, words, slot):
    q = paired(words, slot)
    initial = [ALL, *q[:46]]
    lines = []
    events = []
    states = []
    for line in source.splitlines():
        op, *args = line.split()
        wires = [int(a[1:]) for a in args if a.startswith("q")]
        lines.append((op, wires))
        if op in ("Z", "CZ", "REGISTER", "APPEND_TO_REGISTER"):
            continue
        target = wires[-1]
        if "if" in args:
            raise ValueError("Guarded value mutation")
        if op == "HMR":
            q[target] = 0
        elif op == "X":
            q[target] ^= ALL
        elif op == "CX":
            q[target] ^= q[wires[0]]
        elif op == "CCX":
            v = q[wires[0]] & q[wires[1]]
            states.append(q.copy())
            events.append((len(lines) - 1, v, target))
            q[target] ^= v
        else:
            raise ValueError(op)
    if q != [((v >> N) | ((v & ((1 << N) - 1)) << N)) for v in paired(words, slot)]:
        raise ValueError(f"Endpoint mismatch {slot}")
    products = [v for _, v, _ in events]
    rows = []
    for mask in (ALL, TWO):
        _, kernel = binary_relations([v & mask for v in initial + products])
        rows.append([r >> len(initial) for r in kernel if r >> len(initial)])
    if rows[0]:
        raise ValueError("Unexpected full dependence")
    sites = sorted({i for r in rows[1] for i in range(len(events)) if r >> i & 1})
    live = [i for i in sites if affine(states[i], 1 << events[i][2], events[i][1])]
    counts = {}
    if slot in SLOTS:
        # Eight smallest displacements on each of the eight dependent products.
        for mix in (False, True):
            proposals = sorted(
                (r.bit_count(), r.bit_length() - 1, step) for r in rows[1] for step in range(1, 9)
            )
            reasons = {}
            for _, i, step in proposals[:64]:
                probe = basis_window if mix else move
                reason = probe(lines, states, events, i, i + step) if i + step < len(events) else "end"
                reasons[reason] = reasons.get(reason, 0) + 1
            counts["basis" if mix else "delay"] = reasons
    return dict(
        slot=slot,
        products=len(events),
        relations=len(rows[1]),
        support=len(sites),
        live=live,
        proposals=counts,
    )


def run(audit: Path, legacy: Path, backend: Path, work: Path):
    control = read_json(work / "control.json")
    if (
        sha256(work / "control.json") != read_json(work / "registration.json")["control"]
        or sha256(backend) != control["backend"]
        or sha256(audit / "words.npy") != read_json(LOCK)["audit"]["words.npy"]
    ):
        raise ValueError("Changed comparison")
    _, km, _, _ = runtime(backend)
    api = import_module("dfthcsos.verify")
    current = audit / "chemistry"
    for root, pins in [
        (legacy, read_json(LEGACY / "registration.json")["members"]),
        (current, control["members"]),
    ]:
        for name, digest in pins.items():
            if name.startswith("dfthcsos/") and sha256(root / Path(name).name) != digest:
                raise ValueError("Changed chemistry member")
    words = np.load(audit / "words.npy", allow_pickle=False)
    edges = api.load_tree_edges(None, current)
    if not np.array_equal(edges, api.load_tree_edges(None, legacy)):
        raise ValueError("Changed Givens tree")
    fits = [api.load_inputs(root / "submission.npz") for root in (legacy, current)]
    old = api.evaluate_circuits(
        fits[0], api.load_circuits(legacy, format="kmb"), edges, shots_per_address=1, seed=36071
    )["angle_words"]
    diff = old != words
    a, b = transitions(old), transitions(words)
    changed = np.flatnonzero((a != b).any(axis=(0, 2))).tolist()
    if changed != list(SLOTS) or diff[76:].any() or diff.sum() != 743 or diff.any(1).sum() != 20:
        raise ValueError("Unexpected transition basis")
    slots = []
    for i in range(15):
        asm = work / f"loader-{i}.kmx"
        km.Circuit.from_file(current / f"angle_k_{i}.kmb", format="kmb").to_file(asm, format="kmx")
        slots.append(scan(asm.read_text("ascii"), words, i))
    write_json(work / "slots.json", slots)
    passes = []
    for flags in product((0, 1), repeat=5):
        take = [k for k, flag in zip(SLOTS, flags, strict=True) if flag]
        trial = a.copy()
        trial[:, take] = b[:, take]
        table = np.bitwise_xor.accumulate(trial, axis=1).reshape(N, 75)
        for j, fit in enumerate(fits):
            metrics = api.evaluate_words(fit, table, edges, 7)
            if api.passes_accuracy(metrics):
                passes.append(
                    dict(slots=take, weights=j, error_1=metrics["error_1"], error_2=metrics["error_2"])
                )
    if [(p["slots"], p["weights"]) for p in passes] != [([], 0), ([], 1), (list(SLOTS), 1)]:
        raise ValueError("Changed numerical controls")
    write_json(
        work / "angle.json",
        dict(
            registration=sha256(work / "registration.json"),
            slots=slots,
            changed=changed,
            checks=64,
            passes=passes,
            rank44=read_json(audit / "c44.json"),
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("audit", "legacy", "backend", "work"):
        parser.add_argument(key, type=Path)
    run(**vars(parser.parse_args()))
