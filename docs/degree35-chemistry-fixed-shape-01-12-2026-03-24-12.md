# Fixed-shape chemistry screen for score 35

The previous 126-row merge exceeded the physical two-body limit even after
relaxing the coefficient fit to its entire retained projector span. This
screen starts from the frozen v227 `(9,127,46)` factorization to measure
whether directions outside the existing basis can create accuracy margin at
the current shape before changing the loader or dropping projectors.

The opening round uses the four registered seeds with one proposal per
lane. It keeps an unchanged two-body word table as the refit control and
selects 8, 32, or 128 rows for moves of 0.002, 0.01, or 0.05 radians,
respectively. It compares the continuous proposal to the decoded
seven-bit proposal before fitting up to 32 coefficient evaluations per
lane. A bounded identity-offset rescaling targets the energy gap. Each
lane reconstructs its one-body target after refitting, compares fresh
encoded eigenvectors against the original word initializer, and checks
single-word edits using the exact frozen-assignment error change. The
final residual uses the pinned verifier's current eigenvalue assignment.

The two residuals, normalization, gap and regeneration gate determine
snapshot eligibility. The best feasible points are retained by a Pareto
comparison of decoded effective normalization and XOR-transition count.
The latter measures a property of the table and has no direct conversion
to native Toffoli counts. Later loader pricing requires the frozen NPZ
and angle family together.

## Google Cloud results

The pinned evaluator reproduced the v227 controls of **0.01999999977 Ha**
and **0.01999999975 Ha** for the one- and two-body residuals. The analytic
directional derivative of the squared two-body residual was
`-0.00088048607` and the centered finite difference was `-0.00088048751`.

| Lane | Continuous two-body (Ha) | Decoded before refit (Ha) | Refitted two-body (Ha) | Regenerated one-body (Ha) | Effective normalization | XOR transition bits |
|---|---:|---:|---:|---:|---:|---:|
| v227 control | 0.02000000 | 0.02000000 | 0.02000000 | 0.02000000 | 46.91066 | 323,952 |
| 35101, unchanged basis | 0.02000000 | 0.02000000 | 0.01992855 | 0.01994559 | 47.87324 | 323,914 |
| 35102, 8 rows | 0.02041102 | 0.02015734 | 0.02008145 | 0.02169450 | 47.89382 | 323,810 |
| 35103, 32 rows | 0.06250760 | 0.05200377 | 0.05110896 | 0.08874590 | 48.82544 | 321,784 |
| 35104, 128 rows | 0.62380065 | 0.56128151 | 0.47683403 | 0.16564271 | 111.04553 | 320,522 |

Two cloud runs reproduced every decision. The opening run took
102.1 seconds and peaked at 1,061,836 KiB process RSS with one BLAS
thread. The replay took 103.7 seconds and peaked at 1,049,796 KiB
with two threads. The replay snapshot also stores the decoded
two-body orbitals in its NPZ and binds that snapshot to the report
by SHA-256. The source and snapshot hashes matched on download.
[Opening receipt](evidence/aggregate36-20261126/chem-resource-v227-opening-cloud.json)
[Replay receipt](evidence/aggregate36-20261126/chem-resource-v227-replay-cloud.json)

The unchanged-basis refit passed the official numerical limits but
missed the interior margin. Its effective normalization increased
**2.05%**. At the incumbent width and charged gate count, that would
increase the projected chemistry cost from **249.04M** to **254.15M**.
It would need a saving of **1,246 charged equivalents** at the same
width to reach **230M**, compared with **1,002** for the control. The
38-bit proxy saving does not establish a native saving.

All three finite moves increased the continuous residual before
quantization. Quantization softened those increases, and the same three
lanes failed both decoded residual limits after refit. This rules out
these three finite proposals. The next direction experiment needs an
exact residual line search for the selected block, followed by a
decoded lattice neighbor check. It should also control the energy gap
as an objective because the unchanged-basis refit moved the gap from
**3.914898** to **4.076103** and raised the complete cost multiplier.

## Research for the next screening round

Nagel et al. select rounding directions using the task objective and a
local second-order model in neural-network quantization. For chemistry,
the analogous decision variables are neighboring Givens words, and the
loss can be computed exactly for a single changed projector with frozen
weights. A bounded local poll over legal words also follows the granular
search idea in Audet et al. These are method transfers. The published
results provide no chemistry feasibility or resource estimates.
[Nagel et al., ICML 2020](https://proceedings.mlr.press/v119/nagel20a.html)
[Audet et al., NOMAD 4](https://arxiv.org/abs/2104.11627)

For a single projector change, let `d` be the change in its packed
feature, `w_c` its channel weights, `g_c` the current packed factors
in that group, and `E` the packed Gram residual. With
`z = sum_c w_c g_c` and `a = sum_c w_c²`, the exact Gram change is
`D = zdᵀ + dzᵀ + a(ddᵀ)`. Score an integer proposal by
`2<E,D> + ||D||²`. Low-rank contractions suffice to evaluate the
expression, and a direct tensor evaluation can check the winner.
Before ranking by resource proxy, recompute the residual after each
accepted edit so interactions among edits enter subsequent polls.
