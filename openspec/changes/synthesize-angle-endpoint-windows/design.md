# Design: bounded synthesis of paired ANGLE windows

## 1. Starting evidence and objective

Research base: f44a665641ca8962cac0b7382ee0900d1b82e3ce on codex/invsqrt-chemistry. Reconcile a changed implementation HEAD against the frozen inputs before execution. Read AGENTS.md and docs/angle-research/evidence-contract.md.

The frozen six-bit source core has 2,421 mixed products and 94 side preparations/recreations in slot zero. Eliminating the 94 preparations alone cannot meet the entire held five-slot allowance of 1,303. The cache rank/lifetime certificates concern specified separated constructions. Existing endpoint screens allow shallow controls over original endpoint functions and leave nonlinear intermediates open.

The objective is a reproducible net reduction in a real emitted window at admissible physical width. Raw AND count, a smaller abstract graph, a satisfiable grammar, or an optimistic family bound does not meet that objective.

## 2. Source-bound window contract

Proposed immutable WindowContract fields:

- protocol, candidate, table, NPZ, ordered-tree, source, full-circuit and native-backend SHA-256 identities;
- slot index, exact instruction interval, instruction digest, retained prefix and suffix digests;
- physical-to-logical mapping at both cuts, address mapping and named-register ownership;
- every quantum input/output, classical outcome reader, guard and later observer;
- both reachable endpoint supports, all legal physical addresses, and the proof establishing coverage of relevant measurement histories;
- expected values, phase relation, scratch state, allowed gate grammar and complete resource boundary.

Discover APIs from the pinned source. Proposed functions are extract_window(), verify_support(), synthesize_window(), emit_replacement() and compose_candidate(); they are not existing commands. Reuse the shared src/qcompile/chemistry/endpoint_frames.py physical-map and lease contract proposed by the routing lane; do not introduce a second incompatible wire-map representation.

Both complete slot entry families matter:

C_k(a,W_(k-1)(a),0) = (a,W_k(a),0)
C_k(a,W_k(a),0) = (a,W_(k-1)(a),0).

The same circuit bytes are reused on the return visit; reversing the family order does not authorize replacing each circuit by its adjoint. A local replacement need not be an involution by itself, but it must match the original window on the reachable cuts from both visits, so the complete slot preserves the paired relation.

Derive the local cuts by replaying the exact retained prefix on both endpoint families. Do not assume slot-entry words are the values at an interior window. Cover all 2,380 physical addresses for B128; the internal folded domain is not an alternative official domain.

A state captured with all measurement outcomes set to zero is a discovery fixture only. Before admitting the window, prove independence from previous outcomes, enumerate the tractable histories, or represent their effect symbolically and verify it. If that cannot be done within the lane, record blocked_support. Excluding a measurement instruction from the slice does not alone prove outcome independence.

Preserve all observers, including non-word wires, later product factors, phase repayments and classical guards. A dead output must be proved dead through its last possible reader. Any checkpoint with unresolved ownership or phase dependence is ineligible.

## 3. Initial grammar and bounded search

The first lane searches windows with five or six independent live input functions and exact reversible value gates. The functions must cover all inputs used by the candidate; omitted dependencies are not free constants. Permit affine operations and new two-input nonlinear products, including products of earlier intermediates. Each product has a physical target, creation point, last use, erasure method and available repayment factors.

Initially use an exact X/CX/CCX value grammar with no internal measurement, rotation, reset, classical write or unresolved conditional guard. This gives a simple phase-preserving baseline. A measurement-aware extension must be a separately registered grammar with explicit branch equivalence and phase-repair obligations; it is not an automatic lowering pass.

Select at most eight source windows per lane by complete charged cost and supported boundary, not by whether a trial candidate happened to pass. Proposed engineering defaults:

| Limit | Default |
|---|---:|
| Independent input functions | 5, then 6 |
| Windows | 8 |
| Grammar/schedule configurations per window | 4 |
| Solver time per query | 60 seconds |
| Total search wall time | 30 minutes |
| Solver memory | 4 GiB |
| Concurrent solver workers | 1 |
| Counterexample refinements per configuration | 256 |
| Complete native candidate emissions | 2 |

Record actual limits, solver version, seed, deterministic options and environment before execution. These are engineering caps, not official requirements. A changed cap or continuation receives a new registration referencing the previous outcome.

Start at charged budgets below the original window total, with at most twelve newly created nonlinear nodes in the initial grammar. If the original is already smaller, use its cost minus one. Record any restricted allowed linear forms and fanout choices; an exclusion is limited to that grammar.

Search jointly over graph and schedule. Retain a Pareto set under complete charged operations, peak live physical wires and cleanup obligations. A graph with fewer products can lose to a graph with shorter lifetimes. Affine control preparation, guards, frame conversion, restoration and reused data are part of the schedule.

## 4. Counterexample-guided verification

Use deterministic discovery rows selected from the bound endpoint support, including header boundaries and both visits. The solver proposes a candidate; an independent evaluator checks it on the entire support and returns the first deterministic counterexample. Add it and repeat until exact support agreement, exhausted caps or a checked unsatisfiability result.

Record the support digest and count, discovery subset, counterexample sequence, exact candidate grammar, gate limit, solver exit, proof format and verifier result. A satisfiable assignment becomes a candidate only after independently replaying its circuit.

Diagnostic meanings below describe local results. Canonical outcome and evidence_level fields, reason codes and process exit codes come from docs/angle-research/evidence-contract.md; a successful execution and a verified window are separate facts.

- verified_window: exact declared support relation and admissible physical schedule were independently checked;
- unsat_scoped: a proof/checkable exhaustive result excludes the declared window, grammar and limit;
- budget_limited: time, memory, node or refinement cap was reached;
- rejected_semantics: a concrete value, phase, scratch, observer or guard counterexample exists;
- rejected_resources: complete composition cannot satisfy the registered bound;
- blocked_support / blocked_assets: required support or runtime input cannot be established.

A timeout is not UNSAT. UNSAT for one grammar is not an impossibility result for the full table. Finding a local witness is not complete-family correctness.

## 5. Physical composition and phase

Emit through the existing pinned native builder. Carry the physical-to-logical map across swaps, encodings and interval reuse. Recompute the declared serialized width after splicing; allocator peak alone is insufficient.

For any later measured extension, prove the ancilla equals its declared product on every admitted branch, retain the original factor values until repayment, and preserve the original measurement guard and downstream readers. A useful sufficient local channel condition is K_m Pi = c_m V Pi with input-independent c_m and sum_m |c_m|^2 = 1 on the declared subspace. An equivalent explicit branch proof is acceptable. Boolean output agreement alone is insufficient.

For c = ab, an X-basis measurement outcome m introduces (-1)^(mab); repayment must use the same live factors and the matching outcome. Borrowed wires must be clean on every admitted outcome branch when reused.

Compare matched original and replacement windows under the same prefix/suffix, table and backend. Then replay the entire slot on both visits. Price all encoding, factor generation, recreation, phase repair, restoration and routing. A saving disappears if another required window or later observer needs the removed intermediate.

## 6. Resource stop rules and handoff

The original-table seven-cache relaxation gives 236 per slot including its 16-gate route. Only within that exact model, a complete first slot over 359 gates, or its core over 343, already exceeds the 1,303 allowance after adding four valid 236 floors.

Generally stop when emitted completed charge plus valid lower bounds for the unfinished pieces exceeds the exact current allowance. Bind each lower bound to the table, encoding, grammar, cache assumptions and route. The completed-padding table, nonlinear recoding and bank-local frames require new bounds. Do not mix the original 1,180 floor with a different representation's favorable assumptions.

A cheap window advances to full-family composition through qualify-angle-portfolio-frontier. It cannot close optimize-degree35-components tasks 3.9/3.12 or the portfolio release tasks.

## 7. Validation and receipts

Implement planted solvable and unsatisfiable small fixtures, then semantic mutations: wrong return visit, omitted live observer, missing guard, phase-only error, altered source slice, stale table hash, wrong wire map, and a reset/measurement crossing. Test timeout and memory-cap outcomes independently from UNSAT. A fake lower bound for a different table must not prune a lane.

Receipt fields additionally include original and replacement native hashes, support-verification method, proof/checker identities, charge breakdown, declared width, table-specific lower-bound references, parent control, composed-slot result and highest evidenced stage. Keep all raw logs and counterexamples in immutable run directories. Resume only hash-verified completed work; a changed grammar or candidate starts a continuation record.

Run focused tests, Ruff, changed-module Pyright under the project Python 3.13 environment, and strict OpenSpec validation. Native tests unavailable because of absent assets remain blocked, never passed or silently checked off.

## 8. Sources and integration

Repository sources: tools/chem_b128_endpoint_controls.py, tools/chem_endpoint_products.py, src/qcompile/chemistry/loaders.py, docs/degree35-compact-angle-cache-10-12-2026-12-26-47.md and the registered lifetime receipts. Methodological references are the review's Meuli XOR–AND compilation, Soeken small-function SAT synthesis, Solar-Lezama counterexample-guided synthesis and Gidney temporary-AND erasure papers.

See docs/angle-research/source-audit.md for their evidence scope and docs/angle-research/integration.md for parent task ownership. All proposed implementation tasks remain open until their own evidence exists.
