# Shared contract for the ANGLE completion/factoring experiment

This contract governs the eight new OpenSpec changes linked by the
[implementation coordinator](completion-factorial-implementation-plan-11-12-2026.md).
It is a successor registration. Historical registrations, full-table receipts,
source catalogs and benchmark identities remain immutable.

## 1. Immutable identities and clean branches

The planning baseline is main `2e29752ad93772c6edcab675107f1004a489b264`, with
the same tree as the reviewed `bfd82080a7404b5183b2a9109f23818353364ce8`.
These are research anchors, not instructions to undo later main changes.
The shared harness is implemented on a new clean scaffold branch, reviewed,
and merged before freezing `EXPERIMENT_BASE_SHA`. All A–D source worktrees
start independently at that exact main SHA. The coordinator's branch table is
mandatory. Never run experimental implementation or synthesis on main.

A reviewed availability-only scaffold may freeze a base for a conditional
selector registration with `primary_backend_status=unavailable`. It does not
admit A–D or complete their foundation tasks. Once a compiler/scheduler becomes
available, freeze a new primary base and round. Every actual run must satisfy
its own required capability checks; a selector probe does not require an XAG
backend it does not use.

Before a run, require a clean tracked/untracked status, committed source, a
complete dependency closure and a verified identity for every executable/backend
actually required by that run.
Write registration and outputs outside the source tree. The registration binds:

- round ID, cell ID, lane, member and both treatment factors;
- planning/review anchors, frozen common base and actual execution-source SHA;
- compiler/scheduler implementation-file hashes, dependency lock, tool build
  hashes, patches, runtime, configuration, seed and finite resource policy;
- primary scientific input hashes, `PreparedSlot.binding()`, physical map,
  encoding, active-output order, both endpoint sets and legal support;
- separately hashed full-table completion, tensor/graph inputs when relevant,
  cost model, wrapper ledger and exact rational allowance;
- full source catalog and attribution identities.

The registration's SHA-256 is supplied independently to execution and retained
outside its own bytes. Neither a registration nor a manifest includes its own
digest or its future commit SHA. Commit source first, register second, execute
third, commit evidence fourth. Record evidence-commit and execution-source SHA
separately. A later receipt-only commit cannot invalidate or impersonate the
original executable source. Changes to implementation closure or limits open a
new named round; they never overwrite previous failed or incomplete runs.

## 2. Scientific input and the two extension choices

The original-lane slot-zero pilot has 11 folded address bits and 95 active
output bits. Recover inputs with `recover_intake` and `prepared_lanes` from
`tools/chem_angle_endpoint_budget_intake.py`, preserving its historical source
and fixture checks. Bind the actual `PreparedSlot` and wire order rather than
rebuilding a differently ordered table that happens to have the same rank.

Legal folded addresses are the initial interval 0 through 1227. Derive and
check that fact from the recovered data. Define a 2,048-entry vector table
`F_zero` by the required legal XOR deltas and zero elsewhere. Compute its
Boolean ANF by a deterministic GF(2) subset transform. Define `F_alternate` by
retaining coefficients with mask below 1228, setting every other coefficient
to zero, and applying the inverse transform. Verify equality on every legal
address, then freeze the complete 2,048-entry bytes of each extension.

Use a documented canonical serialization (including output-bit and address
order) and hash it. The legal transition hash alone does not identify a full
completion. Changing off-support values is legal for the endpoint promise but
creates a different full-table oracle identity. Preserve original/completed
physical lanes as a separate field; the word "completed" must not ambiguously
select the alternative extension.

Reference observations to reproduce before optimization are 16,398 versus
8,474 literal residual charges in the original lane and 16,387 versus 8,463 in
the completed lane. These are diagnostic counts under the old separate
monomial emitter. Do not price XAGs with them. The depth-64 separate-ladder
2,608 bound remains a rejection of that emitter, not a bound for shared XAGs.
See the retained [review](../evidence/angle-completion-factorial-review-20261211/review.md).

## 3. Factorization treatment and shared compilation

Let `h` be folded bit 10, `u` the lower ten bits, `L(u)=F(0,u)`,
`H(u)=F(1,u)`, and `D(u)=L(u) XOR H(u)`.

| Cell | Extension | Initial front end |
| --- | --- | --- |
| A | zero | Shannon: `((NOT h) AND L) XOR (h AND H)` |
| B | alternate | Same Shannon construction |
| C | zero | Positive Davio: `L XOR (h AND D)` |
| D | alternate | Same positive Davio construction |

Use one common deterministic cofactor synthesis policy, lower-bit order,
cross-output/cofactor sharing policy, optimizer sequence, seed and output
ordering. Build L/H for Shannon and L/D for Davio, then apply identical
downstream rewrites. Root controls, mux products, XOR fanout, factor preparation
and all cleanup are part of the actual graph/schedule. Do not secretly encode
the initial Shannon front end as Davio and describe this as a distinct method.

Common rewrites may legitimately make the representations identical. Record
initial and rewritten canonical ordered graph bytes and hashes. Functional
truth-table equality alone is never a deduplication criterion: A/C and B/D
are intentionally functionally equal. Deduplicate only exact canonical graph
identity plus identical scheduler version, policy, seed, output ordering,
physical work mapping and remaining scheduling allowance. Reference the one
verified schedule/tape in each cell receipt; retain four treatment identities,
an explicit shared-execution ID and the reason. Do not report independent
replications or a measured factoring effect from the same execution twice.

The alternate table's D has exactly eight essential lower inputs (bits 0–7),
while its high cofactor has 1,024 nonzero rows instead of 204. Reproduce these
properties as semantic diagnostics. Neither property implies a gate saving.

## 4. Scheduler and ownership

The initial common gate grammar is **static X/CX/CCX**. Use a shared reversible
schedule with at most 21 owned clean work wires: 11 external work wires plus
10 word wires proved zero at the encoded writer entry. The 128-wire layout
also contains 11 folded address wires, raw child q7 and 95 active outputs.
Raw child is preserved and excluded from work. Use the real composition
allocator and prove every lease; a declared width of 21 alone is insufficient.

For the primary oracle, output wires are arbitrary on entry. They may be
targets of address-derived XOR updates, but must not be used as control or
scratch unless a complete symbolic proof establishes output independence and
restoration. The simplest admitted implementation computes factors solely
from address/clean work, XORs them into outputs and uncomputes them. Every
work wire must return to zero before the existing decoder/wrapper resumes.

The scheduler owns node lifetimes and may recompute products to satisfy the
work cap. Count all executed CCX creation, recomputation and uncomputation.
Do not estimate cost from unique AND nodes or assume that a shared product is
available after its live operands have changed. The full tape includes root
controls, parity materialization, synthesis and cleanup; retain ordered event
ownership to prevent omission or double charging.

Adding INIT_AND/DEL_AND, measurement, guarded averages or a different inverse
price requires another explicit common gate-model registration and applicable
phase/counter proof. Native calibration alone is not candidate phase evidence.

## 5. Correctness obligations

The primary full-table oracle claims, for every address and every output word,

`(a, y, 0_work) -> (a, y XOR F_extension(a), 0_work)`.

Prove this compositionally from a checked address-only/write-only-output gate
discipline, or use a complete formal equivalence argument. Exhaustively check
the frozen 2,048-address table and every intermediate scheduling invariant.
Zero-output replay plus random dirty output samples is useful regression data
but is not a proof over all 95-bit dirty words. Store the proof kind, proof
object/checker version, table digest and actual serialized tape digest.

Independently compose the body with existing encoded endpoints and wrappers
and call or preserve the full obligations of `verify_member`. Replay all
2,380 physical addresses at both endpoints: 4,760 cases, including all raw
aliases. Check every active output, preserved address/raw child, all borrowed
and external scratch, and restoration at each public boundary. The same
serialized body handles both visits. An endpoint-only selector experiment
may establish only its promised mapping, but must label that weaker interface
and cannot masquerade as an arbitrary-output XAG oracle.

Static X/CX/CCX gives a mathematical zero-extra-phase argument once its gates
and coherent reversible mapping are established. Native serialization/value/
phase/counter verification is a distinct status tied to the exact candidate
bytes and native environment. Missing official assets must not be called a
portable compiler failure; neither must portable Boolean success be called
native or portfolio qualification.

## 6. Cost and stage admission

Retain unique AND-node count, executed AND evaluations, paid CCX by owner,
recomputation count, all gate types, complete body cost, maximum live work,
declared physical width, and graph/schedule/tape hashes. A lower-bound prefix
and a completed cost are different fields. Incomplete or invalid observations
have `complete_body_cost: null`, with their partial accounting and reason.

The held exact family cap is the Fraction

`582742458555921292389229649440140519200791684070552548 / 233029415298307618550116011457479067038719762966125`.

For the fixed symmetric static interface only:

`family_cost = 160 + 2 * sum(B[0:5])`, `sum(B) <= 1170`.

The 160 is ten fixed 16-charge wrappers. The compatible body floors are
`[95,90,90,90,90]`. Slot zero must cost at most 810 to enter family expansion.
Passing 810 does not establish feasibility of later floors, phase or native
admission. Continue a bounded slot-zero schedule above 810 when possible to
obtain comparable complete costs; do not expand that candidate's family.

Recompute applicability before using these figures if wrappers, boundaries,
gate model or visit symmetry change. In particular, a distinct-direction
variant cannot inherit an independent 810 allowance per direction. It is not
part of the A–D pilot. The approximate 2,500.725 is display only.

## 7. Initial finite resource policy

These are engineering defaults for the first registered round, not claims
about minimum compute. Freeze them before any A–D optimization. Use one seed
(`20261211`), one deterministic worker/thread and one heavy cell at a time.
An increase creates a named continuation with all affected comparison cells
registered under the same new policy.

| Resource | First-round limit |
| --- | ---: |
| Construction and common rewrite phase, per cell | 300 seconds |
| Reversible scheduling phase, per cell | 450 seconds |
| Complete portable verification phase, per cell | 120 seconds |
| Reserved cell closeout | 30 seconds |
| Total cell wall bound | 900 seconds |
| All four cells | 3,600 seconds |
| Shared intake, comparison and aggregate closeout | 600 seconds |
| Whole primary campaign | 4,200 seconds |
| Worker process-tree memory | 4 GiB |
| Canonical graph nodes | 262,144 |
| Scheduler search states | 1,000,000 |
| Retained tape events | 250,000 |
| Retained bytes per cell | 128 MiB |
| Aggregate retained bytes | 1 GiB, including a 32 MiB closeout reserve |

Each phase has its own unchanged allowance. Fast graph construction must not
buy extra schedule search in one arm. Enforce child-process accounting and
preserve a terminal receipt before limits exhaust recording capacity. Poll or
checkpoint long-running work so cancellation and supervision remain effective.
Native and conditional campaigns need their own finite registrations and do
not silently consume or extend the four-cell budget.

## 8. Required observations and comparison decisions

Each receipt includes the immutable identities above plus terminal status,
stage coverage, all counters, exact completed costs or null, replay/proof
coverage, independent Boolean/phase/native/family flags, dedup binding,
resource use, raw failure details and the per-tape attribution record.
Use separate booleans such as `complete_body_verified`, `cost_within_allowance`,
`phase_proved`, `native_verified` and `complete_family_verified`.

Distinguish at least: `complete_verified`, `complete_over_budget`,
`shared_execution`, `invalid`, `source_mismatch`, `backend_unavailable`,
`schedule_incomplete`, `timeout`, `memory_limited`, `output_limited` and
`cancelled`. Stage outcomes and cost qualification are orthogonal; a
completely verified over-budget body remains usable for a cost contrast.
`shared_execution` must name the underlying completed/unfinished status.

For complete matched pairs calculate `delta_Shannon=B-A`, `delta_Davio=D-C`
and `interaction=delta_Davio-delta_Shannon`. Negative deltas favor the alternate
completion. Also compare the minimum complete verified cost per extension,
with incomplete coverage disclosed. Do not infer statistical confidence from
one seed, or a cost difference from a bound/timeout. Ties are no measured
improvement; they are not failures. Preregister the continuation tie-break as
lowest verified complete body cost, then lowest peak work, then cell ID in
lexicographic A/B/C/D order. This deterministic choice is not a superiority
claim when the paid costs tie. Exact graph confluence is an explanatory
result and reduces the number of independent executions.

Use the coordinator's decision rules. Completed-lane robustness runs only the
configuration chosen from the original lane, compiled anew on its own table.
Family expansion requires complete in-lane tapes and cannot mix lane winners.
Keep later conditional BASE/selector results outside this factorial estimate.

## 9. Attribution and preserved historical ownership

Read [circuit-sources.json](circuit-sources.json) and bind the actual catalog
bytes to each circuit. Relevant existing entries include the XAG methods of
**Giulia Meuli, Mathias Soeken, Earl Campbell, Martin Roetteler and Giovanni
De Micheli**, and the later XAG compilation work of **Giulia Meuli, Mathias
Soeken and Giovanni De Micheli**. If used, preserve the actual file-level
mockturtle/caterpillar author records and their exact builds. The conditional
Polytof/BASE plan credits **Kirill Khoruzhii, Patrick Gelß and Sebastian
Pokutta** with its adopted version and software identities.

If a later measured-AND variant adopts that construction, retain **Craig
Gidney** and the applicable **Cody Jones** lineage. These references do not
claim those authors supplied the new ANGLE tables or endorsed a result.
Shannon/Davio factorization names are mathematical method labels; do not
invent a backend author or claim a literature circuit was implemented merely
because a method was cited.

Use the existing sidecar roles `method_adapted`, `code_adapted`,
`research_tool_used` or `comparison_only` accurately. Preserve lineage-only
acknowledgments in readable provenance using `comparison_only` where the
current sidecar requires a role; the catalog's `lineage_reference` label is not
a new admitted sidecar enum. Any schema extension needs a separately versioned
validator and cannot rewrite historical validation. Preserve applicable source headers, licenses
and NOTICE. The existing Apache-2.0 admission rule for vendored public circuit
components is not automatically satisfied by an MIT research tool. Classify
and admit actual use under the current policy rather than silently relabeling
it. Extend attribution through a versioned successor catalog and preserve
historically bound catalog bytes and receipts.

## 10. Meaningful implementation checks and publication

Test changed-completion hash mismatches, output-controlled dirty-state bugs,
missing high root products, stale factors, work/child aliases, missing cleanup,
incorrect cost ownership, graph-context dedup mismatches, timeout-as-loss,
changed source after registration and missing/stale attribution. Use exact
small positive controls plus the required full real-domain checks; a synthetic
success alone cannot close a real-cell task. Test a genuine bounded failure
with reserved closeout. Avoid broad unrelated regressions without a gate.

Each cell commits/pushes its own source/evidence checkpoint and PR; the
comparison records all outcomes before integration. Read current main again
for a selected integration, create a fresh clean integration branch and rerun
checks needed by actual changes. Source/native/portfolio/release statuses
remain separate. All plan-only tasks start unchecked.
