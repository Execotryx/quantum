# Research-investigator challenge of the ANGLE successor plans

**Date:** 12 December 2026, Asia/Qyzylorda.\
**Reviewed inputs:** `draft-common.md`, `draft-selector-family.md`, and `draft-base.md` in the same planning directory.\
**Verdict:** The two proposed routes are scientifically distinguishable and worth specifying, but the drafts need the corrections below before implementation. The largest correction is the canonical slot-zero gate: **225 encoder CCX / 450 body CCX**, rather than using the weaker 405 / 810 gate for this particular architecture.

This is a plan review and bounded deterministic verification. It did not run a new selector search, BASE optimization, native candidate, family campaign, or repository mutation.

## Methods actually applied

I loaded and applied **research-investigator**, selecting **model-based-reasoning** and **strong-inference** as the smallest useful additional set.

The model boundary is a static X/CX/CCX body inside the existing fixed wrappers, on the full physical paired support, with clean work at public/component boundaries. Observables are complete emitted CCX charge, paired-difference rank, exact function/proof identity, and resource/censoring status. The model was manipulated by separating generic body floors from canonical decoder floors, varying an encoder price across its exact boundary, testing affine versus quadratic kernel perturbations, and testing a dirty-output conjugation block.

Strong inference compared concrete alternatives: whether the generic half-body allowance supplies the operative canonical gate; whether the first two nullspace directions actually change quadratic cost; and whether dirty output controls necessarily invalidate an XOR oracle. Exact primary-source inspection and short calculations distinguished these alternatives. The numerical receipt is `investigator-checks.json`; synthetic examples are labeled there and below.

## Required corrections

### I1. Use the stronger canonical decoder floors

The draft correctly derives the generic conditions `sum(B_i) <= 1170`, `B_0 <= 810`, and, for literal `E^-1 X E`, `sum(e_i) <= 585`. However, converting the generic later body floor 90 into the weaker encoder floor 45 discards an already established stronger condition for the proposed canonical route.

The primary intake code uses **difference rank modulo the constant function** for the canonical decoder. Its retained evidence gives encoder/decoder floors:

\[
(95,90,90,90,90).
\]

These are floors on **one decoder**, hence also on the equal-cost encoder. They are not the complete-body floors divided by two. With the canonical premises revalidated,

\[
e_0\le585-4\cdot90=\boxed{225},\qquad B_0=2e_0\le\boxed{450}.
\]

The weaker `e_0 <= 405` remains a true consequence of generic body accounting, but it should not be used as the operational admission or pruning gate when the stronger canonical premises apply. An encoder at 226 passes that weaker test but gives the optimistic family charge `160 + 4*(226 + 360) = 2504`, above the held allowance. At 225, the corresponding value is 2500. The independent physical rank replay reproduced `[95,90,90,90,90]` in **both lanes**.

**Required fix:** Use 225 for the canonical encoder pilot, 450 for its canonical body, 585 for the complete five-encoder sum, and 810 only for the generic complete-body/BASE route. Require the exact premise check before importing any of those gates. Add boundary fixtures at 225/226, 450/452, and family sum 585/586.

Sources: [budget intake `_bounds`](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/tools/chem_angle_endpoint_budget_intake.py); [registered budget archive](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/docs/evidence/angle-endpoint-family-budget-execution-20261211/registered-evidence.zip), member `pilot-retry/baseline-replay.json.gz`.

### I2. Add a goal-aware payload equation and proof adapter

The proposed payload equation is correct:

\[
\Delta g=\Delta x_j.
\]

But the existing `relative_selector.differential_matrix` and `verify_component` both hard-code the selector equation `Delta g = Delta target XOR 1`. Reusing them unchanged would construct another differing label rather than an invariant payload coordinate.

**Required fix:** Introduce an explicit desired-difference goal in the new matrix/proof schema, with 1 for the selector and 0 for payload equalization. Bind that goal in matrix headers, hashes, polynomial replay, and the independent checker. Preserve historical selector schemas and receipts. Include a mutation that accidentally retains the `XOR 1` payload RHS and ensure the invariant verifier rejects it.

Source: [relative selector implementation](https://github.com/Execotryx/quantum/blob/3937d19cace2694b15ea8e8f8ff9ca8817378f1e/src/qcompile/chemistry/relative_selector.py).

### I3. Require a complete exact consistency solve, not “full rank”

The draft's “full-rank solve” wording is incompatible with the intended systems. The existing 2,380-by-5,566 feature matrices have rank 1,228. Constants, address-only functions, physical aliases, and other dependencies make rank deficiency expected.

**Required fix:** Require complete feature enumeration, exact consistency solving, independent witness residual verification, and verified nullspace or dual inconsistency certificates. Do not require full row or column rank. A failed particular solver, truncated feature set, or timeout is not a full-grammar inconsistency certificate.

### I4. Make the limited coset exploration nontrivial and precisely bounded

The source feature order is constant, address singles, payload singles, then quadratic pairs. Since both endpoints of a pair share their address, the first two free-column kernel vectors in the ordinary canonical order are **constant 1 and the first address bit**. Adding either changes no quadratic polar matrix and no charge of the restored-polar-pivot compiler. A short synthetic check reproduced equal CCX charges before and after those affine additions.

This does not prove that affine gauge changes can never influence a later heuristic trajectory. It does mean the draft's three candidates are not meaningful direct quadratic-cost diversity at that step.

**Required fix:** Define and freeze a deterministic rule that quotients or filters affine-only kernel directions and selects bounded nontrivial quadratic directions. State the scan/construction cap, behavior when fewer directions exist, and exact order. Count nullspace generation and every considered perturbation in the existing construction budget. Preserve first-solution and capped-coset outcomes separately from an optimum claim.

Also fix the presentation of the beam counters. With width 2, window 8, depth at most 94, and a shrinking target set, the exact payload-system upper bound is

`8 + 2*sum(min(8,r), r=1..93) = 1440`.

The draft's 1,496 is a conservative upper cap, not an exact attainable maximum. Either label it accordingly or adopt the exact 1,440 bound. Any later-slot selector-refit system and its candidate policy must also be counted explicitly. No limit on successful shear layers should accidentally prevent all 94 coordinates from being processed.

Sources: [feature order and packed columns](https://github.com/Execotryx/quantum/blob/3937d19cace2694b15ea8e8f8ff9ca8817378f1e/src/qcompile/chemistry/relative_selector.py); [quadratic compiler charge](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/quadratic_compiler.py).

### I5. State protection at restored boundaries

“Never target the selector again” and “protect prior invariants against later writes” conflict with the admitted restored-parity realization if interpreted gate by gate. The quadratic compiler temporarily writes its control pivots with CX. Those pivots may be address wires, the selector, or previously invariant payload coordinates; the block subsequently restores them exactly. Raw q7 is excluded from the control set and remains untouched.

**Required fix:** Forbid net changes to the selector, addresses, q7 and previously established payload invariants at accepted component boundaries. Permit temporary parity-pivot writes only with an explicit restored-control proof before any external observer or boundary. Keep the target excluded from its own polynomial, and check all actual parity reads against the live transformed support. If an implementation instead forbids all temporary writes, it needs a different emitter and its own cost/work accounting.

The direct layout check found 95 active wires q22–q116 and 10 affine leases for every slot in both lanes, so those interface counts do not need a correction.

### I6. Give BASE a new, explicit tensor-coordinate schema

The draft's centered truth-coordinate model is mathematically valid:

\[
F(l,h)=c\oplus L(l)\oplus H(h)\oplus M(l,h),
\]

where `c=F(0,0)`, `L(l)=F(l,0) XOR c`, `H(h)=F(0,h) XOR c`, and `M=F XOR c XOR L XOR H`. A 6+5 split yields 63 nonzero low coordinates, 31 nonzero high coordinates, and 95 outputs for the centered mixed tensor.

However, the existing `GlobalTensor.from_input` fixes **zero extension and low-ANF/high-truth coordinates**. `GlobalTerm.low_form` means low monomial coefficients, not truth-table bits. Feeding the new truth-coordinate factors directly to that representation would silently change their Boolean functions.

**Required fix:** Define a successor tensor schema containing basis kind, axis order, bit order, split, full completion hash, centering and output basis. Either remain explicitly in the old mixed coordinate basis with a correct new completion adapter, or implement the proposed centered truth basis and a verified transform to the factor compiler's actual coordinates. Reconstruct the full table independently before and after any conversion. Do not change only the extension label of the old type.

The initial decomposition also needs an explicit rule. Equality of output values at unrelated tensor entries does not make their position mask a rank-one outer product. For example, two equal values on a 2-by-2 diagonal require a rank-two position matrix. Use row-wise terms or exact slice factorization, then merge only terms with matching factor/output identities, verifying the complete tensor afterward.

Source: [global tensor types and reconstruction](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/global_tensor_writer.py).

### I7. Permit proved dirty-output conjugations and price actual mixed couplings

“Dirty-output controls” should not be a blanket invalidity test. The existing `_fanout` uses an output pivot as a CX control before and after one CCX. The conjugation cancels the pivot's arbitrary initial value and XORs the low/high product into every output in the desired direction. It is valid for arbitrary dirty outputs. The independent two-output toy replay passed all 16 combinations of two controls and two dirty outputs.

**Required fix:** Reject unproved dirty dependencies, but admit this explicitly proved output-basis block through a new compositional proof owner. The old `completion_factorial.verify_body` deliberately rejects all output controls and cannot validate this new grammar unchanged. Do not weaken its historical guarantee silently. Price the actually emitted mixed coupling: the `_fanout` policy needs **one CCX per term**, plus its CX basis conjugation and separately priced factor preparation/recomputation/cleanup. Do not assume two CCX per mixed term or confuse a mixed-term count with complete body charge.

Sources: [directional fanout](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/block_bilinear.py); [existing write-only-output proof](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/completion_factorial.py).

### I8. Close execution-policy and resource ambiguities before registration

The primary stage caps are finite, but BASE's candidate-retention rule still says “deterministic sampled improvements under registered epoch/report rule” without specifying the rule. A long first candidate can consume the whole shared scheduling phase. The draft also gives no numeric reservation for BASE family continuation or either completed-lane robustness campaign.

**Required fix:** Freeze exact epoch checkpoints and candidate selection before actual data; store complete factors, canonical dedup identities and attempted schedules. Give each retained candidate a deterministic bounded scheduling allocation inside the total phase, and record all censored candidates. Define whether a complete returned candidate remains an individual result when the rest of the arm is censored, and what additional coverage the matched primary contrast requires. Do not call an absent candidate's cost infinite or a measured loss. Add separate numeric family and robustness caps, or explicitly leave those stages deferred pending a new completed registration rather than implying immediate authorized execution.

Count selector initialization/refit, support transforms, exact solves, nullspace construction, factor lowering, candidate verification and serialization in their stated phases. The existing 5-by-256-MiB selector artifact budget and 5-by-8-MiB closeout reservation are arithmetically consistent. Resource numbers are declared reservations, not minimum hardware claims.

## Additional improvement: a stronger safe prefix bound

At a restored component boundary let

\[
r=\operatorname{rank}(\operatorname{span}\{1,\Delta x_1,\ldots,\Delta x_n\})-1.
\]

A paired X update leaves the differences unchanged; CX performs an invertible linear column operation; one CCX changes only one difference column. Therefore one CCX changes this quotient rank by at most one. A canonical encoder still needs at least `r` more CCX to reach a cut whose only nonzero difference is the constant selector difference.

Under the draft's append-only, no-cross-component-rewrite policy, the necessary condition is

\[
e_{\rm prefix}+r\le225.
\]

This is stronger than pruning only on whether the paid prefix exceeds 225: it can reject an affordable prefix whose unavoidable suffix exceeds the remaining allowance. After the retained q22 selector, the prior independently replayed cut has `e_prefix=13`, `r=94`; completing that fixed prefix therefore requires at least **107 total encoder CCX**. This is a lower bound for this canonical continuation with its specific prefixes and boundaries, not a universal bound on other complete writer architectures. Recompute the rank on the exact current support and retain its certificate; do not substitute the number of unprocessed coordinates when they are dependent.

## Provenance and reporting decisions that should be retained

The draft correctly permits either authenticated recovery of the original backend chain or a **newly named reproducible baseline**, while forbidding claims that a missing historical project commit was recovered. Preserve the old `base-entry.json` bytes and publish an explicit current correction. Old task/checklist text claiming an unqualified reproducible recovered backend should point to the current admission status.

The two independent branches must freeze new source closures after the reviewed merges. Historical receipts still refer to their original execution source. A valid negative or component result may be merged without relabeling it as a budget/native success.

Attribution requirements are appropriate: full actual authors, method-versus-software role, source versions, actual tape binding, licensing classification and notices. No new method should be credited to a comparison paper without actual adoption.

## Revised experiment decision logic

1. **Selector route:** validate the selected label, implement goal-aware sequential payload equalization with restored boundary proofs, use canonical 225 and prefix-plus-rank pruning, and attempt a family only from a complete applicable canonical body at most 450. Verify the whole actual family under `F=160+4*sum(e_i)`.
2. **BASE route:** authenticate or replace the backend provenance honestly, pass the combined fully priced capability fixture, run the two completions through one frozen coordinate/physical compiler policy, and use the generic 810 gate only on complete emitted bodies. Retain all incomplete and unsuccessful observations with their scope.
3. Keep the two methods' interfaces distinct. An endpoint-specific canonical map is not an arbitrary-dirty-output XOR oracle. Cross-backend cost comparisons are descriptive unless a separately matched comparison is registered.

After these corrections and a final consistency check across the OpenSpec files, the plans can be published as implementation instructions. Their publication should not claim either experiment has already succeeded or that no other endpoint circuit can fit.
