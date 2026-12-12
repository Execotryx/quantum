"""Check the selector-late planted production shape and adversarial tape."""

import json
from dataclasses import replace

import pytest

from qcompile.chemistry.endpoint_composition import GateEvent, gate_counts, replay
from tools.chem_angle_selector_late_capability_v4 import _known_trajectory, _physical_mask, _plant
from tools.chem_angle_selector_late_contract_v4 import load_policy
from tools.chem_angle_selector_late_oracle_v4 import LateOracle


def test_planted_selector_late_literal_inverse_exchanges_all_aliases() -> None:
    plant = _plant(load_policy())
    labelled, encoder, steps = _known_trajectory(plant)
    root = plant.root
    assert root.selector is None
    assert root.rank == root.raw_rank == 95
    assert len(steps) == 95
    assert labelled.selector == 22
    assert 0 < labelled.planes[22] & labelled.pair_mask < labelled.pair_mask
    body = (*encoder, GateEvent("X", (22,)), *reversed(encoder))
    assert gate_counts(body)["charged"] == 192
    exchanged = tuple(
        ((value & root.pair_mask) << root.pairs) | (value >> root.pairs) for value in root.planes
    )
    assert tuple(replay(body, list(root.planes), root.ones)) == exchanged

    for cut, query in (
        (root, plant.left),
        (labelled, (_physical_mask(labelled, plant.fixture.steps[0].left),)),
    ):
        oracle = LateOracle(cut)
        outcome = oracle.query(*query)
        assert outcome.status == "found"
        local = oracle.realize(outcome)
        saved = json.loads(json.dumps(local.record()))
        assert oracle.reopen(saved).cut.rank == cut.rank - 1


def test_omitted_paid_plant_product_cannot_recover_the_selector() -> None:
    plant = _plant(load_policy())
    missing = next(index for index, gate in enumerate(plant.operator) if gate.operation == "CCX")
    broken = replace(plant, operator=plant.operator[:missing] + plant.operator[missing + 1 :])
    with pytest.raises(ValueError, match="did not expose"):
        _known_trajectory(broken)
