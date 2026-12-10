"""Reproduce the two scoped ANGLE structural certificates from pinned campaign tapes."""

import gzip
import hashlib
import json
from collections.abc import Mapping
from contextlib import nullcontext
from fractions import Fraction
from itertools import product
from pathlib import Path
from zipfile import ZipFile

from qcompile.chemistry.block_bilinear import HIGH_ROWS, LOW_ROWS, emit_block_bilinear
from qcompile.chemistry.common_recovery import FOLDED_SELECTION
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, bitplanes, gate_counts, replay
from qcompile.chemistry.writer_tensor_bounds import (
    DirectionalFloor,
    Domain,
    Model,
    TensorCertificate,
    TensorInputs,
    Wrapper,
    active_low_masks,
    ordered_floors,
    partition,
    tensor_certificate,
    verify_tensor_certificate,
    wrapper,
)
from qcompile.io import identity, sha256
from tools.chem_angle_block_campaign import MAPS, OPCODES, CampaignBudget
from tools.chem_angle_writer_execution import verified_followup_inputs

REVIEW = Path("docs/evidence/angle-writer-followup-review-20261211")
LANES = ("original", "completed")
ORDERS = ("mask", "degree")
MODELS: dict[str, tuple[Model, Domain]] = {
    "fixed_zero": ("fixed_common_basis", "zero_extension"),
    "fixed_legal": ("fixed_common_basis", "complete_legal_banks"),
    "block_legal": ("block_local", "complete_legal_banks"),
}
WIDE = (7, 8, 16, 24, 32, 63)


def _review_fixture(root: Path, inputs: dict, archive_name: str, member_name: str) -> dict:
    with ZipFile(root / REVIEW / archive_name) as archive:
        raw = archive.read(member_name)
    if hashlib.sha256(raw).hexdigest() != inputs["payloads"][member_name]:
        raise ValueError(f"Imported review fixture changed: {member_name}")
    return json.loads(raw)


def _check_recorded_grammar(raw: Mapping, source: TensorInputs, writer_events: tuple[GateEvent, ...]) -> None:
    """Derive the old grammar from the emitter and every archived event, not labels."""
    compiler_ledger = raw["portable_writer"]
    member = raw["member"]
    low, high = tuple(member["low"]), tuple(member["high"])
    row_xor = compiler_ledger["row_xor"]
    if row_xor is not None:
        row_xor = (row_xor[0], row_xor[1], row_xor[2])
    tape = GateTape()
    realized = emit_block_bilinear(
        tape,
        FOLDED_SELECTION,
        source.outputs,
        high,
        low,
        dict(enumerate(source.words[: compiler_ledger["synthesis_extension"]["supplied_rows"]])),
        order=compiler_ledger["order"],
        row_xor=row_xor,
    )
    if tuple(tape.events) != writer_events or identity(realized) != identity(compiler_ledger):
        raise ValueError("Re-emitted writer or derived lifecycle ledger differs from campaign")


def read_recorded_member(raw: Mapping) -> tuple[TensorInputs, tuple[tuple[str, tuple[GateEvent, ...]], ...]]:
    """Recount the tape, replay its words, and match the archived compiler schedule."""
    inventory = raw["member"]
    width = int(inventory["width"])
    stages = tuple(
        (name, tuple(GateEvent(op, tuple(wires)) for op, wires in raw["gate_tape"][name]))
        for name in raw["stage_order"]
    )
    if set(raw["gate_tape"]) != {label for label, _ in stages} or not 1 <= width <= 128:
        raise ValueError("Invalid archived tape stage inventory")
    digest = hashlib.sha256()
    for label, events in stages:
        digest.update(label.encode() + b"\0")
        for event in events:
            digest.update(bytes((OPCODES[event.operation], *event.wires)))
        if gate_counts(events) != inventory["stages"][label]:
            raise ValueError("Independent stage charge recount failed")
    if digest.hexdigest() != raw["tape_sha256"]:
        raise ValueError("Archived physical tape identity changed")
    outputs = tuple(inventory["active"])
    count = HIGH_ROWS * LOW_ROWS
    states = tuple(
        sum((address >> bit & 1) << wire for bit, wire in enumerate(FOLDED_SELECTION))
        for address in range(count)
    )
    before = bitplanes(states, width)
    writer_events = dict(stages)["writer"]
    after = replay(writer_events, before, (1 << count) - 1)
    if any(after[wire] != before[wire] for wire in range(width) if wire not in outputs):
        raise ValueError("Archived writer did not restore its non-output wires")
    words = tuple(
        sum((after[wire] >> address & 1) << bit for bit, wire in enumerate(outputs))
        for address in range(count)
    )
    source = TensorInputs(words, outputs, inventory["map_sha256"])
    _check_recorded_grammar(raw, source, writer_events)
    return source, stages


def _make_proof(
    source: TensorInputs, wrapped: Wrapper, masks: tuple[int, ...], cap: int, order: str, name: str
) -> TensorCertificate:
    splits = partition(masks, cap, order)
    model, domain = MODELS[name]
    proof = tensor_certificate(source, wrapped, splits, model=model, domain=domain)
    verify_tensor_certificate(proof, source, wrapped)
    return proof


def _analyze_member(
    raw: dict, *, budget: CampaignBudget | None, lane: str, slot: int
) -> tuple[dict, dict[str, TensorCertificate]]:
    source, stages = read_recorded_member(raw)
    wrapped = wrapper(stages, raw["member"]["width"])
    masks = active_low_masks(source.words)
    rows = {}
    best: dict[str, TensorCertificate] = {}
    for cap, order in product(WIDE, ORDERS):
        names = MODELS if cap in {7, 8} else ("block_legal",)
        for name in names:
            if budget is not None:
                budget.begin_attempt(lane, slot)
            proof = _make_proof(source, wrapped, masks, cap, order, name)
            rows[f"{cap}-{order}/{name}"] = proof.record()
            keys = (name, f"wide-{cap}") if name == "block_legal" else (name,)
            for key in keys:
                # Broader relaxations are reported separately from the frozen variants.
                if key == "block_legal" and cap not in {7, 8}:
                    continue
                if key not in best or proof.floor < best[key].floor:
                    best[key] = proof
    return {
        "tape_sha256": raw["tape_sha256"],
        "full_table_sha256": identity(source.words),
        "replayed_words_sha256": hashlib.sha256(
            json.dumps(source.words, separators=(",", ":")).encode()
        ).hexdigest(),
        "archived_member_binding_sha256": identity(raw["member"]),
        "fresh_live_candidate_applicability": False,
        "archived_writer_reemitted": True,
        "archived_wrapper_recounted": True,
        "partitions": rows,
    }, best


def _aggregate(members: list[dict[str, TensorCertificate]], allowance: Fraction) -> dict:
    family = {}
    for model in (*MODELS, *(f"wide-{capacity}" for capacity in WIDE)):
        directional = [
            DirectionalFloor(slot, identity(proof.record()), proof.mixed_floor, proof.floor)
            for slot, member in enumerate(members)
            for proof in (member[model],)
        ]
        # The trusted campaign executed the very same serialized tape in both visits.
        family[model] = ordered_floors(directional, tuple(reversed(directional)), allowance)
        family[model]["beats_paired_child_excluded"] = family[model]["combined"] >= 12_470
    return family


def _validate_reproduction(root: Path, intake: dict, families: Mapping, checked: Mapping) -> None:
    fixed = _review_fixture(
        root, intake, "research-audit.zip", "followup-review-20261211/root/basis-floor-results.json"
    )
    selected = _review_fixture(root, intake, "astra-audit.zip", "astra-followup-review-20261211/flatten.json")
    wider = _review_fixture(root, intake, "astra-audit.zip", "astra-followup-review-20261211/wide.json")
    seen = set()
    for member in fixed["members"].values():
        tape = member["tape_sha256"]
        if tape in seen:
            continue
        seen.add(tape)
        partitions = checked[tape]["partitions"]
        if (
            member["overhead"] != next(iter(partitions.values()))["wrapper"]["charge"]
            or checked[tape]["replayed_words_sha256"] != member["replayed_words_sha256"]
        ):
            raise ValueError("Archived fixed-basis source words or wrapper count differs")
        for variant in member["variants"]:
            for name, old_key in (("fixed_zero", "zero_extension"), ("fixed_legal", "complete_legal_banks")):
                fresh = partitions[f"{variant['capacity']}-{variant['order']}/{name}"]
                if fresh["blocks"] != tuple(tuple(block["masks"]) for block in variant["blocks"]):
                    raise ValueError("Archived fixed-basis partition differs")
                for block, witness in zip(variant["blocks"], fresh["witnesses"], strict=True):
                    if tuple(block[old_key]["all_vector_weights"]) != witness["weights"]:
                        raise ValueError("Archived fixed-basis vector weights differ")
                if variant[f"{old_key}_mixed_floor"] != fresh["mixed_floor"]:
                    raise ValueError("Archived fixed-basis optimum differs")
    for name, family in families.items():
        historical = fixed["families"][name]["combined_mixed_plus_wrapper_floor"]
        if (
            family["fixed_zero"]["combined"] != historical["zero_extension"]
            or family["fixed_legal"]["combined"] != historical["complete_legal_banks"]
            or family["block_legal"]["combined"] != selected[name]["combined_lower_bound"]
            or any(family[f"wide-{cap}"]["combined"] != wider[name][str(cap)] for cap in WIDE)
        ):
            raise ValueError(f"Reviewed floor mismatch for {name}")


def analyze(root: Path, *, budget: CampaignBudget | None = None) -> dict:
    intake = verified_followup_inputs(root)
    allowance = Fraction(intake["held_allowance"])
    archive_path = root / intake["campaign"]["path"]
    if sha256(archive_path) != intake["campaign"]["sha256"]:
        raise ValueError("Campaign ZIP differs from verified intake")
    members = {}
    checked = {}
    families = {}
    with ZipFile(archive_path) as archive:
        for lane, label in product(LANES, MAPS):
            family = []
            for slot in range(5):
                with budget.compute(lane, slot) if budget is not None else nullcontext():
                    path = f"{lane}/families/{label}/slot-{slot}.json.gz"
                    raw = json.loads(gzip.decompress(archive.read(path)))
                    tape = raw["tape_sha256"]
                    if tape not in checked:
                        checked[tape], members[tape] = _analyze_member(
                            raw, budget=budget, lane=lane, slot=slot
                        )
                    elif identity(raw["member"]) != checked[tape]["archived_member_binding_sha256"]:
                        raise ValueError("Duplicate physical tape changed its archived member binding")
                    family.append(members[tape])
            families[lane + "/" + label] = _aggregate(family, allowance)
    _validate_reproduction(root, intake, families, checked)
    return {
        "schema": "angle-writer-structural-reproduction-v1",
        "intake_sha256": intake["intake_sha256"],
        "independent_checks_ok": True,
        "unique_tapes": len(checked),
        "matrix_weights": sum(
            len(witness["weights"])
            for record in checked.values()
            for row in record["partitions"].values()
            for witness in row["witnesses"]
            if "weights" in witness
        ),
        "fixed_basis_optima": sum(
            len(row["witnesses"])
            for record in checked.values()
            for row in record["partitions"].values()
            if row["model"] == "fixed_common_basis"
        ),
        "families": families,
        "member_certificates": checked,
        "budget_admitted": False,
    }
