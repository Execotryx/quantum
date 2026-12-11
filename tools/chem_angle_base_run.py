"""Run ANGLE BASE admission and the preregistered matched completion arms."""

import argparse
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from qcompile.chemistry.circuit_attribution import catalog_index, make_sidecar, validate_sidecar
from qcompile.chemistry.completion_factorial import completion_tables, wrapper_record, writer_layout
from qcompile.chemistry.endpoint_composition import gate_counts
from qcompile.chemistry.endpoint_frames import AffineFrame
from qcompile.chemistry.writer_composition import Encoding, PreparedSlot, prepare_slot
from qcompile.io import canonical_json, identity, read_json, sha256, write_json
from tools import chem_angle_base_backend as backend
from tools import chem_angle_base_successor as compiler
from tools.chem_angle_relative_selector import CATALOG
from tools.chem_angle_router_workspace import PairedSlot
from tools.chem_angle_successor_contract import (
    POLICY_SHA256,
    _wrapped,
    bind_lanes,
    external,
    load_policy,
    member_rows,
    pilot_gate,
    source_record,
    static_body,
    tape_rows,
    validate_reservations,
    verify_wrapped_member,
)
from tools.chem_angle_successor_supervisor import reservation, supervise
from tools.chem_angle_writer_controls import route_b128
from tools.chem_angle_writer_execution import ROOT
from tools.chem_b128_pad_address import PADDED_ROWS, addresses
from tools.degree35_budget import trusted_registration

MODULE = "tools.chem_angle_base_run"
SCHEMA = "angle-base-execution-v2"
PROOF = "verification/result.json"
BUILD = "source_recovery_build"
CAPABILITY = "capability"
ADMISSION_EPOCHS = 1008
DRIVER = ROOT / "tools/angle_base_v2_driver.cpp"
SCHEDULER = compiler.SCHEDULER_POLICY
PHASES = {
    "base_admission": (BUILD, CAPABILITY, "verification"),
    "base_member": ("tensor", "optimization", "factor_schedule", "verification"),
}
COMPLETIONS = ("zero", "alternate")


def _commands(name: str, registered: Path) -> dict[str, list[str]]:
    return {phase: [sys.executable, "-m", MODULE, "_phase", str(registered), phase] for phase in PHASES[name]}


def _qualified_admission(path: Path, digest: str, source: dict) -> dict:
    run = external(path)
    final = trusted_registration(run / "final.json", digest)
    if final["status"] != "completed" or final["reservation_name"] != "base_admission":
        raise ValueError("BASE arms require a completed admission run")
    index = trusted_registration(run / "manifest.json", final["manifest_sha256"])
    registration = trusted_registration(run / "registration.json", index["registration.json"]["sha256"])
    result = trusted_registration(run / PROOF, index[PROOF]["sha256"])
    executable = run / BUILD / "angle-base-v2"
    binary_digest = index[f"{BUILD}/angle-base-v2"]["sha256"]
    build_receipt = run / BUILD / "build-receipt.json"
    build_digest = index[f"{BUILD}/build-receipt.json"]["sha256"]
    if (
        registration["schema"] != SCHEMA
        or registration["policy_sha256"] != POLICY_SHA256
        or {k: v for k, v in registration["source"].items() if k != "branch"}
        != {k: v for k, v in source.items() if k != "branch"}
        or result["status"] != "capability_pass"
        or result["binary_sha256"] != binary_digest
        or sha256(executable) != binary_digest
        or sha256(build_receipt) != build_digest
    ):
        raise ValueError("BASE admission does not cover this source and exact backend")
    return {
        "path": str(run),
        "sha256": digest,
        "binary": str(executable),
        "binary_sha256": binary_digest,
        "build_receipt": str(build_receipt),
        "build_receipt_sha256": build_digest,
        "proof_sha256": index[PROOF]["sha256"],
    }


def _register(args: argparse.Namespace) -> str:
    name = args.reservation
    output = external(args.output)
    path = external(args.registration)
    if output.exists() or path.is_relative_to(output):
        raise ValueError("BASE needs an unused output path and a separate registration file")
    policy = load_policy()
    settings = policy["base"]
    prior = fixtures = history = None
    if name == "base_admission":
        if not args.history or args.completion or args.fixtures or args.admission or args.admission_sha256:
            raise ValueError("Register BASE admission with authenticated history and no actual arm")
        branch = settings["implementation_branch"]
        history = str(external(args.history))
    else:
        if (
            not (args.completion and args.fixtures and args.admission and args.admission_sha256)
            or args.history
        ):
            raise ValueError("Register BASE arm with exact completion, fixture and admission bindings")
        branch = settings[f"{args.completion}_branch"]
        fixtures = str(external(args.fixtures))
    source = {**source_record(args.base, branch), "driver_sha256": sha256(DRIVER)}
    if name == "base_member":
        prior = _qualified_admission(args.admission, args.admission_sha256, source)
    record = {
        "schema": SCHEMA,
        "policy_sha256": POLICY_SHA256,
        "reservation_name": name,
        "reservation": reservation(ROOT, name),
        "phase_commands": _commands(name, path),
        "output": str(output),
        "source": source,
        "route": "base",
        "lane": "original" if fixtures else "synthetic",
        "slot": 0,
        "completion": args.completion,
        "settings": settings,
        "history": history,
        "fixtures": fixtures,
        "admission": prior,
        "build_inputs": backend.build_inputs(Path(history), driver=DRIVER) if history else None,
        "epochs": ADMISSION_EPOCHS if not fixtures else settings["epoch_cap"],
        "scheduler": SCHEDULER,
    }
    write_json(path, record)
    return sha256(path)


def _pair_registrations(registrations: dict) -> dict:
    records = {
        completion: trusted_registration(Path(entry["path"]), entry["sha256"])
        for completion, entry in registrations.items()
    }
    if set(records) != set(COMPLETIONS):
        raise ValueError("The matched BASE experiment needs zero and alternate registrations")
    left, right = (records[completion] for completion in COMPLETIONS)
    for completion, record in records.items():
        branch = load_policy()["base"][f"{completion}_branch"]
        if (
            record["schema"] != SCHEMA
            or record["reservation_name"] != "base_member"
            or record["completion"] != completion
            or record["source"]["branch"] != branch
        ):
            raise ValueError("BASE matched pair registration does not identify its independent arm")
    shared = {
        key: value
        for key, value in left.items()
        if key not in {"source", "completion", "phase_commands", "output"}
    }
    if (
        left["output"] == right["output"]
        or any(right[key] != value for key, value in shared.items())
        or any(right["source"][key] != value for key, value in left["source"].items() if key != "branch")
    ):
        raise ValueError("Matched BASE registrations differ beyond branch and the completion treatment")
    return records


def _freeze_pair(args: argparse.Namespace) -> str:
    pairs = {
        completion: {
            "path": str(external(getattr(args, completion))),
            "sha256": getattr(args, f"{completion}_sha256"),
        }
        for completion in COMPLETIONS
    }
    records = _pair_registrations(pairs)
    if any(Path(record["output"]).exists() for record in records.values()):
        raise ValueError("Freeze both BASE registrations before either arm executes")
    policy = load_policy()
    validate_reservations(policy, "base", {"base_admission": 1, "base_member": 2})
    path = external(args.output)
    write_json(path, {"schema": "angle-base-matched-freeze-v2", "registrations": pairs})
    return sha256(path)


def _frozen_pair(path: Path, digest: str) -> tuple[dict, dict]:
    pair = trusted_registration(external(path), digest)
    if pair["schema"] != "angle-base-matched-freeze-v2":
        raise ValueError("BASE pair freeze schema changed")
    return pair["registrations"], _pair_registrations(pair["registrations"])


def _execute(args: argparse.Namespace) -> dict:
    path = external(args.registration)
    registered = trusted_registration(path, args.sha256)
    policy = load_policy()
    name = registered["reservation_name"]
    completion = registered["completion"]
    settings = policy["base"]
    branch = settings["implementation_branch" if name == "base_admission" else f"{completion}_branch"]
    source = {
        **source_record(registered["source"]["successor_base_sha"], branch),
        "driver_sha256": sha256(DRIVER),
    }
    if (
        registered["schema"] != SCHEMA
        or registered["source"] != source
        or registered["settings"] != settings
        or registered["scheduler"] != SCHEDULER
    ):
        raise ValueError("BASE registration differs from the frozen source or policy")
    if name == "base_member":
        if not (
            args.pair and args.pair_sha256 and registered["lane"] == "original" and registered["slot"] == 0
        ):
            raise ValueError("The original arm requires the preregistered matched pair")
        entries, _ = _frozen_pair(args.pair, args.pair_sha256)
        if entries[completion] != {"path": str(path), "sha256": args.sha256}:
            raise ValueError("This BASE arm is not in the original matched freeze")
        prior = registered["admission"]
        if _qualified_admission(Path(prior["path"]), prior["sha256"], source) != prior:
            raise ValueError("BASE qualified admission binding changed")
        if registered["epochs"] != settings["epoch_cap"]:
            raise ValueError("BASE arm epoch cap differs from the frozen policy")
    elif registered["epochs"] != ADMISSION_EPOCHS or registered["lane"] != "synthetic":
        raise ValueError("BASE admission is restricted to its synthetic capability recipe")
    with TemporaryDirectory(prefix="angle-base-supervisor-", dir="/var/tmp") as scratch:
        return supervise(
            ROOT,
            path,
            args.sha256,
            name,
            Path(registered["output"]),
            _commands(name, path),
            environment={
                "QCOMPILE_BASE_REGISTRATION_SHA256": args.sha256,
                "QCOMPILE_BASE_SCRATCH": scratch,
            },
        )


def _synthetic() -> PreparedSlot:
    # Each nonzero low selector has one nonlinear low factor. The shared high
    # product crosses an eight-entry cache boundary and therefore is recreated.
    parent, local = addresses(compact_header=True)
    physical = tuple(map(int, parent * PADDED_ROWS + local))
    folded = tuple(sorted(set(physical)))
    word_width = 105
    frame = AffineFrame(
        tuple(1 << i for i in range(word_width)), (0,) * word_width, (0,) * word_width, 11, tuple(range(10))
    )
    before = tuple(((address * 23) & 31) << 10 for address in folded)
    after = []
    for address, word in zip(folded, before, strict=True):
        low, high = address & 63, address >> 6
        change = (1 << 94) | (1 << 31)
        if low & 3 == 3:
            change ^= (1 << 63) | 1
        if high & 6 == 6:
            change ^= 1 << 64
        if 1 <= low <= 9 and high & 3 == 3:
            change ^= 1 | (1 << 64) | (1 << 94) | (1 << (low + 1))
        after.append(word ^ (change << 10))
    return prepare_slot(PairedSlot(folded, physical, before, tuple(after)), Encoding(frame))


def _prepared(registered: dict) -> tuple[PreparedSlot, dict | None]:
    if registered["lane"] == "synthetic":
        return _synthetic(), None
    ledger, lanes = bind_lanes(Path(registered["fixtures"]))
    return lanes["original"][0], ledger


def _write_gzip(path: Path, value) -> None:
    with path.open("xb") as file:
        file.write(gzip.compress(canonical_json(value), compresslevel=5, mtime=0))


def _read_gzip(path: Path):
    with gzip.open(path, "rb") as file:
        return json.load(file)


def _tensor(prepared: PreparedSlot, completion: str, output: Path):
    output.mkdir(parents=True)
    table = completion_tables(prepared).select(completion)
    tensor = compiler.centered_tensor(table)
    terms = compiler.initial_terms(tensor)
    compiler.verify_terms(tensor, terms)
    (output / "table.json").write_bytes(table.canonical_bytes)
    (output / "mixed.bin").write_bytes(backend.encode_mixed(tensor.mixed))
    (output / "initial.factor").write_bytes(backend.encode_factors(terms))
    write_json(output / "tensor.json", tensor.record())
    write_json(output / "legacy-basis.json", compiler.verify_legacy_round_trip(table, tensor))
    if backend.decode_mixed((output / "mixed.bin").read_bytes()) != tensor.mixed:
        raise ValueError("BASE mixed tensor did not survive its exact ABI round trip")
    if backend.decode_factors((output / "initial.factor").read_bytes()) != terms:
        raise ValueError("BASE initializer did not survive its exact ABI round trip")
    return table, tensor


def _optimizer_env() -> dict[str, str]:
    return {name: value for name, value in os.environ.items() if not name.startswith("LD_")}


def _optimize(executable: Path, epochs: int, inputs: Path, destination: Path) -> None:
    command = backend.optimizer_command(
        executable, epochs, inputs / "mixed.bin", inputs / "initial.factor", destination
    )
    subprocess.run(command, check=True, env=_optimizer_env())


def _attribution(source: dict, tape_sha256: str, build_sha256: str, *, wrapped: bool) -> dict:
    path = ROOT / CATALOG
    catalog = read_json(path)
    catalog_sha = sha256(path)
    if catalog_sha != source["catalog_sha256"]:
        raise ValueError("BASE source catalog changed")
    scopes = {
        "xag-oracle-2019": "comparison_only",
        "xag-compiler-2022": "comparison_only",
        "polytof-tensor-2026": "method_adapted",
        "polytof-software": "research_tool_used",
        "temporary-and-2018": "method_adapted" if wrapped else "comparison_only",
        "toffoli-jones-2013": "method_adapted" if wrapped else "comparison_only",
    }
    index = catalog_index(catalog)
    record = make_sidecar(
        circuit_sha256=tape_sha256,
        catalog_sha256=catalog_sha,
        project_commit=source["execution_source_sha"],
        sources=scopes,
        adaptation="Project centered truth adapter, paid address-factor schedule and verified dirty-output coupling",
        research_tools={
            "polytof-software": {
                "revision": index["polytof-software"]["revision"],
                "build_sha256": build_sha256,
                "patch_sha256": identity([]),
            }
        },
    )
    record.update(
        credited_authors={key: index[key]["authors"] for key in scopes},
        polytof_software_copyright=index["polytof-software"]["copyright"],
        polytof_software_license=index["polytof-software"]["spdx"],
        execution_closure_sha256=source["closure_sha256"],
        dependency_lock_sha256=source["uv_lock_sha256"],
        project_implementation="Execotryx/quantum",
        license_sha256=source["license_sha256"],
        notice_sha256=source["notice_sha256"],
    )
    validate_sidecar(record, catalog, circuit_sha256=tape_sha256, catalog_sha256=catalog_sha, root=ROOT)
    return record


def _schedule(
    prepared: PreparedSlot, completion: str, registered: dict, optimized: Path, output: Path, build_sha: str
) -> None:
    table = completion_tables(prepared).select(completion)
    tensor = compiler.centered_tensor(table)
    layout = writer_layout(prepared)
    settings = registered["settings"]
    records = {}
    seen = {}
    total_states = 0
    for epoch in backend.snapshot_epochs(registered["epochs"]):
        factors = optimized / f"snapshot-{epoch:06}.factor"
        factor_sha = sha256(factors)
        record = {"epoch": epoch, "factor_sha256": factor_sha, "status": "scheduling"}
        path = output / f"attempt-{epoch:06}.json"
        write_json(path, record)
        if factor_sha in seen:
            first = seen[factor_sha]
            previous = optimized / f"snapshot-{first:06}.factor"
            if previous.read_bytes() != factors.read_bytes():
                raise ValueError("BASE equal factor digest collision")
            record.update(status="exact_duplicate", first_epoch=first)
        else:
            seen[factor_sha] = epoch
            try:
                terms = backend.decode_factors(factors.read_bytes())
                compiler.verify_terms(tensor, terms)
                schedule = compiler.compile_factor_body(
                    table,
                    tensor,
                    terms,
                    layout,
                    state_limit=settings["scheduler_states_per_candidate"],
                    event_limit=settings["complete_body_event_cap"],
                )
            except compiler.FactorScheduleCensored as error:
                details = error.record()
                total_states += details["scheduler_states"]
                record.update(details, status="scheduler_censored")
            except ValueError as error:
                record.update(status="invalid_factor_schedule", complete_body_cost=None, reason=str(error))
            else:
                ledger = schedule.record()
                total_states += ledger["scheduler_states"]
                rows = tape_rows(schedule.events)
                complete = member_rows(_wrapped(prepared, schedule.events))
                candidate = output / f"candidate-{epoch:06}.json.gz"
                _write_gzip(
                    candidate,
                    {
                        "member": complete,
                        "ledger": ledger,
                        "body_attribution": _attribution(
                            registered["source"], identity(rows), build_sha, wrapped=False
                        ),
                        "member_attribution": _attribution(
                            registered["source"], identity(complete), build_sha, wrapped=True
                        ),
                    },
                )
                record.update(status="scheduled", candidate_sha256=sha256(candidate))
            if total_states > settings["scheduler_states_per_arm"]:
                raise ValueError("BASE scheduler exceeded its aggregate registered state budget")
        write_json(path, record, replace=True)
        records[str(epoch)] = record
    write_json(
        output / "schedule.json",
        {"records": records, "scheduler_states": total_states, "table_sha256": table.sha256},
    )


def _verify_schedule(
    prepared: PreparedSlot,
    completion: str,
    registered: dict,
    optimized: Path,
    schedule_dir: Path,
    output: Path,
    build_sha: str,
    wrapper_sha: str,
) -> dict:
    table = completion_tables(prepared).select(completion)
    tensor = compiler.centered_tensor(table)
    layout = writer_layout(prepared)
    records = read_json(schedule_dir / "schedule.json")
    if records["table_sha256"] != table.sha256:
        raise ValueError("BASE verification reconstructed a different complete table")
    checked = {}
    verified = {}
    for epoch in backend.snapshot_epochs(registered["epochs"]):
        attempt = records["records"][str(epoch)]
        factors = optimized / f"snapshot-{epoch:06}.factor"
        if attempt["epoch"] != epoch or attempt["factor_sha256"] != sha256(factors):
            raise ValueError("BASE saved snapshot no longer matches its attempted schedule")
        if attempt["status"] == "exact_duplicate":
            first = attempt["first_epoch"]
            original = optimized / f"snapshot-{first:06}.factor"
            if first >= epoch or original.read_bytes() != factors.read_bytes():
                raise ValueError("BASE duplicate must bind the same earlier verified factor bytes")
            if first in verified:
                verified[epoch] = {**verified[first], "duplicate_of": first}
                checked[epoch] = {"status": "verified_duplicate", **verified[epoch]}
            else:
                checked[epoch] = {
                    "status": "blocked_duplicate",
                    "first_epoch": first,
                    "complete_body_cost": None,
                }
        elif attempt["status"] == "scheduled":
            candidate_path = schedule_dir / f"candidate-{epoch:06}.json.gz"
            if sha256(candidate_path) != attempt["candidate_sha256"]:
                raise ValueError("BASE saved schedule no longer matches its candidate digest")
            candidate = _read_gzip(candidate_path)
            try:
                schedule = compiler.FactorSchedule.from_record(candidate["ledger"])
                rows = candidate["ledger"]["events"]
                body = static_body(rows)
                if schedule.events != body:
                    raise ValueError("BASE proof ledger changed the saved body")
                terms = backend.decode_factors(factors.read_bytes())
                evidence = compiler.verify_factor_body(table, tensor, terms, layout, schedule)
                for key in (
                    "factor_reuses",
                    "factor_recreations",
                    "factor_preparations",
                    "paid_ccx_by_owner",
                ):
                    evidence[key] = candidate["ledger"][key]
                verify_wrapped_member(prepared, rows, wrapper_sha, saved_member=candidate["member"])
                for key, tape in (("body", rows), ("member", candidate["member"])):
                    expected = _attribution(
                        registered["source"], identity(tape), build_sha, wrapped=key == "member"
                    )
                    if expected != candidate[f"{key}_attribution"]:
                        raise ValueError("BASE saved circuit attribution is incomplete")
                counts = gate_counts(body)
                if counts["charged"] != evidence["complete_body_cost"]:
                    raise ValueError("BASE calculated price disagrees with the verified emitted tape")
                verified[epoch] = {
                    "complete_body_cost": counts["charged"],
                    "peak_work": evidence["peak_work"],
                    "cx": counts.get("CX", 0),
                    "tape_sha256": evidence["tape_sha256"],
                    "candidate_sha256": attempt["candidate_sha256"],
                }
                checked[epoch] = {
                    "status": "verified_complete",
                    "proof": evidence,
                    "member_sha256": identity(candidate["member"]),
                    **verified[epoch],
                }
            except ValueError as error:
                checked[epoch] = {"status": "invalid_proof", "reason": str(error), "complete_body_cost": None}
        else:
            checked[epoch] = attempt
        write_json(output / f"verification-{epoch:06}.json", checked[epoch])
    best = (
        min(
            verified,
            key=lambda epoch: (
                verified[epoch]["complete_body_cost"],
                verified[epoch]["peak_work"],
                verified[epoch]["cx"],
                verified[epoch]["tape_sha256"],
            ),
        )
        if verified
        else None
    )
    return {
        "completion": completion,
        "table_sha256": table.sha256,
        "verified_snapshots": len(verified),
        "complete_coverage": len(verified) == 64,
        "expected_snapshots": 64,
        "distinct_verified_bodies": sum(row["status"] == "verified_complete" for row in checked.values()),
        "observed_best": {"epoch": best, **verified[best]} if best is not None else None,
        "scheduler_states": records["scheduler_states"],
        "verification_ledger_sha256": identity(checked),
    }


def _verified_trajectory(registered: dict, prepared: PreparedSlot, completion: str, directory: Path) -> dict:
    epochs = registered["epochs"]
    moves = backend.decode_moves((directory / "moves.bin").read_bytes(), epochs)
    tensor = compiler.centered_tensor(completion_tables(prepared).select(completion))
    unique = {}
    last_key = None
    for epoch in backend.snapshot_epochs(epochs):
        path = directory / f"snapshot-{epoch:06}.factor"
        payload = path.read_bytes()
        digest = sha256(path)
        key = (len(backend.decode_factors(payload)), digest)
        if last_key is not None and key > last_key:
            raise ValueError("BASE optimizer did not retain a non-increasing rank/digest incumbent")
        last_key = key
        if digest not in unique:
            compiler.verify_terms(tensor, backend.decode_factors(payload))
            unique[digest] = path
        elif unique[digest].read_bytes() != payload:
            raise ValueError("BASE equal factor digest collision in optimizer replay")
    return {"snapshots": 64, "verified_decompositions": len(unique), "moves": len(moves)}


def _negative_abi(executable: Path, inputs: Path, output: Path) -> None:
    raw = (inputs / "mixed.bin").read_bytes()
    # ABI offsets: 8-byte magic, three 2-byte dimensions, 2-byte field,
    # 4-byte count, then pairs of 64-bit limbs with 33 unused high bits.
    case_bytes = {
        "dimension": raw[:8] + bytes([62]) + raw[9:],
        "field": raw[:14] + bytes([3]) + raw[15:],
        "padding": raw[:-1] + bytes([raw[-1] | 128]),
    }
    # The axis case permutes packed words while preserving the original field
    # encoding. It must fail tensor reconstruction, independently of padding.
    lane = raw[20 : 20 + 16 * 31]
    case_bytes["axis_order"] = (
        raw[:20]
        + b"".join(lane[start : start + 16] for start in range(16 * 30, -1, -16))
        + raw[20 + 16 * 31 :]
    )
    expected = {
        "dimension": "Wrong optimizer magic, axis order, dimensions or GF(2) field",
        "field": "Wrong optimizer magic, axis order, dimensions or GF(2) field",
        "padding": "Nonzero tensor padding",
        "axis_order": "Initializer failed exact centered tensor proof",
    }
    recorded = {}
    for case, payload in case_bytes.items():
        path = output / f"corrupt-{case}.bin"
        path.write_bytes(payload)
        destination = output / f"rejected-{case}"
        check = subprocess.run(
            backend.optimizer_command(executable, 63, path, inputs / "initial.factor", destination),
            check=False,
            capture_output=True,
            text=True,
            env=_optimizer_env(),
        )
        if check.returncode == 0 or expected[case] not in check.stderr:
            raise ValueError(f"BASE ABI corruption did not reach its registered diagnostic: {case}")
        recorded[case] = {"returncode": check.returncode, "sha256": sha256(path), "stderr": check.stderr}
    write_json(output / "abi-negatives.json", recorded)


def _capability(registered: dict, build: Path, output: Path) -> None:
    primary = build / "angle-base-v2"
    repeat = build / "repeat/angle-base-v2"
    if sha256(primary) != sha256(repeat):
        raise ValueError("BASE binary reproducibility did not pass")
    prepared = _synthetic()
    probe = output / "capacity.factor"
    probe.write_bytes(
        backend.encode_factors(
            tuple((1 << (i % 63), 1 << ((i // 63) % 31), 1 << (i // 1953)) for i in range(4096))
        )
    )
    check = subprocess.run(
        backend.capacity_command(primary, probe),
        check=True,
        capture_output=True,
        text=True,
        env=_optimizer_env(),
    )
    if check.stdout.strip() != "capacity_refused 4096 unchanged":
        raise ValueError("BASE rejected-capacity probe did not prove its original operands unchanged")
    write_json(output / "capacity.json", {"stdout": check.stdout, "input_sha256": sha256(probe)})
    for completion in COMPLETIONS:
        root = output / completion
        root.mkdir()
        inputs, optimized = root / "input", root / "optimized"
        _tensor(prepared, completion, inputs)
        if completion == "zero":
            _negative_abi(primary, inputs, root)
        _optimize(primary, registered["epochs"], inputs, optimized)
        _optimize(repeat, registered["epochs"], inputs, root / "repeat")
        all_files = {item.name: sha256(item) for item in optimized.iterdir() if item.is_file()}
        if all_files != {item.name: sha256(item) for item in (root / "repeat").iterdir() if item.is_file()}:
            raise ValueError("Independent BASE builds produced different synthetic optimizer bytes")
        priced = root / "priced"
        priced.mkdir()
        _schedule(prepared, completion, registered, optimized, priced, sha256(build / "build-receipt.json"))


def _verify(registered: dict, staging: Path, output: Path) -> None:
    prepared, premises = _prepared(registered)
    kind = registered["reservation_name"]
    result = {
        "schema": "angle-base-run-result-v2",
        "lane": registered["lane"],
        "slot": registered["slot"],
        "native_verified": False,
        "complete_family_verified": False,
        "cost_within_allowance": False,
        "portfolio_certified": False,
        "release_verified": False,
    }
    if kind == "base_admission":
        build = staging / BUILD
        build_sha = sha256(build / "build-receipt.json")
        wrapper_sha = str(wrapper_record(prepared, route_b128)["ordered_stage_sha256"])
        checks = {}
        for completion in COMPLETIONS:
            root = staging / CAPABILITY / completion
            verified = output / completion
            verified.mkdir()
            checks[completion] = {
                "trajectory": _verified_trajectory(registered, prepared, completion, root / "optimized"),
                "priced": _verify_schedule(
                    prepared,
                    completion,
                    registered,
                    root / "optimized",
                    root / "priced",
                    verified,
                    build_sha,
                    wrapper_sha,
                ),
            }
        initial = read_json(output / "zero" / "verification-000000.json")
        sharing_proved = (
            initial["status"] == "verified_complete"
            and initial["proof"]["factor_reuses"] > 0
            and initial["proof"]["factor_recreations"] > 0
        )
        complete = sharing_proved and all(row["priced"]["complete_coverage"] for row in checks.values())
        result.update(
            status="capability_pass" if complete else "capability_failed",
            binary_sha256=sha256(build / "angle-base-v2"),
            checks=checks,
            sharing_proved=sharing_proved,
            portable_boolean_verified=complete,
            coherent_phase_proved=complete,
            source_qualified=complete,
        )
    else:
        if premises is None:
            raise ValueError("BASE actual arm did not bind physical premises")
        completion = registered["completion"]
        checked = _verify_schedule(
            prepared,
            completion,
            registered,
            staging / "optimization" / "optimizer",
            staging / "factor_schedule",
            output,
            registered["admission"]["build_receipt_sha256"],
            premises["lanes"]["original"][0]["wrapper"]["ordered_stage_sha256"],
        )
        result.update(
            status="complete_arm" if checked["complete_coverage"] else "incomplete_arm",
            arm=checked,
            trajectory=_verified_trajectory(
                registered, prepared, completion, staging / "optimization" / "optimizer"
            ),
            portable_boolean_verified=checked["complete_coverage"],
            coherent_phase_proved=checked["complete_coverage"],
            source_qualified=True,
        )
    write_json(output / "result.json", result)


def _phase(path: Path, phase: str) -> None:
    registered = trusted_registration(path, os.environ["QCOMPILE_BASE_REGISTRATION_SHA256"])
    if phase != os.environ["QCOMPILE_SUCCESSOR_PHASE"]:
        raise ValueError("BASE phase does not match the supervised worker")
    staging = Path(os.environ["QCOMPILE_SUCCESSOR_OUTPUT"])
    output = Path(os.environ["QCOMPILE_SUCCESSOR_PHASE_OUTPUT"])
    if phase == BUILD:
        backend.build_backend(
            Path(registered["history"]),
            output,
            driver=DRIVER,
            expected_inputs=registered["build_inputs"],
            scratch_root=Path(os.environ["QCOMPILE_BASE_SCRATCH"]),
        )
    elif phase == CAPABILITY:
        _capability(registered, staging / BUILD, output)
    elif phase == "tensor":
        prepared, premises = _prepared(registered)
        _tensor(prepared, registered["completion"], output / "input")
        write_json(output / "physical-premises.json", premises)
    elif phase == "optimization":
        admission = registered["admission"]
        _optimize(
            Path(admission["binary"]),
            registered["epochs"],
            staging / "tensor" / "input",
            output / "optimizer",
        )
    elif phase == "factor_schedule":
        prepared, _ = _prepared(registered)
        _schedule(
            prepared,
            registered["completion"],
            registered,
            staging / "optimization" / "optimizer",
            output,
            registered["admission"]["build_receipt_sha256"],
        )
    elif phase == "verification":
        _verify(registered, staging, output)
    else:
        raise ValueError(f"Unknown BASE phase {phase}")


def _partial_best(output: Path, index: dict) -> dict | None:
    verified = []
    for path, entry in index.items():
        name = Path(path)
        if name.parent.as_posix() != "verification" or not name.stem.startswith("verification-"):
            continue
        row = trusted_registration(output / name, entry["sha256"])
        if row["status"] == "verified_complete":
            verified.append(
                {
                    key: row[key]
                    for key in ("complete_body_cost", "peak_work", "cx", "tape_sha256", "candidate_sha256")
                }
                | {"epoch": int(name.stem.removeprefix("verification-"))}
            )
    return (
        min(
            verified,
            key=lambda row: (
                row["complete_body_cost"],
                row["peak_work"],
                row["cx"],
                row["tape_sha256"],
            ),
        )
        if verified
        else None
    )


def _compare(args: argparse.Namespace) -> str:
    entries, records = _frozen_pair(args.pair, args.pair_sha256)
    policy = load_policy()
    outcomes = {}
    premises_path = "tensor/physical-premises.json"
    expected_floors = policy["economics"]["general"]["later_body_floors"]
    for completion in COMPLETIONS:
        registered = records[completion]
        output = external(Path(registered["output"]))
        final_sha = getattr(args, f"{completion}_final")
        final = trusted_registration(output / "final.json", final_sha)
        if final["registration_sha256"] != entries[completion]["sha256"]:
            raise ValueError("BASE final receipt differs from the original pair freeze")
        index = trusted_registration(output / "manifest.json", final["manifest_sha256"])
        result = trusted_registration(output / PROOF, index[PROOF]["sha256"]) if PROOF in index else None
        premises_sha = None
        if premises_path in index:
            digest = index[premises_path]["sha256"]
            premises = trusted_registration(output / premises_path, digest)
            actual_floors = [
                row["general_scalar_output_delta_rank"] for row in premises["lanes"]["original"][1:]
            ]
            if premises["policy_sha256"] == POLICY_SHA256 and actual_floors == expected_floors:
                premises_sha = digest
        outcomes[completion] = {
            "final_sha256": final_sha,
            "supervisor_status": final["status"],
            "physical_premises_sha256": premises_sha,
            "result": result,
            "observed_best": result["arm"]["observed_best"]
            if result is not None
            else _partial_best(output, index),
            "complete_coverage": final["status"] == "completed"
            and result is not None
            and result["status"] == "complete_arm"
            and result["arm"]["verified_snapshots"] == policy["base"]["retained_checkpoint_cap"],
        }
    pair_complete = all(row["complete_coverage"] for row in outcomes.values())
    premises = {row["physical_premises_sha256"] for row in outcomes.values()}
    gate_applicable = len(premises) == 1 and None not in premises
    gate = pilot_gate(policy, "base", body=None, premises=gate_applicable, matched_arms=pair_complete)
    if gate_applicable and not pair_complete:
        gate["status"] = "blocked_incomplete_matched_pair"
    result = {
        "schema": "angle-base-matched-comparison-v2",
        "reporting_source_sha256": sha256(Path(__file__)),
        "pair_sha256": args.pair_sha256,
        "arms": outcomes,
        "matched_arms_complete": pair_complete,
        "status": "complete_matched_pair" if pair_complete else "incomplete_matched_pair",
        "alternate_minus_zero": None,
        "ccx_tie": None,
        "selected_completion": None,
        "pilot_gate": gate,
    }
    if pair_complete:
        candidates = {name: row["observed_best"] for name, row in outcomes.items()}
        selected = min(
            COMPLETIONS,
            key=lambda name: (
                candidates[name]["complete_body_cost"],
                candidates[name]["peak_work"],
                candidates[name]["cx"],
                COMPLETIONS.index(name),
            ),
        )
        change = candidates["alternate"]["complete_body_cost"] - candidates["zero"]["complete_body_cost"]
        result.update(
            alternate_minus_zero=change,
            ccx_tie=change == 0,
            selected_completion=selected,
            pilot_gate=pilot_gate(
                policy,
                "base",
                body=candidates[selected]["complete_body_cost"],
                premises=gate_applicable,
                matched_arms=True,
            ),
        )
    path = external(args.output)
    write_json(path, result)
    return sha256(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    register = sub.add_parser("register")
    register.add_argument("reservation", choices=PHASES)
    register.add_argument("base")
    register.add_argument("registration", type=Path)
    register.add_argument("output", type=Path)
    register.add_argument("--history", type=Path)
    register.add_argument("--completion", choices=COMPLETIONS)
    register.add_argument("--fixtures", type=Path)
    register.add_argument("--admission", type=Path)
    register.add_argument("--admission-sha256")
    pair = sub.add_parser("freeze-pair")
    pair.add_argument("output", type=Path)
    for completion in COMPLETIONS:
        pair.add_argument(completion, type=Path)
        pair.add_argument(f"{completion}_sha256")
    execute = sub.add_parser("execute")
    execute.add_argument("registration", type=Path)
    execute.add_argument("sha256")
    execute.add_argument("--pair", type=Path)
    execute.add_argument("--pair-sha256")
    compare = sub.add_parser("compare")
    compare.add_argument("pair", type=Path)
    compare.add_argument("pair_sha256")
    compare.add_argument("zero_final")
    compare.add_argument("alternate_final")
    compare.add_argument("output", type=Path)
    worker = sub.add_parser("_phase")
    worker.add_argument("registration", type=Path)
    worker.add_argument("phase")
    args = parser.parse_args()
    if args.action == "register":
        print(_register(args))
    elif args.action == "freeze-pair":
        print(_freeze_pair(args))
    elif args.action == "execute":
        print(json.dumps(_execute(args), sort_keys=True))
    elif args.action == "compare":
        print(_compare(args))
    else:
        _phase(args.registration, args.phase)


if __name__ == "__main__":
    main()
