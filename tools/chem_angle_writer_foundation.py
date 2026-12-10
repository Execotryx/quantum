"""Reproduce the registered ANGLE composition controls and actual-map writer bounds."""

import argparse
import resource
from fractions import Fraction
from pathlib import Path
from typing import Any

from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.writer_bounds import (
    FirstCreation,
    MemberPremises,
    directional_writer_bound,
    legal_projected_ranks,
    workspace_allocations,
)
from qcompile.chemistry.writer_composition import (
    Allocation,
    Member,
    PreparedSlot,
    Router,
    Writer,
    compose_member,
    default_allocation,
    emit_paired_child,
    prepare_slot,
    verify_family,
    verify_member,
)
from qcompile.io import identity, sha256
from tools.chem_angle_writer_execution import CampaignOutput, verify_execution
from tools.chem_angle_writer_native import TABLES

ROOT = Path(__file__).resolve().parents[1]
ENCODINGS = ("affine", "selected560", "retained232")
EXPECTED = {
    "affine": {"prefix": 24_650, "paired-child": 6_235},
    "selected560": {"prefix": 25_210, "paired-child": 6_795},
    "retained232": {"prefix": 24_882, "paired-child": 6_467},
}
CONTROL_MEMORY = 1 << 30
POLICY = {
    "scope": "portable control reproduction",
    "lanes": ["original", "completed"],
    "encodings": list(ENCODINGS),
    "writers": ["prefix", "paired-child"],
    "allocation": {"historical": "preserved", "fair_affine": [14, 7]},
    "maximum_worker_bytes": CONTROL_MEMORY,
    "member_count": 5,
    "physical_addresses_per_visit": 2380,
}
BOUND_EXPECTED = {
    "original": {"selected560": (2580,), "retained232": (1924, 2494, 2634)},
    "completed": {"selected560": (2560,), "retained232": (1904, 2474, 2614)},
}


def stage_identity(member: Member) -> tuple[int, str]:
    stages = [
        (name, [(event.operation, event.wires) for event in events])
        for name, events in member.stages
        if name != "writer"
    ]
    overhead = sum(gate_counts(events)["charged"] for name, events in member.stages if name != "writer")
    return overhead, identity(stages)


def bound_report(
    lane: str, encoding: str, table_sha: str, members: list[Member], allowance: Fraction
) -> dict:
    ranks = [
        legal_projected_ranks(
            member.prepared.delta,
            table_sha256=table_sha,
            map_sha256=member.prepared.map_sha256,
            output_wires=member.prepared.active,
        )
        for member in members
    ]
    conditional_creations = encoding == "retained232"
    models = [
        MemberPremises(
            slot,
            rank,
            8,
            *stage_identity(member),
            low_creation=FirstCreation(57, "Require a separate first creation of each nonlinear low monomial")
            if conditional_creations
            else None,
            high_creation=FirstCreation(14, "Require fourteen additional disjoint high first creations")
            if conditional_creations
            else None,
        )
        for slot, (rank, member) in enumerate(zip(ranks, members, strict=True))
    ]
    result = directional_writer_bound(models, tuple(reversed(models)), allowance)
    observed = tuple(
        result["cases"][name]["combined"]
        for name in ("all_preparation_free", "first_low_creations_only", "first_low_and_high_creations")
        if result["cases"][name]["outcome"] == "conditional_lower_bound"
    )
    if observed != BOUND_EXPECTED[lane][encoding]:
        raise ValueError(f"{lane} {encoding} actual-map bounds differ from the expected controls: {observed}")
    return {
        "scope": "conditional separated natural-cache lower bounds on actual legal transitions",
        "prefix_and_paired_child_applicability": "not_applicable",
        "legal_rank_certificates": [rank.record() for rank in ranks],
        **result,
    }


def _family(
    prepared: list[PreparedSlot],
    writer: Writer,
    route: Router,
    *,
    fair_affine: bool,
) -> list[Member]:
    members = []
    for row in prepared:
        allocation = default_allocation(row)
        if fair_affine:
            fair = workspace_allocations(row.active, tuple(lease.wire for lease in row.leases))[0]
            allocation = Allocation(fair.width, fair.high, fair.low)
        member = compose_member(row, allocation, writer, route)
        verify_member(member)
        members.append(member)
    verify_family(members)
    return members


def run(registration: Path, expected_sha: str, fixtures: Path, assets: Path, output: Path) -> None:
    from tools.chem_angle_writer_controls import emit_prefix, load_lane, route_b128

    plan = verify_execution(ROOT, registration, expected_sha, fixture_root=fixtures, asset_root=assets)
    if plan["methods"].get("controls") != POLICY:
        raise ValueError("Foundation controls differ from the registered method")
    limit, _ = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < limit <= CONTROL_MEMORY:
        raise ValueError("Portable writer control requires its 1 GiB worker address-space cap")
    allowance = Fraction(plan["held_budget"]["sum_cap"])
    records = CampaignOutput(output)
    result: dict[str, Any] = {
        "registration_sha256": expected_sha,
        "scope": POLICY["scope"],
        "engineering_done": False,
        "functional": False,
        "responsive": False,
        "net_improvement": False,
        "budget_admitted": False,
        "native_verified": False,
        "source_qualified": False,
        "release_verified": False,
        "controls": [],
    }

    def finalize() -> None:
        result["peak_process_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        records.finish(result)

    for lane, (relative, npz_sha) in TABLES.items():
        asset = plan["assets"][plan["angle_lanes"][lane]["role"]]
        table = assets / relative if asset["outcome"] == "recovered_exact" else None
        if table is not None and sha256(table) != npz_sha:
            raise ValueError(f"{lane} control table differs from its registered NPZ")
        table_sha = npz_sha if table else plan["angle_lanes"][lane]["reviewed_reconstructed_words"]["sha256"]
        slots, encodings = load_lane(lane, fixtures, table=table)
        for encoding in ENCODINGS:
            prepared = [
                prepare_slot(slot, model) for slot, model in zip(slots, encodings[encoding], strict=True)
            ]
            for writer_name, writer in (("prefix", emit_prefix), ("paired-child", emit_paired_child)):
                for allocation_name in ("historical", "fair128") if encoding == "affine" else ("historical",):
                    family = _family(prepared, writer, route_b128, fair_affine=allocation_name == "fair128")
                    width = family[0].allocation.width
                    total = sum(gate_counts(member.events)["charged"] for member in family)
                    if total != EXPECTED[encoding][writer_name]:
                        raise ValueError(f"{lane} {encoding} {writer_name} unexpected total {total}")
                    base = f"{lane}/{encoding}/{writer_name}-{allocation_name}"
                    for slot, member in enumerate(family):
                        record = member.report()
                        record["event_tape"] = {
                            name: [(event.operation, event.wires) for event in events]
                            for name, events in member.stages
                        }
                        if not records.write_json(
                            f"{base}/slot-{slot}.json.gz",
                            record,
                            compressed=True,
                            lane=lane,
                            member=slot,
                        ):
                            finalize()
                            return
                    if encoding in BOUND_EXPECTED[lane] and writer_name == "paired-child":
                        if not records.write_json(
                            f"{lane}/{encoding}/bounds.json.gz",
                            bound_report(lane, encoding, table_sha, family, allowance),
                            compressed=True,
                        ):
                            finalize()
                            return
                    result["controls"].append(
                        {
                            "lane": lane,
                            "encoding": encoding,
                            "writer": writer_name,
                            "table_identity": table_sha,
                            "table_kind": "exact_npz" if table else "reconstructed_angle_words",
                            "allocation": allocation_name,
                            "width": width,
                            "per_traversal": total,
                            "combined": 2 * total,
                            "addresses_per_visit_per_member": len(family[0].prepared.slot.physical_to_folded),
                            "same_member_family_restoration": True,
                            "evidence_directory": base,
                        }
                    )

    result["outcome"] = "completed"
    result["functional"] = True
    result["engineering_done"] = True
    finalize()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registration", type=Path)
    parser.add_argument("registration_sha256")
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.registration, args.registration_sha256, args.fixtures, args.assets, args.output)


if __name__ == "__main__":
    main()
