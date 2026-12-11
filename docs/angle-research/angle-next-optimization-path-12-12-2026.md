# ANGLE next optimization path: budget-directed quadratic synthesis

**2026-12-12, Asia/Qyzylorda (UTC+05:00). Reviewed source: `d49b08eded5525617a9c60f618658c23468110a2`.**

## Decision

Prioritize a **bounded search for low-cost quadratic payload updates**, with a verified cheap-component gate before another sequential selector pilot. The next experiment should search for a different polynomial and, where useful, a different payload output direction. It should directly constrain emitted nonlinear cost to one or two CCX per accepted rank reduction.

The saved BASE decompositions already exceed the 810-CCX pilot ceiling through their mixed couplings alone. The selector has a much less explored solution space, but its tested 13–14-CCX updates are also unaffordable. The recommendation is therefore an information-gathering feasibility screen with a concrete circuit mechanism, not a claim that a qualifying encoder has been found.

**Codex entry:** [OpenSpec proposal](../../openspec/changes/probe-angle-low-cost-payload-v3/proposal.md), [design](../../openspec/changes/probe-angle-low-cost-payload-v3/design.md), [tasks](../../openspec/changes/probe-angle-low-cost-payload-v3/tasks.md), [numeric policy](low-cost-payload-policy-v3.json), and [mathematical appendix](low-cost-payload-algebra-12-12-2026.md). The [review evidence](../evidence/angle-next-path-review-20261212/review.md) contains the independent audits, Cognitive Research challenge, literal-control diagnostic and final plan check.

## 1. What the merged results actually establish

### Selector: valid components, an expensive continuation

The original pilot reproduced the q22 label at 13 CCX. It reached nine payload steps with paid prefix 132 and remaining discrepancy rank 85. Its next 48 proposals all had a necessary complete-encoder bound of 230, above 225. This was a deterministic budget rejection: the run had no inconsistent systems and no event-cap rejection.

Independent replay reproduced all 19 accepted beam states, 153 complete matrices and 457 emitted candidates on all 4,760 endpoint states. Each matrix had rank 1,228 over 5,566 features, leaving a 4,338-dimensional solution kernel. The two selected payload kernel directions were always the same address-only products q0·q1 and q0·q2. Within each of the 152 payload systems, all three tested representatives had identical CCX cost. These are valid registered trials, but they do not demonstrate useful exploration of low-cost representatives.

| Saved point | Paid encoder prefix | Remaining rank | Necessary complete encoder floor |
| --- | ---: | ---: | ---: |
| After the label | 13 | 94 | 107 |
| After seven payload steps | 104 | 87 | 191 |
| After eight | 118 | 86 | 204 |
| After nine | 132 | 85 | 217 |
| Every tested tenth-step candidate | 146 | 84 | 230 |

Under the weaker decoder-floor-only 225 ceiling, after the label 212 charges remain for 94 rank reductions: about 2.255 CCX per reduction on average. The new fixed-prefix family intake can tighten that allowance. The observed nine payload steps consumed 119, or 13.222 per reduction. Restarting from the archived post-selector cut leaves far more freedom than continuing the nearly exhausted depth-nine prefix.

For every retained polynomial, independently recomputed polar rank equaled twice its emitted CCX charge. An invertible control-basis change or a different parity-pivot ordering cannot reduce the polar rank of that fixed polynomial. Useful progress must change the solution representative, chosen output relation, sharing or computational architecture. Address-only/invariant-only gauges must not be forbidden globally: the evidence concerns the two sampled gauges, and other gauges can change polar rank or future support.

Primary sources: [merged selector result](endpoint-selector-results-12-12-2026-01-54-57.md), `selector-original.zip`, `tools/chem_angle_selector_successor.py`, and `src/qcompile/chemistry/quadratic_compiler.py`. The review retains exact archive and source hashes.

### BASE: admitted backend, physically poor retained proposals

The BASE v2 backend passed its separate admission. Two archived 97,056-byte executables are identical, and both actual arms bind execution source `3873fab4267800bedd08c9694acf1f4a03726dac`. The earlier time-scoped source-access problem does not describe the current v2 admission.

| Arm / first retained epoch | Mixed terms | Factor preparation and cleanup CCX | Pure-function CCX | Complete body CCX |
| --- | ---: | ---: | ---: | ---: |
| Zero / 0 | 1,260 | 4,152 | 166 | 5,578 |
| Zero / 1,588 | 1,257 | 26,616 | 166 | 28,039 |
| Zero / 4,762 | 1,256 | 33,700 | 166 | 35,122 |
| Alternate / 0 | 1,953 | 5,240 | 142 | 7,335 |

The zero arm covers 64/64 checkpoint records with three distinct verified bodies. Alternate covers only its initializer: nine distinct schedules hit the event cap and 54 further records refer to those censored decompositions. Their complete costs stay null, and the planned matched completion contrast remains undefined. The alternate initializer and zero initializer can be described individually without treating their difference as the completed primary experiment.

The independent audit verified 1,023 archive manifest entries, 128 factor checkpoint records and all four complete saved bodies. A separate symbolic simulator proved the saved bodies' XOR behavior for 95 arbitrary dirty output bits over all 2,048 addresses, restored scratch and q7, and reconciled paid gate owners.

The optimizer saved four mixed terms while destroying cheap factor structure. Zero's distinct low/high factors grew from 63/20 to 539/578; preparations grew from 223 to 1,651. The best retained physical cost remained the initializer. This is direct evidence that the chosen mixed-rank objective is poorly aligned with complete physical cost for this trajectory.

More decisively, the existing emitter uses one CCX per mixed term. Every retained zero decomposition therefore costs at least 1,256 through coupling alone, or 1,422 with its unchanged pure components. Alternate's corresponding floors are 1,894 and 2,036. Even free preparation cannot meet 810. With those fixed pure components, necessary mixed-count ceilings are 644 and 668, before any factor costs. Cache tuning or raising the event ceiling cannot rescue these same decompositions through the same emitter.

These are scoped exclusions. The exact centered-tensor flattening ranks are 63/20/95 for zero and 63/19/95 for alternate, yielding only a rank lower bound of 95. They do not prove a global tensor or address-only impossibility. A later BASE reopening needs a materially different decomposition or joint compiler, with a physical cost objective and an affordable unavoidable-cost bound.

Primary sources: [merged BASE comparison](endpoint-base-comparison-12-12-2026-02-04-31.md), [admission](endpoint-base-admission-12-12-2026-01-54-57.md), both immutable arm archives, `tools/angle_base_v2_driver.cpp`, and `tools/chem_angle_base_successor.py`.

## 2. Cognitive Research challenge and the new negative result

The investigation applied **research-investigator**, **trisociation** and **strong-inference**. Three interacting frames shaped the proposed mechanism:

1. Paired endpoint geometry identifies which discrepancy dimension can be removed.
2. Quadratic factorization constrains the paid circuit operation to one or two CCX.
3. Reversible physical invariants ensure that those factors survive the update and that the emitted circuit restores protected wires.

Removing the first permits cheap gates that make no progress. Removing the second reproduces the expensive interpolation problem. Removing the third permits algebraic updates that erase their own controls or fail to be reversible. The proposal requires all three.

Strong inference compared concrete explanations. The saved term counts reject the claim that BASE cache tuning alone could meet this pilot budget. Polar-rank invariance rejects the claim that merely changing the basis of a fixed old polynomial saves CCX. The selector's small coset sample leaves low-cost representatives open, but that possibility needed a direct test.

A short, externally recorded exploratory diagnostic tested every one of the 106 literal left parities, with the right parity ranging over the full 106-variable linear space, at two saved cuts. The exact result was **zero admissible one-CCX rank reducers at both cuts**: rank 94 after the label and rank 85 at depth nine. This is a fixed-cut exclusion for the literal-left subclass, including affine complements. It does not cover arbitrary nonliteral left parities or joint two-product corrections.

The corrected diagnostic took 9.40 seconds within its bounded reservation. An earlier 0.56-second attempt failed on an archive field name before examining a cut; both script versions, registrations and receipts are retained. The mathematical criterion was challenged independently with exhaustive small cases and two different fixed-factor feasibility implementations. This was an exploratory diagnosis on saved supports, not a sequential optimizer or a newly emitted ANGLE candidate.

## 3. The next discriminating experiment

The OpenSpec prescribes two separately reserved screens on the same frozen post-selector cut. They are complementary subgrammars, not a matched causal comparison.

**G1 — one-product directional updates with nonliteral left parity.** Enumerate all 5,565 weight-two left parities over the 106 allowed address/payload coordinates. For each, solve exactly over every linear right parity. Use the complete two-kernel feasibility test and construct a mutable output direction whose homogeneous control derivatives vanish. Emit the sparse affine-conjugated CCX, expose its new invariant coordinate, correct any constant discrepancy with the selector, and independently replay all physical pairs.

**G2 — jointly solved two-product corrections.** For the first eight unprotected payload targets, enumerate all 5,460 pairs of target-excluded literal left factors per target. Solve jointly for two dense target-free right factors and a target-free affine correction. This is 43,680 exact systems, each with 315 formal variable coefficients. Two products can cancel unwanted differentials together even when neither product alone reduces rank. Normalize Boolean squares and cross-term cancellation, then price the emitted polynomial. This grammar covers interactions incident to the two chosen literal variables; it is not every polar-rank-at-most-four quadratic.

Before either screen, the plan freezes and verifies the canonical-particular q22 prefix for all five original members. This measures a family-relevant necessary bound without running later payload searches. Both screens require an actual rank decrease of one, restored physical boundaries and a verified charge of one or two CCX. A positive proof admits a new sequential pilot only if its paid-prefix-plus-remaining-rank bound fits the resulting family-conditioned ceiling C0; a correct but unaffordable component remains component evidence. A timeout or exhausted restricted grammar cannot authorize an unchanged expensive fallback. The implementation uses new directional proof schemas and preserves the old fixed-target verifier.

The sequential pilot refits on each transformed support and uses a frozen cheaper-first grammar ladder with a beam of two. It has finite query, elimination, time, event, memory and artifact caps. It retains all censored branches and scope. No witness is assumed to exist.

## 4. Family economics and continuation

The unchanged fixed-wrapper, two-visit family has exact allowance approximately 2,500.7248883577035 charged CCX and ledger `F=160+2*sum(B_i)`, hence integer `sum(B_i)<=1170`. The general 810 body ceiling uses only the 90-body-charge lower bound for each later member. The canonical encoder/inverse class doubles its encoder charges, giving the tighter 450 slot-zero body ceiling. These numbers concern different implementation premises.

For the unchanged canonical architecture, the encoder E, selector X and literal inverse give:

```text
B_i = 2*e_i
F = 160 + 4*sum(e_i)
sum(e_i) <= 585
actual-cut decoder floors = [95,90,90,90,90]
decoder-floor-only slot-zero upper bounds: e0 <=225; B0 <=450
fixed prefix floors: ell_i = max(decoder_floor_i, c_i+r_i)
require all five fixed prefixes and sum(ell_i) <=585
operative pilot ceiling: C0 = min(225, 585-sum(later ell_i))
require e0 <= C0 and B0 =2*e0 <=2*C0
family encoder surplus above summed floors <= 130
```

Here c_i is the actual CCX charge of a fixed independently verified selector prefix and r_i its exact remaining discrepancy rank. The prefix is retained unchanged and charged once inside its eventual encoder. A suffix must remove r_i dimensions, so c_i+r_i is a necessary cost; taking the maximum with the decoder floor avoids double counting. All five initialization rules are frozen before their outputs are observed. Missing/censored evidence or an unaffordable floor stops this particular registration. Prefix replacement or cross-component CCX rewriting requires a new bound and registration. The original 13/r94 prefix already makes this recipe's family floor at least 2,028; this is not a new global endpoint lower bound.

An all-two-CCX path would cost `13 + 94*2 = 201`. Under only the historical decoder floors, it spends 106 of the 130 family excess encoder charges, leaving 24 above the other four floors. The measured fixed-prefix bound can reject 201 or leave less than 24. A family needs enough one-CCX progress or other separately justified savings. The actual five-encoder sum and complete ten-visit proof remain mandatory; an unbuilt member is never assigned its floor as a measured price.

The original witness screen gets 4,140 seconds in separately bounded phases, including 300 for all-five-prefix collection and 300 for independent prefix verification with shared capped artifacts and reserved closeout. Each admitted member gets 6,720 seconds, and actual family composition gets 720. Including capability, screen, pilot once, four later members and family replay, the maximum original-route reservation is 40,080 seconds and 5,824 MiB of artifacts, including 192 MiB reserved closeout. These are finite ceilings, not runtime forecasts or automatic launch instructions. Capability and witness admission can stop the route much earlier. Optional completed-lane slot-zero robustness has a separate member reservation; native and completed-lane full-family campaigns are outside this plan.

## 5. Priority and decision rules

| Option | Current priority | Evidence that would change the decision |
| --- | --- | --- |
| Low-cost quadratic-coset screen | First | All five prefix proofs plus a proved budget-eligible cheap rank reducer open the conditional pilot; complete scoped negatives or censoring are retained without a circuit-success claim. |
| Wider old beam / more old kernel samples | Secondary controlled ablation | A measured improvement in emitted CCX per rank reduction, beyond merely different CX tapes, would justify a new registration. |
| Larger BASE event cap or cache tuning | Low for family feasibility | A new factor list or grammar must first remove the retained coupling-count obstruction. |
| Physically cost-aware BASE / different partition | Open later research | An independently verified affordable unavoidable-cost bound and a concrete factor-sharing mechanism would justify re-prioritization. |
| Persistent state, measurement-assisted body, changed wrappers | Separate architectural research | Each needs a new coherent interface, phase/repayment proof and applicable family ledger. Existing 225/450 premises cannot simply be transferred. |

## 6. Implementation and attribution

Start future implementation from a frozen current main containing this plan, on a fresh clean branch. The policy names separate implementation, witness-screen, original-pilot, conditional-family and optional completed-lane branches. Scientific registrations and generated data stay outside clean execution worktrees; approved implementation, actual execution commit/closure, registration and evidence identities are separate. A family branch imports approved implementation and immutable selected evidence by hash and verifies its own later members.

Every emitted tape must retain actual circuit/method/software authors, source/catalog hashes, adoption roles, versions, licenses and notices. Preserve Craig Gidney and Cody Jones wrapper attribution. Polytof and XAG remain comparison sources unless their methods or software are actually adopted. The new algebra and synthesis adapters are project-derived work, with contributor provenance and no invented external authorship.

The strongest supported decision is to buy a finite answer to the cheap-payload question first. The review has not found a budget-qualified writer or proved the endpoint problem impossible. The formal plan makes those outcomes distinguishable and prevents either from being inferred from a component or a timeout.
