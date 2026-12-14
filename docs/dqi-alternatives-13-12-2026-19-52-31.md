# DQI alternatives for a score of 33.8

**Update 13-12-2026-22-40-48.** The 40-product shortlist and depth-three paired rewrites below have since been excluded. The [later 24-bit review](dqi-field24-review-13-12-2026-22-40-48.md) also excludes one-layer savings from changing ten or fewer of the 99 products. Of 428 sites, 417 have full mixed quadratic feature rank on the recorded panel. Additional short-site savings remain essential to the 40+98 projection.

Created 13-12-2026-19-52-31, Asia/Qyzylorda. Branch `codex/dqi-bounded-synthesis` at `18022bac`. [Screen records](evidence/score338-20261213/alternatives.json) · [40-direction replay](evidence/score338-20261213/alternatives40.json) · [Previous family](dqi-joint17-13-12-2026-19-20-41.md)

## Decision

Prioritize **40 products with mixed input parities**. The best-supported reason to keep looking is the gap between the failure of the old order-39 construction and the weaker constraints available on other output lists. No new circuit has passed synthesis. The next solver should use selectors of weight 13 and 14 as well as the tight ones. A separate depth-three search is worth a bounded experiment only if it accounts for restoring the inputs and dirty accumulator.

The [previous submission](v259-paired-submission-13-12-2026-03-28-30.md) scored 33.58101574 and 33.63235573 in full verification. The user reported 33.63 externally. Everything below uses the editable source at 316,135.1499511719 mean charged operations, the [frozen prices](evidence/score338-20261213/budget.json) and the lower of the two companion-price projections at each error count. The decoder, archive and verifier receipts are unchanged.

| Hypothetical change | Global Q | One DQI error | Two DQI errors | Spare mean gates at one error |
|---|---:|---:|---:|---:|
| 39 at the 2,187 common sites only | 900 | 33.81538 | 33.77163 | 422.75 |
| 39 at all 3,495 sites | 900 | 33.95947 | 33.91554 | 4,346.75 |
| 40 at all sites | 900 | 33.83101 | 33.78725 | 851.75 |
| 40 at all sites, one extra wire | 901 | 33.80598 | 33.76224 | 164.01 |
| 40 at all sites plus three net Q36 equivalents | 900 | 33.85129 | 33.80750 | 1,409.56 |
| 41 at all sites with bridge overhead | 896 | 33.80267 | 33.75895 | 74.24 |
| Width alone with bridge overhead | 891 | 33.80354 | 33.75981 | 99.42 |

Compute the cube root of the baseline cost product divided by the new cost product. Scale DQI as Q² × mean × penalty and subtract 36 per net inverse-square-root equivalent from its component. The [bridge](dqi-field3-bridge-12-12-2026-17-01-13.md) adds about 56.52 mean gates in the two short panels, priced here as an assumption. Its complete splice still declares **900** qubits. The isolated window uses 888 in the gap and peaks at 894 on inverse-copy reconstruction. Check all exterior peaks before attempting three further clean loans at reconstruction. There is no established whole-decoder Q896 or Q891 layout.

At Q900 and one error, a 40-gate implementation needs at least 3,070 of the 3,495 calls before overhead. Across all calls it can afford only 0.244 additional charged operations per call on average. Even one extra charged cleanup at each site would reduce the result to the 41-gate projection of 33.70447. At two errors another eight ANGLE gates saved per pass would also suffice at fixed chemistry accuracy and price factors, projecting 33.80127. No companion saving is assumed in the primary route.

## Output families

Three Astra 6.3 reviewers covered output geometry, depth and companion costs. Cognitive Research used morphological analysis to vary output sets, separated versus mixed inputs, nonlinear depth and width. Strong inference tested whether changing only the output family was enough, whether direct products could be removed with feedback and whether the resulting budgets allowed cleanup. The [published degree table](https://lemmata.iol.berlin/gf128-rank/) addresses ordinary bilinear decompositions. [Boyar and Find](https://arxiv.org/abs/1407.6169) distinguish restricted quadratic circuits from unrestricted circuits. Neither gives a general optimum for this reversible implementation.

Use GF(4096) with modulus 0x1053, generator 2 and H = ⟨2^315⟩ of order 13. For offsets (i,j), concatenate H, 2^i H and 2^j H. Only the output is constrained. The [earlier paired-orbit exclusion](dqi-arithmetic-12-12-2026-22-27-38.md) imposes an additional covariance between two modes.

1. For 0 ≤ i ≤ j < 315, compute all selector weights by adding cyclic shifts of the trace-weight table of H. Of 49,770 lists including repetitions, 22,852 have minimum weight at least 12. Normalize the three offsets by subtracting any one of them, multiplying by powers of two and taking the lexicographically smallest sorted triple modulo 315. This leaves 657 classes.
2. For a selector s, let a product be active when Tr(s·label) = 1. At weight 12 the 24 active endpoint vectors must form a basis. Apply the [individual inverse and joint determinant equations](../tools/dqi_obstruction_audit.py). The individual condition leaves 61 classes and joint consistency leaves 23. These are necessary conditions.
3. For symmetric separated inputs Tr(aᵢX)Tr(aᵢY), enumerate nonzero aᵢ satisfying Tr(aᵢ²/s) = 1 for every tight selector on i. Join domains on Tr(aᵢaⱼ/s) = 0 for every shared tight selector. Choose the smallest remaining domain, intersect neighbors and backtrack until empty or complete. The three classes (1,8), (3,284), (45,135) survived the reviewer's preliminary pruning. Full backtracking exhausted **all 23** without a compatible assignment. The known 42-term control passed with its actual coefficients fixed.
4. For arbitrary mixed inputs, independent inverse replay exhausted (1,152), (1,173), (9,18) and (11,85), reproducing the reviewer's four exclusions. All remaining **19** reached the dimension cap immediately. This is inconclusive. Their endpoint spaces were too large for the current pair enumerator.

### Shortlist for 40 products

Add 2^e to a three-coset list, writing the result as (i,j,e) in exponent coordinates. For the 20 joint survivors with at least 26 tight selectors, test the 312 distinct new cosets per base, one representative per coset under multiplication by H. Keep at least 23 tight selectors to favor tractable searches. This is a computational filter. A smaller tight set can still work. Of 6,240 lists, 116 met the filter and joint conditions. The existing pair cuts rejected none of those 116. This includes cases where no cut applied.

An isolated copy of [the Rust replay](../tools/dqi_orbit_replay/src/main.rs) tested the known 42-product endpoints first. The temporary adaptation changed only argument handling, label generation and the wall limit. Keep the same order within each coset, using exponents 315k + offset for k = 0…12. The additional direction has no tight occurrences because the base has minimum weight 12. An exclusion on the first 39 planes suffices. Accepting them alone would be insufficient.

The [first twelve probes](evidence/score338-20261213/alternatives.json) closed eleven. [Expanded replay](evidence/score338-20261213/alternatives40.json) retains those eleven and uses a different start for the timeout. It closed **105 of 116** in total. Each probe had three seconds and a 12-dimensional enumeration cap. Every record names its starting index when run, followed by the outcome and visits by depth. [Alternate starts](evidence/score338-20261213/alternatives40-retry.json) for five of the six timeouts also timed out. The sixth already used both viable starts in the first two rounds.

| Base offsets | Extra exponents | Outcome | Next test |
|---|---|---|---|
| 11, 85 | **95** | Time cap at both starts. Rank 416/480 and 25 tight selectors | Prioritize this case. Use joint determinant constraints and the low-rank test below before extending the time cap. |
| 11, 85 | 131, 253, 31, 161, 35 | Time cap | Repeat with the same new pruning if it helps on 95. |
| 11, 85 | 97, 233 | Dimension cap | Fix one vector and solve the inverse equations as a linear system for its partner before enumeration. |
| 1, 152 | 170, 44, 27 | At least one base direction has no tight occurrence | Use a search allowing zero field determinant on uncovered terms. |

These 11 are unresolved within the selected subset. The other 40-direction families remain open. High equation rank helps order the search and says little about the chance that a solution exists. A fully compatible list would still require all 276 quadratic coefficients, linear repairs and the native tests.

### Bringing more selectors into the search

For a selector of weight w let U be the 24 × 2w matrix of binary endpoint columns and J the block diagonal swap matrix for pairs. The required polar matrix M is invertible and must equal U J Uᵀ. Hence **D = J + Uᵀ M⁻¹ U has rank 2w − 24**. Indeed J D is the identity plus a rank-24 idempotent, so its kernel is exactly that idempotent’s image. D is alternating. The current tight test handles D = 0 at w = 12. At w = 13 every four-coordinate Pfaffian must vanish, and at w = 14 every six-coordinate Pfaffian must vanish. Equivalently, prune a partial assignment whenever the corresponding principal submatrix exceeds the permitted rank.

I checked the equality for all 4,095 selectors on the canonical 42-term transfer from [the alternate frame](evidence/score338-20261213/alternate-frames.json). With bit zero toggled on its first output, 2,048 selectors failed. The evidence records the distribution of 2w minus the measured rank. This validates the test on one control and one mutation. Its pruning power in a complete synthesis search remains unmeasured.

Keep three looser 40-direction alternatives in reserve. The triples (1,8,135), (3,284,204) and (45,135,270) each have just one tight selector, 12 weight-13 selectors and 178, 161 and 168 weight-14 selectors respectively. Adding one output changes the constraints, so the 39-direction exclusions do not carry over. As an independent control, the [Bierbrauer–Edel code listed by Grassl](https://www.codetables.de/BKLC/BKLC.php?q=2&n=40&k=12) gives 39 nonzero generator columns. Appending mask 3 instead of a zero column retained minimum weight 14 with 188 weight-14 selectors. The last two entries in the candidate list are these coding controls. A code supplies output directions only.

## Multilayer tests

Fix the dirty accumulator and any external controls to zero, normalize constant terms into the surrounding affine maps and call the product of each AND's two direct input forms its seed, obtained by zeroing all preceding AND signals. Restrict the following claims to circuits having the specified seeds after normalization. All affine output repairs and arbitrary nonlinear reuse of earlier signals are permitted unless depth is restricted. The [two original templates](evidence/dqi-product-audit-20261212/constraints.json) use the same parity masks on their left and right inputs. Let C(x) be the 42-bit vector of those parities.

- **Deletion alone fails at any depth.** For every i there are nonzero x,y with C(x) AND C(y) supported just on i. On the rectangle with corners (0,0), (x,0), (0,y), (x,y), removing i makes all remaining seeds vanish. By induction all ANDs vanish. An affine readout has zero four-corner XOR, but multiplication gives the nonzero output direction dᵢ.
- **Two originals replaced by one independent mixed seed.** For dropped i,j, take T to consist of nonzero pairs with intersection supported on {i}, {j} or {i,j}. For the added seed uv the affine readout must agree with multiplication wherever uv vanishes on T or on the axes. On each axis those zeros span the axis unless u and v restrict to the same nonzero form. In the exceptional case on one axis, u+v is nonzero on the other by independence. Both singleton classes project to rank 12 there, so both have points with u+v = 1. On these points the affine readout could take only zero or a single fixed nonzero value, contradicting distinct dᵢ and dⱼ. Hence the affine readout vanishes and both u and v must equal one everywhere on T.
- Enumerate 4,095² pairs in each layout. Solve the binary affine equations on T for each of 861 choices. Exactly 54 choices per layout allow two independent forms, unique up to exchange. They all depend on x XOR y, ruling out separated replacements. Each row in the evidence gives i, j and the two pairs of 12-bit masks. A three-to-one replacement must satisfy all three pair restrictions with the same forms. Of 11,480 triples the pair graph has 18 triangles, and **none** has the same two forms on its three edges. This excludes that normalized three-to-one model even with feedback.
- **Two disjoint pair replacements.** Combine the 54 survivors in all 1,269 disjoint ways per layout, covering 1,242 different four-element deletion sets. Reject if both mixed seeds vanish for a nonzero pair whose intersection is contained in the four deletions. On each axis the points where both mixed seeds vanish span all 12 bits in all 1,269 combinations, checked by binary elimination. The affine readout is therefore zero. This leaves 972 combinations per layout. This construction samples a restricted set of four-to-two rewrites. Two jointly chosen seeds need not each solve a separate pair.
- **Depth bound.** Restrict to axes and the singleton-intersection points for the deleted terms. Partition them by the one or two mixed seed values. In each part all seeds are constant. First-layer outputs are constant there. Second-layer products are affine there because each shifted product differs from its fixed seed by an affine function. Eliminate the input and constant columns from the augmented rows (x,y,1,xy) separately within each part. The combined residual output directions must come from gates at nonlinear depth at least three. Their rank is **two for every one of the 54 single replacements and four for every one of the 972 double replacements** in each layout. These gates count inside the 41 or 40 gate budget. The bound does not require four extra gates.

The next depth experiment should force both mixed seeds into a schedule with at least four late outputs spanning the measured residuals. Test one representative per layout first. Use full Boolean equivalence or all 2²⁴ input pairs for a functional witness. Check dirty-target XOR, uncomputation, phase and scratch separately on both native layouts. Only a measured net gain at full circuit width warrants a paired verification run.

## Follow-up on 13-12-2026 at 21-05-27

The [endpoint and depth challenge](dqi-challenge40-13-12-2026-20-21-02.md) subsequently excluded the eleven shortlisted lists and all 972 paired rewrites per layout through depth three. The [24-bit follow-up](dqi-field24-challenge-13-12-2026-21-05-27.md) confirms 428 disjoint 99-gate opportunities. Their shared one-layer template resists all edits of up to eight original products. Any saving must involve at least five products crossing its local blocks. At Q900, improving only these sites would require a uniform cost of at most 84 for one error or 81 for two. No improved circuit was emitted.
