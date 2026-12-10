# Degree-35 decoded projector and companion screens

The best complete cloud comparison remains **33.20483975**. These screens
measure whether a v245 chemistry successor or a public inverse-square-root
source can approach the **230M** and **56,000** component allocations.
[Joint allocation](degree35-companion-resource-gates-10-12-2026-06-42-00.md)

## Seven-bit chemistry projectors

The B111 exchange driver updates the QR basis after each accepted row and
recomputes the complete residual every 32 polls. The complete-grid lane uses
eight equally spaced samples to recover the second harmonics of each projector
as a Givens angle changes. It scores all 128 words on four shortlisted angles
and verifies the winning exchange with the official decoder. The other lane
shortlists 16 neighboring words on each row of the previous movable fit.
[Exchange driver](../tools/chem_v245_b111_lattice_span.py)
· [Frozen seed selection](evidence/aggregate36-20261126/chem-v245-decoded-seeds.json)
· [Original row omissions](evidence/aggregate36-20261126/chem-v245-decoded-seed-omissions.json)

To reconstruct the target-guided seed, retain the original v245 row order
within each group after applying the published zero-based omissions. Write
`indices_B111`, `indices_B126` as little-endian 64-bit integers, select
`two_body_words_B111` and `two_body_words_B126` from those indices, and keep
the original `tree_edges`. The project's deterministic NPZ writer reproduces
the registered seed SHA-256 from those arrays.

| Seven-bit B111 start | Unrestricted span floor before → after | Floor with group support before → after | Changed rows |
| --- | ---: | ---: | ---: |
| Target-guided removal from the original v245 words | 0.04224924 → 0.04194991 Ha | 0.08283746 → 0.08278615 Ha | 11 of 128 |
| Rounded movable checkpoint | 0.08104119 → 0.07105830 Ha | 0.09182595 → 0.08218925 Ha | 128 of 128 |

Cloud Shell and WSL produced identical registrations, traces, and word
archives in both lanes. The group-aware bounds add a dual witness for the
target within the joint span to the residual outside that span in quadrature.
Each within-span witness is orthogonal to the operator blocks supported by
the physical groups, with measured normalized leakage below `7e-16`. The
bound allows arbitrary symmetric coefficients in each group and applies to
these exact decoded dictionaries at working precision. Both exceed the
**0.020 Ha** two-body limit before a rank-45 refit or loader build.
[Grid replay](evidence/aggregate36-20261126/chem-v245-b111-grid-cloud.json)
· [Rounded replay](evidence/aggregate36-20261126/chem-v245-b111-lattice-cloud.json)
· [Group-aware witness](evidence/aggregate36-20261126/chem-v245-b111-final-group-witness-wsl.json)

## B126 grouped residual

The grouped deletion driver scores each possible single-row omission by
projecting the affected group's 45 channels onto its retained span and
computing the exact change in the full two-body Gram residual. It checks the
prediction against the directly recomputed tensor after deleting one row from
each group, then refits all channel weights for at most 256 objective evaluations.
[Grouped deletion driver](../tools/chem_v245_grouped_b126.py)

| B126 deletion rule | Unrestricted span floor | Initial grouped residual | Final residual after 256 evaluations |
| --- | ---: | ---: | ---: |
| Target-span selection | 0.01417643 Ha | 0.12178161 Ha | 0.02975842 Ha |
| Group-projection loss | 0.02107583 Ha | 0.05125350 Ha | 0.03334327 Ha |

Cloud Shell reproduced the group-projection registration, trace and checkpoint
exactly. That start lowers the initial residual. Its frozen span floor
already exceeds **0.020 Ha**. The target-span start finished lower and has a
group-aware floor of **0.01760165 Ha**, which leaves feasibility open for that
dictionary. The final 32 refit evaluations improved its residual by about
**0.00007373 Ha**. The measurements support screening a different decoded
geometry before spending a longer budget on the same weights.
[Target-span refit](evidence/aggregate36-20261126/chem-v245-b126-lbfgs-wsl.json)
· [Group-aware initial bounds](evidence/aggregate36-20261126/chem-v245-group-witness-wsl.json)
· [Group-projection replay](evidence/aggregate36-20261126/chem-v245-b126-grouped-cloud.json)

### Conditional fit for a decoded word

For a normalized decoded projector `p`, let `C` be the group factor with the
old row removed. Let `K` be the target minus all other groups' Gram matrices.
Using `c = C p`, `q = pᵀ K p`, `H = C Cᵀ − c cᵀ` and `d = C K p − c q`,
the 45 replacement weights are `t − c`. The conditional objective, up to a
constant, is `(‖t‖² − q)² + 2 tᵀ H t − 4 dᵀ t`. Solve
`(H + λ I)t = d` with `‖t‖² = q + λ` and a positive semidefinite shifted
matrix. At a singular endpoint, a direction from the lowest eigenspace can
fill missing norm if `d` is orthogonal to that eigenspace. The residual
relative to the old word needs a separate conditional solve for the old word.

A local screen selected three high-gradient rows from distinct groups of the
target-span B126 checkpoint. It tried all 128 words on four angles per row and
solved the 45-weight conditional problem for each try. None of the 1,536
combinations improved the residual over the matched old-word solve at working
precision. Recomputing the full Gram confirmed the top result and its
matched old-word control for each row.
The checkpoint needs a further **0.00048556 Ha²** of squared-residual reduction
to reach the two-body limit. Ranking by continuous gradient alone provided
no useful opening moves on this panel. A new discrete ranking would need a
matched old-word control and an initial gain consistent with its registered
poll budget before a longer run.
[Conditional fit pilot](evidence/aggregate36-20261126/chem-v245-b126-row-channel-grid-wsl.json)

## Exact-gauge loader and source inverse square root

The local J6 family uses the ThemBones compiler design with gauge changes on
Ertuğrul Özer's v245 factorization. It preserved all 1,219 decoded projectors
up to sign and passed **78,016** official chemistry trajectories. It emitted
**3,899** ANGLE gates per pass at **412** task qubits and cost **274.5446M**.
Maoxin123's v245 J5 control uses **3,223** per pass at **405** task qubits and
costs **244.2205M**. At the observed normalization and width, J6 would need
at most **2,745** per pass to hit 230M.
[Local J6 verifier receipt](evidence/aggregate36-20261126/chem-v245-j6-gauge-wsl.json)
· [J5 provenance and cloud evidence](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

The Rithvik Redrouthu Q37 generator produced the published KMB digest. The
local run reported a pass on all **1,048,576** development trajectories with
the pinned native backend. Its
exact expected arithmetic charge is **1,408.4375** and it executes **33** fine
rotations. Pricing those rotations with the observed sample margin gives
**60,955.33**. At that margin it would need to save **133.93** arithmetic
equivalents at Q37, or **47.44** at Q35, to reach 56,000. The scratch-reuse pass
found 37 simultaneously live intervals and emitted Q38 with the same charged
operations. The source replay used a compatibility shim for 31 missing
historical files and local NumPy 2.3.5. Its emitted KMB hash and pinned-backend
trajectory checks establish development evidence within that scope.
[Published generator](https://www.kaggle.com/datasets/rithvikredrouthu/qcc-milestone-generators/versions/5)
· [Build and resource profile](evidence/aggregate36-20261126/invsqrt-rithvik-q37-source-profile-wsl.json)
· [Development registration](evidence/aggregate36-20261126/invsqrt-rithvik-q37-registration-wsl.json)
· [Scratch reuse](evidence/aggregate36-20261126/invsqrt-rithvik-q37-reuse-wsl.json)

The separately published `alexon` Q51 KMB preserved input and cleared scratch
on the local boundary and random panel. All 64 phase checks failed against
the pinned verifier. The artifact digest identifies the tested bytes.
[Q51 boundary receipt](evidence/aggregate36-20261126/invsqrt-alexon-q51-boundary-wsl.json)
