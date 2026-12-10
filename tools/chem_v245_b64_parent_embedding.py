"""Reproduce the v245 decoded control in an exact unsqueezed split."""

import argparse
from math import isclose
from pathlib import Path
from typing import Any

import numpy as np

from qcompile.artifacts import deterministic_npz
from qcompile.io import sha256, write_json
from tools.banked_chemistry import backend
from tools.chem_v245_group_rank import CONTROL
from tools.chem_zero_angle_words import BROT


def split_channels(rows: Any) -> Any:
    first, second = rows[..., :23], rows[..., 23:]
    padded = np.concatenate((second, np.zeros_like(second[..., :1])), axis=-1)
    return np.stack((first, padded), axis=1).reshape(18, *first.shape[1:])


def run(asset: Path, output: Path, checkpoint: Path) -> None:
    if sha256(asset) != CONTROL:
        raise ValueError("Unexpected v245 factorization")
    _, _, _, _, verify = backend()
    with np.load(asset, allow_pickle=False) as data:
        arrays = {key: data[key] for key in data.files}
    words = arrays["angle_words"]
    if arrays["W"].shape != (9, 127, 45) or arrays["H2_I"].shape != (9, 45) or words.shape != (1219, 75):
        raise ValueError("Unexpected parent shape")
    edges = arrays["tree_edges"]
    baseline = verify.evaluate_words(verify.load_inputs(asset), words, edges, BROT)
    split_words = np.repeat(words[76:].reshape(9, 127, 75), 2, axis=0).reshape(-1, 75)
    embedded = {**arrays, "U": np.repeat(arrays["U"], 2, axis=0),
        "W": split_channels(arrays["W"]), "H2_I": split_channels(arrays["H2_I"]),
        "angle_words": np.concatenate((words[:76], split_words), axis=0)}
    decoded = verify.evaluate_words(verify.load_inputs(embedded), embedded["angle_words"], edges, BROT)
    for metric, before in baseline.items():
        after = decoded[metric]
        if (type(before) is bool and before != after) or not isclose(before, after, rel_tol=0.0, abs_tol=1e-10):
            raise ValueError(f"Exact split changed the decoded metric {metric}")
    if not verify.passes_accuracy(decoded):
        raise ValueError("Exact parent embedding failed the decoded accuracy gate")
    deterministic_npz(checkpoint, embedded)
    write_json(output, {"factorization_sha256": CONTROL, "driver_sha256": sha256(Path(__file__)),
        "checkpoint_sha256": sha256(checkpoint), "parent_shape": [9, 127, 45], "embedded_shape": [18, 127, 23],
        "target_shape": [18, 64, 23], "active_channels_per_pair": [23, 22],
        "parent_metrics": baseline, "embedded_metrics": decoded,
        "scope": "exact quantized seed for projector-count continuation with duplicated dictionaries"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("asset", "output", "checkpoint"):
        parser.add_argument(key, type=Path)
    run(**vars(parser.parse_args()))
