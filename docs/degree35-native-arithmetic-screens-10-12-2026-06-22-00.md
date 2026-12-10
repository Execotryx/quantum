# Native arithmetic screens for DQI and inverse square root

## Direct field products in the public v227 DQI decoder

The E-backed WSL export reproduced the native hash from the v227 stage
profile. The screen covered all ten ordered decoder stages after the
zero-charge prefix. It examined **311,850** CCXs across **49,798,114**
instructions. The **396** inline-guarded CCXs sit outside the tested
rewrite. A classical scope change, conditional value operation or
measurement ends a window. The broadest screen grants **2,184,849**
diagonal phase instructions free handling.
[Member identity and measured stage profile](degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

A direct 12-bit multiply-accumulate reads two intact input words and
adds rank-one terms to a destination word. In a common affine frame the
control span has dimension at most 24, the output directions span at
most 12, and every control annihilates every output direction. The
screen transports both sides through CNOTs and swaps. It retains a
binary basis for each possible suffix and calculates the maximum saving
over disjoint windows, charging 42 replacement gates per window.
[Screen implementation](../tools/dqi_public_mac_screen.py)

| Scope | WSL static saving ceiling |
|---|---:|
| Phase-fenced windows with no rank restrictions | 194,540 |
| Phase-transparent windows with no rank restrictions | 197,540 |
| Direct accumulation with phase handling granted free | **0** |

The longest admissible window in every stage contains **42 CCXs**.
The direct substitution therefore contributes zero toward the
conditional **12,479-gate** development gap. These ceilings cover
uninterrupted rank-one accumulations with preserved operand values.
They leave cross-measurement algorithms and identities between values
already present at a window's entry open.
[Matching Google Cloud and WSL receipt](evidence/aggregate36-20261126/dqi-v227-direct-mac-cloud.json)

Astra's supplementary read-only WSL screen priced the published
28-gate field cube. With a 12-dimensional control limit it found zero
savings. With a 24-dimensional limit it found an optimistic **49,687**
static gates across all stages. The wider case would require an exact
Frobenius identity between separately live operand banks. Observing
control rank above 12 with the mask, guard and measurement outcomes
fixed would refute such a link at that window. Reaching the conditional
budget with 42-to-28 substitutions requires at least **892** executed
sites. The supplementary pass has no archived receipt. The complete
quotient-cleanup experiment from **jday96314** motivates checking
actual dependent registers and phase repayment in those candidate
windows. [Cube and quotient experiments](https://github.com/jday96314/QuantumAI-archive/blob/main/docs/optimization_iteration_6.md#agent14-dqi-experiments)

## Fine-rotation count in the public Q36 inverse square root

The v245 catalog supplies `19ac00a3612d` as published by **Ertuğrul Özer**
and **Márcio Santos**'s retuned `1e3077c34b08`. Their native text differs
at **29** rotation angles. Both have **33** unconditional fine rotations,
five Clifford powers and eight T-like powers. The value operations,
wire targets and guards are identical.
[Pinned circuit catalog](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/245)
· [Original publication](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62172-sota-apex)
· [Q36 lineage and sign-frame audit](degree35-q36-creative-review-10-12-2026-08-12-00.md)

The exact verifier target intervals for all **3,133,452** legal inputs
are pairwise disjoint modulo one turn. Their smallest consecutive gap
after subtracting both tolerances is **420,581,691** units of `2⁻⁶⁴`
turns. With the retained value circuit, exact Clifford and T phases
give at most eight base phases. With 18 fine rotations the phase
alphabet contains at most `8 × 2¹⁸ = 2,097,152` values. At least **19**
fine rotations are therefore required in this fixed unguarded schedule.

The native control passed phase, input and scratch checks on
**1,048,576** registered development trajectories. The sampled mean
arithmetic charge was **1,433.2535** gates. The one-sided Hoeffding
lower bound is **1,431.6242** at a `2⁻³²` tail probability, using the
static range **1,261–1,762**. The official synthesis formula, the maximum
possible tolerance margin and free exact T powers give an optimistic
cost floor of **56,024.86** for 19 rotations at this mean bound. The
floor with all 33 rotations is **59,463.09**. This rules out a fixed
unguarded coefficient-only route to the **56,000** budget at the stated
confidence. A cheaper arithmetic schedule or a different rotation
schedule needs its own verification.
[Phase-cardinality implementation](../tools/invsqrt_public_phase_cardinality.py)
· [Matching Google Cloud and WSL receipt](evidence/aggregate36-20261126/invsqrt-v245-phase-cardinality-cloud.json)

The existing symbolic width pass advanced 449 resets, lent 28 input
segments and retained **36 qubits**. It deleted 48 static Toffoli-like
instructions. Replaying the same 1,048,576 trajectories gave identical
executed arithmetic totals and minimum phase margins. The earlier
audit from **Kydyrbek Kozykorpesh** and the review by **Acceleratorer**
also found 48 inactive Toffoli-like operations in this circuit.
[WSL reuse receipt](evidence/aggregate36-20261126/invsqrt-v245-symbolic-reuse-wsl.json)
· [Earlier public audit](https://github.com/Acceleratorer/quantum-circuit-compilation-clean/blob/main/experiments/exp-146/README.md)
