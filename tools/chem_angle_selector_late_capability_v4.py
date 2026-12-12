"""Qualify selector-late ANGLE on the frozen control and full physical plant."""

import gzip
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from qcompile.chemistry.common_recovery import B128_WORDS, FOLDED_SELECTION
from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts, replay
from qcompile.chemistry.endpoint_frames import column_relations
from qcompile.chemistry.relative_selector import physical_cut
from qcompile.chemistry.writer_composition import PreparedSlot, prepare_slot
from qcompile.io import identity, read_json, sha256, write_json
from tools import chem_angle_low_cost_g1_v3 as g1
from tools.chem_angle_low_cost_affine_v3 import SyntheticFixture, synthetic_fixture
from tools.chem_angle_low_cost_search_v3 import Meter, metered
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_selector_late_body_v4 import build_body, reopen_body
from tools.chem_angle_selector_late_contract_v4 import load_policy
from tools.chem_angle_selector_late_cut_v4 import LateCut, close_cut, load_inputs
from tools.chem_angle_selector_late_oracle_v4 import LateOracle
from tools.chem_angle_successor_contract import tape_rows
from tools.chem_angle_writer_execution import ROOT

_CONTROL_SCHEMA = "angle-selector-late-controls-v4"
_SHAPE_SCHEMA = "angle-selector-late-planted-shape-v4"
_CAPABILITY_SCHEMA = "angle-selector-late-capability-v4"
_LITERAL_COUNT = 106
_PAIR_COUNT = 5565
_CONTROL_QUERIES = _LITERAL_COUNT + _PAIR_COUNT
_SELECTOR = 22
_V = 115
_U = 116
_TESTS = (
    "tests/test_angle_selector_late_cut_v4.py",
    "tests/test_angle_selector_late_oracle_v4.py",
    "tests/test_angle_selector_late_capability_v4.py",
)


def _reduced_tests(output: Path) -> dict:
    # Pytest creates convenience symlinks under basetemp. Retained artifacts
    # must be regular files, so skip just those aliases in this subprocess.
    entrypoint = """
import sys

import pytest
from _pytest import pathlib

original = pathlib._force_symlink

def skip_current(root, name, target):
    if not str(name).endswith("current"):
        original(root, name, target)

pathlib._force_symlink = skip_current
raise SystemExit(pytest.main(sys.argv[1:]))
"""
    log = output / "reduced-tests.log"
    with TemporaryDirectory(prefix="reduced-", dir=output) as tmp, log.open("xb") as stream:
        basetemp = Path(tmp) / "pytest"
        completed = subprocess.run(
            (
                sys.executable,
                "-c",
                entrypoint,
                "-q",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(basetemp),
                *_TESTS,
            ),
            cwd=ROOT,
            env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if any(path.is_symlink() for path in basetemp.rglob("*")):
            raise ValueError("V4 reduced controls produced an unsupported temporary symlink")
    if completed.returncode:
        raise ValueError("V4 reduced controls failed; inspect reduced-tests.log")
    return {"paths": _TESTS, "exit_code": completed.returncode, "log_sha256": sha256(log)}


def _physical_control(registered: dict, policy: dict) -> LateCut:
    slots = load_inputs(Path(registered["fixtures"]), Path(registered["archive"]), policy)
    cut = slots[0].raw_cut
    if (
        len(slots) != 5
        or cut.selector is not None
        or cut.rank != 95
        or cut.pairs != policy["physical"]["physical_pairs"]
        or len(cut.controls) != _LITERAL_COUNT
    ):
        raise ValueError("V4 control changed the unlabelled original slot-zero support")
    return cut


def _controls(registered: dict, policy: dict, output: Path) -> None:
    reduced = _reduced_tests(output)
    cut = _physical_control(registered, policy)
    manifest = output / "pre-label-g1.jsonl.gz"
    counts: dict[int, int] = {1: 0, 2: 0}
    with (
        (output / "meter.bin").open("xb") as stream,
        gzip.GzipFile(manifest, "xb", mtime=0) as ledger,
    ):
        meter = Meter(stream, _CONTROL_QUERIES, policy["search"]["max_cell_eliminations"])
        oracle = LateOracle(cut, meter.elimination)
        for left in g1.g1_anchors(len(cut.controls), (1, 2)):
            meter.query()
            result = oracle.query(left)
            record = result.record()
            row = {"left": hex(left), "status": result.status, "proof": record}
            ledger.write(json.dumps(row, sort_keys=True, separators=(",", ":")).encode() + b"\n")
            if result.status != "no_witness":
                raise ValueError("Actual v4 control disagrees with the pre-label old-grammar negative")
            counts[left.bit_count()] += 1
    if tuple(counts.values()) != (_LITERAL_COUNT, _PAIR_COUNT) or meter.queries != _CONTROL_QUERIES:
        raise ValueError("V4 control omitted a frozen pre-label left anchor")
    write_json(
        output / "result.json",
        {
            "schema": _CONTROL_SCHEMA,
            "status": "controls_pass",
            "queries": meter.queries,
            "eliminations": meter.eliminations,
            "literal_anchors": _LITERAL_COUNT,
            "weight_two_anchors": _PAIR_COUNT,
            "witnesses": 0,
            "input_support_sha256": cut.support_sha256,
            "input_frame_sha256": cut.frame_sha256,
            "ledger_sha256": sha256(manifest),
            "reduced_tests": reduced,
        },
    )


def _reopen_controls(registered: dict, policy: dict, controls: Path) -> dict:
    cut = _physical_control(registered, policy)
    result = read_json(controls / "result.json")
    ledger = controls / "pre-label-g1.jsonl.gz"
    reduced = result["reduced_tests"]
    if (
        result["schema"] != _CONTROL_SCHEMA
        or result["status"] != "controls_pass"
        or result["queries"] != _CONTROL_QUERIES
        or (result["literal_anchors"], result["weight_two_anchors"]) != (_LITERAL_COUNT, _PAIR_COUNT)
        or result["witnesses"] != 0
        or result["input_support_sha256"] != cut.support_sha256
        or result["input_frame_sha256"] != cut.frame_sha256
        or sha256(ledger) != result["ledger_sha256"]
        or metered(controls / "meter.bin") != (result["queries"], result["eliminations"])
        or reduced["paths"] != list(_TESTS)
        or reduced["exit_code"] != 0
        or sha256(controls / "reduced-tests.log") != reduced["log_sha256"]
    ):
        raise ValueError("V4 independent capability lost the complete pre-label control receipt")
    oracle = LateOracle(cut)
    boundary = {0, _LITERAL_COUNT - 1, _LITERAL_COUNT, _CONTROL_QUERIES - 1}
    with gzip.open(ledger, "rt", encoding="utf-8") as stream:
        anchors = g1.g1_anchors(len(cut.controls), (1, 2))
        for index, (left, line) in enumerate(zip(anchors, stream, strict=True)):
            row = json.loads(line)
            proof = row["proof"]
            if (
                row["left"] != hex(left)
                or row["status"] != "no_witness"
                or proof["lefts"] != [hex(left)]
                or proof["status"] != "no_witness"
                or proof["witness"] is not None
                or proof["support_sha256"] != cut.support_sha256
                or proof["frame_sha256"] != cut.frame_sha256
            ):
                raise ValueError("V4 archived control order, support or outcome changed")
            if index in boundary and oracle.reopen_query(proof).status != "no_witness":
                raise ValueError("Independent replay of a V4 control boundary found a witness")
    return result


def _mask(cut: LateCut, *wires: int) -> int:
    return sum(1 << cut.controls.index(wire) for wire in wires)


def _physical_mask(cut: LateCut, mask: int) -> int:
    return _mask(cut, *(wire for wire in range(128) if mask & (1 << wire)))


def _parity(cut: LateCut, coefficients: int) -> int:
    result = 0
    for index, wire in enumerate(cut.controls):
        if (coefficients >> index) & 1:
            result ^= cut.planes[wire]
    return result


def _prepared_plant(fixture: SyntheticFixture) -> PreparedSlot:
    slot = fixture.prepared.slot

    def toggle(words: Sequence[int]) -> tuple[int, ...]:
        values = []
        for address, word in zip(slot.folded, words, strict=True):
            p = ((address >> 1) ^ (address >> 3) ^ (address >> 4)) & 1
            q = (address >> 2) & 1
            u = (word >> (_U - B128_WORDS[0])) & 1
            v = (word >> (_V - B128_WORDS[0])) & 1
            values.append(word ^ (((p & u) ^ (q & (u ^ v))) << (_SELECTOR - B128_WORDS[0])))
        return tuple(values)

    moved = PairedSlot(slot.folded, slot.physical_to_folded, toggle(slot.before), toggle(slot.after))
    return prepare_slot(moved, fixture.prepared.encoding)


@dataclass(frozen=True)
class PlantedCapability:
    fixture: SyntheticFixture
    prepared: PreparedSlot
    root: LateCut
    operator: tuple[GateEvent, ...]
    left: tuple[int, int]


def _plant(policy: dict, meter: Meter | None = None) -> PlantedCapability:
    fixture = synthetic_fixture()
    prepared = _prepared_plant(fixture)
    root = LateCut.from_reference(physical_cut(prepared))
    if meter:
        root = root.tracked(meter.elimination)
    p = _mask(root, *(FOLDED_SELECTION[index] for index in (1, 3, 4)))
    q = _mask(root, FOLDED_SELECTION[2])
    u, uv = _mask(root, _U), _mask(root, _U, _V)
    direction = _mask(root, _SELECTOR)
    terms = tuple(zip((p, q), (u, uv), strict=True))
    operator: list[GateEvent] = []
    for left, right in terms:
        tape = g1.emit_directional(root.controls, left, right, direction)
        g1.verify_directional(root.controls, left, right, direction, tape)
        operator.extend(tape)
    labelled = LateCut(
        root.reference,
        fixture.cut.planes,
        tuple(wire for wire in root.mutable if wire != _SELECTOR),
        _SELECTOR,
    )
    if meter:
        labelled = labelled.tracked(meter.elimination)

    def rank(columns: Sequence[int]) -> int:
        if meter:
            meter.elimination()
        return column_relations(columns)[0]

    # Distinct address and payload forms imply normalized polar rank four.
    if rank((p, u, q, uv)) != 4 or gate_counts(operator)["charged"] != 2:
        raise ValueError("V4 planted two-product polynomial lost its polar rank or literal charge")
    product = tuple(root.quotient(root.difference(_parity(root, a) & _parity(root, b))) for a, b in terms)
    if (
        root.pairs != policy["physical"]["physical_pairs"]
        or 2 * root.pairs != policy["physical"]["endpoint_states"]
        or len(root.controls) != policy["physical"]["allowed_parity_coordinates"]
        or len(root.planes) != policy["physical"]["allocated_width"]
        or len(root.reference.work) != policy["physical"]["work_bits"]
        or root.selector is not None
        or root.rank != 95
        or root.raw_rank != 95
        or labelled.rank != 94
        or any(rank((*root.columns, value)) != 96 for value in product)
        or rank((*root.columns, product[0] ^ product[1])) != 95
        or tuple(replay(operator, list(labelled.planes), root.ones)) != root.planes
    ):
        raise ValueError("V4 full-shape unlabelled plant lost its support, ranks or transverse cancellation")
    return PlantedCapability(fixture, prepared, root, tuple(operator), (p, q))


def _known_trajectory(plant: PlantedCapability) -> tuple[LateCut, tuple[GateEvent, ...], list[dict]]:
    root = plant.root
    pair_tape = tuple(reversed(plant.operator))
    labelled, closure = close_cut(root.advance(pair_tape))
    if (
        labelled.rank != 94
        or labelled.selector != _SELECTOR
        or labelled.planes != plant.fixture.cut.planes
        or labelled.planes[_SELECTOR] & labelled.pair_mask in (0, labelled.pair_mask)
    ):
        raise ValueError("Reversing the paired plant did not expose the nonconstant live selector")
    encoder = [*pair_tape, *closure]
    proofs = [
        {
            "kind": "planted_pair_inverse",
            "input": root.support_sha256,
            "input_rank": root.rank,
            "output": labelled.support_sha256,
            "output_rank": labelled.rank,
            "selector": labelled.selector,
            "events": tape_rows(encoder),
            "counts": gate_counts(encoder),
        }
    ]
    cut = labelled
    for step in plant.fixture.steps:
        left, right, direction = (
            _physical_mask(cut, mask) for mask in (step.left, step.right, step.direction)
        )
        operator = g1.emit_directional(cut.controls, left, right, direction)
        proof = g1.verify_directional(cut.controls, left, right, direction, operator)
        updated, exposed = close_cut(cut.advance(operator))
        if updated.rank != cut.rank - 1 or updated.selector != labelled.selector:
            raise ValueError("A frozen known v4 trajectory step lost its one-rank or live-selector invariant")
        events = (*operator, *exposed)
        proofs.append(
            {
                "kind": "planted_single_inverse",
                "input": cut.support_sha256,
                "input_rank": cut.rank,
                "output": updated.support_sha256,
                "output_rank": updated.rank,
                "selector": updated.selector,
                "operator_proof": proof,
                "events": tape_rows(events),
                "counts": gate_counts(events),
            }
        )
        encoder.extend(events)
        cut = updated
    if len(proofs) != 95 or cut.rank or cut.mutable or gate_counts(encoder)["charged"] != 96:
        raise ValueError("V4 known shape did not end at rank zero with the exact planted gate charges")
    return labelled, tuple(encoder), proofs


def _shape(source: dict, policy: dict, output: Path) -> None:
    search = policy["search"]
    with (output / "meter.bin").open("xb") as stream:
        meter = Meter(stream, search["max_cell_queries"], search["max_cell_eliminations"])
        plant = _plant(policy, meter)
        labelled, encoder, steps = _known_trajectory(plant)

        pair = LateOracle(plant.root, meter.elimination)
        meter.query()
        paired_result = pair.query(*plant.left)
        if paired_result.status != "found":
            raise ValueError("The actual v4 paired oracle missed the planted full-shape witness")
        write_json(output / "searched-pair.json", pair.realize(paired_result).record())

        single = LateOracle(labelled, meter.elimination)
        left = _physical_mask(labelled, plant.fixture.steps[0].left)
        meter.query()
        single_result = single.query(left)
        if single_result.status != "found":
            raise ValueError("The actual v4 single oracle missed its designated labelled witness")
        write_json(output / "searched-single.json", single.realize(single_result).record())

        write_json(output / "known-steps.json", steps)
        saved = build_body(plant.prepared, source, encoder, _SELECTOR, search["max_complete_body_events"])
        write_json(output / "body.json", saved)
    write_json(
        output / "result.json",
        {
            "schema": _SHAPE_SCHEMA,
            "status": "capability_candidates_saved",
            "rank": 95,
            "full_difference_rank": 95,
            "known_steps": len(steps),
            "endpoint_cases": 2 * plant.root.pairs,
            "queries": meter.queries,
            "eliminations": meter.eliminations,
            "input_support_sha256": plant.root.support_sha256,
            "body_sha256": sha256(output / "body.json"),
            "single_sha256": sha256(output / "searched-single.json"),
            "pair_sha256": sha256(output / "searched-pair.json"),
            "steps_sha256": sha256(output / "known-steps.json"),
        },
    )


def _independent(registered: dict, policy: dict, staging: Path, output: Path) -> None:
    source = registered["source"]
    controls = _reopen_controls(registered, policy, staging / "controls")
    shape = staging / "planted_shape"
    result = read_json(shape / "result.json")
    plant = _plant(policy)
    labelled, encoder, steps = _known_trajectory(plant)
    if (
        result["schema"] != _SHAPE_SCHEMA
        or result["status"] != "capability_candidates_saved"
        or result["rank"] != 95
        or result["full_difference_rank"] != 95
        or result["known_steps"] != len(steps)
        or result["endpoint_cases"] != 2 * plant.root.pairs
        or result["queries"] != 2
        or metered(shape / "meter.bin") != (2, result["eliminations"])
        or result["input_support_sha256"] != plant.root.support_sha256
    ):
        raise ValueError("Saved V4 full-shape result changed its physical input, rank or execution inventory")
    for name, key in (
        ("body.json", "body_sha256"),
        ("searched-single.json", "single_sha256"),
        ("searched-pair.json", "pair_sha256"),
        ("known-steps.json", "steps_sha256"),
    ):
        if sha256(shape / name) != result[key]:
            raise ValueError(f"Saved V4 planted proof changed: {name}")
    for name, cut, anchors in (
        ("searched-single.json", labelled, (_physical_mask(labelled, plant.fixture.steps[0].left),)),
        ("searched-pair.json", plant.root, plant.left),
    ):
        oracle = LateOracle(cut)
        saved = read_json(shape / name)
        found = oracle.query(*anchors)
        if found.status != "found" or identity(saved) != identity(oracle.realize(found).record()):
            raise ValueError(
                f"Saved V4 recovery departed from its designated oracle and frozen anchor: {name}"
            )
        reopened = oracle.reopen(saved)
        if reopened.cut.rank != cut.rank - 1:
            raise ValueError("Independently reopened V4 searched result failed its exact rank drop")
    if identity(read_json(shape / "known-steps.json")) != identity(steps):
        raise ValueError("Reopened V4 known trajectory differs from the serialized reduction tapes")
    body = read_json(shape / "body.json")
    expected_body = build_body(
        plant.prepared, source, encoder, _SELECTOR, policy["search"]["max_complete_body_events"]
    )
    if identity(body) != identity(expected_body):
        raise ValueError("Saved V4 body differs from the frozen known encoder and literal inverse")
    _, proof = reopen_body(plant.prepared, source, body)
    if (
        proof["encoder_cost"] != 96
        or proof["complete_body_cost"] != 192
        or proof["endpoint_cases"] != 2 * plant.root.pairs
        or proof["nonconstant_selector_baseline"] is not True
    ):
        raise ValueError("Reopened V4 body lost its full-shape endpoint coverage or price")
    write_json(
        output / "result.json",
        {
            "schema": _CAPABILITY_SCHEMA,
            "status": "capability_pass",
            "rank": 95,
            "known_steps": len(steps),
            "endpoint_cases": 2 * plant.root.pairs,
            "recovered": ["single", "pair"],
            "searched_grammars": ["g1", "g2"],
            "controls_sha256": sha256(staging / "controls" / "result.json"),
            "control_queries": controls["queries"],
            "control_witnesses": controls["witnesses"],
            "planted_shape_sha256": sha256(shape / "result.json"),
            "body_proof": proof,
        },
    )


def capability_phase(registered: dict, phase: str, staging: Path, output: Path) -> None:
    """Execute a single supervisor-reserved capability phase."""
    policy = load_policy()
    if phase == "controls":
        _controls(registered, policy, output)
    elif phase == "planted_shape":
        _shape(registered["source"], policy, output)
    elif phase == "independent":
        _independent(registered, policy, staging, output)
    else:
        raise ValueError(f"Unknown V4 capability phase: {phase}")
