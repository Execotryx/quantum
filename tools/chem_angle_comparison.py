"""Register and run an independent bounded ANGLE pilot on frozen main inputs."""

import argparse
import gzip
import json
import os
import resource
import time
from dataclasses import dataclass
from fractions import Fraction
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from random import Random
from zipfile import ZipFile

from qcompile.chemistry.circuit_attribution import catalog_index, make_sidecar, validate_sidecar
from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.writer_composition import (
    EXTERNAL,
    WRITER_WIDTH,
    Member,
    PreparedSlot,
    prepare_slot,
    verify_family,
    verify_member,
)
from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_block_campaign import CampaignBudget, CampaignStop, _paired_affine, _tape_bytes
from tools.chem_angle_global_witness import VISIT_ORDER, ConstructiveVisit, screen_constructive_counts
from tools.chem_angle_high_dictionary import _verify_folded
from tools.chem_angle_writer_controls import load_lane
from tools.chem_angle_writer_execution import (
    FOLLOWUP_LIMITS,
    ROOT,
    CampaignOutput,
    freeze_followup,
    revision,
    source_closure,
)
from tools.degree35_budget import trusted_registration

SCIENTIFIC_BASELINE = "14d65c109018e299742e45580e423c5443888683"
CATALOG = Path("docs/angle-research/circuit-sources.json")
CATALOG_SHA = "c8ac27088fc5396088b5cce4f48e7b4c2e77e5a7d67e4018a88cc96492951e30"
INTAKE = Path("docs/evidence/angle-main-three-plan-20261211")
INTAKE_SHA = "3c36b8dde0b4ce1bb7e6cf94197b61cac3b714f99a2e64968936b276ec29a60e"
CONTRACT_SHA = "e90e6b6f75e890b1041e431d76b83d20c1d61a9a5b53858d26b5ac7e180f50f7"
OPTIONS = {
    "joint_xag": "tools.chem_angle_joint_xag",
    "polytof_base": "tools.chem_angle_polytof_base",
    "endpoint_cache": "tools.chem_angle_endpoint_cache",
}
LANES = ("original", "completed")
PILOT_SECONDS = 600
MAX_RECIPES = 6
MAX_PROPOSALS = 12
CONTROL_CHARGE = 12_470
SCOPES = {"dirty_xor", "endpoint_exchange"}
OUTCOMES = (
    "complete_family",
    "portable_correct",
    "phase_proved",
    "competitive",
    "budget_admitted",
    "native_verified",
    "source_qualified",
    "portfolio_certified",
    "release_verified",
)


@dataclass(frozen=True)
class SlotInput:
    prepared: PreparedSlot
    words: tuple[int, ...]
    work: tuple[int, ...]
    baseline: Member
    binding: dict


def available_options() -> tuple[str, ...]:
    """List pilots whose implementations are present in this checkout."""
    return tuple(option for option, name in OPTIONS.items() if find_spec(name) is not None)


def _load_option(option: str):
    if option not in available_options():
        raise ValueError(f"ANGLE comparison option is unavailable in this checkout: {option}")
    return import_module(OPTIONS[option])


def _recipe_policy(option: str) -> dict[str, list[int | None]]:
    module = _load_option(option)
    recipes = module.PILOT_RECIPES
    if not 1 <= len(recipes) <= MAX_RECIPES or 2 * sum(map(len, recipes.values())) > MAX_PROPOSALS:
        raise ValueError("Too many registered pilot recipes or primary proposals")
    for label, seeds in recipes.items():
        if not label or not seeds or tuple(seeds) not in ((None,), (0,), (0, 1)):
            raise ValueError("Expected deterministic recipe or ordered registered seed prefix")
    return {name: list(seeds) for name, seeds in recipes.items()}


def _verify_intake() -> dict:
    if (
        sha256(ROOT / CATALOG) != CATALOG_SHA
        or sha256(ROOT / INTAKE / "intake.zip") != INTAKE_SHA
        or sha256(ROOT / INTAKE / "comparison-contract.md") != CONTRACT_SHA
    ):
        raise ValueError("Comparison archive, contract or circuit catalog identity changed")
    catalog = read_json(ROOT / CATALOG)
    if catalog["baseline_commit"] != SCIENTIFIC_BASELINE:
        raise ValueError("Circuit sources refer to the wrong scientific baseline")
    catalog_index(catalog)
    return catalog


def freeze(option: str, fixture: Path, assets: Path, dependencies: dict[str, Path]) -> dict:
    _verify_intake()
    if revision(ROOT, "merge-base", SCIENTIFIC_BASELINE, "HEAD") != SCIENTIFIC_BASELINE:
        raise ValueError("Option source is outside the frozen scientific lineage")
    module = _load_option(option)
    if not dependencies.keys() <= set(getattr(module, "DEPENDENCY_ROLES", ())):
        raise ValueError("Unregistered dependency role")
    parent = freeze_followup(ROOT, fixture, assets)
    policy = _recipe_policy(option)
    return {
        **parent,
        "schema": "angle-writer-comparison-execution-v1",
        "option_id": option,
        "scientific_baseline": SCIENTIFIC_BASELINE,
        "contract_sha256": CONTRACT_SHA,
        "intake_zip_sha256": INTAKE_SHA,
        "source_catalog_sha256": CATALOG_SHA,
        "policy": policy,
        "recipe_order": list(policy),
        "method_policy": getattr(module, "METHOD_POLICY", {}),
        "dependencies": {
            role: {"path": str(path.resolve()), "sha256": sha256(path)}
            for role, path in sorted(dependencies.items())
        },
        "limits": {
            **FOLLOWUP_LIMITS,
            "pilot_seconds": PILOT_SECONDS,
            "recipe_slots": MAX_RECIPES,
            "primary_proposals": MAX_PROPOSALS,
            "computational_threads": 1,
        },
        "domain": {
            "folded_bits": 11,
            "entries": 2048,
            "legal_folded": 1228,
            "physical": 2380,
            "raw_child": 7,
            "interior_work": 21,
            "local_width": 128,
            "zero_extension": True,
        },
        "outcomes": dict.fromkeys(OUTCOMES, False),
    }


class PilotSession:
    """Own common receipts, exact baseline slots and proposal limits for a single option."""

    def __init__(self, registration: dict, fixture: Path, records: CampaignOutput) -> None:
        self.registration = registration
        self.fixture = fixture
        self.records = records
        self.dependencies = {role: Path(row["path"]) for role, row in registration["dependencies"].items()}
        self.catalog = read_json(ROOT / CATALOG)
        self._lanes: dict[str, tuple] = {}
        self._slots: dict[tuple[str, int], SlotInput] = {}
        self._members: dict[str, Member] = {}
        self._verified_reports: dict[str, str] = {}
        self._screens: dict[str, dict] = {}
        self._requests: list[tuple[str, int, str, int | None]] = []
        self._selected_recipe: dict[str, str] = {}
        self._campaign_budget = CampaignBudget(FOLLOWUP_LIMITS)

    def member_budget(self, lane: str, index: int):
        if lane not in self._selected_recipe or index not in range(1, 5):
            raise ValueError("A later member requires a selected lane and registered position")
        return self._campaign_budget.compute(lane, index)

    def retain_bytes(self, relative: str, payload: bytes) -> None:
        if not self.records.write_bytes(relative, payload):
            raise CampaignStop("recording_limit")

    def retain(self, relative: str, record: object, compressed: bool = False) -> None:
        if not self.records.write_json(relative, record, compressed=compressed):
            raise CampaignStop("recording_limit")

    def slot(self, lane: str, index: int) -> SlotInput:
        if lane not in LANES or not 0 <= index < 5:
            raise ValueError("Unknown frozen ANGLE slot")
        key = (lane, index)
        if key in self._slots:
            return self._slots[key]
        if lane not in self._lanes:
            self._lanes[lane] = load_lane(lane, self.fixture)
        slots, encodings = self._lanes[lane]
        prepared = prepare_slot(slots[index], encodings["affine"][index])
        work = (*range(EXTERNAL, WRITER_WIDTH), *(lease.wire for lease in prepared.leases))
        words = tuple(prepared.delta.get(address, 0) for address in range(2048))
        if (
            len(prepared.slot.folded) != 1228
            or len(prepared.active) != 95
            or len(work) != 21
            or len(prepared.slot.physical_to_folded) != 2380
            or len(set(work)) != 21
        ):
            raise ValueError("Comparison input differs from frozen B128 ownership or domain")
        archive_name = f"{lane}/families/affine/slot-{index}.json.gz"
        with ZipFile(ROOT / self.registration["review"]["campaign"]["path"]) as archive:
            archived = json.loads(gzip.decompress(archive.read(archive_name)))
        archived_member = archived["member"]
        binding = prepared.binding()
        prepared.check_binding({key: archived_member[key] for key in binding})
        baseline = _paired_affine(prepared)
        verify_member(baseline)
        result = SlotInput(
            prepared,
            words,
            work,
            baseline,
            {
                **binding,
                "lane": lane,
                "member_index": index,
                "zero_extended_words_sha256": identity(words),
                "physical_alias_sha256": identity(prepared.slot.physical_to_folded),
                "certified_interior_work": list(work),
            },
        )
        self._slots[key] = result
        receipt = self._record_tape(
            lane,
            index,
            "paired-child-affine",
            baseline,
            sources={"temporary-and-2018": "method_adapted", "toffoli-jones-2013": "comparison_only"},
            guarantee_scope="endpoint_exchange",
            descriptors={"role": "matched control"},
            checked_folded=0,
        )
        self.retain(f"inputs/{lane}-{index}.json", {**result.binding, "control": receipt})
        return result

    def begin(self, lane: str, index: int, recipe: str, seed: int | None = None) -> int:
        request = (lane, index, recipe, seed)
        if lane not in LANES or not 0 <= index < 5 or recipe not in self.registration["policy"]:
            raise ValueError("Proposal is outside the registered chart and recipe inventory")
        if seed not in self.registration["policy"][recipe] or request in self._requests:
            raise ValueError("Unexpected seed or repeated primary proposal")
        if index == 0 and sum(row[1] == 0 for row in self._requests) >= MAX_PROPOSALS:
            raise CampaignStop("primary_proposal_limit")
        if index > 0 and self._selected_recipe.get(lane) != recipe:
            raise ValueError("Later members require the frozen in-lane passing pilot recipe")
        number = len(self._requests)
        self._requests.append(request)
        self.retain(
            f"requests/{number:02d}.json",
            {"lane": lane, "member_index": index, "recipe": recipe, "seed": seed},
        )
        return number

    def select_recipe(self, lane: str, report: dict) -> None:
        screen = self.screen(lane, (report,))
        if report["member_index"] != 0 or screen["outcome"] == "rejected_constructive_completion":
            raise ValueError("Selection requires a passing emitted slot-0 cost screen")
        recipe = report["recipe"]
        if lane in self._selected_recipe or recipe not in self.registration["policy"]:
            raise ValueError("An in-lane recipe can be frozen only once")
        self._selected_recipe[lane] = recipe
        self.retain(f"selection-{lane}.json", {"member_id": report["member_id"], "recipe": recipe})

    def _record_tape(
        self,
        lane: str,
        index: int,
        recipe: str,
        member: Member,
        *,
        sources: dict[str, str],
        guarantee_scope: str,
        descriptors: dict,
        checked_folded: int,
        research_tools: dict | None = None,
    ) -> dict:
        from hashlib import sha256 as sha_bytes

        payload = _tape_bytes(member, {})
        digest = sha_bytes(payload).hexdigest()
        member_id = f"{lane}-{index}-{len(self._members):03d}"
        name = f"circuits/{member_id}"
        sidecar = make_sidecar(
            circuit_sha256=digest,
            catalog_sha256=CATALOG_SHA,
            project_commit=self.registration["source"]["head"],
            sources=sources,
            adaptation=f"{self.registration['option_id']}: {recipe}; {guarantee_scope}",
            research_tools=research_tools,
        )
        sidecar["dependency_hashes"] = {
            role: pin["sha256"] for role, pin in self.registration["dependencies"].items()
        }
        validate_sidecar(sidecar, self.catalog, circuit_sha256=digest, catalog_sha256=CATALOG_SHA, root=ROOT)
        self.retain_bytes(f"{name}.tape.json.gz", payload)
        self.retain(f"{name}.sources.json", sidecar)
        self._members[member_id] = member
        summary = member.report()
        stages = {label: gate_counts(events) for label, events in member.stages}
        body = stages["writer"]["charged"]
        wrapper = sum(counts["charged"] for label, counts in stages.items() if label != "writer")
        return {
            "member_id": member_id,
            "lane": lane,
            "member_index": index,
            "recipe": recipe,
            "artifact": f"{name}.tape.json.gz",
            "attribution": f"{name}.sources.json",
            "circuit_sha256": digest,
            "guarantee_scope": guarantee_scope,
            "portable_correct": True,
            "folded_dirty_cases": checked_folded,
            "physical_addresses_per_endpoint": 2380,
            "phase_proved": False,
            "native_verified": False,
            "native_serialized_width": None,
            "portable_allocated_width": summary["width"],
            "maximum_wire_touched": summary["maximum_wire_touched"],
            "work_reserved": len(member.allocation.caches),
            "body_charge": body,
            "wrapper_charge": wrapper,
            "charge": body + wrapper,
            "stages": stages,
            "descriptors": descriptors,
        }

    def record_member(
        self,
        lane: str,
        index: int,
        recipe: str,
        member: Member,
        *,
        source_ids: tuple[str, ...],
        guarantee_scope: str,
        descriptors: dict,
        research_tools: dict | None = None,
        source_roles: dict[str, str] | None = None,
    ) -> dict:
        if not any(request[:3] == (lane, index, recipe) for request in self._requests):
            raise ValueError("A retained circuit requires a registered primary proposal")
        if guarantee_scope not in SCOPES:
            raise ValueError("Unrecognized circuit guarantee scope")
        slot = self.slot(lane, index)
        member.prepared.check_binding(slot.prepared.binding())
        member.allocation.validate(slot.prepared)
        if member.allocation.width != WRITER_WIDTH or not set(member.allocation.caches) <= set(slot.work):
            raise ValueError("Candidate exceeds the held physical allocation")
        verify_member(member)
        checked = _verify_folded(member, slot.baseline, Random(0)) if guarantee_scope == "dirty_xor" else 0
        roles = {
            "temporary-and-2018": "method_adapted",
            "toffoli-jones-2013": "comparison_only",
            **dict.fromkeys(source_ids, "method_adapted"),
            **(source_roles or {}),
            **dict.fromkeys(research_tools or {}, "research_tool_used"),
        }
        report = self._record_tape(
            lane,
            index,
            recipe,
            member,
            sources=roles,
            guarantee_scope=guarantee_scope,
            descriptors=descriptors,
            checked_folded=checked,
            research_tools=research_tools,
        )
        self.retain(f"members/{report['member_id']}.json", report)
        self._verified_reports[report["member_id"]] = identity(report)
        return report

    def screen(self, lane: str, reports) -> dict:
        selected = {}
        for report in reports:
            index = report["member_index"]
            if (
                lane != report["lane"]
                or index in selected
                or self._verified_reports.get(report["member_id"]) != identity(report)
            ):
                raise ValueError("Cost screen needs distinct verified members in one lane")
            selected[index] = report
        if len({report["recipe"] for report in selected.values()}) > 1:
            raise ValueError("Cost screen cannot mix recipe families")
        complete = set(selected) == set(range(5))
        if complete:
            verify_family(tuple(self._members[selected[index]["member_id"]] for index in range(5)))
        visits = tuple(
            ConstructiveVisit(
                direction, index, selected[index]["body_charge"], selected[index]["wrapper_charge"]
            )
            for direction, index in VISIT_ORDER
            if index in selected
        )
        allowance = Fraction(self.registration["held_budget"]["sum_cap"])
        gate = screen_constructive_counts(visits, allowance)
        charge = gate["optimistic_charge"]
        result = {
            **gate,
            "lane": lane,
            "member_ids": [selected[index]["member_id"] for index in sorted(selected)],
            "forward": [selected[index]["charge"] if index in selected else None for index in range(5)],
            "return": [
                selected[index]["charge"] if index in selected else None for index in reversed(range(5))
            ],
            "competitive": complete and charge < CONTROL_CHARGE,
            "cost_within_allowance": complete and charge <= allowance,
            "budget_admitted": complete
            and charge <= allowance
            and all(report["phase_proved"] for report in selected.values()),
        }
        if complete:
            self._screens[lane] = result
        return result


def run(path: Path, digest: str, fixture: Path, assets: Path, output: Path) -> dict:
    start = time.monotonic()
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    if not 0 < soft <= hard <= FOLLOWUP_LIMITS["worker_memory_bytes"]:
        raise ValueError("Comparison pilot needs the registered 1 GiB worker ceiling")
    if any(
        os.environ.get(key) != "1" for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
    ):
        raise ValueError("Set all numerical runtime thread limits to one before starting the worker")
    plan = trusted_registration(path, digest)
    dependencies = {role: Path(row["path"]) for role, row in plan["dependencies"].items()}
    if plan != freeze(plan["option_id"], fixture, assets, dependencies):
        raise ValueError("Comparison registration changed before execution")
    records = CampaignOutput(
        output,
        limit=FOLLOWUP_LIMITS["retained_output_bytes"],
        final_reserve=FOLLOWUP_LIMITS["reserved_finalization_bytes"],
    )
    session = PilotSession(plan, fixture, records)
    result = {
        "schema": "angle-writer-comparison-pilot-v1",
        "scientific_baseline": SCIENTIFIC_BASELINE,
        "option_id": plan["option_id"],
        "execution_sha256": digest,
        "source": {"head": plan["source"]["head"], "closure_sha256": plan["source"]["closure_sha256"]},
        "limits": plan["limits"],
        "recipe_order": plan["recipe_order"],
        "source_catalog_sha256": CATALOG_SHA,
        "contract_sha256": CONTRACT_SHA,
        "domain": plan["domain"],
        "stage_blockers": plan["stage_blockers"],
        "matched_control_combined_charge": CONTROL_CHARGE,
        "portable_metric": "exact unconditional CCX/INIT_AND count with portable repayment/value replay",
        "official_metric_sha256": plan["backend"]["metric_sha256"] if plan["backend"] else None,
        "public_boundary": "same member on both visits; preserve raw child/selection and restore scratch",
        "outcomes": dict.fromkeys(OUTCOMES, False),
        "outcome": "pilot_incomplete",
    }
    try:
        session.retain_bytes("registration.json", path.read_bytes())
        module = _load_option(plan["option_id"])
        budget = CampaignBudget({**FOLLOWUP_LIMITS, "campaign_wall_seconds": PILOT_SECONDS})
        with budget.compute("two-lane-pilot"):
            detail = module.pilot(session)
        session.retain("pilot.json", detail)
        if session._selected_recipe and (expand := getattr(module, "expand", None)) is not None:
            session.retain("expanded.json", expand(session, detail))
        original_screen = session._screens.get("original", {})
        result["outcomes"].update(
            {
                name: original_screen[name]
                for name in ("complete_family", "competitive", "budget_admitted")
                if name in original_screen
            }
        )
        result["outcomes"]["portable_correct"] = bool(original_screen.get("complete_family"))
        result["lane_screens"] = session._screens
        result["outcome"] = "bounded_pilot_complete"
        result["pilot_sha256"] = sha256(output / "pilot.json")
        for role, dependency in dependencies.items():
            if sha256(dependency) != plan["dependencies"][role]["sha256"]:
                raise ValueError(f"Comparison dependency changed during execution: {role}")
        if source_closure(ROOT) != plan["source"]["files"]:
            raise ValueError("Comparison source closure changed during execution")
        session.retain(
            "manifest.json.gz",
            {
                entry.relative_to(output).as_posix(): {"bytes": entry.stat().st_size, "sha256": sha256(entry)}
                for entry in sorted(output.rglob("*"))
                if entry.is_file()
            },
            compressed=True,
        )
    except CampaignStop as stop:
        result.update(outcome="budget_limited", stop_reason=str(stop))
    except MemoryError:
        result.update(outcome="budget_limited", stop_reason="worker_address_space")
    except (OSError, ValueError) as error:
        result.update(outcome="failed", failure=f"{type(error).__name__}: {error}")
    result.update(
        primary_proposals=sum(row[1] == 0 for row in session._requests),
        later_proposals=sum(row[1] != 0 for row in session._requests),
        elapsed_seconds=time.monotonic() - start,
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    return records.finish(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register")
    register.add_argument("option", choices=available_options())
    register.add_argument("registration", type=Path)
    register.add_argument("--dependency", action="append", default=[], metavar="ROLE=PATH")
    execute = commands.add_parser("run")
    execute.add_argument("registration", type=Path)
    execute.add_argument("sha256")
    execute.add_argument("output", type=Path)
    for command in (register, execute):
        command.add_argument("--fixture-root", required=True, type=Path)
        command.add_argument("--asset-root", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "register":
        dependencies = {}
        for value in args.dependency:
            role, equals, path = value.partition("=")
            if not equals or not role or not path or role in dependencies:
                parser.error("Use exactly one ROLE=PATH for each dependency")
            dependencies[role] = Path(path)
        write_json(args.registration, freeze(args.option, args.fixture_root, args.asset_root, dependencies))
    else:
        result = run(args.registration, args.sha256, args.fixture_root, args.asset_root, args.output)
        if result["outcome"] != "bounded_pilot_complete":
            raise SystemExit(2)


if __name__ == "__main__":
    main()
