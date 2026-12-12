"""V4 cell and continuation phases with independent prefix and family proof."""

from pathlib import Path

from qcompile.chemistry.relative_selector import RelativeCut
from qcompile.chemistry.writer_composition import Member
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_low_cost_family_v3 import verify_original_family
from tools.chem_angle_low_cost_member_v3 import _reference_from_record, _reference_record
from tools.chem_angle_selector_late_body_v4 import attribution, build_body, reopen_body
from tools.chem_angle_selector_late_contract_v4 import terminal
from tools.chem_angle_selector_late_cut_v4 import LateCut, SlotInputs, load_inputs
from tools.chem_angle_selector_late_search_v4 import PREFIX, State, reopen_search, search
from tools.chem_angle_successor_contract import static_body, tape_rows
from tools.degree35_budget import trusted_registration

INTAKE = "angle-v4-cell-intake"
RESULT = "angle-v4-independent-experiment"


def _checked_state(reference: RelativeCut, record: dict) -> State:
    events = static_body(record["events"])
    cut = LateCut.from_record(reference, record["cut"])
    trail = tuple((tag, digest) for tag, digest in record["trail"])
    state = State(cut, events, trail)
    if identity(state.record()) != identity(record) or cut.rank != len(cut.mutable):
        raise ValueError("V4 saved state differs from its exact closed planes, price or tape")
    if LateCut.from_reference(reference).advance(events).planes != cut.planes:
        raise ValueError("V4 saved state does not restore its exact archived physical endpoint planes")
    return state


def open_prefix(slot_input: SlotInputs, path: Path, digest: str) -> State:
    """Import only the byte-pinned independently verified late-arm prefix."""
    record = trusted_registration(path, digest)
    root = slot_input.raw_cut
    if (
        record["schema"] != PREFIX
        or record["arm"] != "late"
        or record["source_input_sha256"] != slot_input.prefix_file_sha256
        or record["root_support_sha256"] != root.support_sha256
        or record["wrapper_sha256"] != slot_input.wrapper_sha256
        or not record["attribution"]
    ):
        raise ValueError("V4 continuation prefix changes the registered original late-arm input")
    state = _checked_state(root.reference, record["state"])
    if (
        state.events[: len(slot_input.raw_events)] != slot_input.raw_events
        or record["drops"] != root.rank - state.cut.rank
        or state.paid + state.cut.rank < root.rank
    ):
        raise ValueError("V4 continuation prefix changes its raw affine tape or rank ledger")
    return State(state.cut, state.events)


def _inputs(registered: dict, policy: dict) -> tuple[SlotInputs, State]:
    slots = load_inputs(Path(registered["fixtures"]), Path(registered["archive"]), policy)
    slot_input = slots[registered["slot"]]
    seed = registered.get("seed")
    arm = registered["arm"]
    if arm == "late":
        start = (
            open_prefix(slot_input, Path(seed["path"]), seed["sha256"])
            if seed
            else State(slot_input.raw_cut, slot_input.raw_events)
        )
    elif arm == "q22" and not seed and registered["reservation_name"] == "cell":
        start = State(slot_input.q22_cut, slot_input.q22_events)
    else:
        raise ValueError("V4 phase has an unrecognized arm or a seed on a matched control")
    if start.paid + start.cut.rank > registered["ceiling"]:
        raise ValueError("V4 input already exceeds its registered complete encoder ceiling")
    return slot_input, start


def _intake_record(registered: dict, slot_input: SlotInputs, start: State, reference_sha256: str) -> dict:
    return {
        "schema": INTAKE,
        "slot": registered["slot"],
        "arm": registered["arm"],
        "reference_sha256": reference_sha256,
        "source_input_sha256": slot_input.prefix_file_sha256,
        "raw_support_sha256": slot_input.raw_cut.support_sha256,
        "wrapper_sha256": slot_input.wrapper_sha256,
        "bank": slot_input.bank,
        "state": start.record(),
    }


def _write_intake(registered: dict, policy: dict, output: Path) -> None:
    slot_input, start = _inputs(registered, policy)
    reference = output / "reference.json"
    write_json(reference, _reference_record(start.cut.reference))
    write_json(output / "result.json", _intake_record(registered, slot_input, start, sha256(reference)))


def _read_intake(registered: dict, staging: Path) -> tuple[dict, State]:
    path = staging / "intake"
    intake = read_json(path / "result.json")
    if intake["schema"] != INTAKE or (intake["slot"], intake["arm"]) != (
        registered["slot"],
        registered["arm"],
    ):
        raise ValueError("V4 staged intake changes the registered arm or slot")
    reference = _reference_from_record(
        trusted_registration(path / "reference.json", intake["reference_sha256"])
    )
    return intake, _checked_state(reference, intake["state"])


def _reopened_intake(registered: dict, policy: dict, staging: Path) -> tuple[SlotInputs, State]:
    saved, retained = _read_intake(registered, staging)
    slot_input, start = _inputs(registered, policy)
    if identity(saved) != identity(
        _intake_record(registered, slot_input, start, saved["reference_sha256"])
    ) or identity(_reference_record(retained.cut.reference)) != identity(
        _reference_record(start.cut.reference)
    ):
        raise ValueError("V4 staged intake differs from its independently reconstructed source input")
    return slot_input, start


def _serialize(registered: dict, policy: dict, staging: Path, output: Path) -> None:
    slot_input, start = _reopened_intake(registered, policy, staging)
    summary = read_json(staging / "search" / "result.json")
    selected = trusted_registration(staging / "search" / "selected.json", summary["selected_sha256"])
    state = _checked_state(start.cut.reference, selected)
    selector = state.cut.selector
    if state.cut.rank != 0 or selector is None:
        write_json(
            output / "result.json",
            {"status": "member_incomplete", "rank": state.cut.rank, "paid": state.paid, "body_sha256": None},
        )
        return
    body = build_body(
        slot_input.prepared,
        registered["source"],
        state.events,
        selector,
        policy["search"]["max_complete_body_events"],
    )
    path = output / "body.json"
    write_json(path, body)
    write_json(output / "result.json", {"status": "member_body_saved", "body_sha256": sha256(path)})


def _body_proof(
    slot_input: SlotInputs, state: State, registered: dict, policy: dict, staging: Path
) -> tuple[str, dict | None]:
    completion = read_json(staging / "serialize" / "result.json")
    selector = state.cut.selector
    if state.cut.rank != 0 or selector is None:
        if completion != {
            "status": "member_incomplete",
            "rank": state.cut.rank,
            "paid": state.paid,
            "body_sha256": None,
        }:
            raise ValueError("V4 incomplete member serialization claims a different ledger")
        return "member_incomplete", None
    if completion["status"] != "member_body_saved":
        raise ValueError("V4 complete member has no serialized evidence")
    path = staging / "serialize" / "body.json"
    saved = trusted_registration(path, completion["body_sha256"])
    expected = build_body(
        slot_input.prepared,
        registered["source"],
        state.events,
        selector,
        policy["search"]["max_complete_body_events"],
    )
    if identity(saved) != identity(expected):
        raise ValueError("V4 complete member does not reopen the exact independently verified encoder")
    _, proof = reopen_body(
        slot_input.prepared, registered["source"], saved, wrapper_sha256=slot_input.wrapper_sha256
    )
    if proof["encoder_cost"] != state.paid or proof["complete_body_cost"] != 2 * state.paid:
        raise ValueError("V4 literal-inverse member did not preserve the verified charged-gate ledger")
    within = state.paid <= registered["ceiling"]
    return ("member_admitted" if within else "member_verified_over_budget"), {
        **proof,
        "complete_encoder_verified": True,
        "portable_boolean_verified": True,
        "coherent_phase_proved": True,
        "cost_within_allowance": within,
        "body_sha256": sha256(path),
    }


def _independent(registered: dict, policy: dict, staging: Path, output: Path) -> None:
    slot_input, start = _reopened_intake(registered, policy, staging)
    state, summary = reopen_search(start, slot_input.bank, registered, policy, staging, output)
    prefix = output / "prefix.json"
    raw_rank = slot_input.raw_cut.rank
    write_json(
        prefix,
        {
            "schema": PREFIX,
            "slot": registered["slot"],
            "arm": registered["arm"],
            "root_support_sha256": slot_input.raw_cut.support_sha256,
            "source_input_sha256": slot_input.prefix_file_sha256,
            "wrapper_sha256": slot_input.wrapper_sha256,
            "state": state.record(),
            "drops": raw_rank - state.cut.rank,
            "attribution": attribution(registered["source"], tape_rows(state.events), "verified_prefix"),
        },
    )
    result = {
        **summary,
        "schema": RESULT,
        "slot": registered["slot"],
        "arm": registered["arm"],
        "raw_rank": raw_rank,
        "initial_rank": start.cut.rank,
        "initial_paid": start.paid,
        "rank": state.cut.rank,
        "paid": state.paid,
        "drops": start.cut.rank - state.cut.rank,
        "excess": state.paid + state.cut.rank - raw_rank,
        "prefix_sha256": sha256(prefix),
    }
    if registered["reservation_name"] == "member":
        status, proof = _body_proof(slot_input, state, registered, policy, staging)
        result.update(
            search_status=result["status"],
            status=status,
            encoder_cost=None if proof is None else proof["encoder_cost"],
            complete_body_cost=None if proof is None else proof["complete_body_cost"],
            body_sha256=None if proof is None else proof["body_sha256"],
            body_proof=proof,
        )
    write_json(output / "result.json", result)


def _family(registered: dict, policy: dict, output: Path) -> None:
    slots = load_inputs(Path(registered["fixtures"]), Path(registered["archive"]), policy)
    members: list[Member] = []
    costs: list[int] = []
    selectors: list[int] = []
    references = registered["previous_members"]
    if len(references) != len(slots):
        raise ValueError("V4 family needs all five independently verified original members")
    for slot, (slot_input, reference) in enumerate(zip(slots, references, strict=True)):
        path = Path(reference["path"])
        ref, result, prior = terminal(
            (str(path), reference["sha256"]),
            "member",
            registered["source"]["approved_sha"],
            registered["campaign"],
        )
        if (
            reference["slot"] != slot
            or prior["slot"] != slot
            or prior["arm"] != "late"
            or prior["fixtures"] != registered["fixtures"]
            or prior["archive"] != registered["archive"]
            or result["status"] != "member_admitted"
            or result["encoder_cost"] != reference["encoder_cost"]
            or result["body_sha256"] != reference["body_sha256"]
            or reference.get("result_sha256", ref["result_sha256"]) != ref["result_sha256"]
        ):
            raise ValueError("V4 family member differs from its registered independent admission")
        record = trusted_registration(path / "serialize" / "body.json", reference["body_sha256"])
        member, reopened = reopen_body(
            slot_input.prepared, prior["source"], record, wrapper_sha256=slot_input.wrapper_sha256
        )
        if reopened["encoder_cost"] != reference["encoder_cost"] or reopened["endpoint_cases"] != 4760:
            raise ValueError("V4 family member did not reopen all physical rows and its exact ledger")
        members.append(member)
        costs.append(reopened["encoder_cost"])
        selectors.append(reopened["selector"])
    economic = {**policy["economics"], "canonical_decoder_floors": policy["economics"]["raw_rank_floors"]}
    consumer = registered["consumer"]
    proof = verify_original_family(
        members,
        costs,
        Path(consumer["path"]),
        {**policy, "economics": economic},
        official_math_path=Path(consumer["math_path"]),
        selector_wires=selectors,
    )
    if list(proof["visit_order"]) != policy["physical"]["visits"]:
        raise ValueError("V4 family proof changed the exact ordered visit sequence")
    write_json(
        output / "result.json",
        {**proof, "schema": "angle-v4-independent-original-family", "member_references": references},
    )


def experiment_phase(registered: dict, phase: str, staging: Path, output: Path, policy: dict) -> None:
    """Execute one strictly owned phase of a v4 cell, member or family."""
    name = registered["reservation_name"]
    if name == "family" and phase == "composition":
        _family(registered, policy, output)
    elif name in {"cell", "member"} and phase == "intake":
        _write_intake(registered, policy, output)
    elif name in {"cell", "member"} and phase == "search":
        intake, start = _read_intake(registered, staging)
        search(start, tuple(intake["bank"]), registered, policy, staging, output)
    elif name == "member" and phase == "serialize":
        _serialize(registered, policy, staging, output)
    elif name in {"cell", "member"} and phase == "independent":
        _independent(registered, policy, staging, output)
    else:
        raise ValueError(f"V4 unknown reservation or phase: {name}/{phase}")
