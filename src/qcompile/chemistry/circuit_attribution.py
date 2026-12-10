"""Validate ANGLE circuit attribution against the pinned source catalog."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from qcompile.io import sha256
from qcompile.portfolio import is_digest

ROLES = {"method_adapted", "code_adapted", "research_tool_used", "comparison_only"}


def catalog_index(catalog: dict) -> dict[str, dict]:
    index = {}
    for collection in ("sources", "software"):
        for row in catalog[collection]:
            authors = (
                row.get("authors")
                or row.get("source_authors")
                or [author for names in row.get("source_authors_by_file", {}).values() for author in names]
            )
            if not authors and row.get("citation_source_id") in index:
                authors = index[row["citation_source_id"]]["authors"]
            if (collection == "sources" and not authors) or any(
                not isinstance(name, str) or not name.strip() for name in authors
            ):
                raise ValueError(f"Circuit source lacks authors: {row['id']}")
            if row["id"] in index or not row.get("url"):
                raise ValueError(f"Ambiguous circuit source: {row['id']}")
            index[row["id"]] = {**row, "authors": authors, "kind": collection}
    return index


def validate_sidecar(
    record: dict,
    catalog: dict,
    *,
    circuit_sha256: str,
    catalog_sha256: str,
    root: Path,
) -> None:
    if not is_digest(circuit_sha256) or not is_digest(catalog_sha256):
        raise ValueError("Invalid circuit or catalog SHA-256")
    if (
        record.get("circuit_sha256") != circuit_sha256
        or record.get("source_catalog_sha256") != catalog_sha256
    ):
        raise ValueError("Circuit attribution byte binding changed")
    index = catalog_index(catalog)
    roles = record["sources"]
    if not roles or sorted(roles) != record["source_ids"]:
        raise ValueError("Circuit source IDs do not match classified sources")
    for source, role in roles.items():
        if source not in index or role not in ROLES:
            raise ValueError(f"Unknown source or attribution role: {source}")
        row = index[source]
        if role in {"code_adapted", "research_tool_used"} and row["kind"] != "software":
            raise ValueError(f"Code and tool roles require classified software: {source}")
        if role in {"code_adapted", "research_tool_used"} and not row["authors"]:
            raise ValueError(f"Active software requires source-author attribution: {source}")
        if role == "method_adapted" and row["kind"] != "sources":
            raise ValueError(f"A software artifact requires an explicit use classification: {source}")
    expected_tools = {name for name, role in roles.items() if role == "research_tool_used"}
    if set(record["research_tools"]) != expected_tools:
        raise ValueError("Research tools lack a classified and pinned identity")
    for name, evidence in record["research_tools"].items():
        if evidence.get("revision") != index[name]["revision"] or not all(
            is_digest(evidence.get(key)) for key in ("build_sha256", "patch_sha256")
        ):
            raise ValueError(f"Stale tool revision or build/patch identity: {name}")
    adapted = {name for name, role in roles.items() if role == "code_adapted"}
    if {entry["source_id"] for entry in record["reused_files"]} != adapted:
        raise ValueError("Reused implementation is missing its source classification")
    for entry in record["reused_files"]:
        source = entry["source_id"]
        row = index[source]
        if row.get("spdx") != "Apache-2.0" or entry.get("revision") != row.get("revision"):
            raise ValueError(f"Imported circuit component violates pinned source policy: {source}")
        for field in ("path", "license", "notice"):
            relative = entry.get(field)
            if not isinstance(relative, str):
                raise ValueError(f"Adapted source lacks its license or notice: {source}")
            file = (root / relative).resolve()
            if not file.is_relative_to(root.resolve()) or not file.is_file():
                raise ValueError(f"Missing adapted-code file or notice: {relative}")
        if sha256(root / entry["path"]) != entry.get("sha256"):
            raise ValueError(f"Reused implementation bytes changed: {source}")
    if not record.get("adaptation") or len(record.get("project_commit", "")) != 40:
        raise ValueError("Circuit attribution lacks implementation scope or project revision")


def make_sidecar(
    *,
    circuit_sha256: str,
    catalog_sha256: str,
    project_commit: str,
    sources: Mapping[str, str],
    adaptation: str,
    research_tools: Mapping[str, Any] | None = None,
) -> dict:
    return {
        "schema": "angle-circuit-attribution-v1",
        "circuit_sha256": circuit_sha256,
        "source_catalog_sha256": catalog_sha256,
        "source_ids": sorted(sources),
        "sources": dict(sources),
        "project_commit": project_commit,
        "adaptation": adaptation,
        "reused_files": [],
        "research_tools": dict(research_tools or {}),
    }
