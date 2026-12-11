from dataclasses import replace

import pytest

from qcompile.chemistry.endpoint_composition import GateEvent
from qcompile.chemistry.xag_schedule import replay_schedule, schedule_xag
from qcompile.chemistry.xag_writer import GraphLimitError, Xag, anf_transform, compile_completion_xag
from qcompile.io import identity

ADDRESS = (0, 1, 2, 3)
OUTPUTS = (10, 11)
WORK = tuple(range(20, 32))
CHILD = (7,)
# The high and low cofactors both have several terms for each output.
WORDS = anf_transform((1, 2, 3, 0, 0, 1, 2, 3, 0, 1, 2, 3, 1, 0, 2, 3))


def test_root_treatments_and_ordered_graph_records() -> None:
    assert anf_transform(anf_transform(WORDS)) == WORDS
    shannon = compile_completion_xag(WORDS, 2, "shannon")
    davio = compile_completion_xag(WORDS, 2, "positive-davio")
    high = 1 << len(ADDRESS)
    assert any((high ^ 1) in pair for pair in shannon.initial.ands)
    assert any((high ^ 1) in pair for pair in shannon.canonical.ands)
    assert all((high ^ 1) not in pair for pair in davio.initial.ands)
    assert all((high ^ 1) not in pair for pair in davio.canonical.ands)
    assert shannon.initial != shannon.canonical
    assert davio.initial != davio.canonical
    assert shannon.canonical != davio.canonical
    assert shannon.rewrite == davio.rewrite
    for graph in (shannon.initial, davio.initial, shannon.canonical, davio.canonical):
        assert graph.truth() == WORDS
        record = graph.record(identity(WORDS))
        assert Xag.from_record(record, WORDS) == graph
        with pytest.raises(ValueError, match="identity"):
            Xag.from_record(record, WORDS[:-1] + (WORDS[-1] ^ 1,))


@pytest.mark.parametrize("factoring", ["shannon", "positive-davio"])
def test_complete_schedule_pays_and_checks_all_live_owners(factoring: str) -> None:
    graph = compile_completion_xag(WORDS, 2, factoring).canonical
    schedule = schedule_xag(graph, ADDRESS, OUTPUTS, WORK, protected=CHILD)
    receipt = schedule.record()
    assert schedule.status == "complete"
    assert receipt["paid_ccx_by_owner"]["root_compute"] > 0
    assert receipt["paid_ccx_by_owner"]["root_compute"] == receipt["paid_ccx_by_owner"]["root_cleanup"]
    assert schedule.charge == 2 * len(graph.ands) == receipt["counts"]["charged"]
    assert receipt["executed_and_evaluations"] == len(graph.ands)
    assert receipt["repeated_and_computations"] == 0
    assert receipt["preparation_cliffords"] == (2 if factoring == "shannon" else 0)
    assert all(end is not None and end > first for _, _, first, end in schedule.lifetimes)
    proof = replay_schedule(graph, schedule, ADDRESS, OUTPUTS, WORK, protected=CHILD)
    assert proof["dirty_xor"] and proof["clean_exit"] and proof["body_phase_proved"]
    assert proof["logical_addresses_replayed"] == 16

    root_control = next(
        i for i, owner in enumerate(schedule.event_owners) if owner[0] == "root" and owner[2] == "compute"
    )
    old_gate = schedule.events[root_control]
    corrupted = (
        *schedule.events[:root_control],
        GateEvent("CCX", (OUTPUTS[0], *old_gate.wires[1:])),
        *schedule.events[root_control + 1 :],
    )
    with pytest.raises(ValueError, match="ownership"):
        replay_schedule(graph, replace(schedule, events=corrupted), ADDRESS, OUTPUTS, WORK, protected=CHILD)

    stale_fanout = next(
        i for i, owner in enumerate(schedule.event_owners) if owner[0] == "root" and owner[2] == "fanout"
    )
    changed_owners = (*schedule.event_owners[:stale_fanout], *schedule.event_owners[stale_fanout + 1 :])
    changed_events = (*schedule.events[:stale_fanout], *schedule.events[stale_fanout + 1 :])
    with pytest.raises(ValueError, match="restoration"):
        replay_schedule(
            graph,
            replace(schedule, events=changed_events, event_owners=changed_owners),
            ADDRESS,
            OUTPUTS,
            WORK,
            protected=CHILD,
        )


def test_registered_caps_and_protected_child_fail_closed() -> None:
    graph = compile_completion_xag(WORDS, 2, "shannon").canonical
    assert schedule_xag(graph, ADDRESS, OUTPUTS, WORK, event_limit=4).status == "event_limit"
    assert schedule_xag(graph, ADDRESS, OUTPUTS, WORK, state_limit=1).status == "state_limit"
    assert schedule_xag(graph, ADDRESS, OUTPUTS, ()).status == "workspace_limit"
    with pytest.raises(GraphLimitError):
        compile_completion_xag(WORDS, 2, "shannon", graph_limit=1)
    with pytest.raises(ValueError, match="overlaps"):
        schedule_xag(graph, ADDRESS, OUTPUTS, (*WORK, *CHILD), protected=CHILD)


def test_full_size_over_budget_schedule_completes_without_prefix_gate() -> None:
    # A synthetic dense lower ANF drives the actual 11-bit scheduling path.
    words = anf_transform(
        tuple(1 if mask < 1024 else (1 if mask.bit_count() & 1 else 0) for mask in range(2048))
    )
    graph = compile_completion_xag(words, 1, "shannon").canonical
    address = tuple(range(11))
    work = tuple(range(12, 33))
    schedule = schedule_xag(graph, address, (11,), work, charge_limit=None)
    assert schedule.status == "complete"
    assert schedule.charge > 810
    assert schedule.peak_clean_work <= 11
    assert replay_schedule(graph, schedule, address, (11,), work)["logical_addresses_replayed"] == 2048
