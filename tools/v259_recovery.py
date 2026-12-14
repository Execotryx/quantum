"""Bounded eight-key sign synthesis and reversible carry scheduling for Q36."""

import argparse
import platform
import resource
import time
from fractions import Fraction
from functools import cache
from importlib import import_module
from itertools import combinations, product
from pathlib import Path

from invsqrt_q36_carry_proof import planes
from v259_control import LOCK, PLAN

from qcompile.io import identity, read_json, sha256, write_json


def lower_bound(domain, sign):
    """Test decomposable degree-five leading forms modulo masked degree four."""
    _, x = planes(8)
    basis = {}

    def reduce(v):
        while v and (pivot := v.bit_length()) in basis:
            v ^= basis[pivot]
        return v

    def monomial(indices):
        v = domain
        for i in indices:
            v &= x[i]
        return v

    for degree in range(5):
        for indices in combinations(range(8), degree):
            v = reduce(monomial(indices))
            if v:
                basis[v.bit_length()] = v
    forms = [0]
    for col in x:
        forms += [v ^ col for v in forms]
    hits = total = 0
    for pivots in combinations(range(8), 5):
        rows = []
        for p in pivots:
            choices = [1 << p]
            for j in range(p + 1, 8):
                if j not in pivots:
                    choices += [a | 1 << j for a in choices]
            rows.append([forms[i] for i in choices])
        for a, b, c, d, e in product(*rows):
            total += 1
            hits += reduce((sign ^ (a & b & c & d & e)) & domain) == 0
    return dict(rank=len(basis), subspaces=total, hits=hits, degree_four=not reduce(sign & domain))


def carry_search(limit=100000):
    """Expected cost dynamic program. The high update costs one extra gate."""
    count = 0

    @cache
    def visit(position, live, debt, replays):
        nonlocal count
        count += 1
        if count > limit:
            raise OverflowError("state cap")
        if position == 7 and not (live or debt):
            return Fraction(0)
        prior = (live << 1) | 1
        best = Fraction(1 << 32)
        for i in range(min(position + 1, 7)):
            bit = 1 << i
            if live & bit:
                if position < 7 and i == position - 1:
                    continue
                price = visit(position, live ^ bit, debt, replays)
                if not prior & bit:
                    price = (price + visit(position, live ^ bit, debt | bit, replays)) / 2
            elif prior & bit and live.bit_count() < 3:
                replay = i < position
                if replay and (not replays or not debt >> (i + 1)):
                    continue
                price = 1 + visit(max(i + 1, position), live | bit, debt & ~(3 << i), replays - int(replay))
            else:
                continue
            best = min(best, price)
        return best

    try:
        cost = 1 + visit(0, 0, 0, 12)
    except OverflowError:
        return dict(status="capped", states=limit)
    return dict(status="completed", states=count, mean=str(cost), replays=12)


def evaluate(graph, key):
    word = 1 | key << 1
    for i, (a, b) in enumerate(graph[:-1]):
        word |= ((word & a).bit_count() & (word & b).bit_count() & 1) << (i + 9)
    return (word & graph[-1][0]).bit_count() & 1


def solve(domain, sign, n, seconds, *, model_limit=1, schedule=None):
    """Bit-parallel XOR–AND synthesis. Search resource caps are inconclusive."""
    z = import_module("z3")
    solver = z.SolverFor("QF_BV")
    solver.set(random_seed=36071, threads=1, timeout=seconds * 1000)
    # Each affine coefficient selects an entire truth-table column.
    ones, x = planes(8)
    cols = [z.BitVecVal(v, 256) for v in [ones, *x]]
    params = []

    def form(name):
        mask = z.BitVec(name, len(cols))
        result = z.BitVecVal(0, 256)
        for j, col in enumerate(cols):
            result ^= z.If(z.Extract(j, j, mask) == 1, col, z.BitVecVal(0, 256))
        return mask, result

    for i in range(n):
        a, u = form(f"a{i}")
        b, v = form(f"b{i}")
        # Affine offsets in a product can be folded into later affine forms.
        solver.add(z.ULT(a, b), a != 0, a & 1 == 0, b & 1 == 0)
        params.append((a, b))
        cols.append(u & v)
    out, result = form("out")
    solver.add((result & domain) == (sign & domain), z.Extract(n + 8, n + 8, out) == 1)
    params.append((out,))
    start = time.process_time()
    deadline = time.monotonic() + seconds
    rejected = []
    receipt = dict(
        products=n,
        solver=z.get_version_string(),
        keys=domain.bit_count(),
        status="capped",
        reason="model limit",
        rejected=rejected,
    )
    for _ in range(model_limit):
        remaining = int((deadline - time.monotonic()) * 1000)
        if remaining < 1:
            receipt.update(reason="timeout")
            break
        solver.set(timeout=remaining)
        status = solver.check()
        if status == z.unknown:
            receipt.update(reason=solver.reason_unknown())
            break
        if status == z.unsat:
            receipt.update(status="unsat", reason="remaining constrained graphs")
            break
        model = solver.model()
        graph = [[model.eval(p, model_completion=True).as_long() for p in row] for row in params]
        if any(evaluate(graph, i) != (sign >> i & 1) for i in range(256) if domain >> i & 1):
            raise ValueError("Invalid model")
        try:
            if schedule is not None:
                steps = schedule(graph)
                if sum(action != "erase" for action, _ in steps) > 9:
                    raise ValueError("No positive saving after recomputation")
        except ValueError as exc:
            rejected.append(dict(graph=graph, reason=str(exc)))
            solver.add(z.Or(*[p != model.eval(p) for row in params for p in row]))
            continue
        receipt.update(status="sat", reason="scheduled witness", graph=graph)
        break
    receipt.update(cpu_seconds=round(time.process_time() - start, 3))
    return receipt


def resume_or_solve(work, n, registration, generate):
    """Reuse only a completed record bound to this registration and product count."""
    path = work / f"sat{n}.json"
    if path.exists():
        row = read_json(path)
        if (
            row["registration"] != registration
            or row["result"]["products"] != n
            or row["digest"] != identity(row["result"])
        ):
            raise ValueError("Changed solver checkpoint")
        return row["result"]
    result = generate(n)
    write_json(path, dict(registration=registration, digest=identity(result), result=result))
    return result


def run(audit: Path, work: Path, seconds_per_size: int = 240):
    if type(seconds_per_size) is not int or not 1 <= seconds_per_size <= 1800:
        raise ValueError("Each search requires a budget of 1 to 1800 seconds")
    path = audit / "sign-bound.json"
    control = read_json(work / "control.json")
    if (
        control["inputs"] != sha256(LOCK)
        or control["policy"] != sha256(PLAN / "experiment-policy.md")
        or sha256(path) != read_json(LOCK)["audit"][path.name]
    ):
        raise ValueError("Unbound sign evidence")
    raw = read_json(path)
    domain, sign = (int(raw[k], 16) for k in ("domain", "sign"))
    params: dict = dict(
        control=sha256(work / "control.json"),
        version=import_module("z3").get_version_string(),
        seed=36071,
        seconds_per_size=seconds_per_size,
        models_per_size=256,
        workers=1,
        replay_limit=12,
        state_limit=100000,
        source=sha256(Path(__file__)),
        memory_gib=7.6,
        python=platform.python_version(),
        compiler=platform.python_compiler(),
        memory_limit=resource.getrlimit(resource.RLIMIT_AS)[0],
        drivers={f.name: sha256(f) for f in sorted(Path(__file__).parent.glob("v259_*.py"))},
        angle_proposals=64,
        angle_refits=32,
        angle_sweeps=20,
        dqi_interventions_per_class=1,
    )
    registration = work / "registration.json"
    if registration.exists():
        if read_json(registration) != params:
            raise ValueError("Changed registration")
        if (work / "recovery.json").exists():
            raise FileExistsError("Completed search")
    else:
        write_json(registration, params)
    bound = lower_bound(domain, sign)
    if bound != dict(rank=163, subspaces=97155, hits=0, degree_four=False):
        raise ValueError("Changed restricted domain")
    from v259_lower import schedule

    def generate(size):
        return solve(
            domain,
            sign,
            size,
            params["seconds_per_size"],
            model_limit=params["models_per_size"],
            schedule=schedule,
        )

    records = [resume_or_solve(work, n, sha256(registration), generate) for n in (5, 6)]
    write_json(
        work / "recovery.json",
        dict(bound=bound, registration=sha256(registration), results=records, fallback=carry_search()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--seconds-per-size", type=int, default=240)
    run(**vars(parser.parse_args()))
