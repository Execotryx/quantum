# Companion resource gates for score 35

## Source and release budget

Tony Li's twice-rebuilt DQI member `4b5721411adc` has a v245 catalog
multi-draw cost estimate of **305.794B**. With inverse square root at
**56,000** and chemistry at **230M**, that price projects **35.09958**
with **0.85%** cost-product headroom. It allows **56,479.32** for inverse
square root at chemistry 230M, or **231.969M** for chemistry at inverse
square root 56,000. At the observed mean of 316,131.22 gates per shot,
two DQI failures in a 102,400-shot role fit the pair and three exceed it.
Release still requires two complete verifier roles with the exact selected
members. The development registration separately asks for five percent
headroom. [Budget definition and measured controls](degree35-joint-cost-screen-27-11-2026-04-37-37.md)
· [v245 catalog](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/245)

Astra's exact v227 wire replay reduces the speculative Frobenius-linked
cube substitution ceiling from **49,687** to **98** static CCXs. The
replay matched all eleven registered 900-by-1,024 wire matrices. The
98 includes 14 gates inside inactive guards and grants a correct cheap
cube to every surviving window. Direct subfield replacements priced at
15, 9 and 6 CCXs also give zero savings. This supports focusing on the
companion costs while retaining the source-built DQI for pricing.
[WSL linked-bank receipt](evidence/aggregate36-20261126/dqi-v227-frobenius-native-window-rank-wsl.json)
· [WSL subfield receipt](evidence/aggregate36-20261126/dqi-v227-subfield-direct-mac-window-wsl.json)

Rithvik Redrouthu's v5 generator offers a separate Q890 source path.
Acceleratorer reports an external rebuild at **309.449B** with zero
errors on one 102,400-shot draw. The v245 multi-draw estimate of
**309.800B** would require inverse square root at **55,749.13** with
chemistry at 230M. The upstream build requests about **40 GB RAM**.
The expanded dataset includes James Day-derived source with permission
attributed in the NOTICE. Local admission would need to reconcile that
specific permission and the missing packed kit with the current source
rules. [Rithvik's source](https://www.kaggle.com/datasets/rithvikredrouthu/qcc-milestone-generators/versions/5)
· [External rebuild receipt](https://github.com/Acceleratorer/quantum-circuit-compilation-clean/blob/main/evals/2026-11-30-exp102-rithvik-dqi-source.json)

## Q36 stage profile and phase band

Syed Asad Ali's exact Boolean guard counter gives **1,433.25** mean
Toffoli-like gates, **4.5** T-like gates and **33** fine rotations for
the pinned Özer circuit. The first and last fine rotations delimit
**645.50** mean gates before phasing, **64.00** in that phase window,
and **723.75** after it. The exact mean agrees with the previous
1,048,576-shot estimate. [Pinned Syed source and attribution](../third_party/invsqrt-syed-v12/SOURCE.json)

All **3,133,388** target intervals from input 65 through the maximum
lie strictly inside the same eighth-turn band. An assignment of the
fine-rotation control bits reaches at most one phase in that band when
shifted by an exact Clifford/T phase. The disjoint official intervals
therefore require **22** unconditional fine rotations. At the largest
possible synthesis margin and the exact arithmetic mean, that gives
**56,855.72** as the cost floor. Keeping the original 33 fine rotations
gives **59,562.12**. Both the 56,000 development allocation and the
56,479.32 companion ceiling require cheaper arithmetic or a different
schedule. [Cloud stage and phase-band receipt](evidence/aggregate36-20261126/invsqrt-v245-band-profile-cloud.json)

The vendored Syed audit found zero affine replacements across all
legal inputs with its seeded measurement sample. It found **197**
recomputed product pairs, each spanning a 36-wire peak. One additional
wire can hold at most five of those reported pairs through to their
later use. The resulting reduction falls below the **156.70** mean
gate equivalents needed at Q37 at the incumbent price. The same audit's
phase merge found zero identical fine-rotation predicates. A separate
fixed-zero-outcome width replay reached affine rank **36** at **279** of
425 selected cuts on 8,215 legal inputs, with restored input and clean
scratch. Lowering the width across those cuts requires changing the
representation beyond a fixed affine wire encoding.
[WSL width witness](evidence/aggregate36-20261126/invsqrt-v245-affine-width-wsl.json)

The literature search checked low-workspace square-root and divider
paths. The published non-restoring divider comparison measures 152
qubits for its 32-bit count-optimized example. The admitted Syed RN3
root alone uses 39 qubits in its isolated proof. Those resource counts
exceed the Q36 allowance for a direct splice.
[Quantum divider design-space study](https://arxiv.org/abs/2403.01206)
· [RN3 native root proof](../third_party/invsqrt-syed-v12/src/src/work/c10/narrow/arithmetic_round2/research/root_normalization/native_rn3/README.md)

## v245 chemistry rows and resource steps

The v245 control has 127 projectors per group, 6,422 fixed gates and
3,223 ANGLE gates per pass at Q405. Dropping to 111 projectors would cut
the fixed charge to **5,985** and raise the 230M loader allowance to
**3,066 whole gates per pass** at the control effective normalization.
That requires at least **157 fewer gates** per pass. The 95-row resource
model gives **227.633M** even with the original 3,223-gate loader price.
The reduced shapes need new legal factorization and loader evidence.

The omission driver constructs signed dual witnesses for the frozen
decoded projector rows. Every operator fitted in a retained span is
orthogonal to the witnesses for the omitted vectors. The driver bounds
the corresponding principal Gram eigenvalues with positive weighted row
sums, using only the allowed number of omitted entries per group. It
adds the residual outside the full dictionary span. The two environments
reproduced the exact working-precision output.

| Rows per group | Residual floor for any frozen subset |
|---:|---:|
| 119 | 0.01906784 Ha |
| 111 | 0.02330386 Ha |
| 95 | 0.02946300 Ha |

The 111- and 95-row floors exceed **0.020 Ha** even with unrestricted
fitted coefficients in the retained span. For a passing 111-row
candidate, its two-body operator must contribute at least
**0.00330386 Ha** outside the corresponding frozen span by the
triangle inequality. This is a gate for moving projectors during a fit.
[Driver and cloud receipt](../tools/chem_v245_omission_bound.py)
· [Omission bounds](evidence/aggregate36-20261126/chem-v245-omission-bound-cloud.json)

The retained-table screen found zero affine substitutions or pair-fusion
savings across all 3,223 existing loader predicates. Maoxin's v4
notebook copies nine loader KMBs from Aaron Flouro's compiled archive
and decodes the other six complete KMBs. Özer's assembly publishes the
exact factorization and verifies the compiled family. A regenerated
loader family needs its own source construction and two build receipts.
[Native predicate-rank evidence](evidence/aggregate36-20261126/chem-v245-frozen-predicates-rank-wsl.json)
· [Maoxin's loader assembly](https://www.kaggle.com/code/maoxin123/qcc-33-627-3-223-ccx-chemistry-loader)
· [Özer's verified factorization](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62700-sota-apex)

## First movable B111 fit

The registered fit used reference channel pursuit to initialize
`(9,111,45)` and jointly optimized all projector directions and weights.
It reached the 128-evaluation cap. The best two-body residual fell from
**0.38183446 Ha** to **0.06694692 Ha**, with **0.13398870 Ha** of operator
movement outside the initial span. Cloud Shell and WSL produced the
same best checkpoint hash and residual trace. The result remains above
the **0.019 Ha** continuous gate for a loader build.
[Registration](evidence/aggregate36-20261126/chem-v245-b111-movable-registration-cloud.json)
· [Cloud decision](evidence/aggregate36-20261126/chem-v245-b111-movable-decision-cloud.json)

An unrestricted refit in the final continuous span has a working-
precision lower bound of **0.02653240 Ha**. Encoding those orbitals
with the retained Givens tree at seven-bit precision raises that floor
to **0.08104119 Ha**. The next geometry study must account for the
decoded projector span while fitting. The measured result applies to
this initializer, checkpoint and quantization rule.
[Final-span comparison](evidence/aggregate36-20261126/chem-v245-b111-movable-span-wsl.json)
