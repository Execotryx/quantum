# Can the restored 99-product decoder portfolio reach 33.7?

* **Author** Execotryx
* **Date** 2026-12-31
* **Status** Brainstorm for review. The candidate comparisons below are proposed tests.

## Overview

The same restored decoder produced estimated scores of **33.50262** and **33.63638**. Its average execution cost changed by less than one operation per shot. Three failed shots account for most of the difference. A higher score on a fresh sample could hide an unchanged circuit.

The [working hypothesis](hypothesis.md) asks whether a different combination of public components can reach 33.7 on both independent runs. A separate test asks whether an original circuit change reduces the cost of its starting component.

## Analysis

### What the restored runs imply

The [restoration](../../restore-dqi99-31-12-2026-13-09-06.md) contains 319,472 charged operations in the circuit file. Execution skips some operations. The [two recorded runs](restore.json#L30-L54) each cover 102,400 shots at 900 qubits. A shot is one simulated test case.

| Run | Failed shots | Mean executed charge | Estimated score | Required cost reduction | Maximum width at the same mean | Maximum mean at 900 qubits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 3 | 316,639.42760 | 33.50262 | 1.7468% | 892 | 311,108.38 |
| Confirmation | 0 | 316,639.14219 | 33.63638 | 0.5653% | 897 | 314,849.14 |

The last three columns are **modeled limits**. Holding the other two costs fixed, the changed component may cost at most `(recorded score / 33.7)³` times its starting cost. The decoder cost equals width squared times mean executed charge times the penalty for failed shots. Each row holds that penalty fixed. At 892 qubits the three-error case allows about 74 extra executed operations per shot for cleanup. A schedule that adds more could erase the benefit of saving eight qubits.

### Two ways a test could give the wrong answer

* **Scoring blocker.** The [older comparison](../../../tools/v259_portfolio.py#L22-L53) uses 33.6 and its [penalty table](../../../tools/v259_control.py#L77-L79) stops at three failures. Use the [33.7 cost product comparison](../../../tools/dqi_337_release.py#L18-L27) with current costs and unrounded means. Recompute the verifier penalty at each error count from zero through eight, extending the range if needed to find the first miss. The inverse through five and the combined alternative through seven are predictions to test.
* **Decoder profiling blocker.** The [existing profiler](../../../tools/dqi_executed_stages.py#L16-L17) pins a different decoder. Bind each profile to its own source assembly and compiled circuit. On identical inputs, reconcile stage totals, values, phase, masks and temporary qubits with the complete circuit. The extra simulation helps locate any unexplained charge or state change.

### An original change worth testing

The [lifetime analysis](../../../src/qcompile/liveness.py#L78-L111) records resets and counts each temporary qubit from first to last use. Test whether two disjoint uses can share a physical qubit. Split a lifetime only after proving that the first use has ended, the qubit is clean, and every measurement-dependent phase correction remains valid. An observed zero in a sample cannot establish this. Rebuild the complete schedule and measure the declared width and executed cost. Stop this line if the proof fails or the net cost does not fall.

The ideal result is a verified 892-qubit circuit at unchanged average charge. That would clear the modeled three-error target. Record any smaller saving against its starting circuit too.

## Goals vs. Non-Goals

Keep the uploaded archive and [18 member hashes](restore.json#L9-L28) frozen. For all public comparisons, keep `dqi.kmb` from `60dbd91` unchanged. For a separate decoder experiment, retain all 428 original 99-product blocks, both guard repairs and the 900-qubit ceiling. Replay both original failure cases.

This review excludes further submissions, credit for a different decoder's public score and any claim of original savings from selecting public files. The 94-product trial changed the arithmetic. Earlier exact rewrites added linear gates without cutting the charged count.

## Alternatives Weighed

| Comparison | What it tests | Main risk |
| --- | --- | --- |
| Restored components | Establish the matched control in each run | Prior estimates alone cannot qualify a new candidate |
| Public 36-qubit inverse only | Replace `invsqrt.kmb`, verify all 17 siblings byte for byte | A small phase margin can raise rotation cost or fail verification |
| Public chemistry only | Treat all 15 angle loaders and the tensor file as one unit | The projected gain misses 33.7 even at zero errors. Check both residuals and the gap at full precision |
| Both public changes | Measure their combined margin with the same decoder | The total alone cannot identify the source of a gain |
| Original schedule change | Compare the emitted circuit with its actual parent on matched inputs | Extra cleanup can consume the savings |

## Key Decisions & Staging for Next Steps

1. **Screen once per distinct lead.** Group identical member hashes and cost estimates. Record the source, use fresh output paths and check permitted changes with the [archive verifier](../../../tools/restore_dqi99.py#L54-L65). Keep the restoration builder's pinned inputs intact.
2. **Verify each component.** Check phase and clean temporary qubits across 200,540,928 inverse shots. Derive [chemistry coverage](../../../src/qcompile/component_confirmations.py#L10-L20) from tensor shape. Record the margins for normalization, both gap bounds, both residuals and loader width.
3. **Count each failed shot once.** A wrong value or dirty temporary qubit counts as a value failure. Add phase failures only on the remaining shots, as in the [restoration replay](../../../tools/dqi_restoration_replay.py#L143-L165). Keep shot IDs, raw phase errors, replay seeds and execution totals.
4. **Compare four combinations per run.** Use one verified decoder result for all four combinations within each run. The [comparison script](paired.py#L57-L109) saves partial results. Require all component results and four scores before treating a run as complete. Keep development and confirmation records with distinct seeds, member hashes and verifier identity.
5. **Report each decision separately.** Reject verifier failures. Mark missing evidence incomplete. Show the cost change from the starting circuit and each run's margin to 33.7. Require both runs to reach the target for a paired pass. Keep valid results below target and distinguish measured savings, public selection and projections.

All seven independent reviews completed. They covered design, codebase details, scope and simplicity, comprehension, implementation readiness, maintainability and inventive alternatives.

## Agreed priorities after review

The user prioritized the strongest verified public combination and an original saving measured against it. Treat the separate public decoder as an additional comparison. The repaired-decoder branch still holds its decoder fixed. The primary evidence is the [paired comparison](comparison.json), [control replay](control.json) and [matched coefficient test](chemistry.json). The qubit-reuse idea is a separate proposal. This investigation does not claim a width saving.
