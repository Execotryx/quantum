# Design: Cell D — alternate extension with positive-Davio factoring

## 1. Registration, source and branch boundaries

Read `AGENTS.md`, the [coordination plan](../../../docs/angle-research/completion-factorial-implementation-plan-11-12-2026.md), the [shared contract](../../../docs/angle-research/completion-factorial-contract.md) and the [retained review](../../../docs/evidence/angle-completion-factorial-review-20261211/review.md). The planning snapshot is `2e29752ad93772c6edcab675107f1004a489b264`, whose tree matches the reviewed `bfd82080a7404b5183b2a9109f23818353364ce8`. Neither is automatically the future experiment base.

Implement and merge `prepare-angle-completion-comparison` first. Freeze one literal `EXPERIMENT_BASE_SHA` containing its qualified shared harness, contract, backend and source catalog. Create a new clean worktree and branch `codex/angle-completion-d-alternate-davio` from that exact SHA. Never start from another cell, a previous experiment's worktree, an evolving `origin/main`, or a later rebased branch. Retain the base, branch, clean-state check and full source dependency closure in the registration.

| Registration item | Cell D value |
| --- | --- |
| Physical lane | `original` only |
| Member | slot zero only |
| Completion | `alternate` |
| Initial factoring | `positive-davio` |
| Top variable | bit 10, with lower bits 0 through 9 in the shared order |
| Work allowance | at most 21 work wires under the frozen physical map |
| Compiler and scheduler | one shared version and rewrite policy; seed `20261211` |
| Execution resources | one worker, one heavy cell at a time, 4 GiB memory |
| Paid model | static X/CX/CCX; every CCX execution is charged |
| Matched completion cell | C |
| Same-table factoring cell | B |

All executable code, compiler/scheduler configuration and primary fixtures are already committed in the frozen foundation. Execute each cell from that unchanged clean source. Create the cell registration outside the source tree; it carries only treatment declarations and hashes, binding `execution_source_sha`, `EXPERIMENT_BASE_SHA`, the shared source/dependency closure and shared configuration by hash. Do not add or modify cell-specific code or fixtures. A code or fixture bug fix returns to the foundation and starts a new common round. Later cell commits may publish documentation, the retained registration and evidence without changing executables; those publication checkpoints do not replace the execution SHA.

The planned runner is `python -m tools.chem_angle_completion_compare`, backed by `src/qcompile/chemistry/completion_factorial.py`; both are unimplemented at this planning checkpoint. Use only the foundation's finalized interface after it exists. In particular, do not modify `tools/chem_angle_comparison.py` to weaken its legacy zero-extension validation. A missing reproducible backend or missing actual input is a recorded blocker, not permission to invent a historical reproduction.

## 2. Exact table and initial graph

Use the unchanged original physical lane's registered slot-zero delta table on folded addresses `0..1227`. Reconstruct the alternate completion by the shared exact Boolean Möbius procedure: retain every ANF coefficient forced by this legal down-set and set every unforced coefficient to zero. In the fixed eleven-bit mask ordering, no nonzero ANF coefficient remains above mask 1227. Freeze all 2,048 `F_alt` outputs and their exact coefficient identity; require equality with Cell B's full table and with every one of the 1,228 legal values. The alternate extension is independent of the separately named completed physical-data lane.

Let `h = a_10` and `u = (a_0,...,a_9)` in the shared frozen bit order. Construct `L(u) = F_alt(u)`, `H(u) = F_alt(1024 + u)` and `D(u) = L(u) XOR H(u)`. The initial positive-Davio frontend must express

`F_alt(h,u) = L(u) XOR (h AND D(u))`

componentwise, through the common XAG frontend. Because each retained ANF mask containing bit 10 has a lower mask at most 203, `D` is independent of lower bits 8 and 9. Verify both independence identities exactly on all 1,024 lower-bit rows. Keep `L` as the actual ten-input function; do not describe the complete writer as an eight-input problem.

This structural certificate licenses only the simplification already admitted by the common rewrite policy. It supplies no gate estimate. Charge `L`, `D`, their sharing and recomputation, every root-controlled product, output lowering and cleanup under the same 21-work-wire schedule. Do not add a special eight-input synthesizer, a private truth-table library or a cell-only optimization pass. Common rewriting may converge with Cell B, and that outcome must be disclosed.

Use the foundation's unchanged multi-output sharing, graph normalization and rewrite passes. All output coordinates, address encoding, physical map, the backend's shared complement/constant semantics and each registered frontend's cofactor construction rules are frozen before running. A different cell cannot receive a more favorable search grammar, library, output order, compiler pass or scheduler. A common defect or desired change returns to the foundation and creates a new registered base for all affected cells.

## 3. Bounded execution and confluence

Preflight the shared input manifest, complete source and dependency hashes, backend version/license, frozen configuration and named stage-cap policy. The initial common caps are synthesis/rewrite 300 seconds, scheduling 450 seconds, verification 120 seconds and reserved closeout 30 seconds, for 900 seconds per cell. Use seed `20261211`, one worker, at most one heavy cell at a time and 4 GiB memory, with the remaining exact limits defined by the shared contract. Keep these phase caps separate so a faster graph build does not buy extra scheduling time. Every stage must have the concrete numerical wall-time, memory, search/iteration and artifact limits required by the shared contract, with reserved closeout capacity. An unset cap blocks the run. Use the same registered caps and seed for every cell; do not privately extend a cap, tune from another cell's outcomes, donate unused resources, or quietly restart a failed attempt. A continuation needs a separate explicit registration.

Retain the initial graph, canonical post-rewrite graph and rewrite provenance before reversible lowering. Deduplicate only when canonical graph equality and the actual scheduling inputs agree: output order, physical/work map, table hash and physical lane, scheduler configuration, seed, resource policy, shared backend complement/constant semantics and other actual scheduler context. The initial Shannon/Davio treatment declarations remain separate provenance and are not equality conditions for deduplication; they may differ while producing the same canonical graph. Hash equality must be backed by the canonical artifact comparison required by the shared contract. Identical graphs with different actual scheduling inputs are not duplicate executions.

If Cell D converges with Cell B, retain both declared initializations and link both records to the one actual schedule, tape and proof receipt. Do not describe the reused result as an independent run. Deduplication cannot change the requirement that a future completed-lane robustness check emit and verify that lane's own circuit and frame.

Schedule the complete body with at most 21 work wires and the same physical leases as the foundation. The single static XOR body must implement both legal endpoint visits. Preparation, root-controlled operations, output updates, uncomputation and any recomputation all belong to this body; no supplied-product or prepared-cofactor assumption may be smuggled across its boundary. The primary model is deterministic static X/CX/CCX only: charge every CCX computation, recomputation and uncomputation. `INIT_AND`, `DEL_AND`, measurement-based erasure, adaptive branches and free deletion are outside this registration. A measured variant needs a new common registration for all cells, with its own phase and counter-calibration proof.

## 4. Correctness and complete accounting

The full-table claim is the reversible map `(a, y, 0_work) -> (a, y XOR F(a), 0_work)` for every address and every arbitrary dirty output word `y`. Establish it with a formal or compositional argument binding the actual emitted tape: outputs may be target-only while all computed controls depend only on address and clean work, or an equivalently strong proof may track arbitrary symbolic output variables. Replay all 2,048 table entries against the exact frozen `F`. Testing the all-zero output alone, even exhaustively over addresses, does not prove arbitrary-dirty-output XOR semantics.

Independently replay all 4,760 physical endpoint cases: both endpoint alternatives over all 2,380 physical addresses, including every physical alias. Check the actual wire map, required output exchange, unchanged address/selection and every required work/leased-wire restoration. The 1,228 folded legal rows are insufficient coverage by themselves. Bind the same emitted body to both endpoint directions; portable Boolean evidence remains distinct from native phase, serialization and native measured-cost qualification.

Retain a complete accounting ledger with at least the following separately identified values: unique graph AND nodes; executed AND evaluations including repeated computations; actual paid gate events; preparation and root-control charges; cleanup and recomputation charges; peak live work; required clean boundaries; initial/canonical graph, schedule and tape hashes. Reconcile stage subtotals to the complete paid body without double counting. Unique AND count, cofactor density, essential-input count and a prefix charge cannot replace the complete cost.

For this fixed symmetric static slot-zero body only, a correctness-qualified complete cost `B_0 <= 810` admits consideration for family expansion. `B_0 > 810` rejects this candidate under the fixed model because the later member floors are four times 90. Passing 810 does not establish those floors are attainable. Complete family admission still needs `sum(B_i) <= 1170` and the unchanged exact `Fraction` allowance for `160 + 2*sum(B_i)`, with the 160 wrapper charge retained. Do not use the 810 gate for distinct directional tapes, adaptive costs, partial schedules or changed wrappers. Crossing 810 during construction does not stop the bounded schedule attempt: continue within the original stage caps to obtain a complete cost for the factorial contrasts. The threshold stops family expansion, not completion of the registered measurement.

## 5. Receipts, interpretation and handoff

Keep every attempt immutable with its source/configuration/table identities, raw logs, stop reason, retained graph/schedule/tape, coverage and proof receipts. A timeout, unlowered graph, interrupted schedule or missing proof is incomplete/censored for comparison and has a null qualified complete-body cost. Preserve any partial counts as explicitly partial diagnostics; never assign infinity, an extrapolated cost or a loss to a censored cell. A complete valid body that exceeds 810 is a measured budget rejection, scoped to this candidate and backend.

Compare D minus C only when both costs are complete and aligned, then compare that difference with B minus A. An alternate-only Davio win identifies this measured pairing; it does not prove that completion or eight-input support is generally cheap. Preserve B/D confluence as one execution rather than independent evidence.

Bind every emitted tape to the existing [circuit source catalog](../../../docs/angle-research/circuit-sources.json), including actual circuit and backend authors, upstream URLs, exact source versions, local modifications, licenses and dependency hashes. Attribute the experiment proposal and review separately from implemented circuit authorship. Missing provenance prevents a source-qualified result; crediting the current implementer or review model alone cannot satisfy this obligation.

After the run or honest blocked/censored closeout, commit the retained external registration, evidence manifest and dated report on `codex/angle-completion-d-alternate-davio`, push that branch and create its reviewable PR checkpoint. Preserve raw artifacts at their registered immutable locations and identify their hashes; do not publish credentials or transient signed URLs. The closeout names the execution SHA separately from the evidence commit and links all common proof/schedule reuse. Do not merge this cell before `compare-angle-completion-results` has compared the aligned records. This future checkpoint is part of implementation; the present change only publishes plans.

## 6. Focused validation and remaining gates

Reuse the foundation's unchanged regression fixtures and existing treatment-identity checks. The foundation must already cover an off-support mismatch, a wrong initial-factorization declaration, a nonzero dirty-output counterexample, a missing physical alias, dirty final work, work demand above 21, omitted root/preparation/cleanup costs, a stale graph or execution SHA, falsely independent duplicate runs and a cap reached before completion. Execute those registered checks without adding or editing per-cell fixtures; each must fail the intended identity, correctness, accounting or comparison gate. A missing or defective check requires a new common foundation round.

Run the relevant frozen tests and strict OpenSpec validation during future execution closeout. Any Python change belongs to a new common foundation round and receives the repository's required Python checks there. Preserve blocked native checks explicitly. Passing portable proof and the 810 screen does not close the later-slot, completed-lane robustness, native phase/cost, decoded chemistry, full-family or portfolio release gates.
