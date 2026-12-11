# ANGLE completion and selector experiment review

**Review date:** 12 December 2026, Asia/Qyzylorda (UTC+5).\
**Repository:** <https://github.com/Execotryx/quantum>.\
**Scope:** Read-only review of the experiment branches, retained circuits, comparison, and follow-up diagnostics. No repository files were changed, committed, pushed, or merged.

## 1. Main finding

The requested branches exist, and the retained results reproduce. **Alternate completion plus positive Davio, cell D, is the best of the four matched pilot bodies at 2,432 charged gates per visit.** It remains above the necessary 810 slot-zero gate. Its completed-lane robustness run independently reaches the same charge with a different table and circuit. The relative-selector branch establishes four valid alternative selector components costing 13 charged CCX each; it has not produced a complete endpoint writer.

The most useful new conclusion from this review is structural. All four pilot circuits pay 2,026 gates for the same lower-prefix computations and their cleanup. Improvements confined to the high-bit guards cannot remove that obstruction under this compiler. The selector result changes the available interface, but its remaining payload transformation must be synthesized and priced before it can count as a writer improvement.

Sources: [committed comparison](https://github.com/Execotryx/quantum/blob/302b1de151b82ec62019d38d2eac45533a17d45f/docs/evidence/angle-completion-factorial-20261211/comparison/comparison.json), [robustness receipt](https://github.com/Execotryx/quantum/blob/8de09e0a7c31222d039c9bd6566183aabf45c25d/docs/evidence/angle-completion-factorial-20261211/robustness/final.json), and [selector receipt](https://github.com/Execotryx/quantum/blob/3937d19cace2694b15ea8e8f8ff9ca8817378f1e/docs/evidence/angle-relative-selector-20261211/final.json). New derivations and counterexamples are identified separately below.

## 2. Branch and merge state

The live GitHub branch list and pull-request metadata were checked, together with current remote Git refs. Stale local remote-tracking refs were not used as evidence that a branch still exists.

| Work | Branch | Reviewed head | State |
| --- | --- | --- | --- |
| Shared scaffold | `main` | `867d731ea893f36a9575d066fcc8295bdcc8c127` | Merged through [PR #8](https://github.com/Execotryx/quantum/pull/8) |
| A: zero / Shannon | `codex/angle-completion-a-zero-shannon` | `b66a1422983a97ae3613da5dde86549fb3002a13` | [PR #9](https://github.com/Execotryx/quantum/pull/9), open draft |
| B: alternate / Shannon | `codex/angle-completion-b-alternate-shannon` | `cdc7db7c3a3e2dc63fb45440a07b49230ba36ccc` | [PR #10](https://github.com/Execotryx/quantum/pull/10), open draft |
| C: zero / Davio | `codex/angle-completion-c-zero-davio` | `466c10ae48afc98caa03983ef122d81f600cd41a` | [PR #11](https://github.com/Execotryx/quantum/pull/11), open draft |
| D: alternate / Davio | `codex/angle-completion-d-alternate-davio` | `6d67a14d18d44734e69cee73855daa812c529720` | [PR #12](https://github.com/Execotryx/quantum/pull/12), open draft |
| Comparison | `codex/angle-completion-comparison` | `302b1de151b82ec62019d38d2eac45533a17d45f` | [PR #13](https://github.com/Execotryx/quantum/pull/13), open draft |
| Completed-lane robustness | `codex/angle-completion-robustness` | `8de09e0a7c31222d039c9bd6566183aabf45c25d` | [PR #14](https://github.com/Execotryx/quantum/pull/14), open draft |
| Relative selector | `codex/angle-relative-selector` | `3937d19cace2694b15ea8e8f8ff9ca8817378f1e` | [PR #15](https://github.com/Execotryx/quantum/pull/15), open draft |

The four primary evidence heads and robustness head are direct children of the frozen scaffold. They add their evidence and documentation without changing the shared compiler, scheduler, fixture definitions, or prices. The selector implementation has its own execution source, `3eb5ddc01450d9abb0c683a1f2ffe5ea6798c87f`, followed by its evidence commit.

There is no current `codex/angle-completion-family` or `codex/angle-completion-base` branch. Family expansion failed its entry gate, while BASE remains deferred at admission. Their absence is consistent with the experimental contract. Main contains the shared scaffold, not the seven draft result PRs. Exact API snapshots are retained in `root/remote-snapshot.json` in the audit archive.

## 3. The four-cell comparison is valid within its registered scope

| Cell | Frozen completion | Initial factorization | Complete body charge | AND computations | Cleanup CCX | Recomputation | Peak clean work |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | Zero | Shannon | **6,118** | 3,059 | 3,059 | 0 | 11 |
| B | Alternate | Shannon | **6,118** | 3,059 | 3,059 | 0 | 11 |
| C | Zero | Positive Davio | **4,072** | 2,036 | 2,036 | 0 | 10 |
| D | Alternate | Positive Davio | **2,432** | 1,216 | 1,216 | 0 | 9 |

These are complete, uncensored `complete_over_budget` observations. None is a timeout, paid prefix, incomplete cleanup, or estimated cost. The fixed wrapper adds 16 charged operations per visit, making the corresponding complete member prices 6,134, 6,134, 4,088, and 2,448.

The exact contrasts are:

\[
B-A=0,\qquad D-C=-1640,\qquad (D-C)-(B-A)=-1640.
\]

Thus alternate completion saves **40.28%** relative to zero completion within the positive-Davio pair. It produces no charged saving within the Shannon pair. This supports a completion/factoring interaction for this specific backend. It does not show that either factorization is generally optimal.

All four canonical graph identities and tapes differ. A and B have equal charged prices but different CX counts and different graph/tape bytes; this is a price tie, not graph confluence. A/C bind the same zero-completion table; B/D bind the same alternate table. The completions agree at all 1,228 legal addresses and differ at all 820 off-support addresses.

Every cell passed both the repository's checkers and an independent bit-sliced interpreter over all **2,048** frozen table rows. The arbitrary-dirty-output claim is compositional: output wires never control body gates, the body XOR depends only on address and restored work, and all work clears. This proves the claimed XOR for every 95-bit starting output word without pretending to enumerate all such words.

The actual saved full member, including its fixed wrappers, was also replayed over both endpoints at every one of **2,380 physical addresses**, totaling **4,760 endpoint cases** per cell. These replays checked aliases, raw child q7, addresses, public cleanup boundaries, and all 128 final wires. The work bound is 21; all five retained schedules use fewer work wires.

Source: [dated comparison report](https://github.com/Execotryx/quantum/blob/302b1de151b82ec62019d38d2eac45533a17d45f/docs/angle-research/completion-factorial-results-11-12-2026-23-01-56.md). Independent evidence is in `cells/observations.json` and `comparison/replay-observations.json` in the audit archive.

### Completed-lane robustness

The comparison decision was already frozen in commit `e076f826a58eb5774638497bd992d0eb9407b297` before the robustness evidence. Its SHA-256 remains `93b20a1187a65f8f866394d6363c894ce196091fa9036d749e4c4ecd8d31d909`.

The completed lane uses its own table, canonical graph, body, and member tape. All differ from original-lane D. It independently verifies 2,432 body charge, 9 live clean work wires, 2,048 full-table rows, and all 4,760 physical endpoint cases. Equal cost therefore does not arise from reusing the original lane's emitted circuit. It is also not a second primary factorial sample; the primary comparison remains original-lane only.

Source: [robustness report](https://github.com/Execotryx/quantum/blob/8de09e0a7c31222d039c9bd6566183aabf45c25d/docs/angle-research/completion-robustness-11-12-2026-23-06-13.md).

## 4. D does not satisfy the family allowance

The **2,432** figure is the body charge **per visit**. The unchanged symmetric family ledger is

\[
F=160+2\sum_{i=0}^{4}B_i,
\]

with the exact held allowance

\[
\frac{582742458555921292389229649440140519200791684070552548}
{233029415298307618550116011457479067038719762966125}
=2500.7248883577035\ldots.
\]

Integer body costs require \(\sum_iB_i\le1170\). Reserving the checked 90-charge lower bound for each of the four later bodies leaves the necessary \(B_0\le810\) gate. D exceeds it by **1,622**. Even granting every later body exactly its floor,

\[
F\ge160+2(2432+4\cdot90)=\boxed{5744}.
\]

This is a necessary family floor **conditional on including this body and retaining these wrappers, symmetric visits, and later-member premises**. It is not a measured complete family and is not a lower bound for every endpoint implementation.

D is also numerically 1,203 above the earlier retained 1,229-charge endpoint-cache body. That older construction uses a different primitive/repayment and endpoint contract, so it is not another matched factorial treatment. Nevertheless, calling D the new overall cheapest writer would be misleading. D is the winner of this particular complete static-body pilot.

Sources: [family contract](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/openspec/changes/compare-angle-completion-results/design.md) and [earlier endpoint-cache checkpoint](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/docs/angle-research/endpoint-cache-checkpoint-11-12-2026-03-40-38.md). Arithmetic was independently recomputed in `root/backend-scope.json`.

## 5. New structural diagnosis: lower-prefix materialization dominates

The shared implementation is an in-tree guarded-monomial-prefix XAG compiler. It expands the low/high cofactors into ANF, builds lower monomials through a fixed highest-bit-removal prefix rule, distributes high-bit guards onto lower monomials, and shares exact repeated products. The scheduler explicitly admits that guarded-prefix grammar. It does not search arbitrary products of XOR forms, general nonlinear bases, or unrestricted XAG resubstitutions.

The actual decomposition of the paid tapes is:

| Cell | Lower products: create | Guarded roots: create | Lower products: clear | Guarded roots: clear | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A / B | 1,013 | 2,046 | 1,013 | 2,046 | 6,118 |
| C | 1,013 | 1,023 | 1,013 | 1,023 | 4,072 |
| D | 1,013 | 203 | 1,013 | 203 | 2,432 |

D's saving is exactly **820 fewer guarded products**, each avoiding one creation and one cleanup: \(820\times2=1640\). The common lower subtotal remains **2,026**, already above 810 before any guarded root is paid.

The first 1,024 addresses all belong to the legal support and comprise the fixed low cofactor. Changing values only outside the legal support cannot change that low cofactor under the same split and address order. In the original lane, every one of the \(2^{10}-10-1=1013\) nonlinear monomial coefficients is nonzero. The completed lane has 1,012 directly nonzero nonlinear coefficients, but its required prefix closure still contains all 1,013 nodes: mask 127 is absent directly and required as an intermediate prefix. This distinction was checked explicitly; equal node counts do not imply identical coefficient vectors.

Two bounded conclusions follow:

1. **Extra workspace alone has no present recomputation penalty to remove.** Every retained canonical AND is computed once and cleared once. More time or spare wires without a changed representation cannot explain away the 2,026 lower subtotal.
2. **Even free cleanup cannot rescue D's unchanged materialized graph.** Its 1,216 creation events already exceed 810. Giving D's body cleanup zero price while retaining the fixed wrappers and later-member floors would still leave the conditional family floor \(160+2(1216+360)=3312\). This is an intentionally generous counterfactual, not an available native lowering and not a universal circuit bound.

The initial graph counts also should not be used as circuit prices: the common guard-distribution rewrite changes A/B from 1,203 to 3,059 AND nodes, C from 1,108 to 2,036, and D from 1,108 to 1,216. A different scheduler or representation needs an actual emitted circuit and resource ledger before those initial counts acquire an execution interpretation.

Sources: [compiler](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/xag_writer.py), [scheduler](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/xag_schedule.py), and [table definitions](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/src/qcompile/chemistry/completion_factorial.py). These cost-scope deductions are new review analysis; the deterministic checker and output are `root/backend_scope_check.py` and `root/backend-scope.json`.

## 6. The selector components hold, with a precise composition gap

The selector experiment legitimately started after the completed negative primary comparison. It solves the full target-excluded quadratic equation at each candidate target. There are 105 controls and 5,566 degree-at-most-two features, 2,380 physical-pair rows, and matrix rank 1,228. Each retained quadratic has polar rank 26 and is factored into 13 products.

| Selector target | Quadratic monomials before factoring | Paid CCX | Additional CX | Total events | Extra clean work |
| --- | ---: | ---: | ---: | ---: | ---: |
| q22 | 595 | 13 | 2,112 | 2,125 | 0 |
| q23 | 582 | 13 | 2,129 | 2,142 | 0 |
| q24 | 561 | 13 | 2,269 | 2,282 | 0 |
| q25 | 546 | 13 | 1,972 | 1,985 | 0 |

Thus “13” is the charged CCX price under the registered metric, not the total number of circuit operations. Parity pivots temporarily modify dirty controls and restore them exactly; the actual realization includes this work. Each forward and inverse component passed all **4,760** endpoint states, preserving the other wires at its boundary. All 20 manifest artifacts and all 402 source-closure files were rehashed, and all four solver results and event lists reproduced exactly.

The contract requires only a relative endpoint label. The actual four solutions happen to place zero on every before endpoint and one on every after endpoint. They are alternative placements of the same label on support, not four independently available new selector dimensions. The campaign took the first exact solution in its registered search policy and did not optimize over the solution coset; 13 is not an optimum claim.

Source: [selector report](https://github.com/Execotryx/quantum/blob/3937d19cace2694b15ea8e8f8ff9ca8817378f1e/docs/angle-research/relative-selector-results-11-12-2026-23-12-06.md). The component is deliberately reported with `complete_body_cost: null`, and complete-body, family, native, source, portfolio, and release qualification flags remain false.

### New counterexamples to tempting extensions of the component result

The following are new bounded diagnostics from this review. They do not contradict the branch's correctly scoped component claim.

**The four unchanged witnesses cannot be stacked.** Every polynomial uses all 105 controls, including the other three candidate target wires. Applying one shear changes the input support on which another was fitted. All 12 ordered pairs of independently fitted shears invalidate the second selector on some physical pairs; the failure range is **492–608 of 2,380**. For example, q22 followed by unchanged q23 fails on **581** pairs, beginning at raw address 3. A later shear must be refitted or transported to the actual transformed support.

**The remaining payload is still different.** After any single selector, all 94 remaining payload coordinates have nonzero paired differences; their difference matrix has rank 94, and all 2,380 pairs still differ in their payload. These are diagnostics of the retained transformed support, not a nonlinear circuit lower bound.

**A selector alone is not an endpoint swap.** For the target-excluded shear

\[
S_t:x_t\mapsto x_t\oplus p(x_{\ne t}),
\]

the target flip commutes with the shear, so

\[
S_t^{-1}X_tS_t=X_t.
\]

Consequently, “apply the selector, flip its bit, undo the selector” changes only that bit. Direct replay fails the desired full endpoint exchange on all **4,760** states for every retained target. A full canonical transformation must additionally make the other payload coordinates equal for each endpoint pair, or provide another explicitly verified transformation with an equivalent interface.

The independent selector auditor and a separate root rerun reproduced all these diagnostics. Exact ordered-pair counts, polynomial/tape hashes, and the replay checker are retained in `selector/observations.json`, `root/selector-recheck/observations.json`, and `selector/independent_audit.py`.

## 7. BASE and validation limits

**BASE remains deferred.** The current entry record says `actual_data_started: false` and `deferred_missing_priced_capability`. It still requires a fully priced capability fixture combining nonzero pure-low, pure-high, and mixed components, factor preparation, exact reversible cleanup, and arbitrary-dirty-output verification. The older zero-extension adapter also requires a successor registration binding both completions.

The comparison summary records a locally recovered historical backend/build, but the inspected evidence retains only summary digests for those executable/build/patch/archive artifacts. Its referenced project commit `3181580bb3825c79a1f8b9c0f981ad4eb7e8cfca` is absent from fetched Git objects, and a GitHub commit lookup returned 422, “No commit found for SHA.” This review therefore could not authenticate that recovery. It is a reproducibility gap to resolve before future BASE admission, not evidence against A–D or the valid current deferral. [BASE entry record](https://github.com/Execotryx/quantum/blob/302b1de151b82ec62019d38d2eac45533a17d45f/docs/evidence/angle-completion-factorial-20261211/base-entry.json).

**Comparator coverage should be described precisely.** The comparison importer freshly checks the schedule and full-table behavior and binds the saved wrapper identities. It then supplies the expected 4,760-case coverage field rather than itself calling the physical `verify_member` routine. The original runners perform that replay, and this review independently replayed the actual stored physical members for A–D and robustness. Thus the present results are supported; a future importer should either replay the physical fixture directly or explicitly identify inherited/compositional coverage. [Comparator implementation](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/tools/chem_angle_completion_decision.py).

**Some task checkboxes are stale.** Cross-cell confluence checks, pushed draft PRs, and comparison handoff are now observable, while corresponding per-cell task items remain unchecked. This is bookkeeping, not a circuit failure.

**Portable and native qualification remain separate.** Static X/CX/CCX bodies have mathematical zero-extra-phase proofs. Full-member native serialization, outcome-phase, counter, complete family, portfolio, and release qualification remain false. The original round records all seven raw/native roles as `recovered_exact` and no native-asset blocker; it would be incorrect to explain its absent candidate native evidence as missing original assets. This review rehashed the three portable fixtures but did not reacquire those original raw assets or perform new native qualification.

Attribution sidecars validate against the actual tape bytes, project source, catalog, LICENSE, and NOTICE. They credit the new in-tree implementation as project code. Giulia Meuli, Mathias Soeken, Earl Campbell, Martin Roetteler, and Giovanni De Micheli are retained as XAG comparison references; Craig Gidney and Cody Jones remain in wrapper method/lineage attribution. The BASE catalog retains Kirill Khoruzhii, Patrick Gelß, and Sebastian Pokutta. A literature reference is not represented as an executed external backend. [Source catalog](https://github.com/Execotryx/quantum/blob/867d731ea893f36a9575d066fcc8295bdcc8c127/docs/angle-research/completion-circuit-sources.json).

## 8. What the results justify next

The completed factorial answers its registered question. Keep it as reproducible negative budget evidence and a positive completion/factoring interaction result. Family expansion for these exact bodies should remain closed.

For further work, the most concrete new starting point is **one verified selector plus a transformed-payload experiment**. Freeze one chosen selector, its exact transformed support, and its complete control dependencies. Synthesize the remaining payload invariants or another fully specified endpoint mapping on that support; preserve, transport, or recompute any controls that later operations change. Retain the literal inverse and price the complete encoder, payload operation, decoder, preparation, cleanup, and wrappers. Recheck all endpoint cases at each accepted composition boundary. The 13-charge component does not inherit the 810 complete-body or 585 canonical-encoder threshold by itself.

A new address-only experiment needs to alter the established bottleneck: the lower-cofactor representation or materialization grammar. General XOR-factor sharing, a different nonlinear basis, or a separately registered variable-order/interface change would test a new mechanism. More off-support completions under the unchanged low-cofactor split, extra work wires alone, or a longer run of the same deterministic traversal do not address the observed lower subtotal.

These are recommendations from the present evidence, not proof that either route will fit the allowance. The selector and general factor-sharing routes retain different interfaces and must be compared only after each has a complete paid circuit. BASE can become comparable after its admission/provenance gap is closed. No result here establishes that the general endpoint problem is impossible.

## 9. Review procedure and evidence

Three independent audit subtasks examined primary cells, comparison/robustness, and selector evidence. The root review read the compiler and scheduler, checked budget arithmetic, independently reconstructed prefix counts from the frozen tables, reran the new selector composition diagnostics, and ran the four focused completion test modules: **30 passed in 10.43 seconds**. The selector audit separately ran its two focused test modules: **10 passed in 0.69 seconds**.

Original campaign receipts record CPython **3.13.15** and NumPy **2.3.5**. The review used CPython **3.13.5** and NumPy **2.3.5**. This is an independent semantic/artifact replay, not an identical-runtime rebuild or timing replication. Historical wall times and RSS are retained observations, not newly reproduced performance measurements.

The companion findings JSON provides the conclusions, numeric results, scope qualifications, and exact branch identities. The audit archive contains the independently written checks, their detailed observations, selected branch metadata, and a reproduction guide. Repository-backed circuits and raw assets are referenced by immutable Git identities rather than duplicated in the archive.
