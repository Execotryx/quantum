# Independent challenge of the Q900 diagnosis

12 December 2026, Asia/Qyzylorda. [Prior restoration study](dqi-restoration-12-12-2026-22-10-42.md) · [Arithmetic](dqi-arithmetic-12-12-2026-22-27-38.md) · [OpenSpec tasks](../openspec/changes/repair-dqi-restoration-and-price-arithmetic/tasks.md)

**A single missing-root explanation fails.** The two weight-30 failures differ before reversal. Only one misses the required roots. The other has a repeated factor outside the scan domain. Both have a value failure and the earlier raw-phase tests still apply. Neither the first irreversible operation nor a deployable correction has been identified.

## Challenge and independent test

The Research Investigator used Bisociation to relate the physical zero tests to polynomial interpolation, Trisociation to separate root support, mask response and measurement signs, Multiple Working Hypotheses to retain distinct explanations, and Strong Inference to select amplitude and position interventions. The initial examination used forced guard conditions and derived the word bases from cross ratios of interpolation maps. This suggested a repeated quadratic in confirmation. For an independent test I removed the guard overrides, recovered each basis from known maximum-weight inputs and rechecked the predictions on altered inputs.

[Native instrument](../tools/dqi_root_invariants.py) · [Positions, seeds and failures](evidence/dqi-root-invariants-20261212/roots.json) · [Interpolation](../tools/dqi_scan_polynomial.py) · [Polynomial evidence](evidence/dqi-root-invariants-20261212/polynomials.json)

The control is the [Tony Li and Areeb Ali v2 decoder](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2). Hash the complete assembly, backend, original member and replay inputs. In stage 7 copy each of 4,024 twelve-bit words before its guard. Inside the guard record the actual equality and whether it executed. The ordinary guards skipped 14,210 predicate-lanes. Every active equality agreed with the copied zero test. Compare final syndrome and phase with the unsplit KMB and check clean scratch and unchanged masks in both. This diagnostic uses extra probes and has no release price.

- Reconstruct the eight special inputs independently. Draw ordinary lanes with seed 36071. Use only lanes 8 through 1535 to associate each zero-test signature with a unique support column. Check all 512 held-out lanes separately. The 71 unobserved positions include position zero, whose separate conditional block is outside the probe. Their polynomial values are extrapolated.
- At weight 35 a monic degree-35 locator with the sampled support is uniquely determined. Use 38 such calibration inputs to fit a bijective binary map per position. Interpolate from the first 35 words with the leading coefficient fixed. The other 3,989 positions test this assumption. All **9,271,296** decoded words matched across 2,304 lanes. This establishes a representation on these inputs. It cannot identify an internal source variable by itself.
- For each lane compare all 4,095 nonzero evaluations with the sampled support. Divide by the true locator and compute the degree of the gcd with the formal derivative. The comparison with the usual same-weight padding is a diagnostic hypothesis.

| Witness | Directly observed hits / expected | Common degree with true locator | Derivative gcd degree | Evidence |
|---|---:|---:|---:|---|
| Development, weight 30 | 0 / 28 | 0 | 0 | Even the extrapolated root set is empty. |
| Confirmation, weight 30 | 30 / 30 | 30 | 4 | Repeated padding with the correct support. |
| Prior weight 17 | 17 / 17 | 17 | 0 | Both this and the additional weight-17 case fail restoration. |
| Prior weight 33 | 0 / 32 | 0 | 0 | No true roots and a different discrepancy pattern. |

### Predictions tested on 256 variants

For each failure use 16 uniform amplitude scales, 16 changes of one amplitude, 16 moves of one support position and 16 translations. The perturbations repeat the earlier restoration recipe. They are related inputs and cannot estimate a population failure rate.

1. Development failed for every scale and single-value change. Moving a position or translating passed every time. In all 33 failures including the original, subtract the true locator times the usual weight-30 padding. The difference and its derivative vanish together at exactly the field elements 0, 1, 216, 217, 364, 365, 436 and 437. These form a binary subspace. Trace the degree-16 residue modulo the product of their squared linear factors. The agreement at those sites does not locate a faulty FFT stage.
2. Confirmation had padding X(X² + X + 3431)². Among the first 2,048 lanes this occurred once. The other 264 divisible weight-30 cases used X(X² + X + 3633)(X² + X + 3854). All 16 uniform scalings retained the repeated factor and failed. All 48 other perturbations had no repeated factor and passed. A repeated factor makes inversion of the derivative modulo the whole polynomial impossible. Whether the Q900 inverse depends on that operation at this cut remains unproved. Change padding coherently while retaining the same syndrome and evaluator to test causality.
3. Both weight-17 samples had matching padding. Every one of the 64 variants failed restoration with correct support and without a repeated factor. Trace their inverse separately.
4. Weight 33 failed only under uniform scaling. The original and all 16 such changes lacked the eight-site signature. They had no simultaneous field zeros of the difference and derivative using the weight-33 control padding.

### Full-circuit phase challenge

[Initial pair](evidence/dqi-root-invariants-20261212/response-36071-36071.json) · [Changed simulator seed](evidence/dqi-root-invariants-20261212/response-36073-36071.json) · [Changed mask background](evidence/dqi-root-invariants-20261212/response-36073-36073.json)

With the unchanged KMB flip each of the 12 mask bits separately at every true support position and every unobserved position. Each lane gets its own random mask. Compare the raw phase XOR within the pair to the corresponding error bit. Keep the same simulator seed within a pair and unchanged padding lanes as controls. All final value differences stayed fixed. Changing the simulator seed alone changed no differential responses. Changing mask backgrounds changed responses at 71 positions in development and 72 in weight 33. This rules out a fixed incorrect linear mask word as a sufficient explanation on those probes. Confirmation and both weight-17 cases matched every tested response despite value failure. Constant phase offsets can cancel in a difference. The [individual outcome tests](dqi-restoration-12-12-2026-22-10-42.md) remain necessary.

## Rechecking the economic argument

[Independent and concatenated scans](evidence/dqi-root-invariants-20261212/opportunities.json) · [Development](evidence/dqi-triple-fusion-20261212/development-comparison.json) · [Confirmation](evidence/dqi-triple-fusion-20261212/confirmation-comparison.json)

The optimistic single-CCX deletion scan found 31 opportunities in stage 9, ten in stage 11 and 294 in stage 13. A single scan across all 69,836,333 lines still found 335. This model allows free phase and classical repairs and checks displacement through unguarded affine updates to measurements. It supplies no simultaneous circuit and does not exclude other rewriting methods. Even 335 actual mean savings would project to only 33.58677 on development with the same failure count.

The required fractional reduction of a single price is 1 − (score / 33.6)³. Keep the other two costs and the observed penalty fixed. The inverse-square-root verifier charges width times mean Toffoli equivalents including rotation synthesis.

| Draw | Q900 mean gates needed as savings | Q36 equivalent savings | Chemistry cost savings | Projected score after four Q36 equivalents |
|---|---:|---:|---:|---:|
| Development | 707.896 | 3.7401 rounded up | 546,870 rounded up | 33.60174744 |
| Confirmation | 705.898 | 3.7295 rounded up | 545,330 rounded up | 33.60181822 |

Test data-dependent carry or measured cleanup on the [Ertuğrul Özer Q36 source](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md). Include all rotation charges and confirm width. A change in failure penalty can erase this narrow margin. These are projections. No circuit, full score or certificate changed.

The [order-13 result](dqi-arithmetic-12-12-2026-22-27-38.md) also extends to two degenerate slopes. For slope 0, the second input has at most five independent forms across three orbits and two extra terms. A nonzero vector in their common kernel contradicts field multiplication. For slope 12, sum all 13 translates under (ωx, ω⁻¹y). The target is unchanged in characteristic two. Each full orbit then contributes one scalar form times one fixed vector, the sum of its output vectors. Each isolated term still contributes at most one output direction. Five directions cannot span the 12-dimensional product image. This reasoning excludes only the specified orbit family. The earlier ninefold expansion of one joint construction gives no lower bound on other three-layer formulas.

## Reproduction and change log

The new tools separate native replay from portable decoding to allow reanalysis without repeated simulation. The complete KMB differential test runs in two groups to bound memory. The position calibration, word calibration and perturbation analysis share a single instrumented execution. Keep the large packed probes on E-backed storage. With the frozen Python 3.13 environment and the project root, src and tools on PYTHONPATH, run the following using the same paths as in the prior restoration study.

```bash
python tools/dqi_root_invariants.py "$BACKEND" "$CONTROL" "$STAGES" "$FRESH"
python tools/dqi_scan_polynomial.py "$FRESH" "$FRESH/polynomials.json"
```

The portable tests reject ambiguous position signatures, a holdout mismatch, corrupted, singular or incomplete word maps and malformed probes. They check interpolation and the repeated factor. Pyright and Ruff passed. The focused suite passed 15 tests and four subtests. The review leaves the first loss and the 33.6 paired certification open.
