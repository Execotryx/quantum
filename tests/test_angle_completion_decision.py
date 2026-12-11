from hashlib import sha256
from pathlib import Path

import pytest

from qcompile.chemistry.completion_factorial import FullTable, WriterLayout, verify_full_table
from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts
from qcompile.chemistry.xag_schedule import replay_schedule, schedule_xag
from qcompile.chemistry.xag_writer import compile_completion_xag
from qcompile.io import canonical_json, identity
from tools import chem_angle_completion_decision as decision
from tools.chem_angle_completion_registration import POLICY

A = "a" * 64
B = "b" * 64


def _row(cost: int | None, *, matched: bool = True, work: int = 9) -> dict:
    return {"matched": matched, "complete_body_cost": cost, "peak_work": work}


def test_exact_matched_contrasts_and_tie_break() -> None:
    result = decision.rank_results(
        {"A": _row(920), "B": _row(805), "C": _row(805), "D": _row(805, work=8)}, 810
    )
    assert result["contrasts"] == {"B-A": -115, "D-C": 0, "interaction": 115}
    assert result["selected_cell"] == "D" and result["family_expansion_admitted"]
    assert sorted(result["tied_best_body_charge_cells"]) == ["B", "C", "D"]
    assert result["best_observed_by_extension"]["zero"]["cell"] == "C"
    over = decision.rank_results(dict.fromkeys("ABCD", _row(811)), 810)
    assert over["selected_cell"] == "A" and not over["family_expansion_admitted"]


def test_censored_and_unmatched_rows_never_enter_a_contrast() -> None:
    result = decision.rank_results(
        {"A": _row(900), "B": _row(None), "C": _row(400, matched=False), "D": _row(901)}, 810
    )
    assert result["contrasts"] == {"B-A": None, "D-C": None, "interaction": None}
    assert result["matched_complete_cells"] == 2 and result["selected_cell"] == "A"
    assert result["best_observed_by_extension"]["alternate"]["complete_cells"] == 1
    assert not result["family_expansion_admitted"]


def test_exact_graph_bytes_and_scheduler_context_are_required_for_reuse() -> None:
    source = {
        **_row(900),
        "underlying_status": "complete_over_budget",
        "canonical_graph_sha256": A,
        "scheduler_context_sha256": B,
        "evidence": {"receipt_sha256": A},
    }
    linked = {
        **source,
        "shared_execution": {
            "source_cell": "A",
            "source_receipt_sha256": A,
            "underlying_status": "complete_over_budget",
        },
    }
    blobs: dict[str, bytes] = {name: b"same" for name in decision.REUSED_ARTIFACTS}
    assert decision._verify_reuse({"A": source, "C": linked}, {"A": blobs, "C": blobs}) == [["A", "C"]]
    with pytest.raises(ValueError, match="scheduler context"):
        decision._verify_reuse(
            {"A": source, "C": {**linked, "scheduler_context_sha256": A}}, {"A": blobs, "C": blobs}
        )
    with pytest.raises(ValueError, match="graph bytes"):
        decision._verify_reuse(
            {"A": source, "C": linked}, {"A": blobs, "C": {**blobs, "canonical-graph.json.gz": b"changed"}}
        )


def test_committed_manifest_rejects_changed_or_unbound_records() -> None:
    payload = b"frozen"
    manifest = canonical_json({"proof.json": {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}})
    manifest_id = sha256(manifest).hexdigest()
    receipt = {"manifest_sha256": manifest_id}
    raw = canonical_json(receipt)
    entry = {"receipt_sha256": sha256(raw).hexdigest(), "manifest_sha256": manifest_id}
    package = {"final.json": raw, "manifest.json": manifest, "proof.json": payload}
    assert decision._verify_manifest(package, entry, receipt)
    with pytest.raises(ValueError, match="inventory changed"):
        decision._verify_manifest({**package, "proof.json": b"bad"}, entry, receipt)
    with pytest.raises(ValueError, match="receipt digest"):
        decision._verify_manifest(package, {**entry, "receipt_sha256": B}, receipt)


def test_analyzer_refuses_committed_circuit_drift(monkeypatch, tmp_path: Path) -> None:
    base = A[:40]

    def git_stub(_root: Path, *args: str) -> bytes:
        return {
            "rev-parse": base.encode(),
            "symbolic-ref": decision.COMPARISON_BRANCH.encode(),
            "status": b"",
            "merge-base": base.encode(),
            "diff": b"src/qcompile/chemistry/xag_writer.py\0",
        }[args[0]]

    files = {decision.ANALYZER: A}
    monkeypatch.setattr(decision, "_git", git_stub)
    monkeypatch.setattr(decision, "source_closure", lambda _root: files)
    with pytest.raises(ValueError, match="frozen circuit execution source"):
        decision._analyzer(tmp_path, {"experiment_base_sha": base, "source": {"files": files}})


@pytest.fixture
def portable_package(monkeypatch, tmp_path: Path):
    import gzip

    monkeypatch.setattr(decision, "_attributed", lambda *_arguments: None)
    addresses = tuple(i for i in range(12) if i != 7)
    outputs, work = tuple(range(12, 107)), tuple(range(107, 128))
    layout = WriterLayout(addresses, outputs, work, work[:10])
    table = FullTable(addresses, outputs, tuple(int((index & 1025) == 1025) for index in range(2048)))
    graphs = compile_completion_xag(table.values, 95, "positive-davio")
    schedule = schedule_xag(graphs.canonical, addresses, outputs, work, protected=(7,))
    proof = verify_full_table(table, layout, schedule.events)
    proof["scheduler_proof"] = replay_schedule(
        graphs.canonical, schedule, addresses, outputs, work, protected=(7,)
    )
    # This fixture supplies a synthetic wrapper ledger. Production verifier
    # binds the exact immutable member proof and independent wrapper identity.
    wrapper = (GateEvent("CCX", (addresses[0], addresses[1], work[0])),) * 16
    body = tuple((event.operation, event.wires) for event in schedule.events)
    wrappers = (
        ("route", tuple((event.operation, event.wires) for event in wrapper)),
        ("encode", ()),
        ("decode", ()),
        ("unroute", ()),
    )
    member = (*wrappers[:2], ("writer", body), *wrappers[2:])
    compressed = {
        "initial-graph.json.gz": graphs.initial.record(table.sha256),
        "canonical-graph.json.gz": graphs.canonical.record(table.sha256),
        "schedule.json.gz": schedule.record(),
        "event-owners.json.gz": schedule.event_owners,
        "factor-lifetimes.json.gz": schedule.lifetimes,
        "body-tape.json.gz": body,
        "member-tape.json.gz": member,
    }
    payloads = {name: gzip.compress(canonical_json(value), mtime=0) for name, value in compressed.items()}
    payloads["completion-table.json"] = table.canonical_bytes
    proof.update(
        physical_cases=4760,
        allocated_width=128,
        body_tape_sha256=sha256(payloads["body-tape.json.gz"]).hexdigest(),
        member_tape_sha256=sha256(payloads["member-tape.json.gz"]).hexdigest(),
    )
    payloads["proof.json"] = canonical_json(proof)
    receipt: dict[str, object] = {
        pointer: sha256(payloads[name]).hexdigest() for name, pointer in decision.ARTIFACT_POINTERS.items()
    }
    receipt.update(
        layout=layout.record(),
        policy=POLICY,
        body_ceiling=810,
        backend_implementation_sha256=A,
        fixed_wrappers={"ordered_stage_sha256": identity(wrappers)},
        fixed_wrapper_charge_per_visit=16,
        physical_cases=4760,
        body_gate_counts=gate_counts(schedule.events),
        complete_body_cost=schedule.charge,
        peak_work=schedule.peak_clean_work,
        complete_body_verified=True,
        arbitrary_output_proved=True,
        phase_proved=True,
        cost_within_allowance=True,
        resources={
            "elapsed_seconds": 1.0,
            "retained_bytes": sum(map(len, payloads.values())),
            "phases": {
                name: {"status": "completed", "elapsed_seconds": 0.1} for name in decision.PHASE_LIMITS
            },
            "counters": {"scheduler_states": schedule.states},
        },
    )
    receipt["scheduler_context_sha256"] = identity(
        {
            "canonical_graph_sha256": receipt["canonical_graph_sha256"],
            "policy": POLICY,
            "layout": layout.record(),
            "backend": A,
        }
    )
    return tmp_path, payloads, receipt, proof


def test_complete_cost_is_recounted_and_dirty_proof_is_replayed(portable_package) -> None:
    root, payloads, receipt, proof = portable_package
    assert decision._verify_complete(root, payloads, receipt, "complete_verified") == 2
    with pytest.raises(ValueError, match="charged cost"):
        decision._verify_complete(root, payloads, {**receipt, "complete_body_cost": 1}, "complete_verified")
    proof_raw = canonical_json({**proof, "arbitrary_dirty_output_verified": False})
    with pytest.raises(ValueError, match="arbitrary-output"):
        decision._verify_complete(
            root,
            {**payloads, "proof.json": proof_raw},
            {**receipt, "proof_sha256": sha256(proof_raw).hexdigest()},
            "complete_verified",
        )
