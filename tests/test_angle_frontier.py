"""Exercise exact thresholds and evidence identity before ANGLE promotion."""

import os
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from qcompile.errors import BlockedError
from qcompile.io import read_json, sha256, write_json
from tools.chem_angle_frontier import (
    FamilyCandidate,
    FrontierEntry,
    build_frontiers,
    family_charge,
    measured_family,
    qualified_source,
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
        replace(rows[0], evidence="source_qualified", source_sha256=DIGEST, builds=("b" * 64, "c" * 64))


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


def test_measured_family_rejects_fabricated_bytes_even_with_matching_hashes(tmp_path):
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
        "protocol": "angle-native-family-development-v1",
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
    with pytest.raises(ValueError, match="Invalid ANGLE NPZ"):
        measured_family(tmp_path, digest, DIGEST)
    for mutation in (
        {"phase_ok": False},
        {"status": "FAIL"},
        {"role": "confirmation"},
        {"backend_inventory_sha256": "b" * 64},
    ):
        write_json(receipt, {**report, **mutation}, replace=True)
        with pytest.raises(ValueError, match="Incomplete native"):
            measured_family(tmp_path, sha256(receipt), DIGEST)


@pytest.mark.official
def test_actual_pinned_family_reopens_replays_and_rejects_false_summaries(tmp_path):
    family = os.environ.get("QCOMPILE_ANGLE_REAL_FAMILY")
    backend = os.environ.get("QCOMPILE_ANGLE_TEST_BACKEND")
    if family is None or backend is None:
        pytest.skip("This test requires the exact archived B128 family and pinned native backend")
    directory, config = Path(family), Path(backend)
    digest = "e619621af629ed0ba40214835978de919ed6abe7683f2313f855f470561b981a"
    inventory = "132405912244d6232e4ea7fb3c9e941f8cbfbfe8cc51dd49ab3fccb609166237"
    candidate = measured_family(directory, digest, inventory, backend_config=config)
    assert candidate.evidence == "official_component" and candidate.cost == 722966705.0111159
    assert candidate.artifact_sha256 == "947b37c419f7da23f8a24757a9c10c58664e3aa3f2089e0211d97660e234eba7"
    assert len(candidate.member_inventory) == 6

    receipt = read_json(directory / "family-receipt.json")
    official = read_json(directory / "official-verification.json")
    clone = tmp_path / "observation"
    clone.mkdir()
    for artifact in ("submission.npz", *(row[0] for row in receipt["members"])):
        (clone / artifact).symlink_to(directory / artifact)
    raw, summary = clone / "official-verification.json", clone / "family-receipt.json"
    write_json(raw, official)
    original_members = receipt["members"]
    fake_members = [
        [original_members[0][0], original_members[0][1], original_members[0][2] - 1],
        *original_members[1:],
    ]
    write_json(summary, {**receipt, "members": fake_members, "official_receipt_sha256": sha256(raw)})
    with pytest.raises(ValueError, match="Reopened ANGLE artifacts"):
        measured_family(clone, sha256(summary), inventory, backend_config=config)

    write_json(raw, {**official, "submission_sha256": "f" * 64}, replace=True)
    write_json(summary, {**receipt, "official_receipt_sha256": sha256(raw)}, replace=True)
    with pytest.raises(ValueError, match="Reopened ANGLE artifacts"):
        measured_family(clone, sha256(summary), inventory, backend_config=config)

    with pytest.raises(BlockedError, match="Pinned Linux Python 3.13 ANGLE parser"):
        measured_family(clone, sha256(summary), inventory, backend_config=tmp_path / "missing-backend.json")


def test_source_qualification_binds_existing_lineage_and_requires_independent_outputs(tmp_path):
    contents = {
        "invsqrt.kmb": b"identical invsqrt builds",
        "dqi.kmb": b"identical decoder builds",
        "dfthcsos/submission.npz": b"identical factorization builds",
        "dfthcsos/angle_k_0.kmb": b"identical angle builds",
    }
    declarations, refs, inventory = {}, {}, {}
    for task in TASKS:
        files = {name: data for name, data in contents.items() if name.startswith(task)}
        manifest = tmp_path / f"{task}-source.json"
        write_json(manifest, {"task": task})
        builds = []
        for ordinal in range(2):
            sandbox = tmp_path / f"{task}-output-{ordinal}"
            for name, data in files.items():
                artifact = sandbox / name
                artifact.parent.mkdir(parents=True, exist_ok=True)
                artifact.write_bytes(data)
                inventory[name] = sha256(artifact)
            build = tmp_path / f"{task}-build-{ordinal}.json"
            write_json(
                build,
                {
                    "source_sha256": sha256(manifest),
                    "members": {name: inventory[name] for name in files},
                    "build_mode": "clean_source",
                    "outcome": "completed",
                    "invocation_sha256": str(ordinal + 1) * 64,
                    "output_directory": sandbox.name,
                },
            )
            builds.append(build)
        declarations[task] = {"source": manifest.name, "builds": [file.name for file in builds]}
        refs[task] = builds

    lineage = tmp_path / "lineage.json"
    write_json(lineage, declarations)
    proof = tmp_path / "audit.json"
    entry = FrontierEntry(
        "invsqrt", inventory["invsqrt.kmb"], 1, "official_component", "development", DIGEST, DIGEST
    )

    def publish_proof():
        write_json(
            proof,
            {
                "format": "angle-audited-source-builds-v1",
                "outcome": "completed",
                "observation": {
                    "benchmark": "invsqrt",
                    "artifact_sha256": entry.artifact_sha256,
                    "receipt_sha256": DIGEST,
                    "backend_inventory_sha256": DIGEST,
                    "role": "development",
                    "exact_cost": "1",
                },
                "members": inventory,
                "lineage": {"path": lineage.name, "sha256": sha256(lineage)},
                "build_evidence": [{"path": ref.name, "sha256": sha256(ref)} for ref in refs["invsqrt"]],
            },
            replace=proof.is_file(),
        )

    publish_proof()
    eligible = qualified_source(entry, tmp_path, proof, sha256(proof))
    assert eligible.evidence == "source_qualified"
    with pytest.raises(ValueError, match="independent matching build"):
        replace(eligible, cost=2)

    first, second = refs["invsqrt"]
    original = read_json(second)
    write_json(second, {**original, "invocation_sha256": read_json(first)["invocation_sha256"]}, replace=True)
    publish_proof()
    with pytest.raises(ValueError, match="not an independent source build"):
        qualified_source(entry, tmp_path, proof, sha256(proof))

    first_member = tmp_path / read_json(first)["output_directory"] / "invsqrt.kmb"
    second_member = tmp_path / original["output_directory"] / "invsqrt.kmb"
    second_member.unlink()
    second_member.hardlink_to(first_member)
    write_json(second, original, replace=True)
    publish_proof()
    with pytest.raises(ValueError, match="share a physical output file"):
        qualified_source(entry, tmp_path, proof, sha256(proof))
