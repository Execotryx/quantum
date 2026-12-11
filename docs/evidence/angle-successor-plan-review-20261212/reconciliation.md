# ANGLE successor-plan review and reconciliation

**2026-12-12, Asia/Qyzylorda (UTC+05:00). Status: reviewed plans, before successor execution.**

The user authorized merging the reviewed experimental results into main, preparing the family and BASE successor plans, challenging them with research-investigator and an independent Astra subagent, and publishing the reconciled plans on main. The result PRs were merged first; the plans build on their integrated source without rewriting historical receipts.

## Published instructions

Start with the [shared Codex contract](../../angle-research/endpoint-successor-experiments-12-12-2026.md) and [numeric policy](../../angle-research/endpoint-successor-policy.json). The two new OpenSpec changes are:

- [synthesize-angle-selector-family-v2](../../../openspec/changes/synthesize-angle-selector-family-v2/proposal.md): extend one verified relative selector into a complete invariant-payload encoder, emit its literal-inverse endpoint exchange and conditionally expand the original family.
- [qualify-angle-base-completion-v2](../../../openspec/changes/qualify-angle-base-completion-v2/proposal.md): authenticate or establish a reproducible BASE backend, compare zero and alternate completions with fully priced factors, and conditionally expand the original family.

The shared contract and the two final changes govern future execution. Historical contracts remain authoritative for their own receipts. The draft inputs in `review-inputs.zip` document what was challenged; they are superseded and are not implementation instructions. Review reports quote draft errors to explain their corrections. No new scientific selector search, BASE optimization, native candidate or family campaign was run during this publication.

## Merge and verification record

The final result merge is `f2630e7a2d2d6ef4bd717d132cd5b8aeb61b3684`. Ordinary merge commits preserve each original head:

| PR | Result | Original head | Merge commit |
| --- | --- | --- | --- |
| [#9](https://github.com/Execotryx/quantum/pull/9) | A: zero/Shannon | `b66a1422983a97ae3613da5dde86549fb3002a13` | `d9857fa308528741689d7c60aa8f1c6fe620c0d0` |
| [#10](https://github.com/Execotryx/quantum/pull/10) | B: alternate/Shannon | `cdc7db7c3a3e2dc63fb45440a07b49230ba36ccc` | `82a28d82472fa1deb65806603827034595834d79` |
| [#11](https://github.com/Execotryx/quantum/pull/11) | C: zero/positive Davio | `466c10ae48afc98caa03983ef122d81f600cd41a` | `eb761ca28691524b459470922e6b072c36b8dc4e` |
| [#12](https://github.com/Execotryx/quantum/pull/12) | D: alternate/positive Davio | `6d67a14d18d44734e69cee73855daa812c529720` | `921ba4e10085cb79d9267c0f8877bca2ff106846` |
| [#14](https://github.com/Execotryx/quantum/pull/14) | Selected completed-lane robustness | `8de09e0a7c31222d039c9bd6566183aabf45c25d` | `86146f33c358007bb22ff7f0954da50edface7a7` |
| [#15](https://github.com/Execotryx/quantum/pull/15) | Relative-selector component probe | `3937d19cace2694b15ea8e8f8ff9ca8817378f1e` | `dc51461bded41266bf4c6fe44cea10d63677f821` |
| [#13](https://github.com/Execotryx/quantum/pull/13) | Matched comparison and decisions | `302b1de151b82ec62019d38d2eac45533a17d45f` | `f2630e7a2d2d6ef4bd717d132cd5b8aeb61b3684` |

The heads were unchanged from the independent branch audit, their changed paths were disjoint, and the local combined merge was conflict-free. Forty focused tests passed in 10.54 seconds. The actual merged main tree matched the tested preview exactly: `84e3f51a0d8e5e71498bad808b98d0688d188adb`. The merge receipt records the CI state at merge. The selector's previously cancelled macOS job was retried and subsequently passed, along with Ubuntu and plugin jobs; see `selector-ci-followup.json`. No branch-protection policy was changed or bypassed.

The retained branch audit, findings and compact audit archive are historical verification evidence. They retain the branch state and terminology observed before the merge; they do not describe the later merged main as unmerged. The new documentation validation receipt and manifest bind the final plan files separately from the result source.

## Challenges and adopted corrections

Research-investigator selected **model-based-reasoning** and **strong-inference**. It inspected the actual mathematical interfaces and independently replayed the physical rank floors, checked a dirty-output conjugation and verified the resource arithmetic. A separate **Astra 6.2** subagent reviewed the draft models, counterexamples, implementation prerequisites, provenance and execution policies, then helped revise the BASE change. The investigator reread both final changes and the shared contract in a final contradiction check.

| Finding | Final decision and implementation requirement |
| --- | --- |
| I1 / Astra 1: the draft used a weak canonical pilot threshold | Use canonical encoder **225**, body **450**, five-encoder sum **585** and floor **1,980**, after checking actual-cut premises. Keep the general BASE body gate **810**. A canonical encoder at 226 already forces an optimistic family cost of 2,504. |
| I2: the old selector equation has the wrong goal for payload | Introduce a versioned goal-aware matrix/proof: selector desired difference 1, invariant payload desired difference 0. Bind the goal in hashes and independent verification; preserve the old schema. |
| I3 / Astra 3: “full-rank solve” is impossible for the intended grammar | Require complete exact consistency, witness substitution and checked dual inconsistency certificates. Rank deficiency, including constant and address-only kernel columns, is expected. |
| I4 / Astra 3: the first two ordinary kernel directions are trivial for quadratic cost | Scan the canonical basis in a fixed bounded order and select the first two nonzero independent quadratic projections. Preserve their complete kernel vectors. Do not spend the two variants on affine-only directions or claim global optimality. |
| I4 / Astra 5: counters omitted initialization or used a loose maximum | Freeze **1,440 payload systems**, plus one selector system, for **1,441 total systems** and **4,321 polynomial candidates**. Include later-slot selector refitting in each member reservation. |
| I5 / Astra 4: a gate-by-gate ban on all control writes conflicts with the compiler | Protect addresses, selector and prior invariants at restored component boundaries. Permit certified temporary CX parity pivots. Raw q7 remains untouched at every gate. Refit on actual transformed support. |
| I6 / Astra 2: new truth coordinates are not old low-ANF coordinates | Use a new centered 63×31×95 truth-basis schema and an explicitly verified transform to the old low-ANF/high-truth interfaces. Reconstruct all 2,048 words before and after conversion. |
| I6 / Astra 2: equal output values do not justify arbitrary coalescing | Initialize BASE with per-low-row groups of identical nonzero output vectors. Each term has a low singleton, high indicator set and output direction. Reject the two-by-two diagonal counterexample to global equality grouping. |
| I7 / Astra 4: dirty outputs require proof, not a blanket prohibition | Admit the existing output-basis conjugation through a new block-aware proof. It uses one CCX and `2(w−1)` CX per mixed direction update. Independently price all factor preparation, recomputation and cleanup. Preserve the old write-only-output validator. |
| I8 / Astra 5: retention and coverage were under-specified | Retain initial plus 63 deterministic incumbent checkpoints through epoch 100,000. Freeze rank/digest retention independently of physical cost, exact dedup context, scheduling caps and tie-breaks. Both arms need complete coverage for the primary contrast and family entry. |
| I8 / Astra 6: family and robustness resources were incomplete | Add nontransferable phase, memory, worker/thread, event, artifact and closeout caps. Selector original-family reservation is 18,720 seconds plus its separate capability stage; BASE admission through family is 23,340 seconds. Optional completed-lane pilots are separate. |
| Source audit / Astra 6: historical BASE recovery could not be authenticated | Preserve the historical entry receipt, correct current checklist language, and require either an authenticated chain or a separately named upstream-pinned baseline. Two clean builds must be byte-identical under this registration. A new baseline cannot claim recovery of the unavailable old project commit. |
| Additional rank improvement | At restored append-only prefix cost `a`, certify current difference rank modulo the constant `r` and prune if `a+r` exceeds the **total member encoder ceiling**. Slot zero compares with 225, not the already-reduced 212. After the retained label, 13+94 gives a conditional encoder floor of 107. |
| Attribution and source separation | Bind actual circuit, method and software authors, catalog identities, source/build/patch versions, licensing and tape hashes. Keep external MIT research-tool admission distinct from Apache-qualified public-circuit admission and native/portfolio/release qualification. |

## Why the budget figures do not contradict one another

For unchanged static bodies and fixed wrappers, `F = 160 + 2*sum(B_i)` gives an integral body-sum limit of 1,170. Later general body floors of 90 leave at most 810 for slot zero. This applies to the general BASE route after its premises are checked.

The canonical body has an encoder, a selector X and its literal inverse, so `B_i = 2*e_i` and `F = 160 + 4*sum(e_i)`. The physically replayed canonical encoder/decoder floors are `[95,90,90,90,90]`. These are floors for one decoder, not complete bodies divided by two. They leave at most 225 for the first encoder and 450 for its complete body. The earlier general static family floor 1,070 and the stronger canonical floor 1,980 concern different implementation classes. Neither establishes impossibility at the approximately 2,500.725 family allowance.

The 13-CCX component is only an endpoint label. It leaves 94 differing payload coordinates and is not an affordable writer by itself. The 2,432-CCX D body is a complete winner among the four matched pilot bodies, but it does not meet the general 810 gate. The new selector route changes the representation and proof obligation; it is not family expansion of unchanged D. BASE remains a separate new admission and matched study.

## Final consistency result and remaining scientific unknowns

The [final investigator check](final-plan-check.md) found no unresolved blocking contradiction in the final designs. The only remaining naming correction it requested was applied: `economics.canonical.pruning` now names `applicable_total_member_encoder_ceiling`, and the selector design gives both equivalent inequalities without double subtracting the paid prefix. Exact rational arithmetic, initialization-inclusive bounds, 64 distinct BASE checkpoint epochs and all resource totals were rechecked.

This finding is limited to the inspected plan, source and accounting premises. It does not show that the selector payload search will find an affordable complete map, that BASE can produce an affordable schedule, that the historical backend can be recovered, or that a native/full-family result has passed. Those uncertainties have explicit admission, censoring, scoped-failure and independent replay requirements in the plans. A timeout is not a measured loss; a correct individual body is not a qualified family.

Future experiments must use the named separate clean branches/worktrees and frozen source closures. The final implementation tasks remain unchecked. Source admission, complete member proofs, actual ten-visit composition, exact costs, attribution and native/release gates must be satisfied by their own evidence.

## Retained files

- `research-investigator-review.md`, `investigator-checks.json`, `astra-plan-review.md`: substantive draft challenges and bounded independent checks.
- `final-plan-check.md`: investigator recheck of the revised common contract and both complete OpenSpec changes.
- `review-inputs.zip`: superseded draft inputs, retained solely for review reproducibility.
- `merge-receipt.json`, `selector-ci-followup.json`: merged heads, tested tree and later CI state.
- `quantum-angle-completion-branch-review-2026-12-12.md`, `quantum-angle-completion-branch-findings-2026-12-12.json`, `quantum-angle-completion-branch-audit-2026-12-12.zip`: prior independent branch audit, preserved as historical evidence.
- `validation.json`, `manifest.json`: actual documentation checks and SHA-256 identities. The manifest excludes itself and does not invent the future plan commit SHA.
