"""Publish the exact ANGLE submission whose paired portfolio evidence passes audit."""

import argparse
import hashlib
import json
import shutil
import stat
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from qcompile.artifacts import extract_archive
from qcompile.component_confirmations import candidate_coverage
from qcompile.contract import load_contract
from qcompile.io import read_json, sha256
from qcompile.official import METRIC_V10_SHA256, review_backend_pair
from qcompile.portfolio import AT_LEAST_35, is_digest
from tools.degree35_budget import unique_object
from tools.dqi_aggregate_audit import audit

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("metric", "confirmation")
BUNDLE_FILES = {"submission.zip", "registration.json", "structural/preflight.json"} | {
    f"{role}/{name}"
    for role in ROLES
    for name in (
        "preflight.json",
        "decision.json",
        "verification/request.json",
        "verification/verification.json",
    )
}
BASELINE = Path("docs/evidence/v8/v8.0")
ARCHIVE_BYTE_LIMIT = 8 << 30
RECEIPT_BYTE_LIMIT = 8 << 20


def _unpack(bundle: Path, expected_digest: str, destination: Path) -> None:
    with bundle.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected_digest:
            raise ValueError("Certification bundle differs from the trusted SHA-256")
        stream.seek(0)
        with ZipFile(stream) as archive:
            members = archive.infolist()
            if len(members) != len(BUNDLE_FILES) or {item.orig_filename for item in members} != BUNDLE_FILES:
                raise ValueError(
                    "Certification bundle must contain exactly the required archive and receipts"
                )
            for item in members:
                limit = ARCHIVE_BYTE_LIMIT if item.filename == "submission.zip" else RECEIPT_BYTE_LIMIT
                file_type = stat.S_IFMT(item.external_attr >> 16)
                if file_type not in (0, stat.S_IFREG) or item.flag_bits & 1 or item.file_size > limit:
                    raise ValueError(
                        f"Certification bundle member is linked, encrypted, or oversized: {item.filename}"
                    )
            for item in members:
                path = destination / item.filename
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, path.open("xb") as target:
                    shutil.copyfileobj(source, target, 1 << 20)


def _check_registration(record: dict, evidence: Path, root: Path) -> None:
    if record.get("format") != AT_LEAST_35:
        raise ValueError("ANGLE submission requires a portfolio-v5 registration")
    contract = root / "contracts/contract.json"
    baseline = root / BASELINE / "registration.json"
    baseline_report = root / BASELINE / "metric/verification/verification.json"
    baseline_record = read_json(baseline)
    if (
        record.get("metric_sha256") != METRIC_V10_SHA256
        or record.get("contract_sha256") != sha256(contract)
        or record.get("baseline_registration_sha256") != sha256(baseline)
        or record.get("baseline_metric_report_sha256") != sha256(baseline_report)
        or record.get("baseline_costs") != baseline_record["baseline_costs"]
    ):
        raise ValueError("Certification registration differs from the tracked contract, baseline, or metric")
    salts = record.get("salts")
    if (
        not isinstance(salts, dict)
        or set(salts) != set(ROLES)
        or salts["metric"] == salts["confirmation"]
        or any(
            salt in (baseline_record["metric_salt"], baseline_record["confirmation_salt"])
            for salt in salts.values()
        )
    ):
        raise ValueError("Certification requires independent metric and confirmation salts")

    metric, confirmation = (evidence / role / "verification" for role in ROLES)
    metric_report = read_json(metric / "verification.json")
    confirmation_report = read_json(confirmation / "verification.json")
    contract_hash = load_contract(contract).hash
    if any(report.get("contract_hash") != contract_hash for report in (metric_report, confirmation_report)):
        raise ValueError("Certification verifier reports differ from the tracked contract")
    pair = review_backend_pair(
        metric_report, metric / "request.json", confirmation_report, confirmation / "request.json"
    )
    if pair["inventory_sha256"] != record.get("backend_inventory_sha256"):
        raise ValueError("Certification verifier requests differ from the registered backend inventory")


def _require_new_output(output: Path) -> None:
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Submission output already exists: {output}")


def publish(bundle: Path, handoff: Path, output: Path, *, root: Path = ROOT) -> None:
    """Stage two audited delivery files in a new directory."""
    _require_new_output(output)
    request = json.loads(handoff.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if (
        not isinstance(request, dict)
        or set(request) != {"bundle_sha256"}
        or not is_digest(request["bundle_sha256"])
    ):
        raise ValueError("Submission handoff requires exactly one lowercase bundle SHA-256")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".angle-submission-", dir=output.parent) as temp:
        staging = Path(temp)
        evidence = staging / "evidence"
        _unpack(bundle, request["bundle_sha256"], evidence)
        registration = evidence / "registration.json"
        _check_registration(read_json(registration), evidence, root)

        archive = evidence / "submission.zip"
        preflight = evidence / "structural/preflight.json"
        delivery = staging / "delivery"
        certificate = delivery / "certificate.json"
        audit(registration, archive, preflight, evidence, certificate)

        result = read_json(certificate)
        extracted = staging / "extracted"
        members = extract_archive(archive, extracted, max_bytes=ARCHIVE_BYTE_LIMIT)
        if members != result["members"]:
            raise ValueError("Extracted archive members differ from the audited certificate")
        coverage = candidate_coverage(
            {"dfthcsos/submission.npz": {"path": extracted / "dfthcsos/submission.npz"}}
        )
        if coverage != read_json(preflight)["expected_full_coverage"]:
            raise ValueError("Certification coverage differs from the actual archive factorization")

        archive.rename(delivery / "submission.zip")
        _require_new_output(output)
        delivery.rename(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    publish(args.bundle, args.handoff, args.output)


if __name__ == "__main__":
    main()
