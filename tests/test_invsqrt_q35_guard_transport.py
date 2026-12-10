import numpy as np

from qcompile.invsqrt.scratch import ScratchProof
from tools.invsqrt_q35_guard_transport import encoded_planes, fit_phase, max_classes, pack_planes
from tools.invsqrt_q35_value_independence import unresolved_wires


def test_encoded_intervening_phase_matches_literal_measurement_coordinates() -> None:
    wires = (17, 18, 19, 20, 21, 22, 27, 35)
    values = np.arange(1 << len(wires), dtype=np.uint64)
    words = np.zeros_like(values)
    for column, wire in enumerate(wires):
        words |= ((values >> np.uint64(column)) & np.uint64(1)) << np.uint64(wire)
    physical = pack_planes(words)
    encoded = encoded_planes(physical)

    def diagonal(planes: dict[str, int]) -> int:
        q17, q18, q20, q21, q27 = (planes[f"q{i}"] for i in (17, 18, 20, 21, 27))
        return q18 ^ q21 ^ q27 ^ (q17 & q21) ^ (q21 & q27) ^ (q20 & q21)

    assert diagonal(physical) ^ diagonal(encoded) == encoded["diagonal_delta"]


def test_screen_rejects_missing_degree_and_counts_three_distinct_classes() -> None:
    words = np.arange(8, dtype=np.uint64)
    full = pack_planes(words)
    full["target"] = full["q0"] & full["q1"] & full["q2"]
    labels = ("q0", "q1", "q2")
    assert not fit_phase(labels, 2, full, 0xFF, full, 0xFF, "target")["sample_expression_exists"]
    assert fit_phase(labels, 3, full, 0xFF, full, 0xFF, "target")["full_domain_mismatches"] == 0
    counts = max_classes(np.array([1, 1, 1, 1, 2], dtype=np.uint64),
                         np.array([0, 0, 1, 2, 1], dtype=np.uint64), 2)
    assert counts == {"max_classes_per_key": 3, "keys_requiring_more_than_one_bit": 1,
                      "keys_with_conflicting_classes": 1}


def test_measurement_atom_is_tracked_through_products_and_reversed_guards() -> None:
    proof = ScratchProof(1)
    proof.step(["HMR", "q1", "b0"])
    forward = ["CX", "q0", "q2", "if", "b0"]
    proof.step(forward)
    assert unresolved_wires(proof, ("q0", "q1", "q2"), 1) == ["q2"]
    proof.step(forward)
    assert not unresolved_wires(proof, ("q0", "q1", "q2"), 1)
