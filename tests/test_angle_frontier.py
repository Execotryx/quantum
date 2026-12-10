"""Exercise exact thresholds and evidence identity before ANGLE promotion."""

from dataclasses import replace
from fractions import Fraction

import pytest

from qcompile.io import sha256, write_json
from tools.chem_angle_frontier import (
    FamilyCandidate,
    FrontierEntry,
    build_frontiers,
    family_charge,
    measured_family,
)

DIGEST = "a" * 64
TASKS = ("invsqrt", "dfthcsos", "dqi")


def test_frontier_separates_reserve_source_and_role():
    references = dict.fromkeys(TASKS, 35)
    rows = tuple(
        FrontierEntry(task, DIGEST, 1, "official_component", "development", DIGEST, DIGEST) for task in TASKS
    )
    fit = build_frontiers(references, rows)["exploratory"][0]
    assert fit["threshold_met"] and not fit["reserve_met"] and not fit["source_eligible"]
    near = replace(rows[0], cost="100000000000000000001/100000000000000000000")
    misses = build_frontiers(references, (near, *rows[1:]))["exploratory"][0]
    assert not misses["threshold_met"] and Fraction(misses["remaining_reduction"]) > 0
    assert not build_frontiers(references, (replace(rows[0], role="metric"), *rows[1:]))["exploratory"]
    assert not build_frontiers(references, (replace(rows[0], compatibility="b" * 64), *rows[1:]))[
        "exploratory"
    ]
    with pytest.raises(ValueError, match="independent matching build"):
        replace(rows[0], evidence="source_qualified", source_sha256=DIGEST, builds=(DIGEST, DIGEST))


def test_family_shape_width_and_fractional_charges():
    layout = FamilyCandidate(
        DIGEST,
        DIGEST,
        DIGEST,
        (18, 128, 23),
        76,
        7,
        15,
        tuple((f"angle_k_{index}.kmb", DIGEST, 125) for index in range(5)),
    )
    assert layout.legal_addresses == 2380
    resources = {
        "qubits": 478,
        "persistent_qubits": 398,
        "temporary_qubits": 80,
        "angles_qubits": 125,
        "angles_toffoli": 5.75,
        "heuristic_toffoli": 6924,
        "toffoli": 6929.75,
    }
    assert family_charge(layout, resources, "5/2", "13/4") == Fraction(478) * Fraction("6929.75")
    with pytest.raises(ValueError, match="directions"):
        family_charge(layout, resources, 2, 3)
    with pytest.raises(ValueError, match="declared width"):
        replace(layout, members=(("angle_k_0.kmb", DIGEST, 129), *layout.members[1:]))
    with pytest.raises(ValueError, match="every ANGLE slot"):
        replace(layout, members=layout.members[:4])


def test_measured_family_binds_original_members_and_full_coverage(tmp_path):
    factor = tmp_path / "submission.npz"
    factor.write_bytes(b"exact factorization")
    member = tmp_path / "angle_k_0.kmb"
    member.write_bytes(b"exact circuit")
    raw = tmp_path / "official-verification.json"
    write_json(
        raw,
        {
            "status": "PASS",
            "verified_shots": 64 * 8,
            "score": 100,
            "num_circuits": 1,
            "submission_sha256": DIGEST,
        },
    )
    receipt = tmp_path / "family-receipt.json"
    report = {
        "role": "development",
        "status": "PASS",
        "chemistry_observation": 100,
        "backend_inventory_sha256": DIGEST,
        "factorization_sha256": sha256(factor),
        "members": [(member.name, sha256(member), 21)],
        "official_receipt_sha256": sha256(raw),
        "legal_addresses": 8,
        "address_shots": 64 * 8,
        **dict.fromkeys(("paired_visits", "phase_ok", "scratch_ok", "selection_ok", "clean_return"), True),
    }
    write_json(receipt, report)
    digest = sha256(receipt)
    assert measured_family(tmp_path, digest, DIGEST).cost == 100
    for mutation in (
        {"phase_ok": False},
        {"address_shots": 8},
        {"role": "confirmation"},
        {"backend_inventory_sha256": "b" * 64},
    ):
        write_json(receipt, {**report, **mutation}, replace=True)
        with pytest.raises(ValueError, match="Incomplete native"):
            measured_family(tmp_path, sha256(receipt), DIGEST)
    write_json(receipt, report, replace=True)
    member.write_bytes(b"different circuit")
    with pytest.raises(ValueError, match="member changed"):
        measured_family(tmp_path, digest, DIGEST)
