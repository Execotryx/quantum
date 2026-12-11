"""Bind approved v3 witness evidence to a member or family verification phase."""

from pathlib import Path

from qcompile.io import identity, read_json, sha256, write_json
from tools.chem_angle_low_cost_contract_v3 import retained
from tools.chem_angle_low_cost_evidence_v3 import collect_prefix, physical_inputs, reopen_prefix
from tools.chem_angle_low_cost_member_v3 import member_search, reopen_member
from tools.chem_angle_low_cost_run import stored
from tools.chem_angle_low_cost_search_v3 import Meter, metered
from tools.chem_angle_low_cost_witness_v3 import COLLECTION, CONTROLS, prove_body, qualifications, save_body
from tools.chem_angle_successor_contract import static_body, verify_wrapped_member

INTAKE = "intake_initialization"
SEARCH = "bounded_search"
SERIALIZE = "body_serialization"


def _inputs(registered: dict) -> tuple[dict, dict, dict, dict]:
    ref = registered["witness"]
    result, source, custody = stored(ref, registered)
    if result["prefix_budget"] != registered["prefix_budget"]:
        raise ValueError("V3 member changed its admitted prefix budget")
    path = Path(ref["path"])
    premises_path = retained(path, custody["manifest"], f"{CONTROLS}/physical-premises.json")
    premises, lanes = physical_inputs(Path(registered["fixtures"]), premises_path)
    return premises, lanes, result, {"path": path, "source": source["source"], **custody}


def _seeds(registered: dict, result: dict, custody: dict) -> list[tuple[dict, dict]]:
    if registered["lane"] != "original" or registered["slot"] != 0:
        return []
    found = {}
    for row in result["components"]:
        if row["transition_sha256"] in result["seed_sha256"]:
            if not row["verified"] or not row["budget_admitted"]:
                raise ValueError("Unproved or over-budget V3 pilot seed")
            data = retained(custody["path"], custody["manifest"], f"independent_verification/{row['path']}")
            if sha256(data) != row["file_sha256"]:
                raise ValueError("V3 pilot seed bytes changed")
            record = read_json(data)
            if record["transition_sha256"] != row["transition_sha256"]:
                raise ValueError("V3 pilot seed no longer binds its original transition")
            found[row["transition_sha256"]] = (record, custody["source"])
    if len(found) != len(result["seed_sha256"]):
        raise ValueError("V3 pilot seed inventory differs from independent witness verification")
    return [found[digest] for digest in result["seed_sha256"]]


def _fixed_prefix(registered: dict, result: dict, custody: dict) -> dict:
    slot = registered["slot"]
    saved = retained(custody["path"], custody["manifest"], f"{COLLECTION}/slot-{slot}.json")
    expected = result["prefix_budget"]["proofs"][slot]
    if sha256(saved) != expected["prefix_file_sha256"]:
        raise ValueError("V3 member prefix differs from verified witness intake")
    return read_json(saved)


def _initialize(registered: dict, output: Path, policy: dict) -> None:
    premises, lanes, witness, custody = _inputs(registered)
    lane, slot = registered["lane"], registered["slot"]
    prepared = lanes[lane][slot]
    source = custody["source"] if lane == "original" else registered["source"]
    limits = policy["continuation"]
    with (output / "meter.bin").open("xb") as stream:
        meter = Meter(
            stream,
            limits["max_oracle_queries_per_member_including_initialization"],
            limits["max_gf2_eliminations_per_member"],
        )
        meter.query()
        prefix = (
            _fixed_prefix(registered, witness, custody)
            if lane == "original"
            else collect_prefix(
                prepared,
                policy,
                source,
                slot,
                lane=lane,
                count_elimination=meter.elimination,
            )
        )
        write_json(output / "prefix.json", prefix)
        if prefix["status"] != "collected":
            write_json(output / "result.json", {"status": prefix["status"], "complete_body_cost": None})
            return
        cut, _, proof = reopen_prefix(
            prepared,
            policy,
            source,
            prefix,
            recompute=False,
            count_elimination=meter.elimination,
        )
        if lane == "original":
            prior = witness["prefix_budget"]["proofs"][slot]
            if any(prior[key] != value for key, value in proof.items()):
                raise ValueError("Reopened V3 prefix does not equal the already verified fixed recipe")
        seeds = _seeds(registered, witness, custody)
        write_json(
            output / "result.json",
            {
                "status": "initialized",
                "proof": proof,
                "cut": cut.record(),
                "wrapper_sha256": premises["lanes"][lane][slot]["wrapper"]["ordered_stage_sha256"],
                "seed_sha256": [entry["transition_sha256"] for entry, _ in seeds],
            },
        )


def _initialized(registered: dict, staging: Path, policy: dict, meter: Meter | None = None):
    _, lanes, witness, custody = _inputs(registered)
    lane, slot = registered["lane"], registered["slot"]
    prepared = lanes[lane][slot]
    init = staging / INTAKE
    result = read_json(init / "result.json")
    if result["status"] != "initialized":
        return None
    prefix = read_json(init / "prefix.json")
    if lane == "original" and prefix != _fixed_prefix(registered, witness, custody):
        raise ValueError("V3 search attempted to substitute the independently verified fixed prefix")
    source = custody["source"] if lane == "original" else registered["source"]
    cut, events, proof = reopen_prefix(
        prepared,
        policy,
        source,
        prefix,
        recompute=False,
        count_elimination=meter.elimination if meter else None,
    )
    if proof != result["proof"] or identity(cut.record()) != identity(result["cut"]):
        raise ValueError("V3 initialization proof changed")
    seeds = _seeds(registered, witness, custody)
    if [entry["transition_sha256"] for entry, _ in seeds] != result["seed_sha256"]:
        raise ValueError("V3 initialization changed the set of pilot seeds")
    return prepared, cut, events, seeds, result


def _member(registered: dict, phase: str, staging: Path, output: Path, policy: dict) -> None:
    if phase == INTAKE:
        _initialize(registered, output, policy)
        return
    initial_usage = (0, 0)
    if phase == SEARCH:
        queries, eliminations = metered(staging / INTAKE / "meter.bin")
        with (output / "intake-reopen-meter.bin").open("xb") as stream:
            meter = Meter(stream, 0, policy["continuation"]["max_gf2_eliminations_per_member"] - eliminations)
            initialized = _initialized(registered, staging, policy, meter)
        initial_usage = queries, eliminations + meter.eliminations
    else:
        initialized = _initialized(registered, staging, policy)
    if initialized is None:
        info = read_json(staging / INTAKE / "result.json")
        write_json(output / "result.json", {"status": info["status"], "complete_body_cost": None})
        return
    prepared, cut, prefix, seeds, initial = initialized
    source, ceiling = registered["source"], registered["member_ceiling"]
    if phase == SEARCH:
        member_search(
            registered,
            policy,
            cut.reference,
            cut,
            prefix,
            seeds,
            output,
            initial_queries=initial_usage[0],
            initial_eliminations=initial_usage[1],
        )
    elif phase == SERIALIZE:
        selected = staging / SEARCH / "selected.json"
        if selected.is_file():
            encoder = static_body(read_json(selected)["encoder_events"])
            save_body(prepared, source, encoder, output, policy["continuation"]["max_complete_body_events"])
    elif phase == "independent_verification":
        search = read_json(staging / SEARCH / "result.json")
        report = {
            "schema": "angle-v3-member-proof",
            "status": search["status"],
            "slot": registered["slot"],
            "lane": registered["lane"],
            "member_ceiling": ceiling,
            "complete_body_cost": None,
            "search_sha256": sha256(staging / SEARCH / "result.json"),
            "qualifications": qualifications(policy),
        }
        if search["status"] == "complete_encoder":
            final_cut, tape, selected = reopen_member(
                cut, prefix, staging / SEARCH, source, seeds, ceiling=ceiling
            )
            saved = read_json(staging / SERIALIZE / "body.json")
            if final_cut.rank or final_cut.mutable or static_body(saved["encoder"]) != tape:
                raise ValueError("V3 full body did not preserve its independently replayed search tape")
            body = prove_body(prepared, source, saved, initial["wrapper_sha256"])
            observed, price = body["encoder_cost"], body["complete_body_cost"]
            if price != 2 * observed:
                raise ValueError("Verified V3 member did not pay its actual literal inverse")
            allowed = observed <= ceiling
            if registered["slot"] == 0:
                allowed = allowed and observed <= 225 and price <= 2 * ceiling <= 450
            report.update(
                status="member_admitted" if allowed else "complete_over_budget",
                encoder_cost=observed,
                complete_body_cost=price,
                selected=selected,
                full_body=body,
                retained_body_sha256=sha256(staging / SERIALIZE / "body.json"),
                original_allowance_above_later_fixed_prefix_floors=(
                    585 - observed - sum(registered["prefix_budget"]["fixed_prefix_floors"][1:])
                    if registered["slot"] == 0 and registered["lane"] == "original"
                    else None
                ),
                decoder_floor_only_example={
                    "encoder": 201,
                    "later_surplus": 24,
                    "fixed_prefix_budget_may_be_tighter": True,
                },
                qualifications=qualifications(
                    policy,
                    component_verified=True,
                    complete_encoder_verified=True,
                    portable_boolean_verified=True,
                    coherent_phase_proved=True,
                    cost_within_allowance=allowed,
                    source_qualified=True,
                ),
            )
        write_json(output / "result.json", report)
    else:
        raise ValueError(f"Unknown V3 member phase: {phase}")


def _family(registered: dict, output: Path, policy: dict) -> None:
    from tools.chem_angle_low_cost_family_v3 import FamilyCompositionUnavailable, verify_original_family

    premises, lanes, _, _ = _inputs(registered)
    members, costs = [], []
    for ref, prepared in zip(registered["previous_members"], lanes["original"], strict=True):
        key = {k: v for k, v in ref.items() if k not in {"slot", "encoder_cost"}}
        proof, prior, custody = stored(key, registered)
        path = retained(Path(ref["path"]), custody["manifest"], f"{SERIALIZE}/body.json")
        if sha256(path) != proof["retained_body_sha256"]:
            raise ValueError("V3 family member changed its independently verified body")
        saved = read_json(path)
        wrapper = premises["lanes"]["original"][ref["slot"]]["wrapper"]["ordered_stage_sha256"]
        prices = prove_body(prepared, prior["source"], saved, wrapper)
        if prices["encoder_cost"] != ref["encoder_cost"]:
            raise ValueError("V3 family cost disagrees with its exact selected member")
        members.append(verify_wrapped_member(prepared, saved["body"], wrapper, saved_member=saved["member"]))
        costs.append(prices["encoder_cost"])
    consumer = registered["consumer"]
    path = Path(consumer["path"])
    math_path = Path(consumer["math_path"])
    try:
        if sha256(path) != consumer["sha256"] or sha256(math_path) != consumer["math_sha256"]:
            raise ValueError("V3 family consumer or decoder input changed")
        result = verify_original_family(members, costs, path, policy, official_math_path=math_path)
    except (FileNotFoundError, FamilyCompositionUnavailable) as error:
        result = {
            "status": "composition_inputs_unavailable",
            "reason": str(error),
            "encoder_costs_verified": costs,
            "complete_family_cost": None,
            "qualifications": qualifications(policy),
        }
    write_json(output / "result.json", result)


def continuation_phase(registered: dict, phase: str, staging: Path, output: Path, policy: dict) -> None:
    if registered["reservation_name"] == "family_verification" and phase == "composition_replay_ledger":
        _family(registered, output, policy)
    elif registered["reservation_name"] == "member":
        _member(registered, phase, staging, output, policy)
    else:
        raise ValueError("Unregistered V3 continuation phase")
