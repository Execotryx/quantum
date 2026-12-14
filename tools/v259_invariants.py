"""Separate failure classes at the observed scan cut and test paired padding algebra."""

import argparse
from pathlib import Path

from dqi_history_depth import runtime
from dqi_restoration_replay import reconstruct
from dqi_root_invariants import variants
from dqi_scan_polynomial import degree_gcd
from v259_control import LEGACY, LOCK, ROOT

from qcompile.dqi.decoder import _divide, _multiply, bm_locator, syndrome
from qcompile.dqi.degree_padding import padding_factors
from qcompile.dqi.field import GF4096
from qcompile.io import read_json, sha256, write_json


def derivative(p):
    return [v if i % 2 else 0 for i, v in enumerate(p) if i] or [0]


def padding(degree, field):
    """Complete to degree 35 outside the nonzero evaluation set."""
    extra = 35 - degree
    if extra < 0 or degree < 0:
        raise ValueError("Degree")
    pad = [0, 1] if extra % 2 else [1]
    for slope, constant in padding_factors()[: extra // 2]:
        pad = _multiply(pad, [constant, slope, 1], field)
    return pad


def switch_pair(locator, evaluator, old, new, field):
    if not old[-1] or not new[-1] or len(old) != len(new):
        raise ValueError("Invalid padding size")
    pairs = [_divide(p, old, field) for p in (locator, evaluator)]
    if any(r != [0] for _, r in pairs):
        raise ValueError("Nonzero remainder")
    return tuple(_multiply(q, new, field) for q, _ in pairs)


def reference(err, field):
    moments = syndrome(err, field)
    reciprocal = bm_locator(moments, field)
    degree = len(reciprocal) - 1
    locator = reciprocal[::-1]
    # The syndrome starts at power one. Include the zeroth moment for the
    # value/slope orientation at alpha^j, recovering it from the recurrence.
    if not degree:
        return [1], [0]
    zero = 0
    for a, b in zip(locator[1:], moments[:degree], strict=True):
        zero ^= field.mul(a, b)
    zero = field.div(zero, locator[0])
    raw = _multiply(reciprocal, [zero, *moments], field)
    evaluator = (raw + [0] * degree)[:degree][::-1]
    return locator, evaluator


def counterfactual(errors, field):
    locator, evaluator = reference(errors, field)
    pad = padding(len(locator) - 1, field)
    loc, num = (_multiply(v, pad, field) for v in (locator, evaluator))
    slope = derivative(loc)
    if degree_gcd(loc, slope, field):
        raise ValueError("Repeated factor")
    values = {
        j: field.div(field.evaluate(num, field.exp[j]), field.evaluate(slope, field.exp[j])) for j in errors
    }
    if values != errors or syndrome(values, field) != syndrome(errors, field):
        raise ValueError("Paired intervention changed residues")
    return loc, num


def investigate(backend: Path, work: Path):
    control = read_json(work / "control.json")
    if sha256(backend) != control["backend"]:
        raise ValueError("Backend changed")
    _, km, api, _ = runtime(backend)
    field = GF4096()
    spec = api.ProblemSpecDQI.benchmark_instance()
    tables = api.FieldTables(km.GF2Field(spec.degree))
    weights = api.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    _, errors, _ = reconstruct(api, spec, field, tables, weights)
    source = "docs/evidence/dqi-root-invariants-20261212/polynomials.json"
    if sha256(ROOT / source) != read_json(LOCK)["repository"][source]:
        raise ValueError("Changed scan data")
    raw = read_json(ROOT / source)
    paired = read_json(LEGACY.parent / "dqi-restoration-20261212/paired.json")
    traces = {r["lane"]: r for r in paired["lanes"]}
    rows = []
    for i, err in enumerate(errors):
        row = raw["observations"][i]
        loc, num = reference(err, field)
        observed = row["polynomial"]
        common = degree_gcd(observed, loc, field)
        if row["lane"] != i or common != row["common_degree"]:
            raise ValueError("Disagreement with native scan")
        corrected, _ = counterfactual(err, field)
        classification = (
            "missing roots"
            if common < len(err)
            else ("repeated padding" if row["derivative_gcd_degree"] else "support preserved")
        )
        details = dict(
            lane=i,
            weight=len(err),
            observed=common,
            diagnosis=classification,
            reference=degree_gcd(corrected, loc, field),
            return_control=traces.get(i),
            discrepancy=raw["double_roots_of_difference"].get(str(i)),
        )
        if classification == "repeated padding":
            old = row["padding"]
            new = padding(len(err), field)
            # Only the locator was probed. Construct a reference numerator, without
            # assuming the native unobserved evaluator or finish modulus matches it.
            bank = (observed, _multiply(num, old, field))
            rotated = switch_pair(*bank, old, new, field)
            if switch_pair(rotated[0], rotated[1], new, old, field) != bank or rotated[0] != corrected:
                raise ValueError("Pair did not reverse")
            details.update(reference_pair_round_trip=True, old=old, new=new)
        rows.append(details)
    probes = 0
    for err in variants(errors, field):
        counterfactual(err, field)
        probes += 1
    for n in range(36):
        counterfactual({i: field.exp[i] for i in range(n)}, field)
    write_json(
        work / "diagnosis.json",
        dict(
            cases=rows,
            control1440=traces[1440],
            perturbations=probes,
            weights=36,
            native_repair=False,
            registration=sha256(work / "registration.json"),
            scope="Scan and first changed return controls. Reference numerator only. Native first loss unresolved.",
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("work", type=Path)
    investigate(**vars(parser.parse_args()))
