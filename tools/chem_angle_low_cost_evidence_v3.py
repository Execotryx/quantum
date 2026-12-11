"""Open frozen ANGLE physical inputs and collect the v3 fixed q22 prefixes."""

import gzip
import json
from collections.abc import Callable
from hashlib import sha256 as hash_bytes
from pathlib import Path
from zipfile import ZipFile

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts, replay
from qcompile.chemistry.relative_selector import physical_cut
from qcompile.chemistry.writer_composition import PreparedSlot
from qcompile.io import identity, read_json
from tools.chem_angle_endpoint_budget_intake import prepared_lanes
from tools.chem_angle_low_cost_affine_v3 import V3Cut, expose_affine
from tools.chem_angle_low_cost_contract_v3 import RAW_PINS, SELECTOR_ARCHIVE
from tools.chem_angle_selector_run import _attribution
from tools.chem_angle_selector_successor import (
    PackedCut,
    eliminate,
    goal_system,
    historical_selector,
    realize,
)
from tools.chem_angle_successor_contract import static_body, tape_rows
from tools.chem_angle_writer_execution import ROOT
from tools.degree35_budget import pinned_inputs

SELECTOR = 22


def archived_primary(policy: dict, root: Path = ROOT) -> dict:
    pinned_inputs(root, {SELECTOR_ARCHIVE.as_posix(): RAW_PINS[SELECTOR_ARCHIVE.as_posix()]})
    with ZipFile(root / SELECTOR_ARCHIVE) as archive:
        manifest = json.loads(archive.read("manifest.json"))

        def exact(name: str) -> bytes:
            entry = manifest[name]
            raw = archive.read(name)
            if len(raw) != entry["bytes"] or hash_bytes(raw).hexdigest() != entry["sha256"]:
                raise ValueError(f"Archived selector input changed: {name}")
            return raw

        registered = json.loads(exact("registration.json"))
        if registered["source"]["execution_source_sha"] != policy["selector_execution_sha"]:
            raise ValueError("Archived v2 selector execution identity changed")
        payload = gzip.decompress(exact("construction_search/attempts.jsonl.gz"))
        matches = [
            row for name, row in map(json.loads, payload.splitlines()) if name == policy["primary_cut_record"]
        ]
    if len(matches) != 1 or matches[0]["cut_sha256"] != policy["primary_cut_support_sha256"]:
        raise ValueError("Archived v3 primary cut is missing or changed")
    return matches[0]


def physical_inputs(fixtures: Path, premises_path: Path, root: Path = ROOT) -> tuple[dict, dict]:
    premises = read_json(premises_path)
    pinned_inputs(fixtures, {path: row["sha256"] for path, row in premises["fixture_bindings"].items()})
    lanes = prepared_lanes(fixtures, root=root)
    for lane, members in lanes.items():
        for index, prepared in enumerate(members):
            prepared.check_binding(premises["lanes"][lane][index]["binding"])
    return premises, lanes


def circuit_attribution(source: dict, rows: list, role: str, *, wrapped: bool = False) -> dict:
    record = _attribution(source, identity(rows), wrapped=wrapped)
    record.update(
        adaptation="Project-derived ANGLE v3 directional and target-free quadratic payload synthesis",
        implementation_version="angle-low-cost-payload-v3",
        proof_role=role,
    )
    return record


def initial_q22(prepared: PreparedSlot) -> PackedCut:
    reference = physical_cut(prepared)
    return PackedCut(reference, reference.planes)


def archived_q22_cut(prepared: PreparedSlot, policy: dict, root: Path = ROOT) -> V3Cut:
    initial = initial_q22(prepared)
    pinned = historical_selector(root)
    record = archived_primary(policy, root)
    if pinned.points_sha256 != initial.sha256 or record["gates"] != tape_rows(pinned.events):
        raise ValueError("Original q22 no longer belongs to its exact archived physical cut")
    planes = tuple(replay(pinned.events, list(initial.planes), initial.ones))
    cut = PackedCut(initial.reference, planes)
    if cut.sha256 != record["cut_sha256"] or cut.rank != policy["economics"]["post_selector_rank"]:
        raise ValueError("Original post-selector support or remaining rank changed")
    return V3Cut.from_packed(cut)


def collect_prefix(
    prepared: PreparedSlot,
    policy: dict,
    source: dict,
    slot: int,
    *,
    lane: str = "original",
    count_elimination: Callable[[], None] | None = None,
) -> dict:
    initial = initial_q22(prepared)
    matrix = goal_system(initial, SELECTOR, 1)
    if count_elimination is not None:
        count_elimination()
    solution = eliminate(matrix, variants=False)
    record = {
        "schema": "angle-v3-fixed-q22-prefix",
        "lane": lane,
        "slot": slot,
        "preparation": prepared.binding(),
        "matrix": matrix.record(),
        "elimination": solution.record(),
    }
    if solution.particular is None:
        return {**record, "status": "exact_prefix_inconsistent"}
    component = realize(initial, matrix, solution.particular, ())
    if lane == "original" and slot == 0:
        pin = historical_selector(ROOT)
        archived = archived_primary(policy)
        if (
            matrix.matrix.sha256 != pin.legacy_matrix_sha256
            or solution.particular != pin.coefficients
            or component.events != pin.events
            or component.cut.sha256 != archived["cut_sha256"]
            or component.counts["charged"] != policy["economics"]["retained_selector_charge"]
        ):
            raise ValueError("Original fixed q22 failed exact historical reproduction")
        record["historical_selector"] = pin.record()
    current = V3Cut.from_packed(component.cut)
    if count_elimination is not None:
        current = current.tracked(count_elimination)
    closed, affine, closure = expose_affine(current)
    events = (*component.events, *affine)
    rows = tape_rows(events)
    return {
        **record,
        "status": "collected",
        "component": component.record(),
        "q22_event_count": len(component.events),
        "affine_closure": closure,
        "events": rows,
        "cut": closed.record(),
        "counts": gate_counts(events),
        "attribution": circuit_attribution(source, rows, "fixed_selector_prefix"),
    }


def reopen_prefix(
    prepared: PreparedSlot,
    policy: dict,
    source: dict,
    record: dict,
    *,
    recompute: bool = True,
    count_elimination: Callable[[], None] | None = None,
) -> tuple[V3Cut, tuple[GateEvent, ...], dict]:
    if record["status"] != "collected":
        raise ValueError("Fixed prefix did not produce an exact component")
    slot, lane = record["slot"], record["lane"]
    prepared.check_binding(record["preparation"])
    initial = initial_q22(prepared)
    rows = static_body(record["events"])
    cutoff = record["q22_event_count"]
    if type(cutoff) is not int or not 0 <= cutoff <= len(rows):
        raise ValueError("Fixed q22 component boundary is outside its saved tape")
    middle = PackedCut(initial.reference, tuple(replay(rows[:cutoff], list(initial.planes), initial.ones)))
    if middle.wire_difference(SELECTOR) != middle.reference.pair_mask or any(
        plane != initial.planes[wire] for wire, plane in enumerate(middle.planes) if wire != SELECTOR
    ):
        raise ValueError("Fixed q22 tape did not restore all non-target controls")
    middle_cut = V3Cut.from_packed(middle)
    if count_elimination is not None:
        middle_cut = middle_cut.tracked(count_elimination)
    closed, affine, closure = expose_affine(middle_cut)
    if rows[cutoff:] != affine or identity(closure) != identity(record["affine_closure"]):
        raise ValueError("Fixed prefix changed its independent affine closure")
    saved = V3Cut.from_record(initial.reference, record["cut"], count=count_elimination)
    if (
        identity(saved.record()) != identity(closed.record())
        or gate_counts(rows) != record["counts"]
        or tuple(replay(rows, list(initial.planes), initial.ones)) != closed.planes
        or tuple(replay(tuple(reversed(rows)), list(closed.planes), initial.ones)) != initial.planes
        or identity(record["attribution"])
        != identity(circuit_attribution(source, record["events"], "fixed_selector_prefix"))
    ):
        raise ValueError("Fixed prefix tape, frame, full replay or attribution changed")
    if recompute and identity(collect_prefix(prepared, policy, source, slot, lane=lane)) != identity(record):
        raise ValueError("Fixed prefix is not the canonical-particular q22 circuit on its own support")
    return (
        closed,
        rows,
        {
            "schema": "angle-v3-reopened-prefix-proof",
            "slot": slot,
            "lane": lane,
            "verified": True,
            "prefix_sha256": identity(record),
            "tape_sha256": identity(record["events"]),
            "support_sha256": closed.support_sha256,
            "frame_sha256": closed.frame_sha256,
            "ccx": gate_counts(rows)["charged"],
            "rank": closed.rank,
            "physical_endpoint_states": 2 * closed.pairs,
        },
    )
