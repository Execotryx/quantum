"""Measure a frozen comparison archive through the full official verifier."""

import argparse
from pathlib import Path

from hybrid_preflight import preflight

from qcompile.artifacts import manifest
from qcompile.component_confirmations import candidate_coverage, has_full_hybrid_coverage
from qcompile.contract import load_contract
from qcompile.io import read_json, sha256, write_json
from qcompile.official import verify_candidate
from qcompile.reference.scoring import aggregate


def retry_link(receipt: Path, attempt: dict[str, object]) -> dict[str, str]:
    digest = sha256(receipt)
    previous = read_json(receipt)
    serialization = previous.get("serialization", {})
    members = attempt["members"]
    if (
        sha256(receipt) != digest
        or previous.get("kind") != "execution_preflight"
        or previous.get("schema_version") != 1
        or previous.get("status") != "failed"
        or previous.get("stage") != "native_angle_serialization"
        or serialization.get("requested") is not True
        or serialization.get("completed") is not False
        or not isinstance(members, dict)
        or serialization.get("member") not in members
        or serialization.get("member_sha256") != members[serialization["member"]]
        or previous.get("development_attempt") != attempt
        or previous.get("archive_sha256") != attempt["archive_sha256"]
        or previous.get("backend_sha256") != attempt["backend_sha256"]
    ):
        raise ValueError("A storage retry needs the original failed receipt and unchanged development inputs")
    return {"path": str(receipt.resolve()), "sha256": digest}


def measure(
    registration: Path, archive: Path, backend_path: Path, output: Path, *, retry_of: Path | None = None,
) -> None:
    registration_hash = sha256(registration)
    record = read_json(registration)
    backend = read_json(backend_path)
    expected = record["public_comparison"]
    if (
        sha256(registration) != registration_hash
        or sha256(archive) != expected["archive_sha256"]
        or backend["metric_sha256"] != record["metric_sha256"]
    ):
        raise ValueError("Comparison archive or verifier differs from the registration")
    contract = load_contract(Path("contracts/contract.json"))
    contract.require_ready(Path.cwd())
    attempt = {
        "role": "development",
        "registration_sha256": registration_hash,
        "archive_sha256": expected["archive_sha256"],
        "members": expected["member_sha256"],
        "development_salt": record["development_salt"],
        "backend_sha256": sha256(backend_path),
        "contract_sha256": contract.hash,
        "source_sha256": {
            "comparison": sha256(Path(__file__)),
            "preflight": sha256(Path(__file__).with_name("hybrid_preflight.py")),
        },
    }
    link = retry_link(retry_of, attempt) if retry_of is not None else None
    preflight(archive, backend_path, output, check_serialization=True, development_attempt=attempt, retry_of=link)
    members = manifest(output / "extracted", origin="retained_reference", provenance="Versioned public comparison")
    if {name: item["sha256"] for name, item in members.items()} != expected["member_sha256"]:
        raise ValueError("Comparison member hashes differ from the registration")
    report = verify_candidate(
        members, contract, "full",
        {"role": "official_local", "salt": record["development_salt"], "distribution": "public portfolio comparison"},
        {**backend, "project_root": str(Path.cwd())}, output / "verification", verification_profile="candidate-v1",
    )
    complete = has_full_hybrid_coverage(report, candidate_coverage(members))
    if report["status"] != "passed" or not report["complete"] or not complete:
        raise ValueError("Comparison did not complete full verification")
    costs = report["official_results"]["costs"]
    write_json(output / "comparison.json", {
        "kind": "full_reference_comparison",
        "registration_sha256": registration_hash,
        "verification_sha256": sha256(output / "verification/verification.json"),
        "archive_sha256": expected["archive_sha256"],
        "costs": costs,
        "aggregate": aggregate(record["baseline_costs"], costs),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("registration", "archive", "backend_path", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--retry-of", type=Path, help="link the original failed native-serialization preflight receipt")
    measure(**vars(parser.parse_args()))
