# Degree-35 nonlinear wire recovery and folded DQI research

## Inverse-square-root wire recovery

The public Q36 circuit credited to Ertuğrul Özer has full affine wire rank
at the selected cuts. The new screen searches for quadratic decoders from
the remaining wires on the pinned all-zero HMR branch. It computes a basis
of relations from roughly 8,200 directed and sampled inputs, then computes
the null space of the basis residuals over all **3,133,452** legal values.
This gives the exact full-domain quadratic relations on that branch. At the
last rotation, two of the sampled decoder choices failed on 458 and 487
inputs. Computing the full residual null space recovered different, exact
relations for those wires.
[Replay driver](../tools/invsqrt_q36_quadratic_cut.py)
· [Original Q36 phase and arithmetic bounds](degree35-phase-and-angle-resource-bounds-10-12-2026-07-33-00.md)

| Native cut | Sample relation dimension | Full-domain relation dimension | Recoverable wires and minimum product counts |
| --- | ---: | ---: | --- |
| Prefix at line 7,031 | 4 | 4 | `q22` with 1 product |
| Last fine rotation at line 11,643 | 14 | 6 | `q18` or `q19` individually with 2 products |

Neither cut admits joint quadratic recovery of two wires from the same
remaining 34. Any rewrite that retains these value traces and achieves Q35
with this representation would have to switch encoded wires between the
cuts. The observed charged work would price around **58,458** at Q35 with
the current margin, about **1,978** above the conditional 230M-chemistry
allowance. A viable source change needs both the complete change-of-wire
schedule and lower arithmetic or rotation cost. This is a fixed-branch
data relation and cost projection. It does not establish emitted width or
phase equivalence across measurement outcomes.
[Prefix receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-quadratic-prefix-cloud.json)
· [Last-rotation receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-quadratic-cut-cloud.json)
· [Companion cost allowances](degree35-companion-resource-gates-10-12-2026-06-42-00.md)

The receipts and registrations matched byte for byte between E-backed WSL
and Cloud Shell. Pyright, Ruff, four focused tests, and both strict OpenSpec
validations passed.

## Alternative v245 chemistry product sharing

A local binary-rank screen tested target-aware sharing of paired mixed
products, with the restriction that each product removes its full rank
from every output it serves. On the hardest slot, sharing directions from
the tested output basis and its one- or two-vector combinations still
needed at least **255** gates against the shipped **245**. The resulting
family floor was **3,867** per pass even with low-side setup, shared mixed
products, and phase repair granted for free. The current **3,223**-gate
family and the **2,848**-gate allowance both beat that floor. This bounds
the specified elimination strategy, while the shipped `groups` compiler
can temporarily preserve or increase output rank.
[Exact sharing receipt](evidence/aggregate36-20261126/chem-v245-j5-target-monotone-sharing-wsl.json)
· [v245 chemistry source and loader credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

## Additive-pair folding for DQI

Write `Y = X² + X` and `D(X) = A(Y) + X B(Y)`. The paired norm
`D(X) D(X+1)` is `A(Y)² + A(Y)B(Y) + Y B(Y)²`. The local GF(4096)
fixture matched **8,192** field cases. It includes a double-occupancy case
with roots 6 and 7. When both independent mask parities are one, a
single-root orientation alone yields the wrong phase. Uniform weight-35
support on the nonzero field coordinates has a **13.63%** chance of at
least one paired collision.

Taking the related Syed Asad Ali point body as a comparator, the most
favorable per-pair estimate saves ten gates across each of 2,047
doubletons. It grants orientation and collision flags for free before
charging the norm convolution. Two 1,470-gate norm directions and the
12,479-gate development gap leave **5,051** gates for those flags, routing,
and cleanup. The saving needs a separate mapping to Tony Li's exact native
point body to be credited there. A fixed binary linear orientation
dictionary for arbitrary 35 occupied pairs needs at least **139** bits,
while the two coefficient banks leave 60 bits at Q900. An adaptive shared
orientation representation must come inside that remaining width and
gate envelope before native decoder work.
[GF(4096) fixtures and resource derivation](evidence/aggregate36-20261126/dqi-folded-norm-orientation-wsl.json)
