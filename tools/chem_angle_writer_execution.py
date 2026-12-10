"""Bind writer review inputs, execution sources, and the aggregate recording budget."""

import argparse
import gzip
import json
import platform
import stat
from hashlib import sha256 as sha_bytes
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from zipfile import ZipFile

import numpy as np

from qcompile.chemistry.padding_completion import array_identity
from qcompile.errors import BlockedError, ValidationError
from qcompile.io import canonical_json, identity, read_json, sha256, write_json
from qcompile.official import validate_backend
from tools.chem_angle_post_review import (
    CHEMISTRY_OBSERVATION,
    CHEMISTRY_OBSERVATION_SHA256,
    directional_budget,
    measured_companions,
    recovered_inputs,
    review_inputs,
    revision,
)
from tools.chem_angle_post_review import (
    source_closure as reviewed_source_closure,
)
from tools.degree35_budget import (
    CURRENT_FREEZE,
    ROOT,
    check_input_paths,
    pinned_inputs,
    trusted_registration,
    unique_object,
    verify_current_freeze,
)

REVIEW_BASE = "bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf"
IMPLEMENTATION_BASE = "ddac86856c92cf0560e6c03219800a93636920be"
REVIEW = Path("docs/evidence/angle-writer-review-20261210")
PLAN = REVIEW / "review-inputs.json"
PLAN_SHA = "c7a35254f79e9a1bb4d59836529506cb8c728e532d05272438e91c5a9eb2014e"
PARENT = Path("docs/evidence/angle-post-review-execution-20261210")
PARENT_TABLE = PARENT / "post-review-table-final.json"
PARENT_TABLE_SHA = "f13a0774e34eb561d26f02d65b6bfb67e595f752458947b199c85082f533f452"
OUTCOMES = (
    "engineering_done",
    "functional",
    "responsive",
    "net_improvement",
    "budget_admitted",
    "native_verified",
    "source_qualified",
    "release_verified",
)
LANE_TABLES = {"original": "original_padded_npz", "completed": "completed_research_npz"}
TABLE_IDENTITIES = {"original": "before_packet_words", "completed": "after_packet_words"}
TABLE_ROLES = {*LANE_TABLES.values(), "completed_official_npz"}
NATIVE_ROLES = {"backend_config", "native_kickmix", "official_circuits", "official_metric"}
FIXTURES = (
    "emission/all-writer-deltas.json",
    "emission/audit_writer.py",
    "emission/writer-emission-results.json",
    "evidence/cheapest-witnesses.json",
    "focused-232/composition/probe_232.py",
    "focused-232/composition/probe_232_executed.py",
    "focused-232/composition/encoded-232-deltas.json",
    "focused-232/composition/composition-232-results.json",
    "focused-232/composition/probe-execution-provenance.json",
    "investigator/check_writer_rank_and_search.py",
    "investigator/rank-and-search-results.json",
    "root/check_projected_ranks.py",
    "root/projected-rank-check.json",
    "root/budget-replay.json",
)
EXECUTION_SCHEMA = "angle-writer-execution-v1"
INTAKE_SCHEMA = "angle-writer-intake-v1"
LIMITS = {
    "members_per_lane": 5,
    "workers": 1,
    "research_schedule_families": 2,
    "block_orders": 2,
    "allocations_per_map": 4,
    "attempts_per_member": 4096,
    "seconds_per_member": 600,
    "campaign_wall_seconds": 5400,
    "worker_memory_bytes": 1 << 30,
    "retained_output_bytes": 64 << 20,
    "reserved_finalization_bytes": 64 << 10,
}


def _verify_review(root: Path) -> tuple[dict, dict, bytes, dict[str, dict]]:
    plan = trusted_registration(root / PLAN, PLAN_SHA)
    if (
        plan["schema"] != "angle-writer-review-planning-inputs-v1"
        or plan["reviewed_commit"] != REVIEW_BASE
        or plan["implementation_commit"] != IMPLEMENTATION_BASE
    ):
        raise ValueError("Unexpected writer review provenance")
    pins = {item["path"]: item["sha256"] for item in [plan["archive"], *plan["readable_copies"]]}
    check_input_paths(root / REVIEW, pins)
    for item in [plan["archive"], *plan["readable_copies"]]:
        path = root / REVIEW / item["path"]
        if path.stat().st_size != item["bytes"] or sha256(path) != item["sha256"]:
            raise ValueError(f"Unexpected writer review input bytes: {item['path']}")
    archive = plan["archive"]
    manifest_bytes = (root / REVIEW / archive["manifest"]).read_bytes()
    manifest = json.loads(manifest_bytes, object_pairs_hook=unique_object)
    if (
        manifest["schema"] != "quantum-writer-review-artifact-manifest-v1"
        or manifest["reviewed_commit"] != REVIEW_BASE
        or len(manifest["files"]) != archive["payload_files"]
    ):
        raise ValueError("Unexpected writer review payload manifest")
    entries = {item["path"]: item for item in manifest["files"]}
    if len(entries) != len(manifest["files"]):
        raise ValueError("Duplicate writer review payload paths")
    return plan, archive, manifest_bytes, entries


def audit_intake(root: Path, extraction: Path, *, verify_only: bool = False) -> dict:
    """Verify every archived payload and only extract the named regression inputs."""
    plan, archive, manifest_bytes, entries = _verify_review(root)
    selected = {name: entries[name]["sha256"] for name in FIXTURES}
    check_input_paths(extraction, {name: row["sha256"] for name, row in entries.items()})
    prefix = archive["prefix"]
    retained = {}
    with ZipFile(root / REVIEW / archive["path"]) as source:
        infos = source.infolist()
        names = {item.filename for item in infos}
        manifest_name = prefix + "MANIFEST.json"
        if len(infos) != len(names) or names != {manifest_name, *(prefix + name for name in entries)}:
            raise ValueError("Writer audit archive differs from its manifest")
        if source.read(manifest_name) != manifest_bytes:
            raise ValueError("Embedded writer audit manifest differs")
        for item in infos:
            mode = stat.S_IFMT(item.external_attr >> 16)
            if item.is_dir() or mode not in (0, stat.S_IFREG) or item.flag_bits & 1:
                raise ValueError("Writer audit contains a special, linked, or encrypted entry")
            if item.filename == manifest_name:
                continue
            name = item.filename.removeprefix(prefix)
            row = entries[name]
            payload = source.read(item)
            if len(payload) != row["bytes"] or sha_bytes(payload).hexdigest() != row["sha256"]:
                raise ValueError(f"Unexpected writer audit payload bytes: {name}")
            if name in selected:
                retained[name] = payload

    for item in plan["readable_copies"]:
        archived = item["source_relative_path"]
        original = (
            sha_bytes(manifest_bytes).hexdigest()
            if archived == "MANIFEST.json"
            else entries[archived]["sha256"]
        )
        if original != item["sha256"]:
            raise ValueError(f"Readable writer review differs from the original: {item['path']}")
    if not verify_only:
        for name, data in retained.items():
            path = extraction / name
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(data)
    pinned_inputs(extraction, selected)
    return {
        "schema": INTAKE_SCHEMA,
        "reviewed_commit": REVIEW_BASE,
        "review_inputs_sha256": PLAN_SHA,
        "archive_sha256": archive["sha256"],
        "manifest_sha256": sha_bytes(manifest_bytes).hexdigest(),
        "verified_payloads": len(entries),
        "verified_readable_copies": len(plan["readable_copies"]),
        "selected_fixtures": selected,
        "fixture_location": str(extraction.resolve()),
        "scope": "verified_review_artifacts_only",
    }


def source_closure(root: Path) -> dict[str, str]:
    """Bind all package and tool modules plus shipped execution configuration."""
    pins = reviewed_source_closure(root)
    for directory in ("src/qcompile", "tools", "configs", "contracts"):
        for path in (root / directory).rglob("*.json"):
            if not path.name.endswith(".local.json"):
                pins[path.relative_to(root).as_posix()] = sha256(path)
    check_input_paths(root, pins)
    return dict(sorted(pins.items()))


def _parent_inputs(root: Path) -> dict[str, str]:
    evidence = [
        PARENT_TABLE,
        PARENT / "post-review-native-comparison.json",
        PARENT / "common-slot0/original.json",
        PARENT / "common-slot0/completed.json",
    ]
    for lane in LANE_TABLES:
        recovery = PARENT / f"recovery-{lane}-folded-compact"
        evidence.extend(recovery / f"slot-{slot}.json.gz" for slot in range(5))
        evidence.append(recovery / "result.json")
    pins = {item.as_posix(): sha256(root / item) for item in evidence}
    check_input_paths(root, pins)
    return pins


def _inventory(root: Path, asset_root: Path, fixture_root: Path) -> dict:
    # Preserve the original repository-relative locators even when their bytes are recovered elsewhere.
    records = recovered_inputs(root, asset_root)
    availability = {role: row for role, row in records.items() if role in TABLE_ROLES | NATIVE_ROLES}
    parent = trusted_registration(root / PARENT_TABLE, PARENT_TABLE_SHA)
    reviewed_maps = read_json(fixture_root / "focused-232/composition/composition-232-results.json")
    lanes = {}
    for lane, role in LANE_TABLES.items():
        expected = parent[TABLE_IDENTITIES[lane]]
        reconstructed = reviewed_maps["lanes"][lane]["reconstructed_angle_words"]
        if reconstructed != expected:
            raise ValueError(f"Reviewed reconstructed array differs from the pinned {lane} table")
        actual = None
        row = availability[role]
        if row["outcome"] == "recovered_exact":
            with np.load(asset_root / row["original_repository_path"], allow_pickle=False) as data:
                actual = array_identity(np.asarray(data["angle_words"], dtype=np.int64))
            if actual != expected:
                raise ValueError(f"Recovered {lane} container differs from the bound word array")
        lanes[lane] = {
            "role": role,
            "reviewed_reconstructed_words": reconstructed,
            "recovered_npz_words": actual,
        }

    decoded_blockers = sorted(
        role for role in TABLE_ROLES if availability[role]["outcome"] != "recovered_exact"
    )
    native_blockers = [
        *decoded_blockers,
        *sorted(role for role in NATIVE_ROLES if availability[role]["outcome"] != "recovered_exact"),
    ]
    backend = None
    if all(availability[role]["outcome"] == "recovered_exact" for role in NATIVE_ROLES):
        backend_path = asset_root / availability["backend_config"]["original_repository_path"]
        settings = read_json(backend_path)
        try:
            validate_backend(settings)
        except (OSError, BlockedError, ValidationError):
            native_blockers.append("official_backend_inventory")
        else:
            backend = {
                "configuration_sha256": sha256(backend_path),
                "kickmix_files": settings["kickmix_files"],
                "verifiers_files": settings["verifiers_files"],
                "metric_sha256": settings["metric_sha256"],
            }
    if platform.system() != "Linux" or platform.python_version_tuple()[:2] != ("3", "13"):
        native_blockers.append("linux_python_3_13")
    return {
        "asset_location": str(asset_root.resolve()),
        "assets": availability,
        "angle_lanes": lanes,
        "backend": backend,
        "stage_blockers": {
            "portable": [],
            "decoded": decoded_blockers,
            "native": native_blockers,
            "source": ["qualified_companions_and_independent_builds"],
            "release": ["qualified_source_and_paired_full_verification"],
        },
    }


def _held_budget(root: Path, exact_cap: str) -> dict:
    original = review_inputs(root)["held_economics"]
    chemistry = trusted_registration(root / CHEMISTRY_OBSERVATION, CHEMISTRY_OBSERVATION_SHA256)
    if (
        chemistry["status"] != "PASS"
        or chemistry["verified_shots"] != 152_320
        or chemistry["resources"]["qubits"] != original["whole_task_Q"]
        or chemistry["resources"]["heuristic_toffoli"] != original["fixed_non_ANGLE_T"]
    ):
        raise ValueError("Historical B128 chemistry observation differs from the held model")
    companions = measured_companions(root)
    baseline = verify_current_freeze(root, root / CURRENT_FREEZE.relative_to(ROOT), verify_runtime=False)
    budget = directional_budget(
        baseline["baseline_costs"],
        {task: observation["cost"] for task, observation in companions.items()},
        original["whole_task_Q"],
        chemistry["metrics"]["lambda_eff"],
        original["fixed_non_ANGLE_T"],
        0,
        0,
    )
    if budget["sum_cap"] != exact_cap or exact_cap != original["directional_sum_cap_exact"]:
        raise ValueError("Replayed prices differ from the bound exact held sum")
    return {
        "calculation": "portable_receipt_replay",
        "sum_cap": budget["sum_cap"],
        "reserve_sum_cap": budget["reserve_sum_cap"],
        "whole_task_width": budget["whole_task_width"],
        "normalization": budget["normalization"],
        "fixed_non_angle_charge": budget["fixed_non_angle_charge"],
        "companions": companions,
        "baseline_registration_sha256": baseline["registration_sha256"],
        "chemistry_observation_sha256": CHEMISTRY_OBSERVATION_SHA256,
    }


def freeze_execution(
    root: Path,
    intake: Path,
    intake_sha: str,
    *,
    fixture_root: Path,
    asset_root: Path,
    methods: dict,
) -> dict:
    """Register a successor execution without promoting historical diagnostics."""
    if not methods:
        raise ValueError("Execution methods and allocation policy must be explicit")
    intake_record = trusted_registration(intake, intake_sha)
    if intake_record != audit_intake(root, fixture_root, verify_only=True):
        raise ValueError("Intake differs from the verified review and fixtures")
    if revision(root, "merge-base", REVIEW_BASE, "HEAD") != REVIEW_BASE:
        raise ValueError("Execution does not descend from the reviewed source")
    sources = source_closure(root)
    return {
        "schema": EXECUTION_SCHEMA,
        "reviewed_commit": REVIEW_BASE,
        "previous_implementation_commit": IMPLEMENTATION_BASE,
        "execution_commit": revision(root, "rev-parse", "HEAD"),
        "reviewed_to_execution_changes": revision(
            root, "diff", "--name-status", REVIEW_BASE, "HEAD"
        ).splitlines(),
        "execution_checkout": {
            "branch": revision(root, "rev-parse", "--abbrev-ref", "HEAD"),
            "working_tree": revision(root, "status", "--short"),
        },
        "intake": {"path": str(intake.resolve()), "sha256": intake_sha},
        "source_files": sources,
        "source_closure_sha256": identity(sources),
        "parent_inputs": _parent_inputs(root),
        **_inventory(root, asset_root, fixture_root),
        "held_budget": _held_budget(root, read_json(root / PLAN)["held_combined_allowance_exact"]),
        "environment": {"platform": platform.platform(), "python": platform.python_version()},
        "limits": {**LIMITS, "lanes": list(LANE_TABLES)},
        "methods": methods,
        "outcomes": dict.fromkeys(OUTCOMES, False),
        "corrects": ["implement-angle-post-review-findings:2.5", "implement-angle-post-review-findings:8.1"],
    }


def verify_execution(
    root: Path,
    plan_path: Path,
    expected_sha: str,
    *,
    fixture_root: Path,
    asset_root: Path,
    stage: str = "portable",
) -> dict:
    """Verify exact execution identity and the prerequisites for the selected stage."""
    plan = trusted_registration(plan_path, expected_sha)
    if (
        plan.get("schema") != EXECUTION_SCHEMA
        or stage not in {"portable", "decoded", "native"}
        or plan["reviewed_commit"] != REVIEW_BASE
    ):
        raise ValueError("Unsupported writer execution registration or stage")
    sources = source_closure(root)
    if sources != plan["source_files"] or identity(sources) != plan["source_closure_sha256"]:
        raise ValueError("Writer source, constant, or dependency closure changed")
    if revision(root, "rev-parse", "HEAD") != plan["execution_commit"]:
        raise ValueError("Writer execution revision changed")
    if plan.get("outcomes") != dict.fromkeys(OUTCOMES, False):
        raise ValueError("Writer registration cannot promote experiment outcomes")
    intake = plan["intake"]
    intake_record = trusted_registration(Path(intake["path"]), intake["sha256"])
    if intake_record != audit_intake(root, fixture_root, verify_only=True):
        raise ValueError("Writer intake or fixture identities changed")
    if _parent_inputs(root) != plan["parent_inputs"]:
        raise ValueError("Parent writer inputs changed")
    if plan["limits"] != {**LIMITS, "lanes": list(LANE_TABLES)}:
        raise ValueError("Writer execution limits changed")
    if _held_budget(root, read_json(root / PLAN)["held_combined_allowance_exact"]) != plan["held_budget"]:
        raise ValueError("Held writer pricing evidence changed")
    inventory = _inventory(root, asset_root, fixture_root)
    if inventory != {key: plan[key] for key in inventory}:
        raise ValueError("Writer assets or their explicit locators changed")
    if blockers := inventory["stage_blockers"][stage]:
        raise BlockedError(f"Writer {stage} stage blocked by {', '.join(blockers)}")
    return plan


FOLLOWUP_REVIEWED = "03de09aed31f3dd36a59a452f921d82a1eafb1b1"
FOLLOWUP_REVIEW = Path("docs/evidence/angle-writer-followup-review-20261211")
FOLLOWUP_INPUT_SHA = "51fc36c0dd9b81a325e2c26f02761138d91ae65280621320a925c983116cc42a"
FOLLOWUP_CAMPAIGN = Path("docs/evidence/angle-writer-block-20261211/campaign.zip")
FOLLOWUP_MANIFEST_SHA = "89f6ad7b4e5865257e157e7c8d0b8f74e68ee847f837c98c86394a4f55e4e274"
FOLLOWUP_SCHEMA = "angle-writer-followup-execution-v1"
FOLLOWUP_LIMITS = {
    key: LIMITS[key]
    for key in (
        "workers",
        "seconds_per_member",
        "campaign_wall_seconds",
        "worker_memory_bytes",
        "retained_output_bytes",
        "reserved_finalization_bytes",
    )
} | {"attempts_per_member": 256}
FOLLOWUP_OUTCOMES = (
    "engineering_done",
    "portable_functional",
    "cost_response",
    "recovered_coordinate_advantage",
    "strongest_control_improvement",
    "budget_admitted",
    "native_verified",
    "source_qualified",
    "release_verified",
)


def _verified_payloads(
    source: Path,
    entries: dict[str, dict],
    embedded: tuple[str, bytes] | None = None,
) -> None:
    expected = set(entries)
    if embedded is not None:
        expected.add(embedded[0])
    check_input_paths(source.parent, {name: row["sha256"] for name, row in entries.items()})
    with ZipFile(source) as archive:
        members = archive.infolist()
        if len(members) != len(expected) or {member.filename for member in members} != expected:
            raise ValueError(f"Payload inventory differs from manifest: {source.name}")
        for member in members:
            mode = stat.S_IFMT(member.external_attr >> 16)
            if member.is_dir() or mode not in (0, stat.S_IFREG) or member.flag_bits & 1:
                raise ValueError(f"Archive payload must be an unencrypted regular file: {member.filename}")
            if embedded is not None and member.filename == embedded[0]:
                if member.file_size != len(embedded[1]) or archive.read(member) != embedded[1]:
                    raise ValueError(f"Embedded manifest differs: {source.name}")
                continue
            row = entries[member.filename]
            if (
                member.file_size != row["bytes"]
                or sha_bytes(archive.read(member)).hexdigest() != row["sha256"]
            ):
                raise ValueError(f"Payload bytes differ: {member.filename}")


def verified_followup_inputs(root: Path) -> dict:
    """Verify both review ZIPs, original readable copies, and the complete primary campaign."""
    directory = root / FOLLOWUP_REVIEW
    plan = trusted_registration(directory / "review-inputs.json", FOLLOWUP_INPUT_SHA)
    if plan["reviewed_commit"] != FOLLOWUP_REVIEWED:
        raise ValueError("Unexpected follow-up review provenance")
    rows = [*plan["readable_copies"], *plan["archives"]]
    pinned_inputs(directory, {row["path"]: row["sha256"] for row in rows})
    for row in rows:
        if (directory / row["path"]).stat().st_size != row["bytes"]:
            raise ValueError(f"Unexpected follow-up input length: {row['path']}")

    payloads: dict[str, str] = {}
    source_digests: dict[str, str] = {}
    for row in plan["archives"]:
        manifest_bytes = (directory / row["manifest"]).read_bytes()
        manifest = json.loads(manifest_bytes, object_pairs_hook=unique_object)
        entries = {row["prefix"] + item["path"]: item for item in manifest["files"]}
        if (
            manifest["repository_head"] != FOLLOWUP_REVIEWED
            or manifest["payload_count"] != row["payload_files"]
            or len(entries) != len(manifest["files"])
            or len(entries) != row["payload_files"]
            or set(entries) & set(payloads)
        ):
            raise ValueError("Unexpected follow-up audit manifest inventory")
        name = row["prefix"] + row["internal_manifest"]
        _verified_payloads(directory / row["path"], entries, (name, manifest_bytes))
        payloads.update({name: item["sha256"] for name, item in entries.items()})
        source_digests[name] = sha_bytes(manifest_bytes).hexdigest()

    sources = payloads | source_digests
    for row in plan["readable_copies"]:
        # The independent plan review is shipped and pinned separately from the scientific payloads.
        if row["transformation"] == "none; exact source bytes" and row["path"] != "astra-plan-review.md":
            name = row["source_relative_path"]
            if sources.get(name) != row["sha256"]:
                raise ValueError(f"Readable review copy differs from its source: {row['path']}")

    primary = plan["primary_inputs"][0]
    if primary["path"] != FOLLOWUP_CAMPAIGN.as_posix() or primary["repository_commit"] != FOLLOWUP_REVIEWED:
        raise ValueError("Unexpected follow-up campaign provenance")
    pinned_inputs(root, {primary["path"]: primary["sha256"]})
    campaign_manifest = trusted_registration(
        root / FOLLOWUP_CAMPAIGN.with_name("campaign-manifest.json"),
        FOLLOWUP_MANIFEST_SHA,
    )
    _verified_payloads(root / FOLLOWUP_CAMPAIGN, campaign_manifest)
    return {
        "schema": "angle-writer-followup-intake-v1",
        "reviewed_commit": FOLLOWUP_REVIEWED,
        "intake_sha256": FOLLOWUP_INPUT_SHA,
        "campaign": {
            "path": primary["path"],
            "sha256": primary["sha256"],
            "manifest_sha256": FOLLOWUP_MANIFEST_SHA,
            "verified_payloads": len(campaign_manifest),
        },
        "payloads": payloads,
        "numerical_contracts": plan["numerical_contracts"],
        "held_allowance": plan["held_combined_allowance_exact"],
    }


def extract_followup_fixtures(root: Path, destination: Path, members: tuple[str, ...]) -> dict[str, str]:
    """Extract explicitly selected, verified payloads without replacing existing bytes."""
    intake = verified_followup_inputs(root)
    pins = {name: intake["payloads"][name] for name in members}
    if len(pins) != len(members):
        raise ValueError("Duplicate requested follow-up fixtures")
    check_input_paths(destination, pins)
    directory = root / FOLLOWUP_REVIEW
    plan = trusted_registration(directory / "review-inputs.json", FOLLOWUP_INPUT_SHA)
    for row in plan["archives"]:
        with ZipFile(directory / row["path"]) as archive:
            for name in (name for name in pins if name.startswith(row["prefix"])):
                data = archive.read(name)
                if sha_bytes(data).hexdigest() != pins[name]:
                    raise ValueError(f"Follow-up fixture changed during extraction: {name}")
                path = destination / name
                if not path.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as stream:
                        stream.write(data)
    pinned_inputs(destination, pins)
    return pins


def freeze_followup(root: Path, fixture_root: Path, asset_root: Path) -> dict:
    """Bind the actual working source closure and assets to a finite reproduction."""
    intake = verified_followup_inputs(root)
    if revision(root, "merge-base", FOLLOWUP_REVIEWED, "HEAD") != FOLLOWUP_REVIEWED:
        raise ValueError("Follow-up execution does not descend from the reviewed implementation")
    sources = source_closure(root)
    return {
        "schema": FOLLOWUP_SCHEMA,
        "review": intake,
        "source": {
            "head": revision(root, "rev-parse", "HEAD"),
            "working_tree": revision(root, "status", "--short"),
            "files": sources,
            "closure_sha256": identity(sources),
        },
        "parent_inputs": _parent_inputs(root),
        "predecessor_fixtures": audit_intake(root, fixture_root, verify_only=True),
        **_inventory(root, asset_root, fixture_root),
        "held_budget": _held_budget(root, intake["held_allowance"]),
        "limits": FOLLOWUP_LIMITS,
        "policy": "finite frozen attribution, dictionary and structural certificates",
        "environment": {"system": platform.system(), "python": platform.python_version()},
        "outcomes": dict.fromkeys(FOLLOWUP_OUTCOMES, False),
    }


def verify_followup(root: Path, path: Path, digest: str, fixture_root: Path, asset_root: Path) -> dict:
    registered = trusted_registration(path, digest)
    replay = freeze_followup(root, fixture_root, asset_root)
    if registered != replay:
        changed = sorted(
            key for key in registered.keys() | replay.keys() if registered.get(key) != replay.get(key)
        )
        raise ValueError(f"Follow-up execution inputs changed: {', '.join(changed)}")
    return registered


class CampaignOutput:
    """The one retained-output allowance shared by all campaign lanes and slots."""

    FINAL = "final.json"

    def __init__(
        self,
        root: Path,
        *,
        limit: int = LIMITS["retained_output_bytes"],
        final_reserve: int = LIMITS["reserved_finalization_bytes"],
    ) -> None:
        if not 1024 <= final_reserve < limit:
            raise ValueError("Output cap must reserve enough space for terminal metadata")
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=False)
        self.limit = limit
        self.final_reserve = final_reserve
        self.retained_bytes = 0
        self.file_count = 0
        self.attempts: dict[str, int] = {}
        self.unretained_attempts: dict[str, int] = {}
        self.stop_reason: str | None = None
        self.finalized = False

    def _commit(self, path: Path, payload: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(payload)
                stream.close()
                temporary.replace(path)
            finally:
                stream.close()
                temporary.unlink(missing_ok=True)
        self.retained_bytes += len(payload)
        self.file_count += 1

    def write_bytes(
        self,
        relative: str,
        payload: bytes,
        *,
        lane: str | None = None,
        member: int | None = None,
        attempts: int = 0,
    ) -> bool:
        """Reserve the actual encoded size before committing one complete result."""
        if self.finalized:
            raise RuntimeError("Writer campaign already finalized")
        if relative == self.FINAL:
            raise ValueError("Terminal metadata has its own output reservation")
        check_input_paths(self.root, {relative: "0" * 64})
        path = self.root / relative
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"Writer campaign file already exists: {relative}")
        if type(attempts) is not int or attempts < 0:
            raise ValueError("Attempt count must be a nonnegative integer")
        if (attempts or lane is not None or member is not None) and (
            lane not in LANE_TABLES or type(member) is not int or not 0 <= member < LIMITS["members_per_lane"]
        ):
            raise ValueError("Attempt coverage must identify a registered lane and member")
        if self.stop_reason is not None:
            return False
        key = f"{lane}/{member}"
        covered = self.attempts.get(key, 0) + attempts
        if covered > LIMITS["attempts_per_member"]:
            raise ValueError("A writer member exceeds the registered proposal count")
        if len(payload) + self.retained_bytes + self.final_reserve > self.limit:
            self.stop_reason = "recording_limit"
            if attempts:
                self.unretained_attempts[key] = attempts
            return False
        self._commit(path, payload)
        if attempts:
            self.attempts[key] = covered
        return True

    def write_json(
        self,
        relative: str,
        record: Any,
        *,
        compressed: bool = False,
        lane: str | None = None,
        member: int | None = None,
        attempts: int = 0,
    ) -> bool:
        payload = canonical_json(record)
        if compressed:
            payload = gzip.compress(payload, mtime=0)
        return self.write_bytes(relative, payload, lane=lane, member=member, attempts=attempts)

    def finish(self, record: dict) -> dict:
        if self.finalized:
            raise RuntimeError("Writer campaign already finalized")
        # Include the terminal file's own byte length and keep the accounting exact.
        result = {
            **record,
            "recording": {
                "limit": self.limit,
                "final_reserve": self.final_reserve,
                "bytes": self.retained_bytes,
                "files": self.file_count + 1,
                "retained_attempts_by_member": self.attempts,
                "unretained_attempts_by_member": self.unretained_attempts,
            },
        }
        if self.stop_reason is not None:
            result.update(outcome="budget_limited", stop_reason=self.stop_reason)
        payload = self._terminal_bytes(result)
        if len(payload) > self.final_reserve:
            self.stop_reason = "recording_limit"
            result = {
                "outcome": "budget_limited",
                "stop_reason": self.stop_reason,
                "oversized_closeout": True,
                "recording": result["recording"],
            }
            payload = self._terminal_bytes(result)
        self._commit(self.root / self.FINAL, payload)
        self.finalized = True
        return result

    def _terminal_bytes(self, result: dict) -> bytes:
        while True:
            payload = canonical_json(result)
            size = self.retained_bytes + len(payload)
            if result["recording"]["bytes"] == size:
                return payload
            result["recording"]["bytes"] = size


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    intake = commands.add_parser("intake")
    intake.add_argument("fixture_root", type=Path)
    intake.add_argument("output", type=Path)
    freeze = commands.add_parser("freeze")
    freeze.add_argument("intake", type=Path)
    freeze.add_argument("intake_sha")
    freeze.add_argument("methods", type=Path)
    freeze.add_argument("output", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("registration", type=Path)
    verify.add_argument("registration_sha")
    verify.add_argument("--stage", choices=("portable", "decoded", "native"), default="portable")
    for command in (freeze, verify):
        command.add_argument("--fixture-root", required=True, type=Path)
        command.add_argument("--asset-root", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "intake":
        record = audit_intake(ROOT, args.fixture_root)
        write_json(args.output, record)
    elif args.command == "freeze":
        record = freeze_execution(
            ROOT,
            args.intake,
            args.intake_sha,
            fixture_root=args.fixture_root,
            asset_root=args.asset_root,
            methods=read_json(args.methods),
        )
        write_json(args.output, record)
    else:
        verify_execution(
            ROOT,
            args.registration,
            args.registration_sha,
            fixture_root=args.fixture_root,
            asset_root=args.asset_root,
            stage=args.stage,
        )


if __name__ == "__main__":
    main()
