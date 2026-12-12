# DQI restoration and arithmetic compatibility

12 December 2026, Asia/Qyzylorda. Investigation of [the merged triple compiler and paired results](dqi-triple-fusion-12-12-2026-19-27-03.md) at `9065cb1888a82cce8d659715ca7f95fb70fca626`. This report adds local native diagnostics, a source overlap audit, a restricted field-formula search and cost projections. No candidate or certificate changed.

## Decision

Investigate restoration and arithmetic independently. First repair the decoder's **value and measurement phase together**. Freeze the corrected behavior as the reference for arithmetic work. A change proved equivalent to the faulty decoder on every input will retain its faults. The existing equivalence checker is suitable for preserving unaffected intervals. A different algebraic formula needs a tensor or polynomial proof because the checker treats distinct AND expressions as independent symbols.

The 708-gate target is a performance constraint shared by all changes. It applies to the specific Q900, one-error comparison. It does not represent an additional optimization to add to the others. The largest triple's original 85-product goal falls short on its own. A 41-term field multiplier is an open mathematical problem in this investigation. The triple and multiplier routes can be composed with explicit accounting.

## 1. Failure replay and phase

The [development replay](evidence/dqi-triple-fusion-20261212/development-replay.json) used 400 exact candidate batches. I ran [the same replay tool](../tools/dqi_triple_replay.py) for confirmation with the [registered](evidence/dqi-triple-fusion-20261212/registration.json) candidate, control, backend and confirmation salt. The [confirmation failure](evidence/dqi-compatibility-20261212/confirmation-replay.json) also occurs in the original decoder. Each replay located one value failure. The original was tested on that exact batch with identical input and measurement seeds. This avoids the change in the verifier's seed stream when a KMB digest changes.

| Draw | Zero-based shot | Error weight | Syndrome bits changed | Equal candidate and original changes |
|---|---:|---:|---:|---|
| Development | 17,406 | 30 | 427 | Yes |
| Confirmation | 62,854 | 30 | 405 | Yes |

Both changed all 70 syndrome words. The [two historical field-3 cases](evidence/dqi-field3-bridge-20261212/failure-replay.json) extend this to weights 17 and 33. The native control for the following tests was the original Q900 v2 decoder from [Tony Li and Areeb Ali](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2), KMB SHA-256 `4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52`. Inputs came from the pinned DQI verifier with native kickmix on Ubuntu-Quantum-E, Python 3.13. The hashes of the [backend and verifier](evidence/dqi-field3-bridge-20261212/registration.json) remain the original ones.

**A final bit correction alone is insufficient.** The verifier's `verify` computes value failure from syndrome or scratch, then counts raw phase disagreement only outside that set. In [2,048 conditional repeats](evidence/dqi-compatibility-20261212/masks.json), each failing syndrome produced exactly its original XOR difference for all tested masks and seeds. The scratch and mask registers were clean. Raw phase was wrong in 1,023 repeats, including 248 of 512 with the original masks. These are deliberately selected failing inputs. They do not estimate the benchmark failure rate. A terminal correction that only toggles the wrong output bits would expose those raw phase failures.

The [stage replay](evidence/dqi-compatibility-20261212/stages.json) concatenated the 15 original stages, checked the original assembly hash, and matched the unsplit circuit's final qubits, masks and raw phase. Each of eight fixed inputs was repeated 32 times in the same batch. Quantum values were identical across replicas at each stage boundary. Intermediate raw phase varied on passing and failing inputs. At stage 13, `decoder_return`, the passing controls for weights 30, 30 and 33 had repaid phase. The failing cases retained varying raw phase through stage 14. The additional weight-17 case also failed. This identifies a late observable difference. It does not identify the defective instruction. A faulty forward representation could already have made reversal impossible.

### Separate failure classes

The [weight sweep](evidence/dqi-compatibility-20261212/forced-weights.json) used 256 forced draws at every weight 0–35. All 4,352 shots at weights 1–17 failed values. Weight zero had 123 phase failures. All 4,608 shots at weights 18–35 passed. The four archived failures were examined separately. Under the native weight distribution, weights 1–17 together account for about 0.079 expected inputs per 102,400 shots. Fixing only this region leaves both observed score failures untouched.

[Controlled perturbations](evidence/dqi-compatibility-20261212/perturb.json) give the following value failures out of 256 per cell, with zero masks and a fixed simulator seed. The first two columns include identity at index zero. Scaling multiplies every nonzero field value by the same nonzero element. Shifting translates all positions cyclically.

| Input | Scale | Shift | New values on same positions | Move one position | Change one value |
|---|---:|---:|---:|---:|---:|
| Development, weight 30 | 256 | 1 | 256 | 0 | 256 |
| Confirmation, weight 30 | 256 | 1 | 0 | 0 | 0 |
| Prior weight 17 | 256 | 256 | 256 | 256 | 256 |
| Prior weight 33 | 256 | 1 | 0 | 0 | 0 |

The development case is sensitive to the set of positions alone in these tests. Confirmation and the earlier weight-33 case are sensitive to relative values as well. No common position is present across all four. [Additional fixed-position tests](evidence/dqi-compatibility-20261212/positions.json) found 0/1,024 errors at weight 30 with position 1330 present, 1/1,024 with position 4050, 0/1,024 at weight 33 with 4050, and 0/1,024 unconditioned at weight 30. Neither position alone reliably triggers failure. A fixed cyclic shift is also a permutation of the uniform position distribution at each weight. It can move these failures elsewhere without improving expected performance.

Next trace the locator and evaluator independently. For the development case compare a changed amplitude with a single moved position. For confirmation compare uniform rescaling with a relative amplitude change. At successive cuts check leading coefficients, divisors, pole routing, retained spills and the first wrong reconstructed word against independent field arithmetic. At each HMR keep the original outcome, value and downstream sign repayment. Require exact restoration and raw phase on failed inputs and their passing neighbors under multiple masks. Keep low weights as a separate fallback problem. The evidence does not establish a particular pole or pivot defect.

## 2. Required net saving

The [budget](evidence/dqi-compatibility-20261212/budget.json) uses both full receipts and the pinned `clopper_pearson_upper_bound` and `repetition_overhead` functions for 102,400 shots and log2 delta −128. For each role hold the two other member prices fixed. Divide the [baseline product](evidence/aggregate34-20261126/public-cloud-registration.json) by 33.6³ and those two prices to get the DQI ceiling. Divide by the new width squared and the repetition factor. Subtract that gate allowance from the role's measured mean and round up. The table uses the stricter of the two draws. Negative numbers are available overhead in mean charged gates per shot.

| Disjoint value + phase failures | Q899 | Q900 | Q901 | Q902 | Q904 |
|---|---:|---:|---:|---:|---:|
| 0 | −1,446 | −740 | −37 | 663 | 2,058 |
| 1 | 6 | 708 | 1,408 | 2,106 | 3,494 |
| 2 | 1,232 | 1,931 | 2,628 | 3,323 | 4,705 |
| 3 | 2,328 | 3,025 | 3,719 | 4,412 | 5,789 |

At unchanged Q900, eliminating the only failure and adding zero overhead projects to 33.62622 and 33.62629. One extra qubit leaves room for just 37 extra mean gates after a perfect repair. With one error, 708 at Q900 or 706 on confirmation alone are break-even figures. A stronger engineering target is the existing 1% improvement, about 3,162 net gates at Q900, which covers the three-error scenario at these prices. New circuits change the sampled inputs. No projected margin guarantees a future score.

## 3. Triple feasibility and overlap

The [3,072-shot control test](evidence/dqi-triple-fusion-20261212/control-rank-v2.json) gives an exact tradeoff for retaining whole original middle groups in the observed span. After adjoining the largest triple's endpoints and reset values, the first operand bank contributes zero extra dimensions. The second bank contributes 384 dimensions even after any one of its 33 groups is omitted. Each group contributes at most 12. Therefore every set of 32 groups is independent in the quotient, and every smaller subset is independent as well. Keeping k ≤ 32 groups requires at least 67 + k whole field products. All 33 require at least 99. This reasoning assumes fixed affine value maps and at most 12 accessible output coordinates per product. It does not constrain unrelated nonlinear representations or establish a synthesis.

| Largest triple, unchanged width | Net saving before overhead | Necessary middle groups to change |
|---|---:|---:|
| 99 → 85 at 42 gates per product | 588 | ≥15 |
| 99 → 85 with all 85 at 41 gates | 673 | ≥15 |
| 99 → 82 at 42 gates per product | 714 | ≥18 |

Thus 85 is a useful research milestone. Even with a 41-term multiplier inside that pilot it leaves 35 gates to find elsewhere. An 82-product route permits only six gates of overhead at the one-error threshold. A two-output recurrence bypassing the first intermediate remains a hypothesis. Test both outputs, the 48 HMRs and 76 ordinary resets, classical readers, full width and phase before pricing a splice.

The [source audit](evidence/dqi-compatibility-20261212/overlap.json) rehashed the assembly and rescanned all [3,495 identified sites](evidence/dqi-product-audit-20261212/sites.json) across six fragments. Every interval was disjoint within its fragment, with 42 unconditional CCXs and only X, CX or SWAP around them. All 567 products from the nine triples belong to the 1,308-site 0x1897 family. The other 741 sites plus the entire 2,187-site 0x13f3 family lie outside those windows. The audit uses original source coordinates before triple compilation.

A 41-term implementation confined to the 741 sites would leave 33 gates of overhead at Q900 with one error. Applying it just to the other family would leave 1,479. For d eliminated calls and m surviving sites shortened by one term, count 42d + m minus all overhead. If every surviving site qualifies, this simplifies to 3,495 + 41d. Recompute overlaps if restoration changes the decoder. The 708 threshold and 1% gate are evaluated on executed means at the complete width.

## 4. Field formula search

[Published degree-12 binary multiplication bounds, Table 1](https://lemmata.iol.berlin/gf128-rank/) give 34–42. I found no verified 41-term construction. [Earlier local tests](dqi-product-audit-12-12-2026-17-41-03.md) excluded up to three replacements in one mode. The [complete-orbit screen](dqi-joint-12-12-2026-18-02-59.md) covered a restricted symmetric class.

I extended the search to removing four forms in one tensor mode and adding three XOR combinations of those four, leaving both opposite modes free. [Results](evidence/dqi-compatibility-20261212/four-for-three.json) cover all 111,930 deletions per mode and 680 unordered coefficient triples with repetition per deletion. Across both templates and all three modes, 222,918 descriptions passed the minimum-distance screen. **Zero passed the necessary inverse test.** These counts include equivalent descriptions. This excludes the stated local span even for asymmetric replacements. New forms outside that span or larger edits remain open.

To reproduce, read the [three mode lists per template](evidence/dqi-product-audit-20261212/constraints.json). For each mode tabulate the active-bit mask for every nonzero 12-bit contraction by parity. Check the stored weight-12 rows. For each four-index deletion enumerate three masks with replacement from integers 1–15. Their parities against the deleted four bits give the three newly active terms. Reject if any new weight is below 12. Original weights above 15 cannot violate distance. For surviving choices, consider new weight-12 contractions drawn from original weights 12–15. Ignoring possible extra constraints from weight 16 weakens this test safely. Build each original slice M from the active outer products of the opposite two lists and invert by binary elimination. For each active term j a fixed linear functional on M⁻¹ must equal one on all such slices containing j, since the twelve contributing left and right vectors form bases. Reject any inconsistent system by XOR elimination of the augmented rows. The six unedited lists passed as positive controls.

A genuine 41-term formula would need all 144 input basis pairs and the transported output masks checked in both representations. For a disjoint linear frame with nonzero output direction d annihilated by both independent controls, a reversible basis change can put the two controls and target direction on separate wires, apply one CCX and undo the frame. Preserve affine offsets and endpoints, cap serialized size and test the full native circuit. The current exact-expression checker alone cannot certify alternate tensor decompositions. Prioritize new forms outside the deletion span and reject weak candidates by distance and inverse consistency before attempting full tensor synthesis.

## Native diagnostic details

Reconstruct the four exact batches with the registered verifier and seeds. Regenerate original positions and values using the same sampling order and verify their 70 moments against the recorded inputs. For each failing syndrome use simulator seeds 36071 and 36073, with 64 copies of the original mask, 64 zero masks and the last 128 masks of its original batch. Recompute parity against each mask. In the stage test use seed 36071, alternating failed and control groups of 32. For controls use batch seed +1 and the first matching weight, forcing the weight for the low-weight comparator. The sweep uses input seeds 94000 + weight and simulator seed 36071. Perturbation experiments use seed 210712 per case, shifts and generator exponents 0–255, 256 independent amplitude sets, then one moved position per lane cycling through the support and one changed amplitude per lane. Fixed-position trials sample the remaining support without replacement and recompute all moments and reference phases. These targeted probes do not contribute to either official score.
