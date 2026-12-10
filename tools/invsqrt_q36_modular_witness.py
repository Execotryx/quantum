"""Certify phase predicate deletion by exact integer relations modulo an eighth turn."""

import argparse
from collections.abc import Iterator
from fractions import Fraction
from math import lcm
from pathlib import Path
from typing import Any

from qcompile.io import read_json, sha256, write_json
from tools.invsqrt_q36_predicate_screen import PERIOD
from tools.invsqrt_q36_stage_profile import reference_interval


def integer_relations(rows: list[list[int]]) -> Iterator[list[int]]:
    matrix = [[Fraction(value) for value in column] for column in zip(*rows, strict=True)]
    pivots: list[int] = []
    for column in range(len(rows)):
        pivot = len(pivots)
        active = next((i for i in range(pivot, len(matrix)) if matrix[i][column]), None)
        if active is None:
            continue
        matrix[pivot], matrix[active] = matrix[active], matrix[pivot]
        leading = matrix[pivot][column]
        matrix[pivot] = [value / leading for value in matrix[pivot]]
        for i, row in enumerate(matrix):
            if i != pivot and row[column]:
                matrix[i] = [value - row[column] * selected for value, selected in zip(row, matrix[pivot], strict=True)]
        pivots.append(column)
    for free in range(len(rows)):
        if free in pivots:
            continue
        relation = [Fraction(int(i == free)) for i in range(len(rows))]
        for i, pivot in enumerate(pivots):
            relation[pivot] = -matrix[i][free]
        scale = lcm(*(value.denominator for value in relation))
        yield [int(value * scale) for value in relation]


def witness(rows: list[dict[str, Any]]) -> dict[str, Any]:
    signed_patterns = [row["coefficients"] for row in rows]
    for relation in integer_relations(signed_patterns):
        cancel = [sum(weight * value for weight, value in zip(relation, column, strict=True))
                  for column in zip(*signed_patterns, strict=True)]
        if any(cancel):
            raise ValueError("An integer relation leaves a retained fine predicate")
        weights = [-weight if min(pattern) < 0 else weight
                   for weight, pattern in zip(relation, signed_patterns, strict=True)]
        inputs = [row["x"] for row in rows]
        intervals = [reference_interval(x) for x in inputs]
        # Double the interval units to allow half a phase64 unit for verifier rounding.
        rounding = sum(abs(weight) for weight in weights)
        lo = 2 * sum(weight * interval[weight < 0] for weight, interval in zip(weights, intervals, strict=True)) - rounding
        hi = 2 * sum(weight * interval[weight > 0] for weight, interval in zip(weights, intervals, strict=True)) + rounding
        period = 2 * PERIOD
        if (lo + period - 1) // period > hi // period:
            return {"inputs": inputs, "weights": weights, "weighted_interval_phase65": [lo, hi],
                    "distance_from_lattice_phase65": min(lo % period, -hi % period),
                    "lattice_period_phase65": period}
    raise ValueError("The registered rows supplied no modular exclusion")


def run(screen: Path, output: Path) -> None:
    report = read_json(screen)
    deletions = [{"removed_lines": refit["removed_lines"], **witness(refit["certificate"]["rows"])}
                 for refit in report["bounded_refits"] if refit["removed_lines"]]
    write_json(output, {"predicate_screen_sha256": sha256(screen), "driver_sha256": sha256(Path(__file__)),
                        "single_site_collision_exclusions": sum(row["pair_count"] > 0 for row in report["rotation_collisions"]),
                        "modular_exclusions": deletions})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screen", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
