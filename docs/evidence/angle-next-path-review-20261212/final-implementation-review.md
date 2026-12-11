# Independent implementation review of the low-cost payload OpenSpec

**2026-12-12, Asia/Qyzylorda. Verdict: no unresolved blocking implementability or consistency issue found in the revised plan.**

I reread `probe-angle-low-cost-payload-v3` and its shared numeric policy, mathematical appendix and decision report after the coordinating author applied the review corrections. The inspected file hashes are retained in `final-implementation-checks.json`. This is a plan and bounded synthetic-mechanism review; it did not run actual-data prefix synthesis, G1/G2 optimization, a new sequential pilot, or a family campaign.

## Changes requested during the review and confirmed in the final files

1. **Separate local stopping checks from reopened independent verification.** The G1/G2 phases now stop after two distinct local-pass candidates, with their local equation, tape, endpoint and rank checks charged inside their own phase. The reserved independent phase reopens saved bytes and proofs. There is no refill, and a local/independent disagreement blocks the registration. This removes the prior ambiguity about using a later phase's result to determine when an earlier phase stops.
2. **Freeze the affine and directional frame choices.** The policy/design now specify mutable-column scan order, physical row pivots, dependent-column materialization, the largest-wire G1 invariant pivot, direction rowspace and constraint order, free-coefficient convention, lowest eligible parity pivots, ascending gathers and literal reverse cleanup. These choices affect future supports and are no longer left to outcome-driven selection.
3. **Strengthen the family gate using the actual fixed prefixes.** All five original canonical-particular q22 prefixes are collected and independently verified before payload screening. Their actual costs and remaining ranks define `ell_i=max(d_i,c_i+r_i)`. The route requires `sum(ell_i)<=585` and uses `C0=min(225,585-sum(later ell_i))`; no missing/censored prefix permits fallback to the weaker gate. A correct component also needs to fit the resulting prefix-plus-rank allowance before seeding the pilot.
4. **Distinguish source identities after branch imports.** Approved implementation SHA, actual execution HEAD and dependency closure, registration digest and later evidence commit are explicitly separate. Clean result branches import named implementation/evidence from the common base; relevant changed code requires a new source identity and affected controls.
5. **Define state counters and account for the new prefix phases.** The 377-state cap now means retained/stored distinct search states, rather than all temporary verifier copies or proposals. All temporary work still consumes its query, elimination, time, event, memory and artifact limits. The added prefix collection/proof phases each receive 300 seconds, making the witness reservation 4,140 seconds and the full original-route reservation 40,080 seconds.

## Mathematical and physical consistency

The two interfaces remain distinct. G1 searches a product over all 106 allowed parity coordinates and proves a reversible output direction; G2 excludes a scalar target and uses the existing 105-control target-free grammar. The old fixed-target verifier is preserved, and the directional block gets its own versioned proof.

The fixed-left G1 oracle computes a complete joint homogeneous kernel. It examines the complete images of the two relevant linear maps, so a zero particular solution is not confused with absence of a witness. Negatives require complete checkable certificates. The right-space and direction conditions use full endpoint values followed by paired difference and the constant quotient; products of differences are correctly rejected as a substitute.

Protected physical coordinates have zero entries in a mutable direction. Homogeneous derivatives of both factor parities annihilate that direction, ensuring the nonlinear map preserves its own factors globally. Temporary protected parity pivots are legitimate only inside the exact restored block. Raw q7 is excluded from all parity variables and all gates. The saved physical tape must reproduce one rank reduction and every promised endpoint transformation.

Affine closure turns quotient-null relations into explicitly invariant physical coordinates, with a selector CX when the full difference is constant one. The surviving mutable columns are required to be independent modulo the constant. This is compatible with G2's required one-rank drop: a zero-CCX scalar correction cannot eliminate an independent discrepancy under an invertible affine map.

G2's formal count is correct: 315 coefficients, three structural Boolean dependencies, 105 linear monomials and 207 distinct quadratic monomials, hence 312 unique formal monomials before care-set dependencies. The polar matrix has rank at most four, but the design still requires independent rank computation and an actual emitted one/two-CCX tape. The two-literal grammar is correctly described as a restricted subset of all rank-four quadratics.

## Full-rank synthetic capability is feasible

I independently constructed and replayed the design's known-witness fixture on the actual 2,380-address/4,760-endpoint alias shape, using synthetic payload functions. Its selector has a nonconstant common baseline. The left parity is the nonliteral `q22 XOR q1`.

The constructed input has payload quotient rank 94. Its known encoder decreases that rank by exactly one at each of 94 steps, reaches the canonical cut with all payload invariant, and uses 94 CCX and 188 CX. The complete encoder/X/literal-inverse body uses 188 CCX and exchanges all 4,760 endpoints exactly. Raw address/alias state is preserved.

This verifies the feasibility of the requested full-depth capability. It does not qualify the future solver: the plan still requires the actual G1 oracle and actual G2 oracle to recover at least one planted witness in their respective fixtures. The known trajectory is an allowed emitter/verifier control, not a way to bypass those oracle tests. The constructive check is retained in `capability_construction_check.py` and `capability-construction-check.json`.

## Budget transfer and family gates

The strengthened prefix bound is sound under the explicitly preserved architecture. For a fixed prefix costing c_i with current quotient rank r_i, any remaining static scalar-CCX suffix must spend at least r_i more charges to reach rank zero. Hence the complete encoder needs at least c_i+r_i. The decoder-floor certificate gives another lower bound d_i, so they combine by maximum, not by addition.

The derived slot-zero ceiling follows from the actual family sum bound 585 after reserving the independently proved lower bounds for the other four fixed-prefix encoders. If any prefix changes, is removed by cross-component rewriting, or lacks its restored-boundary proof, this exact transferred gate cannot be reused. Prefix fitting time is separately charged as classical experimental runtime; the emitted prefix CCX enters its eventual encoder exactly once.

The retained original prefix alone increases this particular recipe's family floor to at least `160+4*(107+4*90)=2028`. This is correctly scoped to the fixed-prefix recipe. It does not replace the more general endpoint or canonical decoder floors with a universal theorem.

The design correctly treats `13+2*94=201` and the resulting 24 charges above the historical later floors as an illustrative weaker-floor calculation. The measured later prefix floors may reject a 201 encoder. A first two-CCX block with bound 108 cannot seed a route whose operative C0 is 107.

Actual complete encoders, literal-inverse bodies, physical endpoints, public boundaries, all five actual prices and the ten-visit consumer/handoff composition remain required. No partial body, rank floor, cheap component, synthetic result or missing member can stand in for family acceptance.

## Counts, resources and executable policy

The integer and resource calculations passed independent recomputation:

| Quantity | Checked value |
| --- | ---: |
| Initial G1 weight-two anchors | 5,565 |
| Continuation G1 literal plus weight-two anchors | 5,671 |
| G2 literal pairs per target | 5,460 |
| G2 initial first-eight-target systems | 43,680 |
| G2 formal coefficients / unique formal monomials | 315 / 312 |
| Witness-screen reservation | 4,140 seconds |
| Original route through full family | 40,080 seconds |
| Original-route artifact ceiling | 5,824 MiB |
| Included closeout reserve | 192 MiB |

For fewer than eight mutable targets, the G2 census naturally shrinks to that number times 5,460; the count of allowed target-excluded parity controls remains 105 because protected coordinates may still serve as restored controls. Pair-index-first interleaving and target-specific pair lists are defined. The 187 expanded-state and 377 retained-state caps are conservative for the 94-reduction limit; they are not claims of complete search coverage.

The phase/node/aggregate caps can censor an otherwise feasible path. The design represents this honestly and does not transfer unused time between independently bounded phases or quietly add a more expensive fallback. Candidate ordering, stopping, seed eligibility and the cheaper-first continuation rule are fixed. Scope remains limited to the specified finite left-factor dictionaries and canonical representatives.

## Deliberate limitations retained

Exact-tape deduplication may retain different tapes that lead to the same future support and protected frame, consuming two seed/beam positions without providing distinct future-state coverage. The coordinating author deliberately retained this conservative finite policy instead of introducing a new diversity heuristic. It is an efficiency limitation, not a correctness contradiction or an optimality claim.

A complete no-witness result for a finite dictionary is not a proof against arbitrary nonliteral parities, all rank-four quadratics, every output frame or other reversible architectures. No affordable complete encoder is yet demonstrated. The future five-prefix measurements, actual oracle controls, actual witness screens and full family proofs remain open implementation tasks.

Attribution requirements preserve actual circuit/method/software authors, adoption roles, source versions, licenses and wrapper lineage, while keeping component, encoder, portable, native, family, source, portfolio and release qualifications separate. Within these stated limits, the revised OpenSpec is implementable and suitable for publication as a reviewed plan.

## Final structural OpenSpec delta

Rechecked only the shortened fixed-prefix intake requirement and newly separated candidate-verification requirement/scenario after strict-validation formatting. Both retain their substantive gates: five independent prefix proofs, maximum-combined floors, sum at most 585, the tightened C0, no generic 225 fallback, separately paid local checks, two-candidate local cap, reopened independent verification without refill, and registration stop on any disagreement. Exact prefix reuse remains explicit in the canonical budget requirement. No new blocking issue was found. The receipt now hashes the final specification as `b48678b479a9f6bc09b1dfe5f0aa24461cee30aba5aa26d2ddaea8364a9c45ed`. No broader repeat review or actual-data experiment was performed.
