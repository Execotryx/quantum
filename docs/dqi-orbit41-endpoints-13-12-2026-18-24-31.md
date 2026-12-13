# Endpoint synthesis for 41 binary products

Created 13-12-2026-18-24-31, Asia/Qyzylorda. Follow-up to the [four-dimensional audit](dqi-four-dimensional-obstruction-13-12-2026-18-03-46.md) on codex/dqi-bounded-synthesis. The [experiment](../openspec/changes/investigate-bounded-dqi-synthesis/orbit41.md) increases the solver limit from one second to 300 seconds per full-field list. Earlier patch budgets remain unchanged.

## Decision

The primary list H plus 2048 and 1430 is impossible for one layer of binary products with those output labels, even allowing mixed-bank inputs and arbitrary linear repairs. The [solver receipt](evidence/score338-20261213/endpoints/orbit-1430.json) records UNSAT in 0.080 seconds after building the constraints, 2.55 seconds total. Its earlier result was a timeout. The decisive change is a necessary pair constraint, so the timing does not measure a speedup on identical models.

The [fallback H plus 2 and 373](evidence/score338-20261213/endpoints/orbit-373.json) reached the 300-second limit (300.68 seconds in the solver including shutdown, 303.10 total). At indices 9 and 22 only two of eight determinant assignments survived. They admit 36 and 72 ordered cross-bracket matrices respectively. Neither local option establishes compatibility with the other 39 terms. The timeout leaves this list unresolved.

No exact 41-product circuit emerged for native testing. Both native layouts were exercised with the original and seven-point controls. There is no basis for a new decoder build or certification.

## A short certificate independent of Z3

Use canonical GF(4096) with modulus 0x1053 and the [ordered output labels](evidence/score338-20261213/orbit41.json). H contains 39 powers of 2 with exponents 105i. For the two endpoints of term i write the field vectors as u and v. Write [u,v] for their two-by-two determinant and gᵢ = [u,v]. A binary selector x is the linear functional z ↦ Tr(sz) with the corresponding field element s. At weight 12 the 24 active endpoints are a symplectic basis for the inverse polar form. Consequently Tr(gᵢ/s) = 1 for each active term. Between two distinct active terms the same trace is zero for every cross bracket.

Consider the terms at **zero-based indices 8 and 34**, with labels 1955 and 2232. Direct enumeration of all 4,095 selectors gives 30 tight selectors. Of these, nine hit the first term and twelve hit the second. Eight hit both (272, 293, 390, 595, 688, 867, 1040, 1811). Individual trace constraints alone restrict g₈ to 39, 813, 1198, 1956, 2486, 2748, 3391 or 3637 and force g₃₄ = 2748. The shared zero constraints put all four cross brackets in the same four-dimensional space S of 16 elements.

For endpoint pairs (u,v) and (w,z), the identity

```
[u,v] [w,z] = [u,w] [v,z] + [u,z] [v,w]
```

holds by expansion in characteristic two. The binary functional L(t) = popcount(3917 AND t) mod 2 vanishes on **all 256** products of elements of S. It is one on **all eight** possible left sides. This contradicts the identity, independently of the global affine elimination. The [test](../tests/test_dqi_orbit41.py) enumerates these small sets directly. This exclusion also transfers under a change of physical coordinates. Other label lists and multilayer circuits remain open.

## Implementation and physical controls

The [endpoint driver](../tools/dqi_orbit41.py) solves the combined inverse and field equations by binary elimination. Its stored rows give each determinant's constant followed by the effect of each shared free bit. The primary has rank 469 with 23 free bits out of 492. The fallback has rank 450 with 42 free bits. These bits parameterize determinants only. For each pair with at least seven independent shared constraints the driver projects the same affine solution onto both determinants. Their product must lie in the span of products from S. A pair with no allowed values adds an explicit contradiction to the solver.

The full encoding keeps both endpoint words per term. It enforces the determinant equations, all four cross pairings per pair on every tight selector, and the 276 alternating coefficients in the trace-dual basis. The three nonzero binary forms in an endpoint plane can be ordered because changing basis preserves its polar contribution. Boolean squares are repaid by linear gates. The fixed 42-product control bypasses ordering to preserve its original bytes. It passed the same field and polar constraints. A candidate must also pass independent coefficient checks before native testing.

| Native layout by call count | Original CX | Seven-point CX | CCX each | Width each |
|---|---:|---:|---:|---:|
| 1,308 | 716 | 1,272 | 42 | 36 |
| 2,187 | 836 | 1,254 | 42 | 36 |

All four [serialized controls](evidence/score338-20261213/endpoints/control.json) passed 144 basis pairs and 112 seeded dirty-accumulator lanes each, including exact values, phase and second-application restoration. Both seven-point KMB hashes match the earlier receipts. Their additional 556 and 418 CXs buy no charged-gate saving.

## What remains of the orbit family

After the two endpoint runs, the [family screen](../tools/dqi_orbit_pair_screen.py) reproduced all 1,420 ordered joint passes from 429,975 trials. For pairs sharing at least seven independent inverse constraints with a proper product span, it also counts actual two-product sums. For a given target determinant t and n(v) ordered ways to write v as one product in S, the count is the sum of n(v)n(v XOR t) over v. This can reject a determinant that lies in the span but requires more than two products.

| First failure or remaining status | Ordered lists |
|---|---:|
| Empty pair projection after the product-span test | 348 |
| No two-product realization after the span test | 72 |
| Still open under these checks | 1,000 |

The [survey](evidence/score338-20261213/endpoints/pair-screen.json) groups lists under exchange of the two extras, field Frobenius and global multiplication by an element of H. These preserve H and transport field multiplication by an invertible change of coordinates. Of 69 classes under those transformations, 51 survive. Each conflict row gives both added labels, two zero-based indices and the failed check. Each survivor row gives the joint rank and a representative pair. This is a necessary screen. It omits pairs below the shared-rank threshold and does not solve different pairs simultaneously.

**Next experiment.** The three highest surviving ranks are all 466, leaving 26 free determinant bits. Their added labels are the three pairs from 99, 299 and 328. They have the same tight selectors because 99 XOR 299 equals 328. At indices 9 and 35 all three force determinants 4056 and 3657. The [normalization test](../tests/test_dqi_orbit41.py) enumerates all 36 possible cross-bracket matrices and obtains exactly one orbit under independent binary basis changes of the two endpoint planes. A future solve can fix the row-major matrix to (1508, 1067, 914, 1508) and the first plane's ordered endpoints to (1,0) and (0,4056) by a determinant-one field transformation. The matrix then determines the second plane. Remove any conflicting endpoint ordering on these two terms and retain the linear repair. This is a search reduction, with no endpoint solve or circuit claim for these three lists.

## Score sensitivity

The [comparison](evidence/score338-20261213/endpoints/comparison.json) takes the worse of the two pinned companion prices at Q900. Full coverage means removing one charged operation at each of 3,495 sites without additional overhead.

| Scenario | Zero errors | One error | Two errors |
|---|---:|---:|---:|
| Reference model, 42 | 33.63114 | 33.57981 | 33.53637 |
| Hypothetical 41 | 33.75599 | 33.70447 | 33.66087 |
| Hypothetical 41 plus 15 net Q36 savings | 33.85766 | 33.80598 | 33.76225 |

Even zero errors would leave 41 alone below 33.8. None of these scenarios is a new score. The [existing paired archive](v259-paired-submission-13-12-2026-03-28-30.md) and decoder remain unchanged.

## Reproduction

Use the [frozen Linux setup](dqi-bounded-synthesis-13-12-2026-15-38-41.md#replay-and-next-decision), the pinned backend and a fresh WORK directory. The [registration](evidence/score338-20261213/endpoints/registration.json) records hashes, versions, seed and budget. The family analysis is separate from the serial endpoint solves.

```bash
python tools/dqi_orbit41.py "$BACKEND" "$WORK"
python tools/dqi_orbit_pair_screen.py "$WORK/pair-screen.json"
python -m pytest -q tests/test_dqi_orbit41.py tests/test_dqi_bounded_synthesis.py tests/test_dqi_mixed_patch_bound.py
openspec validate investigate-bounded-dqi-synthesis --strict
```

All 24 focused tests passed with the isolated solver installed. Ruff, Pyright and strict OpenSpec validation passed. A separate check with the pinned native field implementation reproduced all 256 zero and eight one evaluations of the separating mask.
