# Degree-35 guard repayment and angle layout

## Inverse-square-root return

The two one-product retained-bit encodings distinguish the pair of
original guarded phase coefficients and the omitted `q35` on all
**3,133,452 legal inputs** with earlier measurement outcomes fixed at
zero. The bare 32 survivors leave **2,892** conflicting keys for the
phase pair and **3,620** for the pair with `q35`. Each bare key has at
most two distinct classes. Appending either retained bit resolves all
conflicts. This establishes that one bit can preserve the needed
information on this branch.
[Previous two-reset screen](degree35-q35-measurement-pair-10-12-2026-09-38-52.md) · [Guard replay](evidence/aggregate36-20261126/invsqrt-q35-guard-transport-cloud.json)

The replay checks every polynomial through degree three on the relevant
coordinates for each of the following proposals.

- Pay the `b535` correction with the second measured bit still live.
  The screen also checks its coefficient independent of that measured bit.
- XOR a polynomial into the second measured bit before both resets and
  pay the remaining phase after both resets. The XOR excludes the target
  wire, so both pieces together must express `q35` in the same polynomial
  basis before the first reset.
- Defer either complete original phase or their XOR until both resets
  have finished.

All tested cubic fits fail. The sole fit that agreed with the initial
sample disagreed on **1,372** legal inputs. Adding **32** of those inputs
produced a rank contradiction for the entire cubic basis in that case.
The screen leaves more general reversible changes of coordinates open.
The Cloud Shell and E-backed WSL receipts match byte for byte.
[Driver](../tools/invsqrt_q35_guard_transport.py) · [Measurement-based temporary AND](https://arxiv.org/abs/1709.06648) · [Boolean multiplicative complexity](https://arxiv.org/abs/1407.6169)

A separate symbolic proof gives each native HMR result an independent
Boolean variable. At cuts after lines **12,092**, **12,116**, **12,126**
and **12,277**, every native quantum value has zero transitive dependence
on those variables. The fixed-zero value replays therefore cover the
other earlier outcome branches at these cuts. Classical controls and
the corresponding phases still need their own checks.
[Value-independence proof](evidence/aggregate36-20261126/invsqrt-q35-value-independence-cloud.json) · [Proof driver](../tools/invsqrt_q35_value_independence.py)

At native line **12,277**, every one of the unchanged tail's 36 wires
can be one on a legal trajectory. The affine column rank including the
constant is **37**, which excludes a fixed affine reduction at this cut.
Quadratic replay on the complete fixed-outcome input domain finds
one-product recoveries for `q22`, `q27` and `q34` individually. In
particular `q27 = q20*q29` immediately after the gate that first writes
it. Reuse now depends on transporting one of those identities across
later value operations, guarded phases and the next reset.
[Tail registration](evidence/aggregate36-20261126/invsqrt-q35-first-live-tail.registration.json) · [Tail replay](evidence/aggregate36-20261126/invsqrt-q35-first-live-tail.json)

## Two local 35-wire circuits

Before native line 12,093, XOR the literal `q30` into encoded `q20`, then
perform the original `q30` measurement. The resulting retained values
distinguish the omitted `q35`, the old `q30` and the literal `q20` and
`q21` over the legal domain. A factored decoder reconstructs `q35` in
the reset slot with **15 CCX gates**. A separate target-free XOR costs
**27 CCX gates** and restores encoded `q20` in place. Clifford updates
then supply the original controls to the first `b534` reader. The lower
cost replaces an earlier **57 CCX** decomposition. The emitted slice
adds **42 CCX** and preserves exit values, classical bits and phases
through line 12,126 across **3,133,452 legal inputs** and all **eight**
local outcome combinations. All six borrowed wires are restored.
[Value map](evidence/aggregate36-20261126/invsqrt-q35-literal-value-map-wsl.json) · [Earlier decoder price](evidence/aggregate36-20261126/invsqrt-q35-literal-decoder-cloud.json) · [Emitted reframe](evidence/aggregate36-20261126/invsqrt-q35-literal-reframe-cloud.kmx) · [Reframe receipt](evidence/aggregate36-20261126/invsqrt-q35-literal-reframe-cloud.json)

The emitted suffix handles lines **12,278–12,348** with logical `q22`
omitted. It exercises **1,048,576** exhaustive local value and phase
cases, including all five local measurement outcomes and all three
external guard assignments. The official Kickmix binary also passes
**4,096** native trajectories. The mean charged cost rises from **2.5**
to **3.5** Toffoli-like gates. The related gadget at line **12,423**
starts with a new cubic carry in `q22` and places a guarded phase earlier.
It needs a different omitted coordinate or a priced transport for that
carry before the full tail can fit at 35 wires.
Cloud Shell reproduces both emitted slices and their receipts byte for byte.
[Native suffix receipt](evidence/aggregate36-20261126/invsqrt-q35-q22-suffix-cloud.json) · [Emitted slice](evidence/aggregate36-20261126/invsqrt-q35-q22-suffix-cloud.kmx) · [Replay sources](evidence/aggregate36-20261126/invsqrt-q35-handoffs-replay-sources.tgz)

## Chemistry angle layout

The B126 siblings share 125 of their 126 angle rows in each of nine
pairs. Any affine reduction of the 12-bit address to 11 bits collides
only along one nonzero XOR mask. The replay exhausts all **4,095** masks
and uses maximum-weight sibling matching with arbitrary child-block
and row ordering. At most **840 of 1,125** shared rows can coalesce
under that map. At least **285** require a different mapping. Padding
to 128 rows still leaves at least **198** exceptions and reduces the
modeled allowance to **2,121 ANGLE gates per pass** at the frozen
pre-normalization B126 value. These counts measure address coverage.

The same replay checks whether six-bit Givens words could preserve
the exact directions. The automorphism that sends the 128th root of
unity to its negative fixes every six-bit rotation. Each seven-bit
projector tested has nonzero orbital coordinates with both signs under
that automorphism, so an off-diagonal projector entry changes sign.
This gives an exact obstruction for all **1,219 v245** and **2,344 B126**
directions under any six-bit Givens tree. Approximate refits can still
change the directions within the decoded error bounds. The address and
precision receipts match between E-backed WSL and Cloud Shell.
[Packing and precision receipt](evidence/aggregate36-20261126/chem-v245-angle-packing-guards-cloud.json) · [Replay sources](evidence/aggregate36-20261126/chem-v245-angle-packing-replay-sources.tgz)

## B125 refit with controlled one-body drift

Six exact quantized geodesic row moves reduce the two-body residual from
**0.02031413439** to **0.02030800019 Ha**. The resulting fit has only
about **6.18e-6 Ha** of one-body headroom. A second fit uses four
Gauss–Newton steps with up to 24 Krylov iterations each. It replaces
the per-projector fixed one-body contraction with tangent constraints
on the one-body error and gap, then checks the exact eigensystem,
matching and normalization after backtracking.

The final decoded residual is **0.02028692170 Ha**, above the **0.020 Ha**
gate. The one-body error is **0.01999741072 Ha**, the gap is **3.91985718 Ha**
and effective normalization is **47.54014**. The unhalved steps raise
the actual one-body error to **0.0361–0.0751 Ha** even though the squared
error's first derivative vanishes. The accepted fractions are 1/8 or
1/32. This supports a trust region on the predicted full residual
matrix with exact rematching at acceptance. It gives little reason to
increase the count of single-projector moves on the same table.
Cloud Shell regenerates all five numerical checkpoints byte for byte.
The acceptance traces match apart from wall-clock measurements.
[Quantized row moves](evidence/aggregate36-20261126/chem-v245-b125-projector-transfer-cloud.json) · [Constrained weight trace](evidence/aggregate36-20261126/chem-v245-b125-scalar-gn-cloud.json)

## Combined resource target

At the projected 64-projector cost of **213.660M**, the exact product
gate leaves **60,798.66** for inverse square root with the held
DQI price. The 35-wire estimate of **58,518.82** leaves about **65.14**
additional mean charged gates for guard transport and suffix changes.
The two measured slices account for 43 of those gate equivalents
before their connecting operations and the rest of the tail. That
base pair would project to **35.44874** before adding those charges.
At 65 projectors, with the
same price assumptions, the projected score is **34.95769**. It needs
at least **21 fewer ANGLE gates per pass** at the 35-wire estimate to
clear the release floor. These projections use the exact cost-product
gate and assume the incumbent loader charge for the changed shapes.
[Chemistry resource estimates](degree35-b64-constrained-pruning-10-12-2026-09-35-48.md) · [Held-companion registration](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)

No complete source-built portfolio has cleared 35 in both cloud roles.
The best complete cloud comparison remains **33.20483975**.
The measurements use the existing v245 and Q36 source and table lineage.
[Q36 credits](degree35-q36-creative-review-10-12-2026-08-12-00.md) · [v245 credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

Ten focused tests passed in E-backed WSL. Pyright, Ruff and strict
validation of both score-35 OpenSpecs passed.
