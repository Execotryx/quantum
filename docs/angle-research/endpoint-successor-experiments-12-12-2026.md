# ANGLE successor experiments: Codex entry point

**2026-12-12, Asia/Qyzylorda (UTC+05:00). Status: reviewed implementation plans, not executed successor experiments.**

The reviewed results were merged through PRs #9–15 with ordinary merge commits. The resulting main commit is **f2630e7a2d2d6ef4bd717d132cd5b8aeb61b3684** (`RESULTS_BASE_SHA`). Its tree equals the conflict-free integration preview that passed 40 focused tests. Historical execution sources and receipts retain their original identities.

## The two experiments

| Plan | Question | Initial clean branch | Necessary pilot gate |
| --- | --- | --- | --- |
| [Selector payload and canonical family](../../openspec/changes/synthesize-angle-selector-family-v2/proposal.md) | Can one verified selector plus a reversible invariant payload produce an affordable complete endpoint exchange? | `codex/angle-selector-payload-v2` | Under the checked canonical premises: encoder `e0 <= 225`, complete body `B0 = 2*e0 <= 450` |
| [Reproducible BASE completion study](../../openspec/changes/qualify-angle-base-completion-v2/proposal.md) | Can a reproducible BASE backend and fully priced factors lower the complete zero/alternate-completion body? | `codex/angle-base-completion-v2`, then separate zero/alternate arms | Under the checked general static-body premises: complete body `B0 <= 810` |

Read this shared contract, the selected change's proposal/design/tasks/spec, the [numeric policy](endpoint-successor-policy.json), and the [review reconciliation](../evidence/angle-successor-plan-review-20261212/reconciliation.md). Then implement the selected plan. Publishing these documents performs no new optimizer, family, or native run.

The completed A–D factorial is historical evidence. D costs **2,432 per body visit**, and its unchanged candidate cannot enter family expansion. The four selector components are alternative placements of an endpoint label, each **13 charged CCX plus 1,972–2,269 CX**. They are neither full writers nor four composable independent labels. BASE's historical entry summary claims local backend recovery; this review could not retrieve the cited project source/build chain. The new BASE admission must authenticate accessible evidence or establish a separately named new baseline.

## 1. Budget models must remain separate

Let `C` be the exact allowance recorded in the policy JSON. All comparisons use exact rational arithmetic; the rounded approximately 2,500.725 value is for display only. For five unchanged members, each visited twice with fixed wrapper charge 16:

```text
F = 160 + 2*sum(B_i), i=0..4
sum(B_i) <= 1170
```

`B_i` is a complete emitted body including preparation, nonlinear updates, recomputation and cleanup. Under the checked general later-member body floors `[90,90,90,90]`, `B0 <= 810` is necessary, not sufficient. All five actual bodies and full-family replay are required for admission. Missing bodies cannot be assigned their lower bounds as measured costs.

For the narrower canonical architecture, the encoder `E_i` puts each endpoint pair into equal payload coordinates and one selector differing by one. The middle operation is a single static X. The decoder is the actual literal, equal-cost, unitary inverse. If `e_i` is the encoder's paid CCX count:

```text
B_i = 2*e_i
F = 160 + 4*sum(e_i)
sum(e_i) <= 585
verified canonical decoder floors = [95,90,90,90,90]
e0 <= 585 - 4*90 = 225
B0 <= 450
canonical family floor = 160 + 4*455 = 1980
total encoder charges above the summed floors <= 130
```

The 585 limit is the **sum of all five encoder charges**. The weaker arithmetic value 405 derived by halving the general 810 body gate is **not an admission threshold for this canonical route**. A hypothetical canonical pilot at 226–405 encoder CCX already fails the stronger applicable family gate. The general 810 body gate remains appropriate to an admitted BASE body under its own premises; the canonical 225 gate must not be transferred to BASE.

Recompute the canonical ranks at the actual member cut, using every physical alias and all live inputs/work. At a canonical cut only the selector has paired discrepancy, the constant one. X/CX preserve the span of paired discrepancy columns modulo the constant; each scalar CCX can add at most one dimension. The decoded physical-word ranks modulo the constant therefore lower-bound each decoder, hence each literal inverse encoder. Bind row order, physical frame, initial side inputs, rank witnesses and source hashes. A failed applicability check produces `gate_inapplicable` and blocks continuation under this registration; it does not license a weaker inherited gate. Primary implementation: `tools/chem_angle_endpoint_budget_intake.py::_bounds`; primary derivation: [endpoint-family investigation](endpoint-family-budget-investigation-11-12-2026.md), section 5.

At a restored boundary of an append-only encoder prefix with cost `a`, compute `r = rank(span{1, all paired wire-difference columns}) - 1`. Any suffix to a canonical cut needs at least `r` more CCX. Thus `a+r > 225` safely prunes the slot-zero canonical recipe, subject to its no-cross-component-rewriting rule. Count the prefix once; do not add a floor for work already represented by `r`. After the retained q22 selector, `a=13`, `r=94`, so the total encoder needs at least 107 and has at most 212 further charges available. This is a scoped search bound, not a universal endpoint lower bound.

Changed wrappers, unequal directional tapes, persistent state across visits, measured body deletion, or different price semantics require a separate registration and a newly applicable ledger. A measured encoder does not obtain an inverse by reversing a measurement event list.

## 2. Physical and semantic interfaces

The current ten slot/lane receipts each expose 95 active wires q22–q116, 11 ordered address wires, raw child q7, and 21 certified interior work wires: 11 external clean wires and ten proved affine leases. Recheck each slot's own map and lease proof instead of assuming slot-zero identity. Local allocated width is 128. Each slot has 1,228 legal folded addresses, 2,380 physical addresses including aliases, and 4,760 endpoint states. Raw q7 is never a work wire or parity pivot.

Static successor bodies use X/CX/CCX. Every emitted CCX is charged, including repeated factor preparation and cleanup. Retain X/CX counts separately. Existing fixed wrappers have separate primitive and phase obligations and cost 16 per visit; their use does not authorize measured deletion inside a new static body.

Distinguish permanently protected wires from temporarily borrowed parity pivots. A certified component may temporarily target an address, selector or established invariant with CX parity operations only when its block identity proves exact restoration for arbitrary control values and no external observer occurs inside that block. A payload shear's **net nonlinear target** excludes the selector and previously established invariant coordinates. Its polynomial excludes its own target. All designated controls and work restore at every accepted-component boundary. Raw q7 remains untouched at every gate.

The canonical route proves the promised endpoint exchange, global reversibility of its unitary tape, and coherent phase. It does **not** claim arbitrary-dirty-output XOR. BASE's address-only oracle must prove `y -> y XOR F(address)` for every 95-bit dirty output and all 2,048 entries of its own frozen full table. Both routes require independent replay of the actual serialized complete member on all 4,760 endpoint states, with every public boundary and all final wires checked.

The same serialized member is used on both visits. Family order is `0,1,2,3,4` then `4,3,2,1,0`. A complete family verifier must reconstruct the actual composition with the correct slot data and consumers, check the inter-slot handoffs and public scratch/selection contracts, and reconcile ten-visit charges. Running five isolated body tests is insufficient. If required actual composition inputs are unavailable, retain per-member proofs and report family qualification blocked.

## 3. Clean branches, frozen sources and result publication

1. Start future implementation from current main containing these plans. If shared successor intake, receipt or verification interfaces need changes, implement them on clean `codex/angle-successor-scaffold-v2`, validate them, and integrate through a PR. Shared setup does not run either scientific experiment.
2. Freeze the resulting main commit as `SUCCESSOR_BASE_SHA`. Both experiments start independently from it in new clean branches/worktrees. Never run experiments on main, reuse a dirty working branch, or derive one method from the other's result branch.
3. Implement each driver and its focused mechanism tests, commit, and freeze its exact execution/dependency closure before scientific registration. Registration and generated results live outside the execution worktree. Record execution source, registration digest and later evidence commit separately.
4. BASE admits its implementation before branching actual zero and alternate arms from the identical `BASE_IMPLEMENTATION_SHA`. These arms differ only through the registered completion choice. Relevant source changes require a new matched round.
5. A family branch is created only after its route's complete pilot and applicability gates pass. Start it clean from `SUCCESSOR_BASE_SHA`, import only named approved implementation commits and immutable selected evidence by hash, commit the resulting source, and register it. The imported source and evidence remain distinct. Do not copy a slot-zero circuit as a solution for a later slot.
6. Completed-lane robustness is a separate new branch after original selection. Compile that lane's own support/table with the frozen policy. It cannot retune or rescue the original comparison. This plan reserves one selected slot-zero robustness run per route; a completed-lane full family needs a new registration.
7. Preserve historical receipts byte-for-byte. Reproduce historical runs from their pinned historical checkout; merged main contains a different source closure. New results get new identities. Relevant integration drift requires applicable rechecks; no receipt is rewritten to point at a newer SHA.
8. Each implementation/evidence checkpoint commits and pushes to its own branch and opens or updates a draft PR with scope, costs, source identity, checks and attribution. Follow the implementing user's merge authorization and actual repository requirements. Prepare integration from current main after the recorded decision, check conflicts/dependencies and rerun affected checks. Neither plan authorizes automatic native release or portfolio publication.

## 4. Finite resource policy

The [JSON policy](endpoint-successor-policy.json) is the numeric source of truth. Implement a validator that rejects a missing cap, a textual/JSON mismatch, an unregistered change or an overspent reservation before scientific execution. Timing uses an external supervisor and covers worker descendants; one worker and one numerical thread are allowed. Memory is process-tree memory with the sampling method/limitations recorded. Phase budgets are nontransferable. Output, events and failed attempts count toward the aggregate caps; preserve the reserved closeout.

| Reservation | Nontransferable phases, seconds | Total seconds | Memory | Retained artifact cap / closeout reserve |
| --- | --- | ---: | ---: | ---: |
| Selector implementation capability | build/control 600; production-shape synthetic 600; verify 300; close 120 | 1,620 | 4 GiB | 128 / 8 MiB |
| Selector member, including any later q22 fit | search 2,400; final schedule 480; verify 600; close 120 | 3,600 | 4 GiB | 256 / 8 MiB |
| BASE source/build and combined capability | recovery/build 1,800; capability 600; verify 300; close 120 | 2,820 | 4 GiB | 512 / 16 MiB |
| BASE actual arm or selected later member | tensor 120; optimize 900; factor/schedule 1,500; verify 600; close 180 | 3,300 | 4 GiB | 512 / 16 MiB |
| Full original-family composition verification, per route | replay/ledger 600; close 120 | 720 | 4 GiB | 64 / 8 MiB |

A selector original family uses the already admitted pilot once plus four member reservations and one family-verification reservation: 18,720 seconds, excluding its separately recorded 1,620-second capability stage. A BASE original campaign uses admission 2,820, two matched pilot arms 6,600, four selected later members 13,200 and family verification 720: 23,340 seconds. The selected pilot is reused, not rerun or charged a second time. Artifact ceilings include all failed attempts: selector family 1,344 MiB including 48 MiB reserved closeout; BASE admission+paired pilot+family 3,648 MiB including 120 MiB reserve. No allowance may silently migrate to extra candidates.

An optional selected original-policy completed-lane slot-zero run has its own one-member reservation (selector 3,600 seconds/256 MiB; BASE 3,300 seconds/512 MiB) and separate branch/registration. No native run is included in these reservations. Native development needs its own finite registration after portable entry and the existing source gates.

Complete verified over-budget bodies retain their real costs. Wall timeout, partial feature inventory, incomplete scheduling/cleanup, missing assets and invalid proofs remain distinct outcomes. A fixed registered optimizer-epoch termination can be a completed bounded search with a retained valid decomposition; it is not an optimum proof. An early wall timeout is censored. Do not assign a censored candidate infinity, a lower bound as its measured cost, or a winner/loser result.

## 5. Evidence, attribution and acceptance

Every receipt binds source/dependency closure, runtime/lock, physical cut, table/support, basis/axis order, configuration, seed, resource policy, all attempts and termination reason. Every admitted circuit retains its exact gate tape, disjoint paid-event ledger, work lifetimes, independent replay, proof scope and SHA-256. Retain source-access evidence and finite failure/censored receipts. Use new receipt schemas for new mathematical interfaces; do not weaken the old full-table or selector validators silently.

Separate `portable_boolean_verified`, `coherent_phase_proved`, `native_verified`, `complete_family_verified`, `cost_within_allowance`, `source_qualified`, `portfolio_certified` and `release_verified`. An allowed local circuit or source catalog entry does not close the later fields. The original campaign's native assets were recorded recovered; the current review did not reacquire them. Missing fresh native evidence is not retroactively called a historical asset failure.

Each emitted tape carries full actual circuit/method authors, source catalog IDs/hash, adaptation roles, upstream revision/build/patch identities, software authors, license/NOTICE and circuit hash. Preserve Gidney/Jones wrapper attribution and XAG comparison authors. New project shears and adapters are attributed as project implementation. If Polytof is adopted, verify and retain **Kirill Khoruzhii, Patrick Gelß and Sebastian Pokutta** as method authors and the actual software copyright/license at the selected pin. Use the existing [catalog](completion-circuit-sources.json); distinguish reference, method adaptation and reused implementation. The external MIT research optimizer must not be silently relabeled as an Apache-2.0 public-circuit component. Missing or misleading attribution blocks qualification.

## 6. Historical plan precedence

The 11 December factorial and relative-selector probe remain completed historical contracts with scoped outcomes. Their old family gate rejected the four pilot bodies. The old BASE probe remains deferred under its original registration. These two **v2 changes govern new execution**; they do not amend old registrations or turn their unchecked steps into successes. Status pointers in those older plan files identify the successors. The review reconciliation records every substantive investigator/Astra correction and the corresponding final requirement.
