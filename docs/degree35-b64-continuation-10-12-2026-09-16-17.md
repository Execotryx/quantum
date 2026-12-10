# Degree-35 fixed-support chemistry continuation

## Continuous admission result

The `(18,64,23)` lane reached **0.01887471804 Ha** on step 24,
passing its **0.019 Ha** continuous gate. It started at **0.04033893362 Ha**
and reproduced the six-step prefix at **0.02427790 Ha**. The descent fixes
all 18 orbital supports and minimizes the shifted two-body residual by
projected gradients with analytic quartic line searches. Each accepted
step checks the residual by direct reconstruction.
[WSL trace](evidence/aggregate36-20261126/chem-v245-b64-continuation-wsl.json)
· [Cloud trace](evidence/aggregate36-20261126/chem-v245-b64-continuation-cloud.json)

Cloud Shell reproduced all 24 accepted residuals within `1e-10 Ha`.
WSL took 32.06 seconds and Cloud Shell took 45.69 seconds. Both
non-pickled checkpoints contain 405 channel matrices represented in
packed symmetric coordinates, the 18 rank-64 orbital support bases,
and their 23/22 channel counts. Floating-point differences give the
two checkpoints separate identities.
[Cloud timing](evidence/aggregate36-20261126/chem-v245-b64-continuation-cloud.timing.json)
· [Replay source and pinned inputs index](evidence/aggregate36-20261126/chem-v245-b64-continuation-replay-sources.tgz)

| Environment | Checkpoint SHA-256 |
| --- | --- |
| E-backed WSL | `03671e240a684275ec5119aee97067b6e5e4947a0af757f959f0a4eef19da6f1` |
| Cloud Shell | `a16b4ebc585978ba8768936e0b34e25f04d9244cb1d99b1a02758607d7cf0c81` |

## Shared-projector gate

Each relaxed channel is a symmetric operator on its 64-dimensional
support. The deployable family needs the same **64 rank-one projectors**
to span the submitted operators in each group. The two fixed
whitened-eigenbasis starts produced **1.548667 Ha** exact shifted
two-body residual. The projected separator seed reduced factor-space
error while raising the two-body residual to **2.445418 Ha**. These
results keep the full tensor residual as the fit objective.
[Projected separator seed](evidence/aggregate36-20261126/chem-v245-b64-projected-separator-seed-wsl.json)

The 18 channel families all fail the exact congruence commutation test
at working precision. For a regular reference mixture, exact common
rank-one projectors would make the inverse-mixture products commute.
The numerical perturbation floor is only about **4.35e-6** in factor
space. It leaves nearby representations and the permitted two-body
residual unresolved. Eight randomized symmetric matrix pencils per
block yield real, adequately conditioned seed bases in **6 of 18**
blocks. This bounded test leaves a complete seed unassembled.
[Congruence evidence](evidence/aggregate36-20261126/chem-v245-b64-congruence-bound-wsl.json)
· [Pencil driver](../tools/chem_v245_b64_pencil_seed.py)
· [Pencil receipt](evidence/aggregate36-20261126/chem-v245-b64-pencil-seed-wsl.json)

Low and coauthors' DFTHC formulation fits shared orbital vectors and
channel weights against the tensor objective while accounting for the
gap and normalization. He and Kressner's congruence method supplies
an initializer for families near joint diagonalization. The measured
seeds above establish the need to optimize the shared directions and
weights on the shifted objective with the official symmetry shifts
fixed. At the modeled 390 wires and 3,223 ANGLE gates per pass,
chemistry-only closure still requires effective normalization
at most **47.92** and both decoded residuals within **0.020 Ha**.
[DFTHC formulation](https://arxiv.org/abs/2502.15882)
· [Randomized congruence](https://doi.org/10.1002/nla.70121)
· [Shape budget](degree35-return-guards-and-width-barriers-10-12-2026-08-42-10.md)

## Exact physical starting point

The `(9,127,45)` parent also embeds exactly as `(18,127,23)`. Each
child keeps its parent's 127 projectors and seven-bit words. Its
weights and identity coefficients keep either 23 channels or 22
channels plus a zero column. The sum of the two child channel Grams
equals the parent Gram. The decoded evaluator reproduces both errors
at **0.019999990 Ha**, the gap at **3.914898005 Ha**, and effective
normalization at **46.86149064**. This supplies a valid finite-precision
seed for reducing projector counts without converting an arbitrary
relaxed operator basis. The cheaper target still requires reducing
each dictionary to 64 and verifying the resulting resource cost.
Cloud Shell and WSL produced the same quantized checkpoint bytes.
Its SHA-256 is `d3a90202987a0d33f92c1ae658b62d6fc7a5577db8cb5e8b67cf08b820360329`.
[Embedding driver](../tools/chem_v245_b64_parent_embedding.py)
· [Embedding receipt](evidence/aggregate36-20261126/chem-v245-b64-parent-embedding-cloud.json)

## Q35 decoder resource check

The after-reset `q30` decoder was lowered from 69 to **61 unconditional
CCX gates**. It XORs the omitted value into the clean slot and restores
the three dirty wires. The independent replay passed **3,056** local
cases, including both target values, and matched the sampled shared
transcripts. Under the unchanged full-circuit arithmetic and rotation
price, 61 added gates alone exceed the gain from removing one declared
wire. The measured 35-wire bridge and a lower-cost subsequent handoff
remain separate requirements.
[Decoder KMX](evidence/aggregate36-20261126/invsqrt-v245-q36-post-measurement-decoder-wsl.kmx)
· [Decoder receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-post-measurement-decoder-wsl.json)

The best complete cloud comparison remains **33.20483975**.
