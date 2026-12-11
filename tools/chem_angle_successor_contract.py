"""Verify the frozen ANGLE successor policy, physical premises and exact ledgers."""

import argparse
import platform
import sys
from collections.abc import Mapping, Sequence
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

from qcompile.chemistry.common_recovery import RAW_CHILD
from qcompile.chemistry.completion_factorial import wrapper_record, writer_layout
from qcompile.chemistry.endpoint_composition import GateEvent, GateTape, gate_counts
from qcompile.chemistry.writer_composition import (
    Allocation,
    Member,
    PreparedSlot,
    compose_member,
    verify_member,
)
from qcompile.io import identity, sha256, write_json
from tools.chem_angle_endpoint_budget_intake import (
    PREDECESSOR,
    _control_member,
    _physical_entry,
    prepared_lanes,
    quotient_rank,
    verify_review,
)
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import ROOT, revision, source_closure
from tools.degree35_budget import pinned_inputs, trusted_registration

PLAN = "4609ee935be95189679a9aab665d90f0da2f3be3"
RESULTS_BASE = "f2630e7a2d2d6ef4bd717d132cd5b8aeb61b3684"
POLICY = "docs/angle-research/endpoint-successor-policy.json"
POLICY_SHA256 = "943bbb60afe17e7b736fbcf359ab83031d6a3b1ddcbb2eb51b018ebc69c05940"
PLAN_FILES = {
    "docs/angle-research/endpoint-successor-experiments-12-12-2026.md": "ce8af342788fe4240dd91299a9e627aac184d3ee93fb9f2fe63d7676738b8895",
    "docs/evidence/angle-successor-plan-review-20261212/reconciliation.md": "f62e6c41924e4036728d9f14b71ad111b8751753d39bc8cd2629294b4094d9cc",
}
STATIC_ARITY = {"X": 1, "CX": 2, "CCX": 3}
SLOTS = 5


def load_policy(root: Path = ROOT) -> dict:
    """Reject changed numerical or reviewed text, then reconcile the derived caps."""
    pinned_inputs(root, PLAN_FILES)
    record = trusted_registration(root / POLICY, POLICY_SHA256)
    if record["schema"] != "angle-successor-plan-policy-v2" or record["results_base_sha"] != RESULTS_BASE:
        raise ValueError("Successor policy schema or reviewed result anchor changed")
    validate_budget_arithmetic(record)
    return record


def allowance(record: dict) -> Fraction:
    economics = record["economics"]
    return Fraction(int(economics["allowance_numerator"]), int(economics["allowance_denominator"]))


def validate_budget_arithmetic(record: dict) -> None:
    physical = record["physical_contract"]
    if (
        physical["members_per_lane"] != SLOTS
        or physical["visits_per_member"] != 2
        or physical["endpoint_states_per_member"] != 2 * physical["physical_addresses"]
        or physical["work_bits"] != physical["external_clean_work"] + physical["affine_leases"]
        or record["body_prices"] != {"X": 0, "CX": 0, "CCX": 1}
    ):
        raise ValueError("Successor visit, work or gate model does not reconcile")
    model = record["economics"]
    wrappers = record["wrapper_charge_per_visit"] * SLOTS * physical["visits_per_member"]
    general, canonical = model["general"], model["canonical"]
    body_cap = (allowance(record) - wrappers) // 2
    encoder_cap = (allowance(record) - wrappers) // 4
    ranks = canonical["decoder_floors"]
    pilot_encoder = encoder_cap - sum(ranks[1:])
    if (
        wrappers != model["wrapper_family_charge"]
        or len(ranks) != SLOTS
        or len(general["later_body_floors"]) != SLOTS - 1
        or general["body_sum_ceiling"] != body_cap
        or general["slot_zero_body_ceiling"] != body_cap - sum(general["later_body_floors"])
        or canonical["encoder_sum_floor"] != sum(ranks)
        or canonical["encoder_sum_ceiling"] != encoder_cap
        or canonical["slot_zero_encoder_ceiling"] != pilot_encoder
        or canonical["slot_zero_body_ceiling"] != 2 * pilot_encoder
        or canonical["family_floor"] != wrappers + 4 * sum(ranks)
        or canonical["encoder_excess_above_floor_ceiling"] != encoder_cap - sum(ranks)
        or canonical["slot_zero_remaining_encoder_charge_ceiling"]
        != pilot_encoder - canonical["retained_selector_charge"]
        or canonical["retained_selector_complete_encoder_floor"]
        != canonical["retained_selector_charge"] + canonical["retained_selector_remaining_difference_rank"]
    ):
        raise ValueError("Successor exact family ledger differs from its fixed-wrapper premises")
    for row in record["reservations"].values():
        if (
            sum(row["phases_seconds"].values()) != row["total_seconds"]
            or any(type(value) is not int or value <= 0 for value in row["phases_seconds"].values())
            or not 0 < row["closeout_reserve_bytes"] < row["artifact_bytes"]
            or row["workers"] != 1
            or row["numerical_threads"] != 1
            or row["phase_transfer_allowed"] is not False
        ):
            raise ValueError("Successor phase or output reservation does not reconcile")
    validate_reservations(record, "selector", {"selector_member": 5, "family_verification": 1}, exact=True)
    validate_reservations(
        record, "base", {"base_admission": 1, "base_member": 6, "family_verification": 1}, exact=True
    )
    selector = record["selector"]
    window, layers, beam = (selector[key] for key in ("target_window", "max_payload_layers", "beam_width"))
    systems = min(window, layers) + beam * sum(min(window, remaining) for remaining in range(1, layers))
    if (
        selector["max_payload_matrices"] != systems
        or selector["max_total_matrices_per_member"] != systems + 1
        or selector["max_polynomial_candidates_per_member"]
        != systems * selector["payload_variants_per_system"] + 1
    ):
        raise ValueError("Selector beam totals differ from the bound search grammar")


def validate_reservations(
    policy: dict, route: str, counts: Mapping[str, int], *, exact: bool = False
) -> dict[str, int]:
    """Charge reservations by admitted identity. Capability and robustness stay separate."""
    limits = {
        "selector": ("selector_original_family", {"selector_member": 5, "family_verification": 1}),
        "base": (
            "base_original_campaign",
            {"base_admission": 1, "base_member": 6, "family_verification": 1},
        ),
    }
    key, slot_caps = limits[route]
    if set(counts) - set(slot_caps) or any(
        type(count) is not int or not 0 <= count <= slot_caps[name] for name, count in counts.items()
    ):
        raise ValueError("Unregistered or overspent successor reservation")
    fields = ("total_seconds", "artifact_bytes", "closeout_reserve_bytes")
    used = {
        field: sum(policy["reservations"][name][field] * count for name, count in counts.items())
        for field in fields
    }
    registered = policy["campaign_caps"][key]
    if any(
        used[field] > registered[field] or (exact and used[field] != registered[field]) for field in fields
    ):
        raise ValueError("Successor aggregate reservation does not match the reviewed cap")
    return used


def external(path: Path, root: Path = ROOT) -> Path:
    resolved = path.resolve()
    if resolved.is_relative_to(root.resolve()):
        raise ValueError("Successor writable artifacts and registrations must live outside execution source")
    return resolved


def clean_source(base: str, branch: str, *, root: Path = ROOT) -> str:
    head = revision(root, "rev-parse", "HEAD")
    if (
        revision(root, "merge-base", PLAN, base) != PLAN
        or revision(root, "merge-base", base, head) != base
        or revision(root, "merge-base", base, "origin/main") != base
        or revision(root, "symbolic-ref", "--short", "HEAD") != branch
        or revision(root, "status", "--porcelain", "--untracked-files=all")
    ):
        raise ValueError("Successor execution must use the named clean branch from the frozen main base")
    return head


def source_record(base: str, branch: str, *, root: Path = ROOT) -> dict:
    """Bind the complete execution source and actual Linux interpreter for one route."""
    head = clean_source(base, branch, root=root)
    if platform.system() != "Linux" or sys.version_info[:2] != (3, 13):
        raise ValueError("Successor execution requires the frozen Linux Python 3.13 environment")
    files = source_closure(root)
    return {
        "execution_source_sha": head,
        "successor_base_sha": base,
        "results_base_sha": RESULTS_BASE,
        "branch": branch,
        "files": files,
        "closure_sha256": identity(files),
        "uv_lock_sha256": sha256(root / "uv.lock"),
        "python_sha256": sha256(Path(sys.executable).resolve()),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "numpy": version("numpy"),
        "catalog_sha256": sha256(root / "docs/angle-research/completion-circuit-sources.json"),
        "license_sha256": sha256(root / "LICENSE"),
        "notice_sha256": sha256(root / "NOTICE"),
    }


def tape_rows(events: Sequence[GateEvent]) -> list[list]:
    return [[gate.operation, list(gate.wires)] for gate in events]


def static_body(rows: Sequence[Sequence]) -> tuple[GateEvent, ...]:
    events = []
    for operation, wires in rows:
        if (
            STATIC_ARITY.get(operation) != len(wires)
            or any(type(wire) is not int or not 0 <= wire < 128 or wire == RAW_CHILD for wire in wires)
            or len(set(wires)) != len(wires)
        ):
            raise ValueError("Invalid static successor opcode, operand ownership or raw-child use")
        events.append(GateEvent(operation, tuple(wires)))
    return tuple(events)


def _wrapped(prepared: PreparedSlot, events: Sequence[GateEvent]) -> Member:
    layout = writer_layout(prepared)

    def writer(tape: GateTape, *_: object) -> None:
        tape.events.extend(events)

    return compose_member(prepared, Allocation(layout.width, layout.work_wires, ()), writer, route_b128)


def member_rows(member: Member) -> list[list]:
    return [[name, tape_rows(events)] for name, events in member.stages]


def verify_wrapped_member(
    prepared: PreparedSlot, rows: Sequence[Sequence], wrapper_hash: str, *, saved_member: list | None = None
) -> Member:
    """Verify a serialized endpoint body after the route-specific proof has passed."""
    member = _wrapped(prepared, static_body(rows))
    wrappers = [(name, tape_rows(events)) for name, events in member.stages if name != "writer"]
    charge = sum(gate_counts(events)["charged"] for name, events in member.stages if name != "writer")
    if identity(wrappers) != wrapper_hash or charge != 16:
        raise ValueError("Successor changed a fixed wrapper premise")
    if saved_member is not None and saved_member != member_rows(member):
        raise ValueError("Saved complete successor member differs from the verified stage composition")
    verify_member(member)
    return member


def _slot_premises(
    prepared: PreparedSlot, index: int, policy: dict, control: Member, control_sha: str
) -> dict:
    layout = writer_layout(prepared)
    physical = policy["physical_contract"]
    size = len(prepared.slot.physical_to_folded)
    if (
        size != physical["physical_addresses"]
        or len(prepared.slot.folded) != physical["legal_folded_addresses"]
    ):
        raise ValueError("Successor physical support or alias coverage differs")
    if (len(layout.address_wires), len(layout.output_wires), len(layout.work_wires), layout.width) != (
        physical["address_bits"],
        physical["active_word_bits"],
        physical["work_bits"],
        physical["allocated_width"],
    ):
        raise ValueError("Successor physical layout differs")
    shell = _wrapped(prepared, ())
    if [row for row in member_rows(shell) if row[0] != "writer"] != [
        row for row in member_rows(control) if row[0] != "writer"
    ]:
        raise ValueError("gate_inapplicable: successor wrappers differ from the bound historical stages")
    cut, both, aliases = _physical_entry(shell)
    one = (1 << size) - 1
    differences = tuple((plane ^ (plane >> size)) & one for plane in cut)
    if any(cut[wire] for wire in layout.work_wires) or any(
        differences[wire] for wire in (*layout.address_wires, RAW_CHILD)
    ):
        raise ValueError("Successor rank premise lost clean work or matched address inputs")
    delta = tuple(differences[wire] | (differences[wire] << size) for wire in layout.output_wires)
    return {
        "member": index,
        "binding": prepared.binding(),
        "layout": layout.record(),
        "wrapper": wrapper_record(prepared, route_b128),
        "historical_control_sha256": control_sha,
        "actual_physical_cases": both.bit_count(),
        "q7_alias_classes": aliases,
        "entry_columns_sha256": identity([hex(column) for column in cut]),
        "paired_differences_sha256": identity([hex(column) for column in differences]),
        "canonical_difference_rank_mod_constant": quotient_rank((one,), differences),
        "general_scalar_output_delta_rank": quotient_rank((both, *cut), delta),
    }


def bind_lanes(fixtures: Path, *, root: Path = ROOT) -> tuple[dict, dict[str, tuple[PreparedSlot, ...]]]:
    """Recover the verified historical source bindings and recompute actual rank witnesses."""
    policy = load_policy(root)
    prior = verify_review(root)
    pins = prior["fixture_bindings"]
    pinned_inputs(fixtures, {path: row["sha256"] for path, row in pins.items()})
    if prior["exact_family_allowance"] != str(allowance(policy)):
        raise ValueError("Successor and historical exact allowances differ")
    lanes = prepared_lanes(fixtures, root=root)
    with ZipFile(root / PREDECESSOR / "registered-pilot.zip") as archive:
        lane_records = {
            lane: [
                _slot_premises(slot, index, policy, *_control_member(archive, lane, index, slot))
                for index, slot in enumerate(slots)
            ]
            for lane, slots in lanes.items()
        }
    for members in lane_records.values():
        canonical = [record["canonical_difference_rank_mod_constant"] for record in members]
        general = [record["general_scalar_output_delta_rank"] for record in members[1:]]
        if (
            canonical != policy["economics"]["canonical"]["decoder_floors"]
            or general != policy["economics"]["general"]["later_body_floors"]
        ):
            raise ValueError(
                "gate_inapplicable: actual successor rank premises differ from the reviewed figures"
            )
    return {
        "schema": "angle-successor-physical-premises-v2",
        "policy_sha256": POLICY_SHA256,
        "fixture_bindings": pins,
        "exact_allowance": str(allowance(policy)),
        "lanes": lane_records,
    }, lanes


def canonical_prefix_admitted(
    paid: int, remaining_rank: int, ceiling: int, *, restored: bool, append_only: bool
) -> bool:
    if not restored or not append_only:
        raise ValueError("gate_inapplicable: canonical prefix bound needs a restored append-only cut")
    if any(type(value) is not int or value < 0 for value in (paid, remaining_rank, ceiling)):
        raise ValueError("Canonical prefix costs and ranks must be nonnegative integers")
    return paid + remaining_rank <= ceiling


def pilot_gate(
    policy: dict,
    route: str,
    *,
    body: int | None,
    premises: bool,
    encoder: int | None = None,
    matched_arms: bool = False,
) -> dict:
    if route not in {"selector", "base"} or any(
        value is not None and (type(value) is not int or value < 0) for value in (body, encoder)
    ):
        raise ValueError("Unknown successor route or invalid integral gate cost")
    if route == "selector" and body is not None and (encoder is None or body != 2 * encoder):
        raise ValueError("Complete canonical body must pay twice its literal encoder")
    if route == "base" and encoder is not None:
        raise ValueError("Canonical encoder pricing is outside the BASE model")
    strategy = "canonical" if route == "selector" else "general"
    cap = policy["economics"][strategy]["slot_zero_body_ceiling"]
    if not premises:
        status = "gate_inapplicable"
    elif body is None:
        status = "incomplete"
    elif body > cap:
        status = "complete_over_budget"
    elif route == "base" and not matched_arms:
        status = "blocked_incomplete_matched_pair"
    else:
        status = "pilot_admitted"
    return {
        "status": status,
        "complete_body_cost": body,
        "encoder_cost": encoder,
        "body_ceiling": cap,
        "family_entry": status == "pilot_admitted",
    }


def family_gate(
    policy: dict, route: str, prices: Sequence[int | None], *, premises: bool, composition_verified: bool
) -> dict:
    if (
        route not in {"selector", "base"}
        or len(prices) != SLOTS
        or any(value is not None and (type(value) is not int or value < 0) for value in prices)
    ):
        raise ValueError("A successor family ledger needs five ordered integral or missing prices")
    measured = (
        None
        if None in prices
        else policy["economics"]["wrapper_family_charge"]
        + (4 if route == "selector" else 2) * sum(value for value in prices if value is not None)
    )
    return {
        "complete_family_charge": measured,
        "exact_allowance": str(allowance(policy)),
        "gate_applicable": premises,
        "complete_family_verified": composition_verified and measured is not None,
        "cost_within_allowance": premises and measured is not None and measured <= allowance(policy),
        "family_admitted": premises
        and composition_verified
        and measured is not None
        and measured <= allowance(policy),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-root", type=Path, help="Verify actual lanes as well as policy")
    parser.add_argument(
        "--output", type=Path, help="Write the verified physical-premise ledger outside source"
    )
    args = parser.parse_args()
    if args.fixture_root is None:
        if args.output is not None:
            parser.error("--output requires --fixture-root")
        load_policy()
        print(POLICY_SHA256)
    else:
        record, _ = bind_lanes(external(args.fixture_root))
        if args.output is not None:
            write_json(external(args.output), record)
        print(identity(record))


if __name__ == "__main__":
    main()
