"""Bounded label proposals and exact mixed-parity synthesis over GF(2)."""

from functools import lru_cache, reduce
from importlib import import_module
from operator import xor

import numpy as np
from dqi_mixed_patch_bound import basis, rank_profile, slices, walsh
from dqi_product_frame import convert
from scipy.optimize import Bounds, LinearConstraint, milp

from qcompile.io import identity

SEED = 36071
FALSE_LIST = [1, 3, 5, 7, 9, 11, 13, 15, 17, 34, 70, 117, 139, 184, 220, 239, 256, 375, 512, 665, 768, 1006]


def compress(values):
    pivots = basis(values)
    columns = [pivots[i] for i in sorted(pivots, reverse=True)]
    words = []
    for v in values:
        w = 0
        for i, c in enumerate(columns):
            if v ^ c < v:
                w |= 1 << i
                v ^= c
        if v:
            raise ValueError("Bad compression")
        words.append(w)
    return columns, words


def activity(selectors, labels):
    return np.bitwise_count(selectors[:, None] & np.asarray(labels, dtype=np.int64)) & 1


def decompose(rows):
    """Return inverse images on the span and a basis of the null space."""
    pivots = {}
    kernel = []
    for i, v in enumerate(rows):
        x = 1 << i
        while v and v.bit_length() in pivots:
            u, t = pivots[v.bit_length()]
            x ^= t
            v ^= u
        if v:
            pivots[v.bit_length()] = (v, x)
        else:
            kernel.append(x)

    def solve(y):
        x = 0
        while y:
            v, t = pivots[y.bit_length()]
            x ^= t
            y ^= v
        return x

    return kernel, solve


def restrict(space, normals):
    for v in normals:
        pivot = next((x for x in space if (x & v).bit_count() & 1), None)
        if pivot is not None:
            space = [x ^ pivot if (x & v).bit_count() & 1 else x for x in space if x != pivot]
    return space


class Patch:
    def __init__(self, modes, mask):
        if modes[0] != modes[1] or not 0 < mask < (1 << 14):
            raise ValueError("Expected a symmetric triplet patch")
        chosen = [i for i in range(42) if mask >> (i // 3) & 1]
        self.inputs, self.factors = compress([modes[0][i] for i in chosen])
        self.outputs, self.labels = compress([modes[2][i] for i in chosen])
        self.matrices = slices(modes, mask)
        self.rank = rank_profile(self.matrices)
        self.selectors = np.arange(len(self.rank))
        self.n = len(self.inputs)
        self.factor = lru_cache(maxsize=len(self.rank))(self._factor)

    def _factor(self, i):
        return decompose(list(map(int, self.matrices[i])))

    def pairing(self, selector, space):
        solve = self.factor(selector)[1]
        row = 0
        for v in space:
            y = solve(v)
            for u in space:
                row = (row << 1) | ((u & y).bit_count() & 1)
        return row

    def screen(self, labels, *, proof=False):
        if not labels or min(labels) <= 0 or max(labels) >= len(self.rank):
            raise ValueError("Label out of range")
        slack = activity(self.selectors, labels).sum(axis=1, dtype=np.int64) - self.rank
        if slack.min() < 0:
            return dict(status="rank", selector=int(slack.argmin()))
        tight = list(map(int, np.flatnonzero(slack == 0)[1:]))
        for label in sorted(set(labels)):
            active = [x for x in tight if (label & x).bit_count() & 1]
            space = [1 << i for i in range(self.n)]
            reducers = []
            for x in active:
                smaller = restrict(space, self.factor(x)[0])
                if len(smaller) < len(space):
                    reducers.append(x)
                space = smaller
                if not space:
                    return dict(
                        status="image",
                        label=label,
                        tight=len(tight),
                        **({"reducers": reducers, "odd": []} if proof else {}),
                    )
            # Each active tight slice must pair the same two endpoints to one.
            # A contradiction in this linear relaxation rules out even mixed endpoints.
            equations = {}
            for x in active:
                row = self.pairing(x, space)
                # XOR the selector provenance alongside each row. Every RHS is one.
                support = 1 << x
                while row and row.bit_length() in equations:
                    a, origin = equations[row.bit_length()]
                    row ^= a
                    support ^= origin
                if not row and support.bit_count() % 2:
                    odd = [v for v in active if support >> v & 1] if proof else []
                    return dict(
                        status="inverse",
                        label=label,
                        tight=len(tight),
                        dimension=len(space),
                        **({"reducers": reducers, "odd": odd} if proof else {}),
                    )
                if row:
                    equations[row.bit_length()] = row, support
        return dict(status="eligible", tight=len(tight))

    def verify_conflict(self, labels, conflict):
        """Reconstruct the obstruction before using it against any other multiset."""
        label, reducers, odd = (conflict[k] for k in ("label", "reducers", "odd"))
        selectors = sorted(set(reducers + odd))
        if (
            label not in labels
            or not selectors
            or min(selectors) <= 0
            or max(selectors) >= len(self.rank)
            or any(not ((v & label).bit_count() & 1) for v in selectors)
        ):
            raise ValueError("Invalid conflict support")
        if not np.array_equal(activity(np.array(selectors), labels).sum(axis=1), self.rank[selectors]):
            raise ValueError("Conflict selectors must be tight")
        space = [1 << i for i in range(self.n)]
        for x in selectors:
            space = restrict(space, self.factor(x)[0])
        if space and (not len(odd) % 2 or reduce(xor, (self.pairing(x, space) for x in odd), 0)):
            raise ValueError("Missing inverse contradiction")
        # The exact 24-term patch must satisfy the same implication, even for
        # directions different from the one that exposed the contradiction.
        control = activity(np.array(selectors), self.labels)
        if control.all(axis=0).any() and np.array_equal(control.sum(axis=1), self.rank[selectors]):
            raise ValueError("Conflict excludes the original product")
        return tuple(selectors)

    def propose(self, dictionary, cost, attempts, seed, cuts):
        """A bounded proposal generator. A solver status alone proves no exclusion."""
        rng = np.random.default_rng(seed)
        z = walsh(self.rank)
        caps = cost - (2 * (z[0] + z) + len(z) - 1) // len(z)
        pool = sorted(set(dictionary))
        columns = [v for v in pool if caps[v] > 0]
        if not columns:
            raise ValueError("Empty proposal dictionary")
        hits = activity(self.selectors, columns).astype(np.int64)
        constraints = [
            LinearConstraint(hits, self.rank, np.inf),
            LinearConstraint(np.ones((1, len(columns))), cost, cost),
        ]
        seen = set()
        installed = set()
        for _ in range(attempts):
            for support in sorted(cuts - installed):
                rows, lower = conflict_rows(hits, self.rank, caps[columns], support)
                constraints.append(LinearConstraint(rows, lower, np.inf))
                installed.add(support)
            fit = milp(
                rng.random(len(columns)),
                integrality=1,
                bounds=Bounds(0, caps[columns]),
                constraints=constraints,
                options={"time_limit": 1.0, "node_limit": 5000},
            )
            record: dict = dict(
                status="limited" if fit.status == 1 else "solver_no_list",
                solver=int(fit.status),
                active_conflicts=len(installed),
            )
            if fit.x is not None:
                counts = np.rint(fit.x).astype(np.int64)
                if min(counts) >= 0 and counts.sum() == cost and np.all(hits @ counts >= self.rank):
                    if np.any(counts > caps[columns]) or any(
                        np.any(c.A @ counts < c.lb) for c in constraints[2:]
                    ):
                        raise ValueError("Solver returned a forbidden integer list")
                    labels = list(map(int, np.repeat(columns, counts)))
                    record.update(labels=labels, status="duplicate" if tuple(labels) in seen else "proposed")
                    seen.add(tuple(labels))
            yield record

    def solve(self, labels) -> dict:
        """Match all alternating slices. The diagonal is repaid with CX after lifting."""
        z3 = import_module("z3")
        s = z3.SolverFor("QF_BV")
        s.set(timeout=1000, random_seed=SEED)
        width = 2 * self.n
        pairs = [(z3.BitVec(f"a{i}", width), z3.BitVec(f"b{i}", width)) for i in range(len(labels))]
        zero = z3.BitVecVal(0, width)
        for a, b in pairs:
            # Canonical ordered pair from the three nonzero vectors on this plane.
            s.add(a != zero, z3.ULT(a, b), z3.ULT(b, a ^ b))
        for i in range(width):
            rows = [z3.If(a & (1 << i) != 0, b, zero) ^ z3.If(b & (1 << i) != 0, a, zero) for a, b in pairs]
            for k in range(len(self.outputs)):
                total = zero
                for label, row in zip(labels, rows, strict=True):
                    if label >> k & 1:
                        total = total ^ row
                target = int(self.matrices[1 << k, i % self.n])
                s.add(total == target << (self.n if i < self.n else 0))
        status = s.check()
        if status != z3.sat:
            return dict(
                status="endpoint_unsat" if status == z3.unsat else "endpoint_limit",
                reason=s.reason_unknown() if status == z3.unknown else "",
            )
        model = s.model()
        lift = self.inputs + [v << 12 for v in self.inputs]
        result = [
            (
                convert(lift, model.eval(a).as_long()),
                convert(lift, model.eval(b).as_long()),
                convert(self.outputs, label),
            )
            for (a, b), label in zip(pairs, labels, strict=True)
        ]
        return dict(status="model", terms=result)


def conflict_rows(hits, rank, caps, support):
    """Require slack on the support whenever a common active direction is used."""
    totals = hits[list(support)].sum(axis=0)
    common = np.flatnonzero(totals == len(support))
    if not len(common):
        raise ValueError("No label activates every selector")
    # m_j <= cap_j * sum_s (activity_s - rank_s), with integer nonnegative slack.
    rows = caps[common, None] * totals
    rows[np.arange(len(common)), common] -= 1
    return rows, caps[common] * rank[list(support)].sum()


def dictionary_for(patch, small, cost, seed):
    selected = set(patch.labels)
    if small:
        from dqi_mixed_patch_bound import column_candidates

        directions = list(map(int, column_candidates(patch.rank, 22)))
        if cost == 22:
            return directions
        selected.update(directions)
    rng = np.random.default_rng(seed)
    # Include structured variations as well as directions outside the old dictionary.
    pairs = sorted({a ^ b for a in patch.labels for b in patch.labels if a != b})
    selected.update(map(int, rng.permutation(pairs)[:16]))
    for v in rng.permutation(len(patch.rank) - 1) + 1:
        selected.add(int(v))
        if len(selected) == 80:
            break
    return sorted(selected)


def search(patch, cost, small, seed, previous=None, *, include_control=False) -> dict:
    dictionary = dictionary_for(patch, small, cost, seed)
    if small and cost == 22 and len(dictionary) != 36:
        raise ValueError("Unexpected small dictionary")
    cuts = set()
    prior = []
    if include_control:
        if cost != 22 or not set(FALSE_LIST) <= set(dictionary):
            raise ValueError("Incorrect control dictionary")
        failure = patch.screen(FALSE_LIST, proof=True)
        cuts.add(patch.verify_conflict(FALSE_LIST, failure))
        prior.append(dict(index="control", **failure))
    if previous is not None:
        if previous["dictionary"] != identity(dictionary):
            raise ValueError("Different proposal dictionary")
        for index, item in enumerate(previous["attempts"]):
            if item["status"] not in ("inverse", "image"):
                continue
            labels = item["labels"]
            failure = patch.screen(labels, proof=True)
            if (
                failure["status"] != item["status"]
                or len(labels) != cost
                or not set(labels) <= set(dictionary)
            ):
                raise ValueError("Historical contradiction did not replay")
            cuts.add(patch.verify_conflict(labels, failure))
            prior.append(dict(index=index, **failure))
    attempts = []
    for record in patch.propose(dictionary, cost, 4 if small and cost == 22 else 2, seed, cuts):
        attempts.append(record)
        if record["status"] == "proposed":
            record.update(patch.screen(record["labels"], proof=True))
            if record["status"] in ("inverse", "image"):
                cuts.add(patch.verify_conflict(record["labels"], record))
            if record["status"] == "eligible":
                record.update(patch.solve(record["labels"]))
    return dict(dictionary=identity(dictionary), size=len(dictionary), attempts=attempts, prior=prior)
