# ANGLE writer state after the post-review implementation

**Review date:** 2026-12-10, Asia/Almaty (UTC+05:00).  
**Repository:** Execotryx/quantum.  
**Reviewed branch:** `codex/angle-research-foundation`.  
**Pinned checkout:** `bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf`.  
**Scientific implementation:** `ddac86856c92cf0560e6c03219800a93636920be`; the later commit dates README paragraphs.

## 1. Finding

**The project now has substantially better recovery, composition, and evidence machinery, but it still has no competitive ANGLE writer. The tested new writer does not use the resources that the new recovery machinery produces.**

The latest native comparison retains the banked reference writer at 12,485 charged gates in each direction. The selected560 portable composition costs 25,210 per direction. Its additional 560 encoding/decoding gates do not reduce its 24,570-gate writer body. Inspection of the actual gate tapes explains this exactly: the selected writer uses ten external prefix wires and none of its eight designated low-cache wires or its newly recovered word wire. [IMPLEMENTATION] [NATIVE] [WRITER]

This investigation adds three consequential findings:

1. **A writer-specific invariance argument:** with the address chart fixed, any injective endpoint word recoding leaves this prefix trie's charged cost unchanged when the same nonzero address support remains. More recovery search cannot reduce this unchanged prefix-trie writer body's charged count.
2. **A stronger conditional obstruction:** the exact legal projected ranks of the selected completed-table transitions are 1,024 per slot. They give a preparation-free combined floor of **2,560** for the retained eight-cache separated writer and its disjoint 640-gate encoding/routing overhead. The earlier 2,490 relaxation is no longer open for that exact composition.
3. **Constructive counterevidence to a broader impossibility claim:** a scratch-only paired-child lookup diagnostic reduces the affine-control traversal from 24,650 to **6,235**. A subsequent focused challenge demonstrated that the retained cheap recovery witnesses compose physically with an exact **232-gate encode/decode subtotal**. Both tested consumers still cost more with these maps than with their affine-only controls. The new maps also require new bounds: their completed-table preparation-free floor is **1,904 combined**, while the separately assumed full-creation model gives **2,614**. Neither portable construction is a native-qualified candidate.

The practical next objective is a writer whose emitted charged schedule responds to the available cache capacity or coefficient structure, evaluated together with its recovery maps. Increasing the current recovery search alone cannot resolve the identified bottleneck.

## 2. Scope and evidence discipline

The review used `research-investigator`, which selected strong inference and model-based reasoning to compare rival explanations. An independent emission audit examined the production builders and every archived writer stage. An evidence audit checked receipts, source manifests, all saved attempts, and exact pricing. The primary review applied external verification through source reads, independent arithmetic, and a separate legal-rank calculation. After the first report was drafted, the user requested a focused challenge of the 232 claim, explicitly adding bisociation and trisociation. That second investigator applied both methods alongside strong inference and model-based reasoning; its conclusions are integrated in Section 7. The pre-challenge draft remains in the audit.

The following were newly checked in this investigation:

- All 20 archived writer stages: original/completed tables, five members, affine control/selected560.
- Exact regeneration of each archived writer stage from its recovered output table.
- The actual scratch wires and low-cache use in each selected writer stage.
- All 41,813 retained search attempts: 853 first-policy attempts plus 40,960 compact-continuation attempts.
- Every compact mask's weight and position pattern.
- Exact symbolic properties of ten selected cheapest individual recovery witnesses.
- A new paired-child portable lookup on all 2,048 folded addresses in each of the 20 cases, including nonzero targets, repeat invocation, and product repayment.
- Legal projected ranks using independent row/column elimination and a separate direct-subset-sum calculation.
- Exact held budget, whole-task width, and the distinction between different companion tuples.
- Exact reconstruction of both 2,380 × 75 angle-word arrays, matching their retained SHA-256 identities.
- Ten cheap physical recovery maps, twenty complete portable member tapes, both endpoints at all 2,380 physical addresses, and four complete forward/return family replays.
- A fresh legal-rank calculation for the 232 maps and an independent review of their composition proof.

**No native simulator or new search campaign was run here.** Native pass and chemistry-cost statements below are retained primary receipts from the implementation, checked for consistency. The exact B128 NPZ containers, serialized native members, and registered backend were not available as executable native inputs in this review checkout. The focused challenge recovered the exact angle-word arrays, but not the complete factorization assets or NPZ containers. Portable algebra and emitted-gate replay do not replace native serialization and phase checks. The repository was not changed by this investigation, and a final live GitHub read confirmed the same branch tip.

## 3. Current costs and the actual budget

Here, one traversal is the sum of all five ANGLE members in one direction. Combined charge means forward plus return. These are charged Toffoli-like counts under the project's objective; CX and X counts are tracked separately.

| Construction | Member width | One traversal | Combined | Evidence |
| --- | ---: | ---: | ---: | --- |
| Original padded B128 banked reference | 125 | 12,485 | 24,970 | Latest native reference receipts |
| Completed B128 banked reference | 125 | 12,485 | 24,970 | Latest native reference receipts |
| Routed affine prefix-trie control | 124 | 24,650 | 49,300 | Current portable packages; historical original-table native pass |
| Selected560 plus the same prefix trie | 128 | 25,210 | 50,420 | Current portable composition; no native candidate qualification |
| New paired-child diagnostic, affine control | 124 | 6,235 | 12,470 | New portable lookup substitution; no native run |
| New paired-child diagnostic, selected560 | 128 | 6,795 | 13,590 | New portable lookup substitution; no native run |
| Newly composed 232 maps plus prefix trie | 128 | 24,882 | 49,764 | New complete portable family replay; no native run |
| Newly composed 232 maps plus paired-child diagnostic | 128 | 6,467 | 12,934 | New complete portable family replay; no native run |

The latest original/completed native lanes each report 152,320 address-shots, whole-task width 478, and chemistry cost **722,966,705.0111159**. Their decoded residuals, gap, and effective normalization agree. Completion changes the table and member hashes but yields **zero measured native cost improvement**. These are native reference results, with source and promotion eligibility still false. [NATIVE]

The earlier routed affine control was already tested natively on the original table. It would be incorrect to describe that architecture as never natively checked. The new selected560 candidate and the new diagnostic remain outside native qualification. [HISTORICAL_NATIVE]

The exact held allowance is:

\[
T_f+T_r\le
\frac{582742458555921292389229649440140519200791684070552548}
{233029415298307618550116011457479067038719762966125}
=2500.724888357703710041\ldots.
\]

It is a combined allowance. The equal integer allocation is 1,250 in each direction; 1,251 plus 1,249 also passes. The optional five-percent cost-product reserve gives an equal integer allocation of 1,014, and remains a separate condition. [BUDGET]

Relative to this allowance:

- The native banked reference is **9.9851 times** the allowed ANGLE sum and needs approximately **89.985%** less ANGLE charge if the held tuple and shape remain fixed.
- The selected560 prefix composition is **20.1622 times** the allowance.
- Even the new paired-child affine diagnostic remains **4.9866 times** the allowance.

The held chemistry ceiling is approximately **213,637,746.8543**. This is an exact-model development comparison using the measured Q37/DQI companions, not source qualification or a complete portfolio certificate. Historical family receipts contain a different companion tuple; their embedded projections must not be mixed with this one. [BUDGET] [NATIVE]

Increasing a member from 125 to 128 wires does not increase the held whole-task width. The official model uses 190 persistent wires plus the maximum temporary requirement. Inner PREPARE requires 288 temporary wires, while ANGLE changes from eight to eleven; therefore the whole-task width remains `190 + max(90, 288, 11) = 478`. This removes a possible width-accounting objection to the comparison. [CONTRACT] [OFFICIAL]

## 4. Why the new resources do not help the current writer

### 4.1 The eight low caches are allocated but unused

`EightCacheLayout` defines fourteen high-cache and eight low-cache positions. `emit_mapped_slot` supplies the concatenation of those positions to `emit_reference_xor`. The latter has an eleven-bit address and needs only ten prefix targets: it indexes `work[0:10]`.

In selected mode those entries are external wires **q117 through q126**. Every selected writer tape confirms:

- Zero uses of the eight designated low-cache wires.
- Zero uses of the newly recovered word wire q51.
- No use of the additional recovered word positions as prefix scratch.

The affine control already has enough scratch: seven external wires plus three preexisting affine-clean word wires. The selected path pays for more recovered workspace without changing the mechanism that writes the words. [LAYOUT] [WRITER]

The common slot-0 maps show the same separation between algebraic progress and economic progress:

| Slot-0 lane | Additional recovered coordinates | Writer-body charge | Complete slot charge | Increase over 4,930 control |
| --- | ---: | ---: | ---: | ---: |
| Original | 2 | 4,914 | 4,978 | 48 |
| Completed | 3 | 4,914 | 5,002 | 72 |

The maps and their inverses were checked on both endpoint families. The additional coordinates are meaningful; the present writer does not consume them. These are slot-0 results, not two or three extra leases established for every slot. With the same resident-high allocation they could support different slot-0 capacities, which would need their own theorem and writer accounting. [COMMON_ORIGINAL] [COMMON_COMPLETED]

### 4.2 Charged cost depends on nonzero address support

Every current writer table has exactly 1,228 nonzero folded deltas at addresses 0 through 1,227. Its prefix counts at depths zero through eleven are:

`1, 2, 3, 5, 10, 20, 39, 77, 154, 307, 614, 1228`.

The emitter constructs and unconstructs each supported non-root prefix using CCX. The writer-body count is consequently

\[
2(3+5+10+20+39+77+154+307+614+1228)=4914.
\]

Five members contribute 24,570. Routing contributes another 80, giving 24,650. Selected encode/decode contributes 560, giving 25,210. This matches the complete event ledgers exactly. [WRITER] [SELECTED]

### 4.3 A limited invariance theorem

At a fixed address, let the two legal endpoint words be \(L\) and \(R\), and let \(E_a\) be an injective word recoding. Then

\[
L\ne R\quad\Longleftrightarrow\quad E_a(L)\ne E_a(R).
\]

Removing coordinates known to be zero at both encoded endpoints preserves that inequality. Thus an injective fixed-address recoding cannot remove a formerly nonzero delta row. Since this emitter's charged cost depends only on the nonzero support and its fixed address chart, such a recoding cannot lower its charged count.

This is a statement about **this prefix writer and fixed chart**. Address recoding, different product scheduling, coded caches, word-controlled operations, and fused maps can fall outside it. It is not a general lower bound on ANGLE.

The selected maps do save 3,054 writer fanout CX gates across the five members, but their map overhead raises the complete CX count by 33,742 in the original lane and 33,658 in the completed lane. Even an uncharged-gate benefit should therefore be assessed over the entire composition.

## 5. A better lookup baseline already follows from existing native code

The native banked reference uses a different schedule from the portable prefix trie. Its 2,497 charged gates per member consist of 133 high-bank selector creations and 2,364 low-tree products. The production builder reproduced those counts with a recording backend. Its charged schedule is independent of output data. [BANKED]

Within a binary branch, the native pattern computes the zero-child flag, visits that child, toggles the flag with CX from its parent to obtain the one-child flag, visits that child, and erases the temporary AND with its live factors. This shares work between siblings and uses measurement-assisted cleanup instead of a second charged CCX.

A scratch-only diagnostic applied this pattern to the actual folded writer tables. It needs **1,231 charged products per member**, down from 4,914. The complete affine-control accounting becomes:

\[
5\cdot1231+80=6235
\]

per traversal. Including selected560 gives 6,795.

For all twenty archived variants, the diagnostic matched the archived writer on all 2,048 folded addresses, restored addresses and scratch, matched nonzero address-dependent targets, and restored the targets on the second invocation of the same program. INIT_AND targets were clean and every DEL_AND saw the exact live product. Word wires are only CX targets, so equality extends algebraically to arbitrary initial word values.

This is a concrete improvement over the current portable consumer, and a useful test control for future synthesis. **It is not a competitive writer:** 12,470 combined still exceeds the allowance by almost a factor of five. It also remains a portable diagnostic: native serialization, measurement-phase behavior, complete family qualification, and portfolio verification have not been performed for it.

## 6. New actual-table ranks strengthen the selected560 obstruction

### 6.1 Why the raw 1,140/1,131 screen ranks are insufficient

`transition_ranks` fills absent folded addresses with zero and uses all 32 high rows. Those values are useful properties of the emitted extension, but unconstrained off-domain values cannot establish a lower bound on every legal-domain implementation. The new bound uses only coefficients determined by legal inputs. [SELECTED] [PADDING]

Split the folded address into six low and five high bits. High banks 0 through 18 are complete; bank 19 contains low addresses 0 through 11. For each low monomial with degree at least two:

1. Compute its low-variable coefficient separately in each legal high bank.
2. XOR the bank-zero coefficient from the other coefficients, allowing a pure-low correction for free.
3. Include high banks 1 through 18.
4. Include partial high bank 19 only for masks below 12, whose required subsets are all legal.

No unknown address value enters these matrices. Arbitrarily replacing all off-domain values leaves the result unchanged.

### 6.2 Exact ranks for all five members

Every slot has the following rank distribution, for both the affine control and selected recoding:

| Table | Distribution among 57 nonlinear low coefficients | Exact sum |
| --- | --- | ---: |
| Original | 7 × 19 + 50 × 18 | 1,033 |
| Completed | 7 × 19 + 49 × 18 + 9 | 1,024 |

The selected projection loses **no actual rank** in these matrices. The earlier generic 967 floor allowed a worst-case loss of one in each of the 57 matrices: `1024 - 57 = 967`. The actual transition tables allow a sharper calculation.

The investigator checked row rank against transposed column rank. The primary review independently recomputed all twenty cases using direct subset sums and separate integer GF(2) elimination. Per-mask ranks and independent-row certificates are included in the audit.

### 6.3 The updated conditional floor

Retain the earlier theorem's exact premises: separated natural low-cache contents, at most eight live low caches, fixed output direction per counted mixed event, the same table/frame/chart, compatible unconditional/static-to-mean accounting, and a **disjoint 640** charge for selected560 and routing.

Each mixed event contributes at most eight incidences to the rank sum. Therefore, for the completed table,

\[
M_k\ge\lceil1024/8\rceil=128,
\qquad
T_{\mathrm{one\ direction}}\ge640+5\cdot128=1280,
\]

and

\[
T_f+T_r\ge2560>2500.7248883577037\ldots.
\]

The excess is **59.27511164229629…** even if all cache preparation is free. The original-table equivalent is 2,580 combined.

| Completed-table low capacity | Preparation-free floor, one traversal | Combined floor |
| --- | ---: | ---: |
| 6 | 1,495 | 2,990 |
| 7 | 1,375 | 2,750 |
| 8 | 1,280 | 2,560 |

This supersedes the earlier 2,490 preparation-free relaxation **for the fixed selected560 composition and stated grammar**. It is not an achieved circuit cost or a general impossibility result. The argument does not require charging first cache creation, so the earlier dispute about inferring preparation counts from cleanup alone does not affect this particular strengthening.

A cheaper encoding, different common map or capacity, different chart, coded caches, word-controlled products, or fused encoding/writer events must be repriced on its own terms. The 640 surcharge cannot be retained as a disjoint charge after a construction validly fuses those events.

## 7. Recovery search succeeded, but its current policy is economically incomplete

The canonical quadratic compiler, common recovery checks, and production cost consistency are genuine improvements. The sixteen-expanded-product fixture compiles to one CCX plus twelve CX through the admission path. Actual-table search now finds valid slot-0 relations, where earlier campaigns admitted none. [IMPLEMENTATION] [QUADRATIC]

However, all ten compact searches stop at their 4,096-attempt cap. Decoding all 40,960 attempts shows exactly 2,048 singleton masks and 2,048 pairs per slot. Every pair uses adjacent positions in the ordered ambient basis. No nonadjacent pairs or masks of weight three or higher are reached. All five admitted 12-CCX corrections are singleton masks, split two original and three completed, all in slot 0. [SEARCH]

The claimed spread across 4,096 basis positions is a valid coordinate-coverage statement. It is not broad combination exploration, saturation, or proof that other cheap relations are absent.

### 7.1 The 12-CCX cutoff rejects cheaper alternatives to selected560

The cheapest retained individual correction costs in both lanes are the following. These are minima among saved attempts, not proven global minima over all relations or writer compositions:

\[
[12,26,26,26,26].
\]

The four 26-CCX entries are classified `over_charge`, not `no_global_word_recovery`. The 12-CCX admission policy rejects them. Independent symbolic checks verified the selected ten witnesses' mask/polynomial correspondence, word-only unit derivative, target exclusion, exact factored polynomial expansion, restored controls, and matching gate counts.

The initially proposed encode/decode subtotal was:

\[
2(12+26+26+26+26)=232,
\]

versus 560 for the saved selected shear. The difference is 328 charged gates per traversal. The fresh focused challenge now establishes that subtotal in complete portable physical compositions; it is no longer merely the sum of individually checked candidates.

The probe reconstructed both complete 2,380 × 75 angle-word arrays from the archived control deltas, inverted the saved affine frame, and accumulated the packets from zero. Both arrays match the committed table identities exactly. It then loaded each witness's affine reduction, emitted the production `FramedRecovery`, and constructed an equivalent full-coordinate `CommonRecovery` map. This checked the quotient lift and direction recoding directly. [TABLE] [FOCUSED_PROBE]

The investigator found an exact reason this composition step matters. For the relation `x XOR (y AND z) = 0`, a one-CCX correction maps endpoint words 0 and 7 to 0 and 6, with x as the low bit. Reusing the old delta 7 then decoding returns the wrong word 6; the newly derived delta 6 returns the required word 7. The actual probe regenerated all ten encoded transition tables and avoided this failure. [FOCUSED_REVIEW]

Each map exposes ten affine-clean coordinates plus one additional coordinate. An explicit partition gives 94 active word wires, eleven folded address wires, the retained raw-child wire, fourteen high-cache positions and eight low-cache positions within 128 wires. Different members may recover different targets because each member restores its raw words before handing off to the next.

The same emitted member exchanges both endpoint families at all 2,380 physical addresses, restores selection, preserves the raw child, and clears temporary and leased coordinates before inverse recovery. Both writers and both table lanes also passed a complete five-member forward traversal followed by the same members in reverse, restoring zero words and clean scratch. An independent source/receipt review found no unclosed functional gap in that portable proof. The 232 subtotal is **per traversal**, including encode and decode; forward plus return pays 464. [FOCUSED_PROBE]

Actual complete costs are:

| Consumer | Affine-only control | With selected560 | With the 232 maps |
| --- | ---: | ---: | ---: |
| Current prefix trie | 24,650 | 25,210 | **24,882** |
| Paired-child diagnostic | 6,235 | 6,795 | **6,467** |

These are per-traversal costs in either table lane. In particular,

\[
5\cdot4914+80+232=24882
\]

per traversal, or **49,764 combined**. The paired-child composition gives **12,934 combined**. Both exceed the held allowance; both remain exactly 232 per traversal more expensive than their corresponding affine-only controls. The 328 saving versus selected560 is valid, but neither consumer turns the extra recovered coordinate into fewer charged writer gates.

The saving does not hide extra charged direction changes, affine transformations, parity preparation, or cleanup. Those operations were included in the emitted tapes. The equivalent CommonRecovery wrappers also use fewer CX gates than selected560: 40,426 versus 42,076 in the original lane and 40,176 versus 41,992 in the completed lane, including encoding and decoding across the five members. Direct FramedRecovery synthesis has different CX counts, so its count must not be substituted for the CommonRecovery schedule used in these compositions. [FOCUSED_PROBE]

The portable result does not establish native measurement-phase behavior, native serialization, full factorization qualification, or portfolio acceptance. The old 26-CCX entries also retain their historical `over_charge` status under the 12-CCX search policy. This new bounded audit does not retroactively admit them under that registration.

### 7.2 Cheaper encoding changes which lower-bound conclusions survive

The focused investigator recomputed the legal projected ranks from the new encoded tables: all five original slots remain at **1,033**, and all five completed slots remain at **1,024**. Therefore, the appropriate disjoint encoding/routing subtotal is now `232 + 80 = 312`, not 640. With eight natural low caches, the preparation-free completed-table bound becomes

\[
2\left(312+5\left\lceil\frac{1024}{8}\right\rceil\right)=1904.
\]

The broader preparation-free exclusion no longer follows. The stronger preparation models must be stated separately:

| Additional preparation premise, eight-cache grammar | Original combined floor | Completed combined floor | Comparison with 2,500.724888… |
| --- | ---: | ---: | --- |
| All preparation granted free | 1,924 | **1,904** | Does not exclude |
| Separately require 57 low first creations per member | 2,494 | **2,474** | Does not exclude |
| Separately require those 57 low and 14 high first creations per member | 2,634 | **2,614** | Excludes this stricter model |

All rows retain the fixed new maps, low-six/high-five chart, natural low-cache incidence, fixed output directions, capacity eight, compatible static-to-mean accounting and disjoint 312 overhead. **Clean member boundaries alone do not prove that 57 and 14 creations are necessary.** They prevent private scratch from silently persisting across members; the creation counts require their separate grammar and necessity premises. [PREVIOUS] [FOCUSED_REVIEW]

The 2,474 and 2,494 figures are lower bounds, not exhibited circuits. Their small differences from the allowance do not mean that only 27 or 7 gates remain to implement. Conversely, the 2,560 bound in Section 6 remains valid for selected560, but cannot rule out these cheaper maps. The focused challenge changes the scope of the impossibility claim without making either tested writer competitive.

### 7.3 What bisociation and trisociation changed

**Bisociation: algebraic recovery and lookup topology.** The algebraic frame concerns invertible word coordinates and clean leases; the lookup frame concerns nonzero address leaves and the prefix products needed to reach them. Their intersection is nonzero transition support: unequal endpoint words remain unequal under an injective map, including after removal of shared zero coordinates. This predicts the unchanged 1,228 leaves and unchanged charged prefix topology observed in both tested consumers. A writer that changes the address chart, shares output expressions, or uses the new lease to change its charged schedule falls outside this limited invariance claim and provides the next discriminating test.

**Bisociation: local search admission and complete-composition selection.** The search policy asks whether a correction costs at most twelve; the engineering objective asks whether the complete resulting member is cheaper and within budget. The retained 26-gate maps fail the first question yet improve the selected560 composition. They also lose to affine-only controls. The design consequence is to retain candidates by complete emitted cost and resource use, with the local cutoff treated as a bounded search policy rather than an economic rejection proof.

**Trisociation: algebra, physical lifetime, and whole-family accounting.** All three contributions are necessary. Algebra supplies the reversible unit-derivative correction. Physical mapping supplies valid wire ownership, common endpoint support and repayment before inverse recovery. Family accounting supplies both map applications, routing, writer charge and the two-direction budget. Removing algebra permits invalid witnesses; removing physical composition permits incompatible or dirty leases; removing accounting confuses 232 with a complete writer price. Combining all three produced a checkable result: 232 is physically composed, the existing consumers remain over budget, and lower bounds must follow the actual maps and preparation premises. [FOCUSED_REVIEW] [FOCUSED_PROBE]

The investigator's strong-inference test distinguished four explanations: an arithmetic-only saving, valid but incompatible maps, a valid portable composition, and an undercharged or invalid witness. Physical replay supports the valid-portable-composition explanation for the examined witnesses. It does not settle native qualification or the existence of a different writer that meets the target.

### 7.4 One compression statistic does not dominate the others

Each original folded delta table has 1,219 distinct nonzero output vectors among 1,228 rows, with maximum multiplicity two. Each completed table has 1,228 distinct vectors. Completion improves the low-coefficient rank statistic but removes nine duplicate-output opportunities.

This does not prove completion is globally worse. It shows why rank reduction, available workspace, repeated outputs, and emitted cost must be compared together. The current writer ignores repeated outputs and therefore benefits from neither version's particular structure.

## 8. Remaining evidence and implementation weaknesses

The latest reports generally distinguish implementation completion from scientific success correctly. The OpenSpec contains 57 checked tasks and ten open tasks. It allows a scoped negative screen as a completed investigation step, while leaving native candidate composition/admission, clean builds, portfolio qualification, and the follow-on PR/branch workflow open. [TASKS]

Two smaller engineering issues remain relevant to reliable future writer experiments:

**Cumulative recording limit.** The compact original and completed outputs are 67,320,834 and 67,500,207 bytes. They exceed the registered 64 MiB by 211,970 and 391,343 bytes respectively. Per-slot recording limits were respected, and the report discloses the overruns, but the parent cumulative cap was not enforced. This does not invalidate the retained witnesses; it means the resource policy is not fully implemented as a stop condition. [IMPLEMENTATION]

**Standalone selected560 source closure.** The compact execution registration binds 321 source files. The standalone selected-screen registration binds thirteen and does not include every imported source that supplies executed constants, including `chem_b128_endpoint_controls.py`, `chem_b126_paired_channels.py`, and `chem_b126_fold_address.py`. This was established by source inspection, not a mutation-tested exploit. The actual archived run's costs remain supported by its tapes; future reuse should bind the complete execution closure or its parent registration. [SELECTED]

Current scratch checks also resolve an earlier ambiguity: the per-member interface restores private scratch and complete packet words at every boundary. A globally clean persistent-cache example does not authorize private caches to remain live across those boundaries. An alternative that uses legal word information or changes the interface belongs to a different implementation model and needs its own validation. [WRITER] [BANKED] [PREVIOUS]

## 9. Recommended next discriminating work

### First: make the writer consume the structure being optimized

Use a backend whose emitted charged count responds to the allocated workspace or coefficient representation. The paired-child diagnostic supplies a much stronger lookup control than the current reversible-prefix implementation. It should be ported and natively checked as a control, with no expectation that it alone reaches the target.

For the research writer, test an explicit changed mechanism: coded low-cache contents, mixed word/address products, a different address/word decomposition, or fusion of recovery with writing. State which maps, cache grammar and preparation premises apply. The 232 maps already change the overhead premise of the 2,560 obstruction; the stronger 2,614 result requires its additional creation premises. A different label or a larger list of clean wires supplies no measured writer improvement.

### Second: rank complete compositions

Compare affine-only, selected560, the newly composed 232 maps, and the verified multi-coordinate slot-0 maps under the same writer and exact budget. For each, record actual used cache wires, full preparation and repayment events, the same member at both visits, and full directional cost. Native qualification must additionally bind the serialized member. A recovery should be retained for its measured effect on that composition, with its standalone charge serving as one measured component.

The first experiment should answer: **does the new writer's charge change when it receives additional useful clean coordinates or a lower-rank coefficient table?** If not, further recovery search is still aimed at a consumer that cannot benefit.

### Third: widen search deliberately only after defining the consumer

Use separate preregistered coverage for nonadjacent pairs, selected higher-weight masks, and alternative basis orderings. Report masks, quotient classes, directions, and whole-writer outcomes separately. A larger cap on the current ordered policy should not be described as generic search breadth.

### Finally: qualify only a genuinely admitted family

After a complete emitted family fits the held budget and interface, run the largest-member serialization check, same-member paired endpoints, native phase and scratch verification, exact resource reconciliation, companion source qualification, two independent clean builds, and the existing metric/confirmation workflow. Those gates remain necessary; the new algebraic and portable findings do not close them.

## 10. Reproduction package

The accompanying audit contains the initial independent reports, the focused investigator and composition reports, exact derived delta tables, rank certificates, decoded search summaries, selected cheapest witness records, twenty new complete member tapes, budget calculations, and scripts. It identifies the pinned repository as the source for committed input archives and ledgers instead of duplicating those repository files.

Key artifacts:

- `emission/audit_writer.py` and `writer-emission-results.json`: archived-tape reconstruction, actual scratch use, native builder count, and paired-child portable diagnostic.
- `emission/all-writer-deltas.json`: exact derived writer truth tables for all twenty cases.
- `investigator/check_writer_rank_and_search.py` and `rank-and-search-results.json`: legal coefficient ranks, independent elimination, off-domain invariance, and mask distributions.
- `root/check_projected_ranks.py` and `projected-rank-check.json`: separate direct-subset rank calculation and scoped floor arithmetic.
- `evidence/audit_evidence.py` and `evidence-audit.json`: input hashes, all search counts, native/portable distinctions, pricing, and source-closure findings.
- `evidence/extract_cheapest.py` and `cheapest-witnesses.json`: ten retained low-cost witnesses and symbolic checks.
- `root/budget-replay.json`: exact budget, cost ratios, and modeled chemistry values.
- `focused-232/composition/probe_232.py` and `composition-232-results.json`: exact angle-array recovery, physical maps, leases, all endpoint checks and complete forward/return family replays.
- `focused-232/composition/encoded-232-deltas.json`: regenerated transition tables for the new maps.
- `focused-232/investigator/audit_232.py` and `audit-232-results.json`: independent wrapper emission, off-endpoint affine-chart checks, the changed-delta counterexample and fresh conditional rank bounds.
- `focused-232/investigator/research-investigator-232-report.md`: explicit hypotheses, bisociation/trisociation applications and final adjudication.

The composition probe was made relocatable after its successful run. `probe-execution-provenance.json` identifies that path/provenance-only change, preserves the original result identity and labels repository source hashes as post-run sidecar metadata. The successful receipt has not been rewritten to imply that it originally bound those extra fields.

The scripts are bounded review tools. Use the pinned checkout and its documented dependencies; consult the audit README for path configuration. No script result should be promoted to native evidence without the corresponding native run.

## Sources

[FOCUSED_PROBE]: focused-232/composition/composition-232-report.md
[FOCUSED_REVIEW]: focused-232/investigator/research-investigator-232-report.md
[TABLE]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-execution-20261210/post-review-table-final.json
[IMPLEMENTATION]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/angle-research/post-review-implementation-10-12-2026-19-31-00.md
[NATIVE]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-execution-20261210/post-review-native-comparison.json
[OFFICIAL]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-execution-20261210/native-original/official-verification.json
[BUDGET]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-execution-20261210/post-review-budget-initial.json
[WRITER]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/tools/chem_angle_router_workspace.py
[LAYOUT]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/endpoint_composition.py
[BANKED]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/loaders.py
[SELECTED]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/tools/chem_angle_selected_screen.py
[QUADRATIC]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/quadratic_compiler.py
[SEARCH]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/recovery_search.py
[PADDING]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/padding_completion.py
[COMMON_ORIGINAL]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-execution-20261210/common-slot0/original.json
[COMMON_COMPLETED]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-execution-20261210/common-slot0/completed.json
[CONTRACT]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/contracts/contract.json
[HISTORICAL_NATIVE]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/angle-research/native-frame-closeout-10-12-2026-14-59-18.md
[PREVIOUS]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/docs/evidence/angle-post-review-20261210/final-synthesis.md
[TASKS]: https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/openspec/changes/implement-angle-post-review-findings/tasks.md
