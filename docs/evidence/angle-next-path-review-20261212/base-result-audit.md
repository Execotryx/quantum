# Read-only audit of merged ANGLE BASE v2 results

**Review date:** 12 December 2026, Asia/Qyzylorda.\
**Frozen repository source:** `d49b08eded5525617a9c60f618658c23468110a2`.\
**Scope:** inspect and independently replay existing evidence; no new optimizer, factor compiler, native candidate, family experiment, or repository mutation.

## Decision

Deprioritize a longer unchanged BASE trajectory, a larger event cap, and cache/scheduler tuning as the immediate path to the ANGLE family budget. The most useful current BASE finding is **a mismatch between the rank-only search objective and complete reversible cost**, accompanied by a stronger cheap rejection: every retained decomposition already has more mixed terms than the entire 810-CCX pilot allowance under this one-coupling-per-term emitter. Even free factor preparation and cleanup cannot admit any retained candidate.

This supports trying a structural current-word/selector improvement next, subject to the selector audit identifying a concrete mechanism that changes its cost per removed difference dimension. It does not show that arbitrary tensor decompositions, other partitions, or address-only circuits are impossible. The exact tensor flattening lower bounds remain only 95, far below the recorded 1,256 / 1,894 best retained term counts.

## Current source admission is real evidence

The new baseline is `polytof-base-v2-serial-centered-truth-from-0dcac107`, pinned to upstream `0dcac107d15adc34dc646242d222f21ae7d32699`. Both actual arms bind execution source `3873fab4267800bedd08c9694acf1f4a03726dac` and closure `58e48d6c21994117b440ef8500baa5013e4c9e3e1e7549a3ed3af414ab96f0b3`.

The admission archive contains two byte-identical 97,056-byte executables, each hashing to `acd61547c924bc7072d7595a68bbc41cd984369fa4b5e70909e0f1768182fdb0`. I compared their bytes and independently verified all 583 manifest entries. The retained Polytof license hashes to `c64f98eb5ee3a50aca305cc91f62e6d293defccaefde954ec3d68a511c670a86`. The build receipt records source/archive and private toolchain package custody; the original historical execution is explicitly not replayed. The new synthetic capability has its own passing receipt and is distinct from historical summary counts.

Therefore it is now incorrect to describe BASE v2 as still blocked solely by the earlier unavailable historical commit. This audit verifies archived evidence and binaries; it does not claim that I rebuilt the toolchain or reran the optimizer.

Primary sources: `tools/chem_angle_base_backend.py` (`BASELINE`, `verify_historical_custody`, `build_inputs`); `docs/evidence/angle-base-admission-20261212/base-admission.zip`, members `source_recovery_build/build-receipt.json`, both executable files and `verification/result.json`.

## Independently reproduced outcomes

I verified the archive digests against their committed sidecars, all 221 zero-arm and 219 alternate-arm manifest entries, 64 factor snapshots per arm, and exact mixed-tensor reconstruction for every distinct decomposition. A separate small simulator replayed all four complete saved bodies. It represents every wire as a linear form in all 95 arbitrary dirty-output variables plus a packed Boolean offset over all 2,048 addresses. CCX controls must have zero dirty-variable coefficient. The final output coefficients must be the identity and the final offsets must be the frozen table; all work must restore and q7 must remain untouched. This independently reproduced the dirty-output property and charges for the saved bodies without invoking their emitter or the production verifier.

| Arm / first retained epoch | Mixed terms | Complete CCX | Low preparation + cleanup | High preparation + cleanup | Pure functions | CX | Peak work |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Zero / 0 | 1,260 | 5,578 | 1,496 | 2,656 | 166 | 125,416 | 18 |
| Zero / 1,588 | 1,257 | 28,039 | 9,168 | 17,448 | 166 | 152,322 | 18 |
| Zero / 4,762 | 1,256 | 35,122 | 13,708 | 19,992 | 166 | 161,902 | 18 |
| Alternate / 0 | 1,953 | 7,335 | 1,496 | 3,744 | 142 | 190,250 | 18 |

Every row has one paid CCX per emitted mixed term. Constant X gates have zero charge under the registered metric; their event count is retained. The owner totals above equal the independently counted CCX in each actual saved tape.

The zero arm has three distinct complete bodies and 61 exact verified duplicate records: **64/64 coverage**. Its cheapest body is the initializer, **5,578 CCX**. The alternate arm has one complete initializer at **7,335 CCX**, nine distinct scheduling censors, and 54 duplicate references to those censored decompositions: **1/64 coverage**. Its censored complete costs remain null. The primary matched contrast and selected family recipe remain undefined; do not report `7335 - 5578` as the planned alternate-versus-zero result.

Both optimizer traces cover 100,000 attempted epochs. Their minimum recorded live ranks agree with the minimum retained counts: **1,256 zero, 1,894 alternate**. Most accepted moves are rank-preserving flips. The alternate distinct partial schedules stop just below 250,000 emitted events with recorded partial charges from 35,571 through 44,959. The event cap is therefore not concealing a near-budget body under the unchanged append-only schedule.

Primary sources: arm archives' `optimization/optimizer/*.factor`, `moves.bin`, `factor_schedule/attempt-*.json`, `candidate-*.json.gz`, and `verification/verification-*.json`; `tools/angle_base_v2_driver.cpp::run`; `tools/chem_angle_base_successor.py::_Builder` and `verify_factor_body`.

## Why rank optimization made physical cost worse

The incumbent key is solely `(canonical mixed term count, factor digest)`. `angle_base_v2_driver.cpp::run` deliberately excludes downstream physical cost. The physical scheduler then sorts low indicators numerically, groups eight low factors, and for each group processes batches of six high factors. Each batch builds its factor truth tables through a shared ANF-prefix walk and performs a literal reverse cleanup. Identical factors are reusable only in their live batches.

For zero completion, the initializer uses only 63 distinct low indicators and 20 distinct high indicators. After the first term-count improvement, those counts rise to 371 and 368; after the last improvement they rise to 539 and 578. Factor preparations grow **223 → 1,387 → 1,651**. Reuses fall **2,297 → 1,127 → 861**. The four saved coupling CCX are overwhelmed by tens of thousands of preparation/cleanup CCX. The final term count improves only 0.317%, while full cost increases about 6.30-fold.

The chosen output directions average around 47 active output bits. The balanced output-basis conjugation has the intended one-CCX charge but uses about 93 total events per term before factor work. This helps explain why alternate schedules hit the **event** ceiling even though CX is uncharged in the family objective. The event cap is a resource bound; it must not be reinterpreted as a gate-cost lower bound or as a completed measurement.

There is room to improve scheduling quality: the registered emitter uses at most 18 of 21 available work wires and uses one fixed loop/batch order. Dynamic use of temporarily inactive factor flags, loop orientation, and cost-aware batching may improve paid factor recreation. They cannot overcome the coupling-only obstruction for the retained decompositions.

## Stronger inexpensive rejection and its exact scope

For this literal-emission grammar, a saved term `(low factor, high factor, output direction)` contributes exactly one mixed-coupling CCX. Therefore any completion of one of these retained decompositions through the same unmerged one-term/one-coupling grammar costs at least its term count, even if preparation and cleanup were free.

- Zero: at least **1,256** mixed coupling CCX. With the unchanged separately emitted pure components, at least **1,422** total CCX.
- Alternate: at least **1,894** mixed coupling CCX. With the unchanged separately emitted pure components, at least **2,036** total CCX.

Both exceed the **810 body** entry gate. The one-term/one-coupling premise is crucial. A joint Boolean rewrite, cancellation across components, new factor grammar, or a different full-table representation needs its own bound and cannot inherit these numbers as universal lower bounds.

With the current pure components, a BASE candidate would need at most **644 zero-completion mixed terms** or **668 alternate-completion mixed terms even before paying any factors**. These are necessary thresholds, not promising targets by themselves. A useful BASE continuation must therefore change more than the event allowance or reduce a few factor-recreation costs.

The exact low/high/output flattening ranks are **63/20/95 for zero** and **63/19/95 for alternate**. Those are necessary CP-rank lower bounds for the exact centered tensors and demonstrate that this audit has not proved the global rank minimum to be above 810. They also show that generic rank lower bounds currently leave a large unfilled gap between possibility and the observed trajectory.

## Candidate next moves and priority

| Move | What it can resolve | Why it should / should not be next |
| --- | --- | --- |
| Raise event cap and finish censored alternate schedules | Complete the old matched coverage and obtain large body prices | Low decision value for family feasibility: all retained counts already exceed the entire budget before factors. Keep it a separately justified audit continuation, not a budget breakthrough. |
| Run longer with the same rank-only objective | Seek additional term reductions | The saved 100,000-epoch trajectory reduces zero by four terms while destroying cheap factors. There is no measured trend toward the necessary <644 mixed threshold. |
| Improve caches/batch order/retention | Reduce preparation and recreation | Useful engineering if BASE later becomes competitive; insufficient on the current factor lists because coupling alone exceeds 810. |
| Physically cost-aware BASE proposals with a new seed/initializer | Test whether preserving sparse/reusable factors avoids the measured cost regression | Scientifically coherent future route, but it still needs a mechanism for a very large coupling-count reduction. Do not equate avoiding 35,122 with approaching 810. |
| Structural current-word / selector continuation | Change the computational model so word correlations can replace expensive address-only factor generation | Best candidate to prioritize if the selector investigation supplies a concrete low-rank/cost mechanism and complete-encoder acceptance test. Its 225 encoder gate and remaining-rank accounting must remain explicit. |

A sensible reopening condition for BASE is a verified candidate or new construction whose mixed-count-plus-unavoidable-components bound fits the pilot allowance, accompanied by a physical cost objective and schedule within 21 work bits. Otherwise, a BASE plan should be labeled an exploratory representation/cost study, not the strongest immediate budget path.

## Limits and retained files

I found no contradiction in the current complete-body prices, dirty-output proof, checkpoint coverage accounting or v2 source-admission identity. The sampled optimizer search does not establish a CP-rank optimum. The incomplete alternate arm does not establish a matched-completion loss. Native, full-family and release qualification remain open.

The primary raw archives remain in the repository unchanged. This audit writes only its own scratch outputs:

- `replay_archives.py`: independent receipt/tensor/affine-dirty-output replay.
- `independent-replay.json`: verification results and per-snapshot statuses.
- `base-receipt-analysis.json`, `zero-receipt-analysis.json`, `alternate-receipt-analysis.json`: exact saved cost owner and factor-complexity diagnostics.
- `flattening-ranks.json`: exact necessary tensor flattening ranks with scoped interpretation.
