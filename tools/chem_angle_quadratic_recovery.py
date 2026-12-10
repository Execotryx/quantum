"""Discover and semantically replay quadratic recovery on complete ANGLE endpoints."""

import argparse
import gzip
import json
import os
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from time import monotonic_ns
from typing import Any

import numpy as np

from qcompile.chemistry.endpoint_recovery import RelationSpace, WordRecovery, quadratic_relations
from qcompile.chemistry.recovery_quotient import AffineReduction, FramedRecovery
from qcompile.chemistry.recovery_search import (
    COMPACT_POLICY,
    HISTORICAL_POLICY,
    POLICIES,
    POLICY,
    QuotientBasis,
    SearchLimits,
    replay,
    search,
)
from qcompile.chemistry.representation import batch_words
from qcompile.io import canonical_json, identity, sha256, write_json
from tools.chem_angle_research import check_stage, reference_registration, verify_registration
from tools.chem_b128_pad_address import PADDED_ROWS, RAW_ROWS, addresses
from tools.chem_endpoint_products import word_masks
from tools.degree35_budget import ROOT, trusted_registration, unique_object

ADDRESS_MODES = {"raw-routed": 12, "folded": 11}
PACKETS, PACKET_SIZE, WORD_SIZE = 5, 15, 7
DEFAULT_LEDGER_BYTES = 16 << 20
MAX_SLOT_BYTES = 128 << 20
SCHEMAS = {POLICY: "angle-quotient-recovery-result-v2", COMPACT_POLICY: "angle-quotient-recovery-result-v3"}
SOURCE = (
    "src/qcompile/chemistry/endpoint_frames.py",
    "src/qcompile/chemistry/endpoint_recovery.py",
    "src/qcompile/chemistry/quadratic_compiler.py",
    "src/qcompile/chemistry/recovery_quotient.py",
    "src/qcompile/chemistry/recovery_search.py",
    "src/qcompile/chemistry/representation.py",
    "src/qcompile/portfolio.py",
    "src/qcompile/reference/scoring.py",
    "tools/chem_angle_quadratic_recovery.py",
    "tools/chem_b128_pad_address.py",
    "tools/chem_endpoint_products.py",
)


def register(
    asset: Path,
    sha: str,
    output: Path,
    *,
    combos: int,
    panel: int,
    seconds: int,
    ledger_bytes: int = DEFAULT_LEDGER_BYTES,
    address_mode: str = "raw-routed",
    slots: Sequence[int] = tuple(range(PACKETS)),
    policy: str = POLICY,
    parent_plan: Path | None = None,
    parent_sha256: str | None = None,
) -> str:
    plan = reference_registration(ROOT, asset, sha, "table")
    limits = SearchLimits(combos, seconds, ledger_bytes)
    if (
        not 10 <= panel <= 2 * RAW_ROWS
        or combos > 4096
        or seconds > 1200
        or ledger_bytes > DEFAULT_LEDGER_BYTES
    ):
        raise ValueError("Recovery exceeds the initial registered bounds")
    if (
        address_mode not in ADDRESS_MODES
        or policy not in POLICIES
        or not slots
        or tuple(sorted(set(slots))) != tuple(slots)
        or not all(type(index) is int and 0 <= index < PACKETS for index in slots)
    ):
        raise ValueError("Invalid recovery policy, address chart or selected packet order")
    if (parent_plan is None) != (parent_sha256 is None):
        raise ValueError("The parent plan must have an independently expected digest")

    source = plan["execution_inputs"]["source"]
    for path in SOURCE:
        source[path] = sha256(ROOT / path)
    if parent_plan is not None and parent_sha256 is not None:
        parent = parent_plan.resolve().relative_to(ROOT).as_posix()
        plan["parent"] = {"path": parent, "sha256": parent_sha256}
        _verify_parent(plan, asset, sha)
        helper = "tools/chem_angle_post_review.py"
        source[helper] = sha256(ROOT / helper)
    plan["execution_inputs"]["source_inventory_sha256"] = identity(source)
    plan["recovery"] = {
        "policy": policy,
        "limits": asdict(limits),
        "panel": panel,
        "address_mode": address_mode,
        "slots": list(slots),
    }
    write_json(output, plan)
    return sha256(output)


def _verify_parent(plan: dict, asset: Path, digest: str) -> None:
    if "parent" not in plan:
        return
    from tools.chem_angle_post_review import verify_execution

    parent = plan["parent"]
    validated = verify_execution(ROOT, ROOT / parent["path"], parent["sha256"], "table")
    name = asset.resolve().relative_to(ROOT).as_posix()
    if not any(
        record["original_repository_path"] == name and record["expected_sha256"] == digest
        for record in validated["inputs_by_stage"]["table"].values()
    ):
        raise ValueError("Recovery table is outside the post-review execution inputs")


def discovery_indices(count: int, panel: int) -> tuple[int, ...]:
    # Include the partial header, the first body row, and both endpoint visits.
    anchors = (0, 75, 76, 127, 128, count - 1, count, count + 75, count + 76, 2 * count - 1)
    kept = set(anchors[:panel])
    for index in range(panel):
        if len(kept) == panel:
            break
        kept.add(index * (2 * count - 1) // max(1, panel - 1))
    return tuple(sorted(kept))


def verify_witnesses(
    states: tuple[tuple[int, int], ...],
    witnesses: Sequence[WordRecovery],
    reduction: AffineReduction | None = None,
) -> list[dict]:
    verified = []
    for witness in witnesses:
        if reduction is None:
            mapping = witness
            width = witness.address_bits
        else:
            mapping = FramedRecovery(reduction, witness)
            width = reduction.address_bits
        target = 1 << (mapping.target - width)
        recoded = tuple((address, mapping.apply(address, word)) for address, word in states)
        if any(word & target for _, word in recoded) or any(
            mapping.apply(address, coded, inverse=True) != original
            for (address, coded), (_, original) in zip(recoded, states, strict=True)
        ):
            raise ValueError("A discovered recovery fails its full-support inverse")
        verified.append(
            {
                **asdict(witness),
                "physical_target": mapping.target,
                "charged_frame_per_direction": mapping.charge,
                "expanded_ccx": len(witness.compiled.polynomial.products),
                "schedule": witness.compiled.record(),
                "support_rows": len(states),
                "recoded_sha256": identity(recoded),
                "original_words_sha256": identity(tuple(word for _, word in states)),
                "injective_projection": True,
            }
        )
    return verified


@dataclass(frozen=True)
class Packet:
    index: int
    support: tuple[tuple[int, int], ...]
    columns: tuple[int, ...]


@dataclass(frozen=True)
class Table:
    npz_sha: str
    words_sha: str
    tree_sha: str
    address_mode: str
    routed: tuple[int, ...]
    sample: tuple[int, ...]
    packets: tuple[Packet, ...]

    @property
    def address_bits(self) -> int:
        return ADDRESS_MODES[self.address_mode]

    def record(self) -> dict:
        order = list(range(12))
        if self.address_mode == "folded":
            order.remove(7)
        return {
            "factorization_sha256": self.npz_sha,
            "table_sha256": self.words_sha,
            "tree_sha256": self.tree_sha,
            "route_sha256": identity(self.routed),
            "address_mode": self.address_mode,
            "address_physical_order": order,
            "address_bits": self.address_bits,
            "word_bits": PACKET_SIZE * WORD_SIZE,
            "retains_raw_child_as_search_coordinate": 7 in order,
            "legal_addresses": RAW_ROWS,
            "rows_per_slot": 2 * RAW_ROWS,
            "discovery_indices": self.sample,
        }


def open_table(plan: dict, asset: Path) -> Table:
    admission = check_stage(ROOT, plan, "table")
    if admission["blockers"]:
        raise FileNotFoundError(f"Blocked table inputs: {admission['blockers']}")
    name = asset.resolve().relative_to(ROOT).as_posix()
    digest = plan["execution_inputs"]["table"].get(name)
    if digest is None or sha256(asset) != digest:
        raise ValueError("Factorization is outside the registered table inventory")
    _verify_parent(plan, asset, digest)
    with np.load(asset, allow_pickle=False) as data:
        words = data["angle_words"]
        tree_sha = identity(data["tree_edges"].tolist())
    if words.shape != (RAW_ROWS, PACKETS * PACKET_SIZE):
        raise ValueError("The registered table must contain all legal B128 addresses and 75 columns")
    settings = plan["recovery"]
    mode = settings["address_mode"]
    parent, local = addresses(compact_header=True)
    raw_child = np.arange(RAW_ROWS, dtype=np.int64) & PADDED_ROWS
    routed = tuple(map(int, local | (parent << 7) if mode == "folded" else local | raw_child | (parent << 8)))
    labels = routed * 2
    address_columns = word_masks(np.asarray(labels, dtype=np.int64).reshape(-1, 1), ADDRESS_MODES[mode])
    parts, _ = batch_words(words, PACKET_SIZE, WORD_SIZE)
    previous = np.zeros_like(parts[0])
    packets = []
    powers = tuple(1 << (WORD_SIZE * column) for column in range(PACKET_SIZE))
    for index, packet in enumerate(parts):
        if index in settings["slots"]:
            paired = np.vstack((previous, packet))
            packed = tuple(
                sum(int(word) * scale for word, scale in zip(row, powers, strict=True)) for row in paired
            )
            support = tuple(zip(labels, packed, strict=True))
            if mode == "folded":
                for visit in (support[:RAW_ROWS], support[RAW_ROWS:]):
                    aliases: dict[int, int] = {}
                    if any(aliases.setdefault(address, word) != word for address, word in visit):
                        raise ValueError("Folded physical aliases have distinct endpoint words")
            packets.append(Packet(index, support, (*address_columns, *word_masks(paired, WORD_SIZE))))
        previous = packet
    sample = discovery_indices(RAW_ROWS, settings["panel"])
    return Table(digest, identity(words.tolist()), tree_sha, mode, routed, sample, tuple(packets))


def _prepare(table: Table, packet: Packet) -> tuple[RelationSpace, AffineReduction, QuotientBasis]:
    space = quadratic_relations(packet.columns, len(packet.support), table.sample)
    reduction = AffineReduction.from_support(
        packet.support, table.address_bits, PACKET_SIZE * WORD_SIZE, space.affine_basis
    )
    return space, reduction, QuotientBasis.build(space, reduction)


def _record(result: dict, path: Path) -> str:
    raw = canonical_json(result)
    if len(raw) > MAX_SLOT_BYTES:
        raise ValueError("Recovery artifact exceeds the fixed complete-basis envelope")
    with path.open("xb") as target, gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=0) as writer:
        writer.write(raw)
    return sha256(path)


def _read_record(path: Path, expected: str) -> dict:
    if sha256(path) != expected:
        raise ValueError("Retained recovery ledger digest mismatch")
    with gzip.open(path, "rb") as stream:
        raw = stream.read(MAX_SLOT_BYTES + 1)
    if len(raw) > MAX_SLOT_BYTES:
        raise ValueError("Retained recovery ledger exceeds its validation envelope")
    return json.loads(raw, object_pairs_hook=unique_object)


def _binding(plan: Path, plan_sha: str, asset: Path) -> tuple[dict, Table, SearchLimits]:
    registration = verify_registration(ROOT, plan, plan_sha)
    if registration["requested_stage"] != "table" or registration["recovery"].get("policy") not in POLICIES:
        raise ValueError("Quadratic replay requires a registered successor table policy")
    return registration, open_table(registration, asset), SearchLimits(**registration["recovery"]["limits"])


def _slot_summary(
    packet: Packet,
    space: RelationSpace,
    reduction: AffineReduction,
    basis: QuotientBasis,
    result: dict,
    witnesses: Sequence[WordRecovery],
) -> dict[str, Any]:
    return {
        "slot": packet.index,
        "support_sha256": identity(packet.support),
        "affine_rank": space.affine_rank,
        "affine_nullity": len(space.affine_basis),
        "quadratic_rank": 1 + len(packet.columns) + len(space.pairs) - len(space.basis),
        "quadratic_nullity": len(space.basis),
        "sampled_nullity": space.sampled_nullity,
        "reduced_basis_dimension": len(basis.reduced_basis),
        "clean_word_rank": len(reduction.clean_equations),
        **{key: value for key, value in result.items() if key != "attempts"},
        "witnesses": verify_witnesses(packet.support, witnesses, reduction),
    }


def _result_header(plan: dict, plan_sha: str, asset: Path, table: Table, summaries: list[dict]) -> dict:
    capped = any(slot["outcome"] == "budget_limited" for slot in summaries)
    found = any(slot["witnesses"] for slot in summaries)
    policy = plan["recovery"]["policy"]
    return {
        "schema_version": 3 if policy == COMPACT_POLICY else 2,
        "format": SCHEMAS[policy],
        "registration_sha256": plan_sha,
        "data_kind": "registered_table",
        "factorization_path": asset.resolve().relative_to(ROOT).as_posix(),
        **table.record(),
        "policy": policy,
        **({"predecessor_policy": POLICY} if policy == COMPACT_POLICY else {}),
        "unreplayed_historical_policy": HISTORICAL_POLICY,
        "limits": plan["recovery"]["limits"],
        "slots": summaries,
        "outcome": "budget_limited" if capped else ("completed" if found else "rejected"),
        "evidence_level": "portable_algebra",
        "promotion_eligible": False,
    }


def discover(plan_path: Path, expected_sha: str, asset: Path, output: Path) -> dict:
    plan, table, limits = _binding(plan_path, expected_sha, asset)
    output.mkdir(parents=True, exist_ok=False)
    summaries = []
    policy = plan["recovery"]["policy"]
    for packet in table.packets:
        started = monotonic_ns()
        space, reduction, basis = _prepare(table, packet)
        result, witnesses = search(basis, reduction, limits, started=started, policy=policy)
        name = f"slot-{packet.index}.json.gz"
        digest = _record({"basis": basis.record(space, reduction), "search": result}, output / name)
        summary = _slot_summary(packet, space, reduction, basis, result, witnesses)
        summaries.append({**summary, "ledger": {"path": name, "sha256": digest}})
    response = _result_header(plan, expected_sha, asset, table, summaries)
    temporary = output / ".result.json"
    write_json(temporary, response)
    os.replace(temporary, output / "result.json")
    return response


def verify_result(plan_path: Path, plan_sha: str, result: Path, result_sha: str) -> None:
    record = trusted_registration(result, result_sha)
    if record.get("format") not in SCHEMAS.values() or record.get("registration_sha256") != plan_sha:
        raise ValueError("Recovery receipt does not match the registered successor protocol")
    relative = Path(record["factorization_path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Invalid registered factorization locator")
    asset = ROOT / relative
    plan, table, limits = _binding(plan_path, plan_sha, asset)
    policy = plan["recovery"]["policy"]
    if record["format"] != SCHEMAS[policy]:
        raise ValueError("Recovery receipt uses a different registered artifact schema")
    summaries = []
    for packet, summary in zip(table.packets, record["slots"], strict=True):
        ledger = summary["ledger"]
        if ledger["path"] != f"slot-{packet.index}.json.gz":
            raise ValueError("Recovery ledger path differs from the declared slot")
        details = _read_record(result.parent / ledger["path"], ledger["sha256"])
        space, reduction, basis = _prepare(table, packet)
        if identity(details["basis"]) != identity(basis.record(space, reduction)):
            raise ValueError(
                "Retained affine, sample, refinement or canonical basis differs from full support"
            )
        witnesses = replay(basis, reduction, limits, details["search"], policy=policy)
        rebuilt = _slot_summary(packet, space, reduction, basis, details["search"], witnesses)
        summaries.append({**rebuilt, "ledger": ledger})
    if identity(record) != identity(_result_header(plan, plan_sha, asset, table, summaries)):
        raise ValueError("Recovery outcome, witnesses or table identities differ from replay")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    freeze = sub.add_parser("register")
    freeze.add_argument("asset", type=Path)
    freeze.add_argument("asset_sha256")
    freeze.add_argument("output", type=Path)
    freeze.add_argument("--combos", type=int, default=4096)
    freeze.add_argument("--panel", type=int, default=256)
    freeze.add_argument("--seconds", type=int, default=1200)
    freeze.add_argument("--ledger-bytes", type=int, default=DEFAULT_LEDGER_BYTES)
    freeze.add_argument("--address-mode", choices=tuple(ADDRESS_MODES), default="raw-routed")
    freeze.add_argument("--slots", nargs="+", type=int, default=list(range(PACKETS)))
    freeze.add_argument("--policy", choices=POLICIES, default=POLICY)
    freeze.add_argument("--parent-plan", type=Path)
    freeze.add_argument("--parent-sha256")
    run = sub.add_parser("discover")
    check = sub.add_parser("verify")
    for command in (run, check):
        command.add_argument("plan", type=Path)
        command.add_argument("plan_sha256")
    run.add_argument("asset", type=Path)
    run.add_argument("output", type=Path)
    check.add_argument("result", type=Path)
    check.add_argument("result_sha256")
    args = parser.parse_args()
    if args.action == "register":
        print(
            register(
                args.asset,
                args.asset_sha256,
                args.output,
                combos=args.combos,
                panel=args.panel,
                seconds=args.seconds,
                ledger_bytes=args.ledger_bytes,
                address_mode=args.address_mode,
                slots=args.slots,
                policy=args.policy,
                parent_plan=args.parent_plan,
                parent_sha256=args.parent_sha256,
            )
        )
    elif args.action == "discover":
        discover(args.plan, args.plan_sha256, args.asset, args.output)
    else:
        verify_result(args.plan, args.plan_sha256, args.result, args.result_sha256)


if __name__ == "__main__":
    main()
