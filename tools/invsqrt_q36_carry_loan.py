"""Four-slot Q36 carry replay with a measured, delayed sign-wire recovery."""

import argparse
import re
import sys
from collections import Counter
from fractions import Fraction
from importlib import import_module
from itertools import combinations
from pathlib import Path

import numpy as np

from qcompile.io import read_json, sha256, write_json
from tools.dqi_history_depth import runtime
from tools.invsqrt_q35_value_independence import DECLARATIONS, ScratchProof, unresolved_wires
from tools.invsqrt_q36_carry_proof import compare, endpoints, planes, schedule
from tools.invsqrt_q36_phase_transport import load_counter
from tools.invsqrt_q36_predicate_screen import (
    MAX_X,
    SIMULATOR,
    SIMULATOR_SHA,
    ZeroOutcomes,
    fine_sites,
    replay,
)
from tools.invsqrt_q36_quadratic_cut import binary_relations

ROOT = Path(__file__).resolve().parents[1]
Q36 = "1e3077c34b0888390dbaeff60eda4748d7e47a14359cff04137bda3495743019"
SOURCE = "11f90e37d2c82d880b66c719632bb3768d647813417d183dd87ed6b76a1c8e3f"
KEY = [*range(15, 22), 30]
ROWS = [(12996, 13487)] + [(13545 + i * 587, 14071 + i * 587) for i in range(12)]
LOAN = 2142
SCRATCH = (22, 27, 34)


def fit(keys, targets):
    """Solve the partial Boolean table, keeping all low-frequency inputs."""
    table = np.full(256, -1, dtype=int)
    table[keys] = targets
    if not np.array_equal(table[keys], targets):
        raise ValueError("Conflicting sign keys")
    seen = np.flatnonzero(table >= 0)

    def packed(bits):
        return int.from_bytes(np.packbits(bits, bitorder="little"), "little")

    y = packed(table[seen])
    monomials = sorted(range(256), key=int.bit_count)
    columns = [packed((seen & m) == m) for m in monomials]
    ranks = []
    for degree in range(9):
        n = sum(m.bit_count() <= degree for m in monomials)
        rank, kernel = binary_relations(columns[:n] + [y])
        ok = bool(kernel and kernel[-1] >> n)
        ranks.append([degree, rank - int(not ok), rank])
        if ok:
            if degree > 5:
                raise ValueError("Need more than three clean product slots")
            solution = kernel[-1] ^ (1 << n)
            # Reduce the number of terms using the null space of the observed keys.
            while True:
                old = solution
                for delta in kernel[:-1]:
                    if (delta ^ solution).bit_count() < solution.bit_count():
                        solution ^= delta
                if old == solution:
                    break
            terms = [m for j, m in enumerate(monomials[:n]) if solution >> j & 1]
            if not np.array_equal(
                np.bitwise_xor.reduce([(seen & m) == m for m in terms] or [np.zeros_like(seen)], axis=0),
                table[seen],
            ):
                raise ValueError("Recovery equation mismatch")
            return {"keys": len(seen), "ranks": ranks, "terms": terms}
    raise ValueError("No decoder")


def check_recovery(lines, terms):
    inputs = [f"q{i}" for i in KEY]
    ones, variables = planes(len(KEY))
    target = 0
    for mask in terms:
        term = ones
        for i, plane in enumerate(variables):
            if mask >> i & 1:
                term &= plane
        target ^= term
    expected = dict.fromkeys((f"q{i}" for i in range(36)), 0)
    expected.update(zip(inputs, variables, strict=True))
    expected["q35"] = target
    for q, phase in endpoints(lines, inputs, [f"b{LOAN}"]):
        if q != expected or phase != ({2: target} if target else {}):
            raise ValueError("Incorrect recovery or phase repayment")


class Emitter:
    def __init__(self):
        self.lines = []
        self.bit = LOAN

    def emit(self, *lines):
        self.lines.extend(lines)

    def measure(self, wire):
        self.bit += 1
        self.emit(f"HMR q{wire} b{self.bit}")
        return self.bit

    def quadratic(self, terms):
        """Eliminate two pivots at a time, including the linear Boolean diagonal."""
        live = set(terms)
        while pairs := sorted(t for t in live if len(t) == 2):
            a, b = pairs[0]

            def adjacent(w):
                return [x + y - w for x, y in pairs if w in (x, y)]

            left, right = adjacent(b), adjacent(a)
            ops = [f"CX q{x} q{a}" for x in left if x != a] + [f"CX q{x} q{b}" for x in right if x != b]
            self.emit(*ops, f"CCX q{a} q{b} q35", *reversed(ops))
            for x in left:
                for y in right:
                    live.symmetric_difference_update([tuple(sorted({x, y}))])
        for t in sorted(live):
            self.emit(f"CX q{t[0]} q35" if t else "X q35")

    def recovery(self, terms, free=SCRATCH):
        """Factor repeated monomials, then repay each temporary AND while its inputs are live."""
        while any(len(t) > 2 for t in terms):
            pairs = Counter(p for t in terms if len(t) > 2 for p in combinations(t, 2))
            a, b = min(pairs, key=lambda p: (-pairs[p], p))
            c = free[0]
            group = [t for t in terms if a in t and b in t]
            terms = [t for t in terms if t not in group]
            self.emit(f"CCX q{a} q{b} q{c}")
            self.recovery([tuple(sorted((set(t) - {a, b}) | {c})) for t in group], free[1:])
            outcome = self.measure(c)
            self.emit(f"CZ q{a} q{b} if b{outcome}")
        self.quadratic(terms)

    def row(self, index):
        """Keep even carries until their successors have been cleared."""
        data = [24, 29, 25, 31, *range(15), 26, 23]
        bank = data[index : index + 9]
        initial = data[index - 1] if index else 5
        # Odd carries share one slot. Even ones each have their own.
        wires = [initial, 35, 22, 35, 27, 35, 34, 35]
        special = bool(index)
        if special:
            self.emit(f"X q{initial}")

        def frame(i):
            a, b, p = 14 + i, bank[i - 1], wires[i - 1]
            ops = [f"CX q{a} q{b}", f"CX q{p} q{a}"]
            shift = [f"CX q{p} q{wires[i]}"]
            if special and i == 1:
                ops.append(f"X q{a}")
                shift.append(f"X q{wires[i]}")
            return a, b, ops, shift

        def compute(i):
            a, b, ops, shift = frame(i)
            self.emit(*ops, f"CCX q{a} q{b} q{wires[i]}", *reversed(ops), *shift)

        def clear(i):
            a, b, ops, shift = frame(i)
            self.emit(*reversed(shift), *ops)
            outcome = self.measure(wires[i])
            self.emit(f"CZ q{a} q{b} if b{outcome}", *reversed(ops))

        for i in range(1, 8):
            if i > 1 and i % 2:
                clear(i - 2)
            a, b, p = 14 + i, bank[i - 1], wires[i - 1]
            self.emit(f"CX q{a} q{b}", f"CX q{p} q{b}")
            if special and i == 1:
                self.emit(f"X q{b}")
            compute(i)
            self.emit(f"Z q{wires[i]} if b{438 - 7 * index + i - 1}")
        high, top = bank[-2:]
        self.emit(
            f"X q{high}",
            f"CX q35 q{high}",
            f"X q{high}",
            "X q35",
            f"CCX q35 q{high} q{top}",
            "X q35",
            f"X q{high}",
            f"CX q35 q{top}",
        )
        clear(7)
        for i in (6, 4, 2):
            outcome = self.measure(wires[i])
            self.emit(f"PUSH_CONDITION if b{outcome}")
            compute(i - 1)
            a, b, ops, shift = frame(i)
            self.emit(f"Z q{wires[i - 1]}", *ops, f"CZ q{a} q{b}", *reversed(ops))
            clear(i - 1)
            self.emit("POP_CONDITION")


def prove(source, km, ops, regs, xs):
    proof = ScratchProof(22)
    lines = source.splitlines()
    operands = [f"q{i}" for i in KEY + [35]]
    start = []
    for j, line in enumerate(lines[: ROWS[-1][1]], 1):
        parts = line.split()
        if parts[0] not in DECLARATIONS:
            proof.step(parts)
        if j == 12132 and any(proof.values[f"q{i}"] for i in SCRATCH):
            raise ValueError("Dirty carry prefix")
        if j == ROWS[0][0] - 1:
            if unresolved_wires(proof, tuple(operands), 22):
                raise ValueError("Outcome-dependent key")
            start = [proof.values[q] for q in operands]
    if [proof.values[q] for q in operands] != start:
        raise ValueError("Key changed before recovery")
    for q, _ in endpoints(lines[12132 : ROWS[0][0] - 1], [], [], dirty_only=True):
        if any(q[f"q{i}"] for i in SCRATCH):
            raise ValueError("Missing reset before first row")
    sim = km.Sim(ops, regs["x"], xs=xs)
    sim.rng = ZeroOutcomes()
    cut = next(i for i, o in enumerate(ops) if o[4] == ROWS[0][0])
    sim.run(stop=cut)
    return fit(sim.value(operands[:-1]).astype(int), sim.value(operands[-1:]).astype(int))


def splice(source, terms, custom=None):
    lines = source.splitlines()
    if max(map(int, re.findall(r"b(\d+)", source))) >= LOAN:
        raise ValueError("Classical bit collision")
    out = Emitter()
    out.emit(*lines[: ROWS[0][0] - 1], f"HMR q35 b{LOAN}")
    paths = []
    previous = ROWS[0][0] - 1
    for i, (start, end) in enumerate(ROWS):
        inner = lines[start - 1 : end]
        writes = {int(m[1]) for line in inner if (m := re.match(r"(?:HMR q\d+ |BIT_INVERT )b(\d+)", line))}
        later = set(map(int, re.findall(r"b(\d+)", "\n".join(lines[end:]))))
        if writes & later or any("q35" in t.split() for t in lines[previous:end]):
            raise ValueError("Retained reader")
        out.emit(*lines[previous : start - 1])
        if any(f"q{w}" in t.split() for t in lines[previous : start - 1] for w in SCRATCH):
            raise ValueError("Carry scratch reused between rows")
        offset = len(out.lines)
        out.row(i)
        paths.append(compare(i, inner, out.lines[offset:]))
        previous = end
    before = len(out.lines)
    if custom is None:
        out.recovery([tuple(q for i, q in enumerate(KEY) if m >> i & 1) for m in terms])
    else:
        terms, emit = custom
        emit(out)
    out.emit(f"Z q35 if b{LOAN}")
    check_recovery(out.lines[before:], terms)
    cost = sum(t.startswith("CCX ") for t in out.lines[before:])
    out.emit(*lines[previous:])
    return "\n".join(out.lines) + "\n", cost, paths


def price(source):
    counts = load_counter().exact_expectation(source, include_gates=True)
    return sum(
        (
            Fraction(row["probability"])
            for row in counts["charged_gates"]
            if row["category"] == "toffoli_like"
        ),
        Fraction(),
    )


def validate(km, api, cir, xs, seed):
    spec = api.ProblemSpecInvSqrt.for_n_p(10)
    xreg, scratch = api.validate_registers(cir, spec)
    sim = km.Simulator(batch_size=len(xs), seed=seed, counting_operations=True)
    sim.use_same_registers_as(cir)
    bits = api.to_bits(xs, 22)
    sim.write_across_shots(xreg, bits)
    sim.do(cir)
    if not np.array_equal(sim.read_across_shots(xreg), bits) or sim.read_across_shots(scratch).any():
        raise ValueError("Wrong value or dirty scratch")
    return [api.half_turns_to_units(sim.read_shot_phase(j)) for j in range(len(xs))]


def run(backend: Path, assembly: Path, output: Path, *, custom=None):
    member = assembly.with_suffix(".kmb")
    if sha256(member) != Q36 or sha256(assembly) != SOURCE or sha256(SIMULATOR) != SIMULATOR_SHA:
        raise ValueError("Unexpected source or simulator")
    if (
        sha256(backend)
        != read_json(ROOT / "docs/evidence/dqi-triple-fusion-20261212/registration.json")["backend"]
    ):
        raise ValueError("Changed backend")
    output.mkdir(parents=True, exist_ok=False)
    _, km, _, _ = runtime(backend)
    api = import_module("invsqrt.verify_submission_invsqrt")
    sys.path.insert(0, str(SIMULATOR.parent))
    model = import_module("kmsim")
    source = assembly.read_text("ascii")
    original = km.Circuit.from_file(member, format="kmb")
    original.to_file(output / "original.kmx", format="kmx")
    if sha256(output / "original.kmx") != SOURCE:
        raise ValueError("Member and assembly disagree")
    ops, regs = model.parse(source)
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    fit_result = prove(source, model, ops, regs, xs)
    rewritten, charge, paths = splice(source, fit_result["terms"], custom)
    if custom is not None:
        fit_result["realized_terms"] = custom[0]
    print("Recovery", fit_result["keys"], charge, flush=True)
    old, new = price(source), price(rewritten)
    print("Charges", old, new, flush=True)
    candidate = output / "candidate.kmx"
    candidate.write_text(rewritten, encoding="ascii")
    kmb = output / "invsqrt.kmb"
    km.Circuit.from_file(candidate, format="kmx").to_file(kmb, format="kmb")
    rebuilt = km.Circuit.from_file(kmb, format="kmb")
    if rebuilt.num_qubits != 36:
        raise ValueError("Width changed")
    broken = rewritten.replace(f"Z q35 if b{LOAN}\n", "")
    (output / "broken.kmx").write_text(broken, encoding="ascii")
    mutation = km.Circuit.from_file(output / "broken.kmx", format="kmx")
    prefix, rest = rewritten.split(f"HMR q35 b{LOAN}\n")
    missing = rest.replace("CCX q15 q24 q35\n", "", 1)
    if missing == rest:
        raise ValueError("Control mutation missed the first carry")
    (output / "control.kmx").write_text(prefix + f"HMR q35 b{LOAN}\n" + missing, encoding="ascii")
    control = km.Circuit.from_file(output / "control.kmx", format="kmx")
    panels = []
    for seed in (36071, 36073):
        sample = np.concatenate(
            (xs[:1024], xs[-1024:], np.random.default_rng(seed).integers(1, MAX_X + 1, 2048, dtype=np.uint64))
        )
        reference = validate(km, api, original, sample, seed)
        observed = validate(km, api, rebuilt, sample, seed)
        wrong = validate(km, api, mutation, sample, seed)
        delta = sum(x != y for x, y in zip(reference, wrong, strict=True))
        if reference != observed or not delta:
            raise ValueError(
                f"Phase mismatch or insensitive mutation {delta} / {sum(x != y for x, y in zip(reference, observed, strict=True))}"
            )
        try:
            changed_control = validate(km, api, control, sample, seed)
        except ValueError as exc:
            if str(exc) != "Wrong value or dirty scratch":
                raise
            detected = "value or scratch"
        else:
            if reference == changed_control:
                raise ValueError("Insensitive control mutation")
            detected = "phase"
        panels.append(
            {"missing_carry": detected, "seed": seed, "shots": len(sample), "mutation_mismatches": delta}
        )
    print(panels, flush=True)
    fixed = replay(model, ops, regs["x"], xs, fine_sites(ops))
    changed, cregs = model.parse(rewritten)
    test = replay(model, changed, cregs["x"], xs, fine_sites(changed))
    if not all(np.array_equal(left, right) for left, right in zip(fixed, test, strict=True)):
        raise ValueError("Changed fixed-outcome phase")
    projections = {}
    for role in ("development", "confirmation"):
        receipt = read_json(ROOT / f"docs/evidence/dqi-triple-fusion-20261212/{role}-comparison.json")
        cost = receipt["costs"]["invsqrt"]
        projected = cost + 36 * float(new - old)
        projections[role] = {"invsqrt": projected, "score": receipt["score"] * (cost / projected) ** (1 / 3)}
    if old - new + charge != len(ROWS) * (schedule(3) - schedule(4)):
        raise ValueError("Checkpoint counts disagree with the complete member")
    write_json(
        output / "build.json",
        {
            "source": SOURCE,
            "paths": paths,
            "mean_per_row": [str(schedule(k)) for k in (3, 4)],
            "projections": projections,
            "control": Q36,
            "candidate": sha256(kmb),
            "assembly": sha256(candidate),
            "backend": sha256(backend),
            "simulator": SIMULATOR_SHA,
            "recovery": fit_result,
            "recovery_ccx": charge,
            "panels": panels,
            "legal_inputs": MAX_X,
            "old_mean": str(old),
            "new_mean": str(new),
            "rows": ROWS,
            "gross_saving": str(old - new + charge),
            "net_saving": str(old - new),
            "price_gate": old - new >= Fraction("3.741"),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("backend", "assembly", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
