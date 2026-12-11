# Cognitive Research investigation: the next ANGLE optimization path

**2026-12-12, Asia/Qyzylorda. Source reviewed: `d49b08eded5525617a9c60f618658c23468110a2`.**

## Recommendation

The strongest next experiment is **budget-directed low-cost quadratic-coset synthesis**, with an exact feasibility screen before any sequential pilot. Search explicitly for one- or two-CCX payload progress using representations the previous selector search did not meaningfully explore. Require an independently verified positive block before investing in a new full encoder trajectory. Keep the actual five-encoder sum of 585 as the family gate.

Use two finite, separately reserved screens on the saved original post-selector cut:

1. A basis-aware one-product screen whose left parity ranges over all weight-two combinations of the 106 current address/payload coordinates and whose right parity is unrestricted linear. A derived exact directional criterion decides whether the product can lower discrepancy rank with one reversible CCX conjugation.
2. A fixed-target two-product screen on the frozen first eight unprotected payload targets. For every pair of target-excluded literal left factors, solve jointly for two dense target-free right factors and arbitrary target-free affine correction. Every valid solution has polar rank at most four and can therefore be tested through the actual existing quadratic compiler for at most two charged CCX.

These are different restricted subgrammars of low-cost quadratic maps. They do not exhaust all rank-two or rank-four polar matrices, and their outcomes are not a matched comparison of equally powerful methods. A positive result is a local mechanism witness, not a complete writer. A complete exhausted screen excludes only its registered dictionary and equations; timeout or output limits remain censored.

The evidence does not justify spending the next campaign on a larger BASE event cap, another rank-only BASE run, or a wider version of the old selector beam with unchanged candidate generation. Those actions leave the observed mechanisms of failure in place.

## Methods actually applied

I loaded and applied **research-investigator**, selecting **trisociation** and **strong-inference**.

The trisociation connects three distinct frames in one proposed mechanism:

- **Paired-discrepancy linear algebra** identifies which nonlinear changes can reduce the remaining canonicalization problem and allows an output direction to be chosen instead of fixing a physical target in advance.
- **Quadratic synthesis cost** identifies products of affine parities and low-polar-rank representatives that cost one or two CCX, rather than accepting an arbitrary valid polynomial whose factorization costs 13 or 14.
- **Reversible circuit invariants** require the selected product to be invariant under its own output direction, preserve the selector and public coordinates, and be realizable through a restored affine frame.

Removing the linear-algebra frame loses a checkable notion of useful progress. Removing the cost frame returns to valid but unaffordable polynomials. Removing the reversible frame admits rank-reducing Boolean rewrites that need not be reversible gates. All three are needed for the proposed directional test.

Strong inference compared live explanations with explicit predictions. A literal-control one-product explanation predicts at least one exact rank-reducing product on the saved cuts. The bounded diagnostic below found none. A broader nonliteral-factor or multi-product explanation remains open. The BASE cap-only explanation predicts that finishing retained censored bodies might rescue their budget; the saved mixed-term counts and already emitted charged prefixes contradict that explanation under the unchanged emitter. A generic endpoint impossibility explanation is unsupported because the exact bounds are architecture- and recipe-dependent.

## Evidence from the merged implementations

### Selector

The saved original pilot reproduced q22 at 13 CCX, then reached depth nine with 132 paid encoder CCX and discrepancy rank 85. It examined 153 full systems and 457 polynomial candidates; the next 48 retained proposals all failed the 225 prefix-plus-rank condition, with the smallest bound 230. Its complete encoder/body price remains null.

The implementation fixes target order and considers only a canonical particular polynomial plus two kernel perturbations. The independent selector audit found that these perturbations were the same two pure-address quadratic features at every payload system and gave the same CCX cost as the particular solution within that system. This is poor observed cost diversity, but it does **not** justify banning every address-only or invariant-only gauge: other such additions can change a polar-rank completion or future support. The failure is evidence about the selected representatives and trajectory, not a lower bound of 13 CCX on every solution of each full coset.

Primary sources: `tools/chem_angle_selector_successor.py` (`goal_system`, `eliminate`, `_State.key`, `_Search.candidates`); `docs/angle-research/endpoint-selector-results-12-12-2026-01-54-57.md`; `docs/evidence/angle-selector-successor-20261212/selector-original.zip`. The archive SHA-256 is `50ad219767c19bf0c52597bef3d42121295896e84cce99b6d9f4b915810f61b0`.

### BASE

The admitted v2 backend is now real evidence. The admission reports two byte-identical clean binaries, production-shape synthetic optimizer and serialization checks, complete dirty-output capability, and explicit source/license attribution. Repeating the previous claim that no BASE backend is available would be stale.

The zero arm covered 64/64 snapshot records with three distinct verified bodies. Its best observed complete body was the initializer at 5,578 CCX. The alternate arm covered only its initializer, at 7,335 CCX; nine distinct later schedules hit the event cap and another 54 snapshot identities reference those censored decompositions. Consequently, alternate-minus-zero and a primary winner remain undefined.

The independent BASE audit found zero-completion mixed counts 1,260 → 1,257 → 1,256 while complete body charge worsened 5,578 → 28,039 → 35,122. Under the current one-CCX-per-emitted-term coupling, even 1,256 mixed terms already exceed the 810 complete-body gate. The current separately emitted pure part adds another 166 charged gates; that is an observed component of this compiler, not a universal pure-function lower bound. Alternate retained decompositions have at least 1,894 terms, and censored schedules had already accumulated far more than 810 charged gates. Raising the event cap cannot make those same schedules affordable. A genuinely different joint factor compiler or a much better decomposition could change the result, but neither improvement has been demonstrated here.

Primary sources: `docs/angle-research/endpoint-base-admission-12-12-2026-01-54-57.md`, `endpoint-base-comparison-12-12-2026-02-04-31.md`, and `docs/evidence/angle-base-admission-20261212/base-matched-comparison.json`. Detailed independent decomposition/tape counts belong to the separate BASE audit supplied to the coordinating reviewer.

## A new bounded diagnostic: literal left factors do not give one-CCX progress

I registered a post-hoc read-only diagnostic before execution, bound to the current source, exact original archive, script hash, and these saved support hashes:

| Saved cut | Support SHA-256 | Paid prefix | Quotient rank |
| --- | --- | ---: | ---: |
| After q22 selector | `7e854e617d3506eb786d578ba7835df779d3a6edb876b59ffd943bbdded44731` | 13 | 94 |
| Best retained depth-nine prefix | `9b743eaf6b68222f855bc905d40d012b382780d747290aadb9705fa3946a983e` | 132 | 85 |

For each cut the left factor was each of the 106 literal current address/payload coordinates. The right factor ranged over the **entire homogeneous linear space on the same 106 coordinates**, handled by exact linear algebra rather than enumerating `2^106` values. Right constant offsets and left literal complements do not change existence in the criterion below. No sequential optimizer, new gate tape or family was emitted.

The diagnostic found **zero admissible one-CCX rank reducers at both cuts, across all 106 literal left anchors per cut**. The corrected run took 9.40 seconds. An initial 0.56-second attempt failed on an archive field-name mismatch before analyzing any cut; its script, registration and failure receipt are preserved under `failed-attempt-1/`. The corrected registration uses only the remaining 119 seconds of the original 120-second aggregate allowance. The run used one numerical thread, a 2-GiB process-address-space cap and an 8-MiB artifact ceiling. This memory cap is `RLIMIT_AS`, not a measured process-tree PSS result.

Independent synthetic checks matched the exact existence criterion against brute-force reversible directions on 1,350 finite Boolean examples, and checked the inclusion-exclusion counting routine against exhaustive enumeration on 100 invented cases. These support the diagnostic implementation; they are not ANGLE candidate qualifications.

Retained files: `diagnostic-registration.json`, `directional_screen.py`, `directional-screen.json`, `synthetic-criterion-check.json`, and the first-attempt directory. Current script SHA-256: `36c22565eb346cb04af13fae166bc0b1dd2e7d382172c23321cc0c41d88e11e2`. Current registration SHA-256: `a0bf0901ef184e1c39653580dd2c0f6fb581324bad7d8a0a3ed27f14bcbbbde3`.

This negative is consequential but narrow. Both nonliteral left parities and multi-product quadratics remain untested. The next plan should explicitly change those features instead of claiming that the cheap directional route already succeeded.

## Exact directional criterion and its physical meaning

Let `z` be the 106 ordered address/payload coordinates at a restored saved cut. Rows index every physical endpoint pair. For a paired Boolean function `h`, let `Δh` be the difference of its two endpoint values. Use the fixed quotient representative

`π(h) = h XOR h[first_pair] * 1`.

Thus constant paired differences vanish. Define `D_j = π(Δz_j)` and `V = span{D_j}`. Compute a product from the **full endpoint values**:

`f = π(Δ(L * R))`.

It is incorrect to replace this by a product of quotient differences. Nonzero endpoint baselines matter.

For affine factors with homogeneous coefficient vectors `ℓ` and `r`, consider the directional transformation

`T_v(z) = z XOR v * L(z) * R(z)`.

If `ℓ·v = r·v = 0`, both factors are invariant under the update and the transformation is an involution. Its paired quotient matrix is

`D' = D + f * v^T`.

Under the present cut's constant protected discrepancies, an admissible direction causing exactly one rank loss exists **if and only if**:

1. `f` belongs to `V`, and
2. `f` is outside `span{Dℓ, Dr}`.

For sufficiency, choose a linear functional `λ` on `V` with `λ(f)=1`, `λ(Dℓ)=λ(Dr)=0`, and set `v=λD`. The factor invariance conditions follow. On `V`, `I+fλ` has a one-dimensional kernel, so the discrepancy rank drops by one. Every protected constant-difference coordinate has `D_j=0`, hence `v_j=0`. This includes address coordinates, the constant-one selector discrepancy and established invariant payload coordinates. Work and raw q7 are excluded from the frame and direction.

For necessity, a rank-one update that reduces matrix rank requires `f∈im(D)` and `v` to annihilate `ker(D)`. Hence `v=λD` with `λ(f)=1`. Factor invariance forces `λ(Dℓ)=λ(Dr)=0`, excluding `f` from their span. Mere membership `f∈V` is insufficient.

To realize a positive witness, choose a target linear functional `t` with `t(v)=1`. The factors and `t` are linearly independent; extend them to an invertible linear frame whose other rows annihilate `v`. In that frame `v` is a single target direction. Apply one CCX controlled by the factor coordinates, then reverse the affine frame. Affine control constants use X operations. This is a global reversible identity with one charged CCX, not just an equality on the saved rows. A real implementation must still emit its actual X/CX tape, verify every restored boundary and the event/work cap, and retain its independent proof. The diagnostic emitted no such tape because it found no positive witness.

For a fixed left parity, `R → πΔ(LR)` is linear in the right coefficients. Reduce its columns modulo `V`; the kernel gives every right parity whose product difference lies in `V`. On that kernel write `A(R)=f`, `B(R)=DR` and `c=Dℓ`. Bad right parities satisfy one of four affine conditions: `A=0`, `A=c`, `A+B=0`, or `A+B=c`. Exact inclusion-exclusion over their 15 nonempty intersections counts all admissible right parities. The diagnostic uses this complete calculation, not sampling.

**Simpler implementation oracle, independently cross-checked after the diagnostic.** Let `P` quotient by `span{c}`. On the same right-factor kernel, admissibility is equivalent to both linear values `P f` and `P(f+DR)` being nonzero. Two proper linear subspaces cannot cover a vector space, including over GF(2). Therefore a solution exists exactly when neither of these two maps vanishes identically. Inspect a complete kernel basis for one vector witnessing each nonzero map; one of these vectors or their XOR gives a valid right parity. This avoids arbitrary canonical-zero selection and is complete over the fixed-left-factor subgrammar. The corresponding exact count is `2^k - 2^(k-rA) - 2^(k-rB) + 2^(k-rStack)`. The three counting methods and the witness construction agreed in 500 further invented finite examples, recorded in `synthetic-two-kernel-check.json`. The implementation plan should prefer this simpler oracle while retaining the four-set diagnostic as independent evidence.

A rank drop must also be made visible to the sequential state representation. After the nonlinear block, expose a newly constant-difference payload parity with an invertible linear transform restricted to the unprotected payload coordinates and allowed selector corrections. If that difference is one, use the selector CX to make it zero. Retain the emitted frame and its actual inverse in the encoder. Check that existing invariant coordinates and the selector remain correct at the restored boundary. A reduced quotient rank alone does not certify that the old physical-target bookkeeping already contains a new invariant wire.

## Why the two-product screen is still meaningful

For fixed target `j` and fixed target-excluded literals `L1,L2`, solve the complete paired equation

`Δ(L1*R1 + L2*R2 + affine) = Δz_j`.

With `L1,L2` fixed, this is linear in the coefficients of both right factors and the affine correction. The two products can individually leave the useful discrepancy span while their sum lands on the required target. Therefore the negative one-product literal screen does not exclude useful two-product blocks.

The exact subgrammar is quadratic interaction matrices whose edges are incident to one of the chosen two literal variables, before affine correction. This is a vertex-cover-at-most-two restriction in the current physical coordinate basis. It is not the whole class of polar-rank-at-most-four matrices. Boolean squares become linear terms, duplicated cross terms cancel, and actual polar rank can be lower than the syntactic two-product count. The current compiler must normalize, emit and independently verify the complete polynomial before reporting charge.

A rank-two polynomial in this two-literal subgrammar can overlap the weight-two one-product screen after cancellation or factoring. Preserve scope and exact identities rather than treating overlap as independent corroboration. Deduplication must bind full restored tape, support and implementation context; equal CCX count or rank alone is not identity.

## Family-budget warning

An all-two-CCX payload path from the retained selector would cost at most

`e0 = 13 + 94*2 = 201`.

That fits the necessary original pilot ceiling 225. However, the canonical floor for slot zero is 95, so this pilot uses 106 of the whole family's 130 available encoder charges above the summed floors. It leaves only

`585 - 201 - (90+90+90+90) = 24`

extra charges above the four later encoder floors. Two-CCX progress at every later coordinate would therefore not supply a family solution. A positive two-CCX local witness establishes a useful new search capability; it does not validate a uniform two-CCX-per-coordinate family strategy.

The final plan should record the actual selected pilot cost, the remaining sum allowance and the applicable later floors at every continuation decision. Keep all five actual encoders, literal inverses, unchanged wrappers, consumer handoffs and ten-visit replay as mandatory family evidence. The original slot-zero screen does not establish easy or hard behavior in later members. A future endpoint-specific direct body or measured design could have different accounting, but it needs a different registration and cannot inherit canonical ceilings or proofs automatically.

## Suggested acceptance ladder

1. Reproduce the archived q22 support and old bounded selector result as read-only controls. Preserve the current BASE comparison's incomplete-arm status and scoped negative costs.
2. Pass synthetic positive and negative directional fixtures, including nonconstant baselines, membership without reversible admissibility, a nonliteral left parity missed by literals, two products whose sum is useful, Boolean square/cancellation handling, raw-q7 exclusion and restored affine frames.
3. Freeze the two independent screen reservations, exact dictionaries, row/feature order, solution conventions, tie-breaks, deadlines, memory/event/artifact caps and closure before actual-data screening. Distinguish complete exhaustion, a prospectively allowed positive stop, censored work and invalid proofs. An early stop cannot claim all candidates were compared or the returned witness was cheapest.
4. Require at least one actual emitted and independently verified block costing at most two CCX and reducing the paired quotient rank before admitting a separately registered sequential pilot. Refitting and rank calculation occur on every actual transformed support; never reuse stale predicates.
5. Freeze the pilot's policy before running it. Enforce append-only prefix-plus-rank pruning and the 225 whole-encoder limit, complete endpoint replay, literal inverse, 21-work and event caps. A cheap local prefix remains a partial result until a complete encoder exists.
6. Permit a separate family only after the actual pilot qualifies; track the remaining 585 sum and actual later member charges. Keep native, source, full-family, portfolio and release gates independent.

Attribution must identify the project-derived screen and proof as project work, retain the actual quadratic compiler and primitive lineage, and distinguish comparison-only XAG/BASE references from adopted implementation. Preserve full author/source/version/license/tape identities. Do not assign external authorship to a new project-specific heuristic merely because an external paper motivated an analogy.

## Confidence and counterevidence

The choice is strongest as a **next discriminating experiment**, not a forecast of success. The previous selector's valid but expensive representatives show that the full quadratic equations have solutions. Their extremely limited observed cost diversity leaves low-cost coset structure largely untested. The new exact negative removes one attractive but narrower explanation and makes the proposed nonliteral/multi-product change explicit. BASE's current retained decompositions have direct cost obstructions, so another run with the same objective and compiler has weaker immediate justification.

Counterevidence remains substantial: no affordable payload block has yet been produced by the new screens; the literal one-product screen was negative; the canonical family has little total overhead; and low polar rank alone does not close emitted event, workspace, phase or full-family obligations. A complete negative or censored result from the two new subgrammars must remain eligible to redirect the research, without being relabeled as general endpoint impossibility.
