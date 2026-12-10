"""Run the registered movable-projector B111 development start from v245."""

import argparse
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
from chem_alternating import polish

from qcompile.artifacts import deterministic_npz
from qcompile.chemistry.factorization import continuation_initialize, factor_rows, shifted_target, svec
from qcompile.io import read_json, sha256, write_json
from tools.chem_fixed_dictionary_prune import SOURCE_PINS
from tools.chem_shape_resource_budget import OFFICIAL
from tools.chem_v245_group_rank import CONTROL

OMISSION_RECEIPT = "413ac81e0485b5d5fa4e0c462f82a13598161287582773433f713adfb468c9e2"
SHAPE = (9, 111, 45)
EVALUATIONS = 128
ACCURACY = 0.020
CONTINUOUS_GATE = 0.019


def run(factorization: Path, omission_receipt: Path, output: Path) -> None:
    verifier = OFFICIAL / "dfthcsos"
    if (sha256(factorization) != CONTROL or sha256(omission_receipt) != OMISSION_RECEIPT
            or any(sha256(verifier / name) != digest for name, digest in SOURCE_PINS.items())):
        raise ValueError("Unexpected v245 factorization, omission receipt or verifier source")
    sys.path.insert(0, str(OFFICIAL))
    native = import_module("dfthcsos.scoreinfra.dfthc_math")
    reference = import_module("dfthcsos.scoreinfra.reference")
    ref = reference.load_reference(reference.check_fcidump())
    shifts = reference.load_fixed_shifts()
    target = shifted_target(ref["tei"], native.symmetric_from_lower(shifts["Hsym_lower"], 76))
    with np.load(factorization, allow_pickle=False) as data:
        weights = data["W"].astype(np.float64)
        vectors = native.reconstruct_u_vectors(data["angle_words"][76:] / 64.0, data["tree_edges"]).reshape(9, 127, 76)
    frozen_floor = max(row["residual_lower_bound_ha"] for row in read_json(omission_receipt)["results"]
                       if row["bases"] == SHAPE[1])
    if frozen_floor <= ACCURACY:
        raise ValueError("The registered movement witness has no positive lower bound")

    output.mkdir(parents=True, exist_ok=False)
    registration = output / "registration.json"
    write_json(registration, {"shape": SHAPE, "factorization_sha256": CONTROL, "omission_receipt_sha256": OMISSION_RECEIPT,
                              "driver_sha256": sha256(Path(__file__)), "polish_evaluations": EVALUATIONS,
                              "continuous_gate_ha": CONTINUOUS_GATE, "initializer": "reference channel pursuit"})
    initial_v, initial_w = continuation_initialize(vectors, weights, SHAPE)
    initial_features = svec(initial_v[..., :, None] * initial_v[..., None, :]).reshape(-1, target.shape[0])
    initial_span = np.linalg.qr(initial_features.T, mode="reduced")[0]
    best_v, best_w, calls, trace, converged = polish(target, initial_v, initial_w, evaluations_limit=EVALUATIONS)
    rows = factor_rows(svec(best_v[..., :, None] * best_v[..., None, :]), best_w)
    projected = rows @ initial_span
    movement_sq = float(np.linalg.norm(rows @ rows.T) ** 2 - np.linalg.norm(projected @ projected.T) ** 2)
    artifact = output / "continuous.npz"
    deterministic_npz(artifact, {"U": best_v, "W": best_w})
    write_json(output / "decision.json", {"registration_sha256": sha256(registration),
                                         "continuous_sha256": sha256(artifact), "evaluations": calls,
                                         "optimizer_converged": converged, "residual_running_best_ha": trace,
                                         "movement_outside_initial_span_ha": float(np.sqrt(max(0, movement_sq))),
                                         "movement_required_to_pass_ha": frozen_floor - ACCURACY,
                                         "continuous_gate_passed": trace[-1] <= CONTINUOUS_GATE})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("factorization", "omission_receipt", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
