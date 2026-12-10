"""Discover and verify word-only recovery on both physical B128 endpoint families."""

import argparse
from dataclasses import asdict
from pathlib import Path

import numpy as np

from qcompile.chemistry.endpoint_frames import column_relations
from qcompile.chemistry.endpoint_recovery import quadratic_relations, screen_recovery
from qcompile.chemistry.representation import batch_words
from qcompile.io import identity, positive_int, sha256, write_json
from tools.chem_angle_research import check_stage, reference_registration, verify_registration, write_attempt
from tools.chem_b128_pad_address import PADDED_ROWS, RAW_ROWS, addresses
from tools.chem_endpoint_products import word_masks
from tools.degree35_budget import ROOT, trusted_registration

ADDRESS_BITS = 12
WORD_BITS = 105


def register(asset: Path, sha: str, output: Path, *, combos: int, panel: int, seconds: int) -> str:
    plan = reference_registration(ROOT, asset, sha, "table")
    plan["recovery"] = {key: positive_int(value, key) for key, value in
                        {"combos": combos, "panel": panel, "seconds": seconds}.items()}
    if not 10 <= panel <= 2 * RAW_ROWS or combos > 4096 or seconds > 1200:
        raise ValueError("Recovery exceeds the initial registered bounds")
    source = plan["execution_inputs"]["source"]
    for path in ("src/qcompile/chemistry/endpoint_frames.py", "src/qcompile/chemistry/endpoint_recovery.py",
                 "tools/chem_angle_quadratic_recovery.py", "tools/chem_b128_pad_address.py",
                 "tools/chem_endpoint_products.py"):
        source[path] = sha256(ROOT / path)
    plan["execution_inputs"]["source_inventory_sha256"] = identity(source)
    write_json(output, plan)
    return sha256(output)


def discovery_indices(count: int, panel: int) -> tuple[int, ...]:
    # Include the partial header, the first body row, and both endpoint visits.
    anchors = (0, 75, 76, 127, 128, count - 1, count, count + 75, count + 76, 2 * count - 1)
    kept = set(anchors[:panel])
    for index in range(panel):
        if len(kept) == panel:
            break
        kept.add(index * (2 * count - 1) // max(1, panel - 1))
    return tuple(sorted(kept))


def verify_witnesses(states: tuple[tuple[int, int], ...], witnesses) -> list[dict]:
    verified = []
    for witness in witnesses:
        target = 1 << (witness.target - ADDRESS_BITS)
        recoded = tuple((address, witness.apply(address, word)) for address, word in states)
        if (any(word & target for _, word in recoded)
                or any(witness.apply(address, coded, inverse=True) != original
                       for (address, coded), (_, original) in zip(recoded, states, strict=True))):
            raise ValueError("A discovered recovery fails its full-support inverse")
        verified.append({**asdict(witness), "charged_frame_per_direction": witness.charge,
                         "support_rows": len(states), "recoded_sha256": identity(recoded),
                         "original_words_sha256": identity(tuple(word for _, word in states)),
                         "injective_projection": True})
    return verified


def discover(plan_path: Path, expected_sha: str, asset: Path, output: Path) -> dict:
    plan = verify_registration(ROOT, plan_path, expected_sha)
    if plan["requested_stage"] != "table":
        raise ValueError("Quadratic discovery needs a registered table stage")
    admission = check_stage(ROOT, plan, "table")
    if admission["blockers"]:
        raise FileNotFoundError(f"Blocked table inputs: {admission['blockers']}")
    name = asset.resolve().relative_to(ROOT).as_posix()
    digest = plan["execution_inputs"]["table"].get(name)
    if digest is None:
        raise ValueError("Factorization is outside the registered table inventory")
    with np.load(asset, allow_pickle=False) as data:
        words = data["angle_words"]
        tree_sha = identity(data["tree_edges"].tolist())
    if words.shape != (RAW_ROWS, 75):
        raise ValueError("The registered table must contain all legal B128 addresses and 75 columns")
    parent, local = addresses(compact_header=True)
    raw_child = np.arange(RAW_ROWS, dtype=np.int64) & PADDED_ROWS
    routed = local | raw_child | (parent << 8)
    labels = tuple(map(int, routed)) * 2
    address_columns = word_masks(np.asarray(labels, dtype=np.int64).reshape(-1, 1), ADDRESS_BITS)
    repetitions = discovery_indices(RAW_ROWS, plan["recovery"]["panel"])
    packets, _ = batch_words(words, 15, 7)
    report = []
    previous = np.zeros_like(packets[0])
    for index, packet in enumerate(packets):
        paired = np.vstack((previous, packet))
        columns = (*address_columns, *word_masks(paired, 7))
        _, affine = column_relations(iter(((1 << len(labels)) - 1, *columns)))
        space = quadratic_relations(columns, len(labels), repetitions)
        count, capped, witnesses = screen_recovery(
            space, ADDRESS_BITS, WORD_BITS, plan["recovery"]["combos"], plan["recovery"]["seconds"],
            affine=affine, admit=lambda option: option.charge <= 12,
        )
        powers = tuple(1 << (7 * column) for column in range(15))
        packed = tuple(sum(int(word) * scale for word, scale in zip(row, powers, strict=True)) for row in paired)
        legal_states = tuple(zip(labels, packed, strict=True))
        report.append({"slot": index, "support_sha256": identity(legal_states),
                       "affine_rank": space.affine_rank, "affine_nullity": len(affine),
                       "quadratic_nullity": len(space.basis), "sampled_nullity": space.sampled_nullity,
                       "quadratic_rank": 1 + len(columns) + len(space.pairs) - len(space.basis),
                       "certified_relation_basis_sha256": identity(tuple(map(hex, space.basis))),
                       "searched": count, "budget_limited": capped,
                       "witnesses": verify_witnesses(legal_states, witnesses)})
        previous = packet
    found = any(item["witnesses"] for item in report)
    capped = any(item["budget_limited"] for item in report)
    result = {"schema_version": 1, "registration_sha256": expected_sha, "data_kind": "registered_table",
              "factorization_sha256": digest, "table_sha256": identity(words.tolist()), "tree_sha256": tree_sha,
              "route_sha256": identity(tuple(map(int, routed))), "legal_addresses": RAW_ROWS,
              "rows_per_slot": 2 * RAW_ROWS, "discovery_indices": repetitions, "limits": plan["recovery"],
              "slots": report, "outcome": "budget_limited" if capped else ("completed" if found else "rejected"),
              "diagnostic_code": "search_cap" if capped else (
                  "verified_algebraic_witness" if found else "no_candidate_in_exhausted_finite_search"),
              "evidence_level": "portable_algebra" if found else "none"}
    write_attempt(output, result)
    return result


def verify_result(plan: Path, plan_sha: str, result: Path, result_sha: str) -> None:
    verify_registration(ROOT, plan, plan_sha)
    record = trusted_registration(result, result_sha)
    if record.get("registration_sha256") != plan_sha or record.get("rows_per_slot") != 2 * RAW_ROWS:
        raise ValueError("Recovery receipt does not match the registered physical support")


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
        print(register(args.asset, args.asset_sha256, args.output, combos=args.combos, panel=args.panel,
                       seconds=args.seconds))
    elif args.action == "discover":
        discover(args.plan, args.plan_sha256, args.asset, args.output)
    else:
        verify_result(args.plan, args.plan_sha256, args.result, args.result_sha256)


if __name__ == "__main__":
    main()
