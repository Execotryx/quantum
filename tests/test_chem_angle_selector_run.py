"""Coverage for binding a selector capability to its exact pilot source."""

from pathlib import Path

import pytest

from qcompile.io import sha256, write_json
from tools.chem_angle_selector_run import PROOF, SCHEMA, _verified_capability
from tools.chem_angle_successor_contract import POLICY_SHA256


def test_capability_gate_uses_saved_proof_and_source(tmp_path: Path) -> None:
    source = {"execution_source_sha": "a" * 40, "closure_sha256": "b" * 64}
    registration, manifest, final = (
        tmp_path / name
        for name in (
            "registration.json",
            "manifest.json",
            "final.json",
        )
    )
    proof = tmp_path / PROOF
    write_json(registration, {"schema": SCHEMA, "source": source, "policy_sha256": POLICY_SHA256})
    write_json(proof, {"status": "capability_pass", "payload_layers": 94})
    write_json(
        manifest,
        {
            name: {"sha256": sha256(path)}
            for name, path in (("registration.json", registration), (PROOF, proof))
        },
    )
    write_json(
        final,
        {
            "status": "completed",
            "reservation_name": "selector_capability",
            "manifest_sha256": sha256(manifest),
        },
    )

    assert _verified_capability(tmp_path, sha256(final), source)["proof_sha256"] == sha256(proof)
    with pytest.raises(ValueError, match="source and policy"):
        _verified_capability(tmp_path, sha256(final), {**source, "execution_source_sha": "c" * 40})
    write_json(proof, {"status": "capability_pass", "payload_layers": 93}, replace=True)
    with pytest.raises(ValueError, match="trusted digest"):
        _verified_capability(tmp_path, sha256(final), source)
