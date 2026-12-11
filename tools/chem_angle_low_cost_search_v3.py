"""Run exact ANGLE v3 grammar censuses and retain scoped observations."""

import gzip
import json
from pathlib import Path
from typing import BinaryIO

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.io import identity, read_json, write_json
from tools import chem_angle_low_cost_g1_v3 as g1
from tools import chem_angle_low_cost_g2_v3 as g2
from tools.chem_angle_low_cost_affine_v3 import V3Cut
from tools.chem_angle_low_cost_contract_v3 import POLICY_SHA256, seed_admitted
from tools.chem_angle_low_cost_evidence_v3 import circuit_attribution
from tools.chem_angle_successor_contract import static_body, tape_rows


class SearchLimit(RuntimeError):
    """Censorship at a registered search resource limit."""


class Meter:
    """Persist a charge before starting each query or independent elimination."""

    def __init__(self, stream: BinaryIO, query_limit: int, elimination_limit: int) -> None:
        self.stream = stream
        self.query_limit = query_limit
        self.elimination_limit = elimination_limit
        self.queries = self.eliminations = 0

    def query(self) -> None:
        if self.queries >= self.query_limit:
            raise SearchLimit("oracle_query_limit")
        self.stream.write(b"q")
        self.stream.flush()
        self.queries += 1

    def elimination(self) -> None:
        if self.eliminations >= self.elimination_limit:
            raise SearchLimit("gf2_elimination_limit")
        self.stream.write(b"e")
        self.stream.flush()
        self.eliminations += 1


def metered(path: Path) -> tuple[int, int]:
    raw = path.read_bytes()
    queries, eliminations = raw.count(b"q"), raw.count(b"e")
    if len(raw) != queries + eliminations:
        raise ValueError("Invalid ANGLE v3 attempt-meter bytes")
    return queries, eliminations


def trace(stream: gzip.GzipFile, row: dict) -> None:
    stream.write(json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n")
    stream.flush()


def envelope(
    grammar: str,
    cut: V3Cut,
    next_cut: V3Cut,
    events: tuple[GateEvent, ...],
    proof: dict,
    source: dict,
    query: tuple[int, ...],
) -> dict:
    rows = tape_rows(events)
    counts = gate_counts(events)
    if (
        next_cut.rank != cut.rank - 1
        or len(next_cut.mutable) != len(cut.mutable) - 1
        or counts["charged"] not in ((1,) if grammar == "g1" else (1, 2))
    ):
        raise ValueError("Local v3 candidate did not prove one paid rank reduction")
    key = {
        "policy_sha256": POLICY_SHA256,
        "input_support_sha256": cut.support_sha256,
        "input_frame_sha256": cut.frame_sha256,
        "input_protected": cut.protected,
        "output_support_sha256": next_cut.support_sha256,
        "output_frame_sha256": next_cut.frame_sha256,
        "output_protected": next_cut.protected,
        "events": rows,
    }
    return {
        "schema": "angle-v3-local-transition",
        **key,
        "grammar": grammar,
        "query": query,
        "transition_sha256": identity(key),
        "input_rank": cut.rank,
        "output_rank": next_cut.rank,
        "counts": counts,
        "proof": proof,
        "attribution": circuit_attribution(source, rows, f"{grammar}_component"),
    }


def rank_key(row: dict) -> tuple[int, int, int, str]:
    counts = row["counts"]
    return counts["charged"], counts.get("CX", 0), counts.get("X", 0), row["transition_sha256"]


def reopen_transition(
    cut: V3Cut, row: dict, source: dict, *, meter: Meter | None = None
) -> tuple[V3Cut, tuple[GateEvent, ...]]:
    grammar, query = row["grammar"], tuple(row["query"])
    charge = meter.elimination if meter is not None else None
    if grammar == "g1":
        observed = g1.verify_g1_transition(cut, row["proof"], count_elimination=charge)
        updated, events = observed.after, observed.events
    elif grammar == "g2":
        oracle = g2.G2Oracle(cut)
        system = oracle.system(*query)
        observed = g2.verify_g2(oracle, system, row["proof"], static_body(row["events"]), count=charge)
        updated, events = observed.cut, observed.events
    else:
        raise ValueError("Unregistered ANGLE v3 grammar")
    exact = envelope(grammar, cut, updated, events, observed.record(), source, query)
    if identity(exact) != identity(row):
        raise ValueError("Reopened v3 transition differs from the local candidate proof or tape")
    return updated, events


def grammar_search(
    cut: V3Cut,
    grammar: str,
    source: dict,
    policy: dict,
    output: Path,
    *,
    initial: bool,
    paid: int = 0,
    ceiling: int | None = None,
    prefix_events: int = 0,
    query_limit: int | None = None,
    elimination_limit: int | None = None,
) -> dict:
    if grammar not in {"g1", "g2"}:
        raise ValueError("Unregistered ANGLE v3 grammar")
    continuation = policy["continuation"]
    screen = policy["initial_screen"]
    q_cap = (
        continuation["max_oracle_queries_per_member_including_initialization"]
        if query_limit is None
        else query_limit
    )
    e_cap = (
        continuation["max_gf2_eliminations_per_member"] if elimination_limit is None else elimination_limit
    )
    output.mkdir(parents=True, exist_ok=True)
    candidates: list[dict] = []
    seen: set[str] = set()
    stats = {"inconsistent": 0, "duplicates": 0, "budget_pruned": 0, "event_pruned": 0}
    status, reason, completed = "complete_no_witness", None, 0
    with (
        (output / "meter.bin").open("xb") as charged,
        gzip.GzipFile(output / "attempts.jsonl.gz", mode="xb", mtime=0) as ledger,
    ):
        meter = Meter(charged, q_cap, e_cap)
        cut = cut.tracked(meter.elimination)
        try:
            oracle: g1.G1Oracle | g2.G2Oracle
            if grammar == "g1":
                oracle = g1.G1Oracle(cut, count_elimination=meter.elimination)
                queries = ((left,) for left in g1.g1_anchors(len(cut.controls), (2,) if initial else (1, 2)))
                candidate_count = (
                    screen["g1"]["left_anchor_count"] if initial else continuation["g1_anchor_count"]
                )
            else:
                oracle = g2.G2Oracle(cut)
                target_window = screen["g2"]["target_window"]
                queries = oracle.queries(window=target_window)
                candidate_count = min(target_window, len(cut.mutable)) * screen["g2"]["left_pairs_per_target"]
            for query in queries:
                meter.query()
                trace(ledger, {"query": query, "status": "started", "ordinal": meter.queries})
                if isinstance(oracle, g1.G1Oracle):
                    solution_a = oracle.query(query[0])
                    trace(ledger, {"query": query, "solution": solution_a.record()})
                    if solution_a.witness is None:
                        stats["inconsistent"] += 1
                        completed += 1
                        continue
                    result_a = g1.realize_g1(cut, solution_a, count_elimination=meter.elimination)
                    row = envelope(
                        grammar, cut, result_a.after, result_a.events, result_a.record(), source, query
                    )
                else:
                    system = oracle.system(*query)
                    solution_b = g2.solve_g2(system, count=meter.elimination)
                    trace(ledger, {"query": query, "solution": solution_b.record()})
                    if solution_b.particular is None:
                        stats["inconsistent"] += 1
                        completed += 1
                        continue
                    result_b = g2.realize_g2(oracle, system, solution_b, count=meter.elimination)
                    row = envelope(
                        grammar, cut, result_b.cut, result_b.events, result_b.record(), source, query
                    )
                completed += 1
                fingerprint = row["transition_sha256"]
                feasible = ceiling is None or seed_admitted(
                    paid, row["counts"]["charged"], row["output_rank"], ceiling
                )
                events_fit = (
                    2 * (prefix_events + len(row["events"])) + 1 <= continuation["max_complete_body_events"]
                )
                duplicate = fingerprint in seen
                stats["duplicates"] += int(duplicate)
                stats["budget_pruned"] += int(not feasible)
                stats["event_pruned"] += int(not events_fit)
                trace(
                    ledger,
                    {
                        "query": query,
                        "status": "local_pass",
                        "transition_sha256": fingerprint,
                        "counts": row["counts"],
                        "rank": row["output_rank"],
                        "budget_admitted": feasible,
                        "event_cap_admitted": events_fit,
                        "duplicate": duplicate,
                    },
                )
                seen.add(fingerprint)
                if duplicate or not feasible or not events_fit:
                    continue
                # Atomic even if an enclosing wall deadline hits during serialization.
                write_json(output / f"candidate-{len(candidates)}.json", row, replace=True)
                candidates.append(row)
                if len(candidates) == screen[grammar]["max_local_pass_candidates"]:
                    status = "positive_stop"
                    break
            else:
                if completed != candidate_count:
                    raise ValueError("The grammar generator did not enumerate its registered full dictionary")
                if candidates:
                    status = "complete_with_witness"
                elif stats["budget_pruned"] or stats["event_pruned"]:
                    status = "complete_no_eligible_transition"
        except SearchLimit as error:
            status, reason = "censored", str(error)
        except ValueError as error:
            status, reason = "invalid", str(error)

    record = {
        "schema": "angle-v3-grammar-census",
        "grammar": grammar,
        "status": status,
        "reason": reason,
        "queries_started": meter.queries,
        "queries_completed": completed,
        "gf2_eliminations": meter.eliminations,
        "local_pass_candidates": len(candidates),
        "complete_body_cost": None,
        **stats,
    }
    write_json(output / "result.json", record)
    return record


def reopen_census(cut: V3Cut, directory: Path, grammar: str, source: dict) -> tuple[dict, list[dict]]:
    result_path = directory / "result.json"
    if (directory / "meter.bin").is_file():
        counts = metered(directory / "meter.bin")
    else:
        counts = (0, 0)
    archives = sorted(directory.glob("candidate-*.json"))
    if len(archives) > 2:
        raise ValueError("Grammar retained more than two local pass candidates")
    result = (
        read_json(result_path)
        if result_path.is_file()
        else {
            "schema": "angle-v3-grammar-census",
            "grammar": grammar,
            "status": "censored",
            "reason": "external_phase_limit",
            "queries_started": counts[0],
            "queries_completed": None,
            "gf2_eliminations": counts[1],
            "local_pass_candidates": len(archives),
            "complete_body_cost": None,
        }
    )
    if (
        result["grammar"] != grammar
        or result["local_pass_candidates"] != len(archives)
        or (result["queries_started"], result["gf2_eliminations"]) != counts
        or result["status"] == "invalid"
    ):
        raise ValueError("Census accounting or local proof disagrees with retained bytes")
    candidates = [read_json(path) for path in archives]
    for row in candidates:
        if row["grammar"] != grammar:
            raise ValueError("Candidate crosses its registered grammar")
        reopen_transition(cut, row, source)
    return result, candidates
