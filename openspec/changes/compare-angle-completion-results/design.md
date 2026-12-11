# Design: immutable factorial comparison and controlled continuation

## Status and source boundary

This document specifies future implementation. The planning checkout starts at main 2e29752ad93772c6edcab675107f1004a489b264; its scientific tree matches the audited bfd82080a7404b5183b2a9109f23818353364ce8 tree. Neither is silently substituted for the future EXPERIMENT_BASE_SHA.

The shared, representation-neutral harness is implemented and merged once before EXPERIMENT_BASE_SHA is frozen. All four treatment branches start from that exact common commit. Do not merge an individual cell into main to obtain a base for later cells. A necessary common compiler, scheduler or pricing fix invalidates the affected comparison: register a new common base and rerun all affected cells under the same change.

Create codex/angle-completion-comparison from EXPERIMENT_BASE_SHA. Permit analyzer/reporting changes on this branch while leaving circuit-generation, scheduling, table, frame and pricing sources unchanged. The analyzer reads exported receipts and immutable artifacts, never a moving branch head or an uncommitted circuit checkout. Record the analyzer closure separately.

Execution source must be committed and clean before registration and running. Keep registration and outputs outside the execution worktree, independently digest them, and retain execution_source_sha separately from a later evidence_commit_sha. An evidence commit is not the source commit that produced itself.

## Intake and admissibility

For each cell, require the complete common-contract manifest and content hashes for its registration, raw attempt receipts, rewritten graph, scheduler inputs, emitted tape, proof artifacts and source/author sidecar. Verify object bytes, not just filenames.

The primary rows are:

| Cell | Physical lane and member | Extension | Top-bit decomposition |
| --- | --- | --- | --- |
| A | Original, slot zero | Zero | Shannon |
| B | Original, slot zero | Alternate | Shannon |
| C | Original, slot zero | Zero | Positive Davio |
| D | Original, slot zero | Alternate | Positive Davio |

The only treatment differences are the extension and the selected frontend decomposition in external cell registrations. All four cells use identical executable source and primary fixtures from EXPERIMENT_BASE_SHA; there are no per-cell source or fixture changes. The scientific legal-function identity, encoding, address/output order, backend revision, rewrite and multi-output sharing policy, seed, scheduler, work policy, environment and equal resource limits must match. Derived graph and tape differences are outcomes. A compiler patch, changed fixture or changed limit makes the rows unmatched.

A and C share the zero-extension identity; B and D share the alternate identity. All preserve the same 1,228 legal folded outputs. Each claimed address-only XOR tape needs a formal or compositional arbitrary-dirty-output guarantee against its own 2,048-entry table. Sampled dirty-output tests from the older chem_angle_comparison.py do not close this gate. Independently require the full 4,760 endpoint-state replay per member, including aliases, preserved selection/raw child and clean public scratch. The 21 interior work wires comprise 11 external clean wires and 10 proved affine leases; raw child q7 is not a spare work wire.

A structurally valid but unmatched row remains an individual result. It cannot enter a matched causal contrast.

The first round uses static X/CX/CCX only. Charge every executed CCX creation, recomputation and uncomputation; no measured deletion or free cleanup is part of this grammar. Native asset absence does not block a complete portable pilot. A measured or differently priced variant requires a separate common registration, applicable phase/counter evidence and fresh applicability checks.

The initial seed is 20261211. Freeze the same separate per-cell phases: 300 seconds for construction/rewrite, 450 for scheduling, 120 for portable verification and 30 reserved for closeout, totaling 900 seconds. Other limits come from the common contract. A faster phase does not buy additional time in another phase. Any later seed or resource expansion is a new registered matched round.

## Metrics, signs and censored results

Use the complete paid event schedule's exact body charge as the primary pilot metric. Keep unique AND nodes, executed AND evaluations including recomputation, factor/parity preparation, output updates, corrections, cleanup, peak live work, complete width and resource usage as separate columns. Explain every price component through disjoint event ownership.

For each matched seed and resource stratum, compute:

~~~text
delta_Shannon = cost(B) - cost(A)
delta_Davio   = cost(D) - cost(C)
interaction  = delta_Davio - delta_Shannon
best_zero    = min(cost(A), cost(C))
best_alternate = min(cost(B), cost(D))
~~~

Negative within-decomposition differences favor the alternate extension. A negative interaction means the alternate-minus-zero contrast is more favorable under Davio. Report a crossover only from complete matched pairs; equal differences mean no measured interaction at this resolution. Do not combine different seeds into a synthetic matched contrast or use the best seed in each cell after observing costs.

A pair requires both complete, semantically verified schedules under the same price identity. The interaction requires all four such rows. If only one pair is complete, report that pair and mark the interaction unavailable. Best-per-extension values over incomplete coverage are explicitly the best observed complete results, not established minima across missing cells.

A timeout, missing backend, invalid circuit, incomplete schedule or unsupported grammar has a distinct status and no assigned complete numerical cost. A paid prefix may be recorded as its actual partial count, clearly outside the complete-cost column; it is not infinity, a loss, or a family price. A formally valid lower-bound rejection must name its exact candidate and applicability premises. Zero measured benefit is a tie, not a correctness failure. When all verified bodies exceed 810, only those candidates fail the symmetric pilot gate; unfinished candidates remain censored.

Continue a bounded slot-zero schedule after it exceeds 810 whenever completion remains possible within its fixed phases. The 810 condition stops family expansion, not completion of a useful over-budget cost contrast.

## Deduplication

The key for schedule reuse contains the canonical rewritten graph identity, ordered input/output map, backend and scheduler revisions, rewrite and scheduling configurations, seed, work/lease manifest, gate-price model, resource/termination policy and remaining scheduling allowance. Equal raw node counts are insufficient. Equal graph bytes under different scheduling context are insufficient.

When the entire key matches, retain both frontend provenance records and one verified schedule/tape receipt. Verify that receipt against every cell's registered full-table and endpoint obligations before attaching it to both. Record the saved execution and actual resource usage, count the schedule once as independent evidence, and preserve the declared per-cell caps. Do not spend the deduplication saving on extra candidates unless a new protocol permits it. Graph confluence shows that the optimizer erased the starting representation distinction; it is not repeated independent support.

## Preregistered decisions

| Complete matched observation | Scoped decision |
| --- | --- |
| Alternate helps only with Davio | Retain that completion/decomposition pairing as the measured mechanism for this backend |
| Literal reduction gives no scheduled reduction | Record zero execution benefit or a loss at the measured schedule; lower this extension's priority for this backend |
| Alternate loses in both complete pairs | Deprioritize this extension under this compiler, scheduler and limits |
| A complete compatible original body is at most 810 | Permit the separate selected-family continuation after its registration |
| Every complete original body is above 810 | Stop family expansion for those candidates; retain a bounded negative result |
| Backend unavailable or pilot yields no viable complete body | Permit the separately registered relative-selector diagnostic; make no superiority claim for it |
| Any required pair is censored | State the remaining comparison gap; do not manufacture a winner |

Select among complete verified configurations by scheduled body cost, then peak live work, then lexicographic cell ID A, B, C, D. Preregister this deterministic rule and report every charge tie as zero measured cost benefit; the tie-break does not establish cost superiority. A selected continuation is an operational choice among measured results, not a proof of global optimality.

## Completed-lane robustness

Only after selecting and freezing the favorable original-lane configuration, create codex/angle-completion-robustness as a separate clean branch from EXPERIMENT_BASE_SHA. Import the selected implementation/configuration and its receipts by hash. Keep the same backend, completion recipe, decomposition, rewrite/scheduler configuration, seed and resource policy.

Bind the completed lane's own legal table, full extension, physical frame, output map and aliases. Compile a separate circuit and independently verify its full table, arbitrary-output behavior, all physical endpoints and cleanup. An original-lane tape cannot be reused without those lane-specific obligations; the planned procedure emits a lane-specific tape. Report robustness as a separate result and keep its Boolean and native states distinct. Do not retune on completed-lane outcomes, pool lane winners, or mix original and completed members into a family.

## Five-member continuation and exact economics

Create codex/angle-completion-family cleanly from EXPERIMENT_BASE_SHA only after a complete original-lane same-tape symmetric slot-zero body passes B_0 <= 810. Import the chosen recipe, implementation and verified slot-zero artifacts by hash. Freeze one original-lane completion/decomposition/backend/configuration/seed policy for all members. Do not assemble a family by selecting different primary-cell winners per slot. Freeze each later member's own tables and frame under that recipe.

For the unchanged public boundaries, same serialized body at both visits and fixed wrappers:

~~~text
C = 582742458555921292389229649440140519200791684070552548
    / 233029415298307618550116011457479067038719762966125
F = 160 + 2 * sum(B_0, B_1, B_2, B_3, B_4)
sum(B_0, B_1, B_2, B_3, B_4) <= 1170
~~~

Use exact rational comparisons. The 160 wrapper charge is ten unchanged visits at 16 each. Forward order is 0,1,2,3,4 and return order is 4,3,2,1,0. Each body includes all preparation, output work, recomputation, correction and cleanup. Scratch returns clean at every public boundary.

The 810 gate reserves the four later 90 rank floors under their checked premises. Equality at 810 leaves no margin above those four floors. It is necessary, not sufficient, for a successful family. Distinct directional tapes, changed wrappers, additional persistent state or measured/adaptive accounting require a new applicable ledger and cannot inherit this gate. Do not add a rank floor to events that already pay for the same required functions.

Require all five actual bodies and complete family replay before reporting a family price or budget admission. A sound nonnegative partial lower bound may reject its named continuation early. A partial count below C admits nothing. Preserve complete original-lane and completed-lane family records separately if a later registration authorizes both.

## Evidence levels, attribution and integration

Keep portable Boolean correctness, coherent phase proof, native serialized cost/width, complete-family economics, source qualification, portfolio certification and release verification as separate fields. A complete portable pilot winner does not establish native savings or a released writer. Native stages retain their existing entry and source/verification gates.

Every emitted tape must have a sidecar binding its SHA-256, generating execution source, dependency closure, source-catalog hash, actual source IDs, full circuit/method authors, adaptation roles, upstream implementation pins and applicable licenses/notices. Use docs/angle-research/circuit-sources.json for actual adopted methods. Do not turn comparison-only citations into implemented lineage or imply author endorsement. Missing attribution blocks qualification.

After a recorded comparison decision, prepare any selected integration on a fresh branch from the latest main. Compare its complete scientific, backend and pricing dependency closure with the frozen experiment. A changed relevant dependency requires fresh applicable builds/proofs/measurements and matched comparisons where the claim depends on them. Preserve the original receipts and mark stale claims until rerun. No automatic release or completion of older research/certification tasks follows from this analysis.

## Validation to implement

Use small synthetic receipt fixtures for wrong source base, unequal limits, changed table/price identity, missing dirty-output proof, changed hash, censored pair, exact tie, graph confluence with equal and unequal scheduling contexts, lane mixing and partial-family admission. Test contrast signs and exact rational boundary arithmetic. Verify the analyzer rejects edits to circuit sources on the comparison branch. These are future implementation checks; planning publication runs only documentation validation.

## Sources

- [Common completion contract](../../../docs/angle-research/completion-factorial-contract.md).
- [Retained review](../../../docs/evidence/angle-completion-factorial-review-20261211/review.md), especially Sections 1–6, with its manifest-bound findings and audit archive.
- [Original comparison contract](../../../docs/evidence/angle-main-three-plan-20261211/comparison-contract.md), whose older immutable extension is not the new treatment contract.
- [Historical selection summary](../../../docs/angle-research/endpoint-cache-selection-11-12-2026-04-42-42.md), a summary whose unrecovered raw XAG/BASE receipts are not controls.
- Existing tools/chem_angle_endpoint_budget_intake.py and src/qcompile/chemistry/writer_composition.py for budget premises and boundary verification.
