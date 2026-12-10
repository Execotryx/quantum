"""Check deletions in the source Q37 normalization program on its care set."""

import argparse
import ast
from collections import Counter
from functools import reduce
from operator import xor
from pathlib import Path

from qcompile.io import sha256, write_json
from tools.invsqrt_q36_quadratic_cut import binary_relations

SOURCE_SHA256 = "c99be7e4b38b24207430fcbae0d25b978420415d806ba63562258f8457b6da55"
LANE = 10


def combine(form: int, columns: list[int]) -> int:
    return reduce(xor, (columns[i] for i in range(len(columns)) if form >> i & 1), 0)


def screen(gates: list[tuple[int, int]], original_outputs: list[int]) -> dict:
    # Each chart map is linear on the active input columns. The unit inputs
    # describe the whole promised subspace, even for the short last chart.
    cases = [(chart, index) for chart in range(LANE + 1)
             for index in range(max(1, LANE - chart))]
    inputs = [sum(1 << i for i, (_, index) in enumerate(cases) if index == column)
              for column in range(LANE)]
    target = [sum(1 << i for i, (chart, index) in enumerate(cases)
                  if index + min(chart, LANE - 1) == column) for column in range(LANE)]
    masks = [sum(1 << i for i, (chart, _) in enumerate(cases) if control >> chart & 1)
             for control, _ in gates]

    def apply(kept: int) -> list[int]:
        columns = inputs.copy()
        for i, (_, form) in enumerate(gates):
            value = masks[i] & combine(form, columns) if kept >> i & 1 else 0
            columns.append(value)
        return columns

    control = apply((1 << len(gates)) - 1)
    if [combine(form, control) for form in original_outputs] != target:
        raise ValueError("Source normalization no longer matches the specified chart shifts")

    successes: Counter[int] = Counter()
    smallest = len(gates)
    witness = (1 << len(gates)) - 1
    for keep in range(1 << len(gates)):
        columns = apply(keep)
        rank, _ = binary_relations(columns)
        joint_rank, _ = binary_relations([*columns, *target])
        if rank == joint_rank:
            used = keep.bit_count()
            successes[used] += 1
            if used < smallest:
                smallest, witness = used, keep
    free_rank, _ = binary_relations(inputs)
    output_rank, _ = binary_relations([*inputs, *target])
    return {"charts": LANE + 1, "active_basis_inputs": len(cases), "source_products": len(gates),
            "lower_bound_from_output_span": output_rank - free_rank, "subsets_checked": 1 << len(gates),
            "successful_subsets_by_products": dict(sorted(successes.items())),
            "smallest_retained_recipe": smallest,
            "retained_indices": [i for i in range(len(gates)) if witness >> i & 1]}


def run(source: Path, output: Path) -> None:
    if sha256(source) != SOURCE_SHA256:
        raise ValueError("Unexpected source normalization program")
    tree = ast.parse(source.read_bytes())
    algorithm = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "ALG" for target in node.targets))
    gates, outputs = ast.literal_eval(algorithm)
    write_json(output, {"source_sha256": SOURCE_SHA256, "driver_sha256": sha256(Path(__file__)),
                        "scope": "delete source products, retain their order and operand recipes, allow arbitrary linear readout",
                        **screen(gates, outputs)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
