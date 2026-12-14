"""Refine Q36 XOR–AND graphs against one observed counterexample at a time."""

import argparse
import json
import platform
import resource
import time
from importlib import import_module
from pathlib import Path

from v259_control import LOCK, PLAN, ROOT
from v259_lower import schedule
from v259_recovery import carry_search, evaluate, lower_bound

from qcompile.io import identity, read_json, sha256, write_json

SEED = 36071
SECONDS = 1800
MODEL_LIMIT = 256
SIZES = (5, 6)


def refine(domain, sign, n, seconds, record, *, limit=MODEL_LIMIT, scheduler=schedule):
    """Partial models are diagnostic only. Admit a graph only after all observed keys and scheduling."""
    z = import_module("z3")
    start = time.process_time()
    solver = z.SolverFor("QF_BV")
    solver.set(random_seed=SEED, threads=1)
    pairs = []
    for i in range(n):
        a, b = z.BitVecs(f"a{i} b{i}", 9 + i)
        solver.add(z.ULT(a, b), a != 0, a & 1 == 0, b & 1 == 0)
        pairs.append((a, b))
    out = z.BitVec("out", 9 + n)
    solver.add(z.Extract(8 + n, 8 + n, out) == 1)
    params = [*pairs, (out,)]
    keys = [k for k in range(256) if domain >> k & 1]
    constrained = set()

    def constrain(key):
        # Concatenate each computed bit above the constant and eight original input bits.
        word = z.BitVecVal(1 | (key << 1), 9)

        def parity(mask):
            bits = word & mask
            result = z.Extract(0, 0, bits)
            for j in range(1, mask.size()):
                result ^= z.Extract(j, j, bits)
            return result

        for a, b in pairs:
            word = z.Concat(parity(a) & parity(b), word)
        solver.add(parity(out) == (sign >> key & 1))
        constrained.add(key)

    for k in keys:
        if k.bit_count() <= 1:
            constrain(k)
    rejected = []
    row = dict(
        products=n,
        solver=z.get_version_string(),
        keys=len(keys),
        status="capped",
        reason="model limit",
        rejected=rejected,
        partial_models=0,
        best_matches=0,
    )
    while len(rejected) < limit:
        remaining = int((seconds - (time.process_time() - start)) * 1000)
        if remaining < 1:
            row.update(reason="timeout")
            break
        solver.set(timeout=remaining)
        status = solver.check()
        if status == z.unknown:
            row.update(reason=solver.reason_unknown())
            break
        if status == z.unsat:
            row.update(status="unsat", reason="remaining constrained graphs")
            break
        model = solver.model()
        graph = [[model.eval(p, model_completion=True).as_long() for p in group] for group in params]
        wrong = [k for k in keys if evaluate(graph, k) != (sign >> k & 1)]
        if constrained.intersection(wrong):
            raise ValueError("Solver violated an active key")
        if wrong:
            row["partial_models"] += 1
            row["best_matches"] = max(row["best_matches"], len(keys) - len(wrong))
            record(dict(graph=graph, mismatch=wrong[0], matches=len(keys) - len(wrong)))
            constrain(wrong[0])
            continue
        try:
            steps = scheduler(graph)
            cost = sum(action != "erase" for action, _ in steps)
            if cost > 9:
                raise ValueError("No positive saving after recomputation")
        except ValueError as exc:
            rejection = dict(graph=graph, reason=str(exc))
            record(rejection)
            rejected.append(rejection)
            solver.add(z.Or(*[p != model.eval(p) for group in params for p in group]))
            continue
        row.update(status="sat", reason="scheduled witness", graph=graph, compute_count=cost)
        break
    row.update(
        cpu_seconds=round(time.process_time() - start, 3),
        active_keys=sorted(constrained),
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    return row


def run(audit: Path, prior: Path, work: Path):
    path = audit / "sign-bound.json"
    control = read_json(prior / "control.json")
    parent = read_json(prior / "recovery.json")
    if (
        control != read_json(ROOT / "docs/evidence/v259-336-20261213/control.json")
        or control["inputs"] != sha256(LOCK)
        or control["policy"] != sha256(PLAN / "experiment-policy.md")
        or sha256(path) != read_json(LOCK)["audit"][path.name]
        or parent["registration"] != sha256(prior / "registration.json")
        or read_json(prior / "registration.json")["seconds_per_size"] != SECONDS
        or [(r["products"], r["status"], r["reason"]) for r in parent["results"]]
        != [(n, "capped", "timeout") for n in SIZES]
    ):
        raise ValueError("Unbound controls or previous search")
    data = read_json(path)
    domain, sign = (int(data[k], 16) for k in ("domain", "sign"))
    bound = lower_bound(domain, sign)
    if bound != parent["bound"] or domain.bit_count() != 191:
        raise ValueError("Changed restricted domain")
    work.mkdir()
    write_json(work / "control.json", control)
    reg = work / "registration.json"
    write_json(
        reg,
        dict(
            schema_version=1,
            method="Q36 incremental first mismatch, observed zero and unit vectors first",
            parent=sha256(prior / "recovery.json"),
            control=sha256(work / "control.json"),
            inputs=sha256(path),
            seconds_per_size=SECONDS,
            seed=SEED,
            workers=1,
            models_per_size=MODEL_LIMIT,
            sizes=SIZES,
            memory=Path("/proc/meminfo").read_text().splitlines()[0],
            solver=import_module("z3").get_version_string(),
            python=platform.python_version(),
            compiler=platform.python_compiler(),
            drivers={
                name: sha256(Path(__file__).with_name(name))
                for name in ("q36_refine.py", "v259_recovery.py", "v259_lower.py")
            },
        ),
    )
    digest = sha256(reg)
    results = []
    for n in SIZES:
        trace = work / f"trace{n}.jsonl"
        print(f"Starting {n} products", flush=True)
        with trace.open("x") as stream:

            def save(event):
                print(json.dumps(dict(registration=digest, **event)), file=stream, flush=True)

            result = refine(domain, sign, n, SECONDS, save)
        result["trace"] = sha256(trace)
        write_json(work / f"sat{n}.json", dict(registration=digest, result=result, digest=identity(result)))
        print(n, result["status"], result["reason"], result["cpu_seconds"], flush=True)
        results.append(result)
    write_json(
        work / "recovery.json",
        dict(bound=bound, registration=digest, results=results, fallback=carry_search()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("audit", "prior", "work"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
