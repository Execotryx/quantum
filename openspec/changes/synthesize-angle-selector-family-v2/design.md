# Design: current-support payload synthesis and canonical family

## 1. Scope and implementation checkpoint

Use the [shared contract](../../../docs/angle-research/endpoint-successor-experiments-12-12-2026.md) and its numeric policy as normative inputs. The scientific question is whether the retained cheap label can be extended to a complete canonical endpoint exchange under the exact family allowance. A failed bounded quadratic search excludes only its registered recipe, target window and resources.

Inspect the actual APIs in `relative_selector.py`, `quadratic_compiler.py`, `endpoint_normal_form.py`, `writer_composition.py` and the budget intake before implementation. Proposed new surfaces are `src/qcompile/chemistry/endpoint_payload.py`, `tools/chem_angle_selector_family.py`, and focused tests. Reuse mathematics and verified blocks through explicit adapters; do not silently broaden historical schemas.

In particular, current `relative_selector.differential_matrix` and `verify_component` hard-code desired target difference one. A new goal-aware schema must bind `desired_difference`, physical target, complete feature inventory/order, input support hash, polynomial identity, emitted tape, protected boundary map and output support hash. Desired difference is one for selector initialization and zero for payload stabilization. Existing goal-one behavior must remain byte/semantics compatible on the retained q22 case.

Before actual-data execution, pass reduced adversarial fixtures and one planted production-shape synthetic case with 95 outputs, 11 address bits, physical aliases, a relative nonconstant selector baseline, and a complete 94-coordinate path. This tests that full-depth traversal, lowering, inversion, independent replay and process/output termination work together; it is not evidence that the actual endpoint family fits. The separately recorded capability reservation is 1,620 seconds, 4 GiB process-tree memory and 128 MiB artifacts including 8 MiB closeout, as split in the policy. No actual-data search is hidden in setup.

## 2. Intake and fixed selector

Validate the new execution source, exact input hashes, actual original slot-zero physical cut, all aliases, work leases and current budget/rank premises. Use q22, chosen prospectively as the lowest physical target among the four retained equal-CCX/equal-work selector components. This is an operational choice, not a selector optimum.

Run the canonical particular-solution goal-one initialization and require original slot zero to reproduce the retained q22 witness and component tape at 13 CCX. The complete feature/row order and particular-solution convention are inherited explicitly from the pinned source. A mismatch blocks reuse of that witness as this pilot's starting point; any altered baseline is a newly named registered study. For each later member the same q22 goal-one rule is solved on that member's own support, with no imported slot-zero polynomial and no extra coset search during initialization. A relative baseline `b(address)` is allowed; do not add an unpriced operation to force it to zero.

Initialization consumes one exact matrix system and one polynomial candidate per member, including slot zero's reproduction. Verify all 4,760 endpoint states forward and inverse and every restored control. The selected initial component's source/evidence SHA and its new support digest remain explicit.

## 3. Sequential payload invariant

At an accepted component boundary, let the two current endpoint rows at physical address a be `u_a` and `v_a`. For an unprotected payload target j, solve

```text
g(u_a) XOR g(v_a) = u_a[j] XOR v_a[j] XOR desired_difference
desired_difference = 0 for payload, 1 for selector
```

The target is excluded from all polynomial variables. The initial grammar is complete degree at most two over the 105 other ordered address/payload controls: 5,566 constant, linear and quadratic features. Work wires and raw q7 are not added as free inputs. Enumerate the full registered feature set and all physical pairs. Constants/address-only columns and aliases make rank deficiency expected; full row/column rank is never required.

Use exact GF(2) elimination. Check every retained particular/nullspace vector by substitution into the full matrix. An inconsistency requires an independently checked left-null certificate `y*A=0, y*b=1`. Missing features, solver failure or timeout is not an inconsistency proof. After fitting, lower the full polynomial with its linear/constant corrections, restored parity pivots and actual work plan; independently replay the emitted block before ranking it.

Apply the accepted tape to the entire current support, certify j's difference is zero, and retain every earlier invariant and the selector's difference one. Update the support hash before constructing another matrix. Do not reuse stale fitted predicates or original-support equations. A zero-difference target may be certified/protected with a recorded no-op; it is never counted as a paid saving from an unexecuted circuit.

The selector and previous invariant coordinates are not later **net shear targets**. Their temporary use as restored CX parity pivots is allowed only under the shared block-restoration contract. Address pivots have the same obligation. Raw q7 is untouched at every gate. All controls and scratch restore before a component boundary or external observer. Track actual gates and ownership, not merely a symbolic polynomial.

## 4. Frozen bounded search

Use seed 20261212, beam width two and at most 94 accepted payload layers. For each beam state, attempt the first eight remaining non-invariant unprotected targets in increasing physical-wire order, or all remaining when fewer than eight. This target-window policy is a deliberate restricted search. Failure of its window does not prove that all other targets or orders fail.

For each exact consistent payload system:

1. Retain the canonical particular solution with all free variables zero in the fixed elimination convention.
2. Enumerate a canonical nullspace basis by increasing free-column index. Scan no more than the complete 5,566-column inventory; all construction and scans count against the same phase.
3. Project each kernel vector onto the quadratic coefficient coordinates. Ignore zero projections and projections linearly dependent on earlier selected projections. Choose the first two independent nonzero projections, retaining their original full kernel vectors.
4. Try the particular solution and its XOR with each selected kernel vector. When fewer than two exist, try only those available. Do not substitute extra directions, combinations or restarts. This is bounded nontrivial quadratic variation, not a coset optimum claim; a variant may still lose after actual lowering.

Emit and check each candidate before ranking. Deduplicate only exact current support, ordered encoder tape, protected coordinates and full policy identities; equal rank or equal paired truth alone is insufficient. Rank states by paid encoder CCX, peak live work, CX count, then lexicographic target/polynomial/tape identity. Keep at most two states globally at a depth.

The shrinking target window gives at most `8 + 2*sum(min(8,r), r=1..93) = 1440` payload systems, plus one initialization system: **1,441 systems** per member. At most three payload polynomials per system plus one initialization polynomial gives **4,321 polynomial candidates**. All rejected, duplicate and failed attempts are recorded and charged to their phase; unused capacity does not fund extra target choices. Counts are upper bounds, not promised search coverage.

The encoder is append-only across accepted components. There is no cross-component CCX rewriting in this registration. At every restored boundary compute and certify `r = rank(span{1, all paired wire-difference columns}) - 1`. Prune when `paid_prefix + r` exceeds the applicable total member encoder ceiling. For slot zero that whole-encoder ceiling is **225**, not the post-selector remainder 212, the weaker 405, or the family sum 585. Equivalently compare `r` alone with `225 - paid_prefix`. Do not add the original decoder floor again to `r`; do not count emitted prefix events twice. Any later cross-component cancellation/rewriting policy needs a new registration and a revised pruning argument.

At final original-family member selection, the dynamic maximum is `585 - sum(actual selected encoder costs already fixed) - sum(applicable floors for unbuilt later encoders)`. Freeze choices in slot order and never replace a measured cost with its floor. A partial nonnegative bound may stop only the named continuation; it cannot admit it.

## 5. Complete pilot and family gates

A complete encoder must make all 94 nonselector payload coordinates equal for each physical pair while its selector differs by exactly one. The common payload and selector baseline may depend on address. Restore all work at the canonical cut. Emit the body as actual `E`, selector X, and the gate-by-gate literal reverse `E^-1`; static X/CX/CCX are self-inverse. The complete body costs `2*e` under this grammar. A lone selector conjugation is rejected by the full endpoint replay.

Verify the saved complete body and member on both endpoints for all 2,380 physical addresses, not just the predicted transformed rows. Check all public boundaries and final wires, preserved address/q7, 21-work limit, exact wrapper identity/price, and mathematical static-body phase. Do not claim arbitrary-dirty-output XOR for this endpoint-specific mapping.

Only a complete original pilot with verified canonical premises and `e0 <= 225` (`B0 <= 450`) admits `codex/angle-selector-family-v2`. The shared five-encoder sum cap is 585. Recompute the rank floors `[95,90,90,90,90]` on the actual physical cut; failed premise verification blocks this gate rather than falling back to 810.

Freeze one initialization/search/lowering/resource policy for all original members. Create the family branch clean from `SUCCESSOR_BASE_SHA`, import the selected implementation and pilot evidence by explicit hashes, commit the actual source and register the continuation. Fit q22 and every payload operation independently on each later member. If q22 or the registered payload search fails for a member, retain a scoped failed/censored recipe; do not switch selector targets, mix other method winners, or use another lane after seeing outcomes.

Require all five actual encoders, complete saved members, their joint ten-visit composition/consumer handoffs and exact family ledger. Orders are 0,1,2,3,4 then 4,3,2,1,0. A missing actual family-composition fixture blocks family qualification. A budget-passing subset is not a family result. Native qualification remains a separate later registration.

## 6. Reservations, statuses and artifacts

Per member, including selector fitting/reproduction, all support transforms, exact solves, nullspace construction, factor lowering, candidate checking and serialization belong to construction/search 2,400 seconds. Final complete-body scheduling gets 480, independent final verification 600, and closeout 120: total **3,600 seconds**, one worker/thread, 4 GiB process-tree memory, 256 MiB artifacts including 8 MiB closeout and at most 250,000 retained events per complete body. These are nontransferable ceilings, not runtime forecasts. Follow the shared policy's hard-cap and censoring semantics.

The original family reuses the pilot once and reserves four later members plus separate full-family replay: **18,720 seconds**, 1,344 MiB artifacts including 48 MiB closeout, excluding the separately recorded capability stage. Optional selected-policy completed-lane slot-zero robustness has a separate clean branch and one 3,600-second/256-MiB reservation; it compiles and verifies its own lane and cannot retune the original result. No completed-lane full family or native run is included here.

Use distinct outcomes for blocked intake, incompatible source/grammar, exact inconsistent system, exhausted registered target/beam search, resource censorship, invalid tape/proof, verified component, complete over-budget body, admitted pilot and verified family. A complete proof for one system is not a global no-solution result. Missing/incomplete body prices are null. Record achieved depth, actual remaining rank, all attempts, stopped phase and reserved closeout.

Retain source/registration identities, component and encoder trajectory, support hashes, all accepted matrices/witnesses/certificates, raw emitted tapes, event ownership/lifetimes, exact body/member/family prices, independent replay and qualification flags. Every emitted tape gets full actual method/software authors, catalog roles, versions, licenses/NOTICE and its hash. Preserve the existing wrapper lineage; do not credit a project-specific payload search as an external paper's implemented circuit without evidence.

## 7. Meaningful validation

Required focused cases include: rank-deficient solvable matrix; exact inconsistent full matrix and corrupt dual certificate; goal-one mistakenly used for payload; omitted alias; stale support after an earlier shear; all twelve retained stale-selector composition counterexamples; selector-only conjugation; nonconstant relative baseline; temporary pivot restoration and prohibited raw-q7 target; protected invariant changed at a boundary; affine-only kernel directions; bounded nontrivial kernel order; target-window exhaustion versus grammar inconsistency; literal inverse corruption; work/event/resource overflow; and a full planted 94-layer canonical mapping.

Budget cases distinguish canonical encoder 225/226, body 450/452, encoder sum 585/586, and BASE/general body 810/811. Test prefix-plus-rank pruning without double counting and reject it when cross-component rewriting is enabled. Family cases reject a reused slot-zero tape, missing slot, wrong member order, mismatched consumer handoff, substituted floor price, mixed lane and incomplete attribution. Run focused tests, changed-module Ruff/Pyright using the required Linux Python environment, and strict OpenSpec validation after implementation. Plan publication runs documentation/policy validation only.
