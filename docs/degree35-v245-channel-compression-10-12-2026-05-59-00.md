# v245 frozen-angle channel compression

The public v245 chemistry control uses shape `(9,127,45)`, 405 task
qubits, and 6,446 charged ANGLE gates across both passes. Its full
component run passed 78,016 verifier trajectories at **244.221M** cost.
[Control and source credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

The PREPARE resource screen kept the 15 angle tables, batch size five
and seven-bit precision. It used the analytical lower bound **46.78617**
for the effective normalization. At the same ANGLE charge and task
width, the 35-channel layout is the largest of the tested layouts that
can fit the **230M** development budget. Its effective normalization
would have to be at most **47.03505**.

| Shape | Fixed charge | Cost at normalization floor |
|---|---:|---:|
| `(9,127,45)` | 6,422 | 243.828M |
| `(9,127,36)` | 5,706 | 230.261M |
| `(9,127,35)` | 5,628 | 228.783M |

The rank screen projects the shifted two-body target into the span of
the frozen projectors. The complementary residual is **0.01238065 Ha**.
Within the span, every candidate has positive semidefinite rank at most
`9 × 35`. The best unrestricted rank-315 approximation contributes at
least **0.01248433 Ha** there. Combining the orthogonal residuals gives
a working-precision floor of **0.01758234 Ha**. A separate dual-frame
projection isolates each group to test its rank cap. Its largest
single-group tail is **0.00059667 Ha** within the span. Accounting for
cross-group overlap leaves the shared rank-315 floor as the strongest
bound in this screen.

The lower bound admits the **0.020 Ha** accuracy limit. Direct channel
truncation gave **0.05166529 Ha**, so I registered one deterministic
200-iteration fixed-dictionary refit from that initializer. It reused
the existing Gram objective and evaluated both truncated offsets and
offsets fitted to recover the original contraction. Both offset choices
used the frozen one-body angle words. The control reproduced the native
two-body residual. The refit reached the iteration cap.
[Refit registration](evidence/aggregate36-20261126/chem-v245-channel-fit-reference.json)

| Checkpoint | One-body residual (Ha) | Two-body residual (Ha) |
|---|---:|---:|
| v245 control | 0.01999999 | 0.01999999 |
| C35 best refit | 0.03171637 | 0.04206568 |

The C35 checkpoint fails both accuracy gates. Its effective normalization
was **63.72776**, which projects to **311.627M** with the retained loader
charge and modeled PREPARE cost. The previous 46-to-35-channel pilot
reached **0.04239428 Ha** on an earlier dictionary. The new checkpoint
improves that development result by **0.00032860 Ha**. These measurements
cover the registered initialization and fixed dictionary. The numerical
lower bound leaves feasibility unresolved for other fits.
[Earlier channel pilot](aggregate-above-36-implementation-26-11-2026-07-19-40.md)

WSL on drive E and Google Cloud Shell reproduced the rank receipt, refit
checkpoints and best factorization hash byte for byte. The refit itself
took 51.28 seconds on WSL and 29.55 seconds on Cloud Shell, excluding
environment setup and transfers. Ten focused regression tests, Pyright
and Ruff passed on WSL. Both score-35 changes passed strict OpenSpec
validation.
[Cloud rank receipt](evidence/aggregate36-20261126/chem-v245-channel-rank-cloud.json)
· [Cloud refit receipts](evidence/aggregate36-20261126/chem-v245-channel-fit-cloud/)
