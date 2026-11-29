# Score-35 evidence freeze, budget and checkpoint replay

The supplied implementation plan starts from `d90ca4038482` and leaves
the `portfolio-v5` release gates in force. The development input freeze
pins the source lock and contract, metric notebook, backend, development
registration, published v227 data, and the retained inverse-square-root,
chemistry, and DQI evidence. The freeze check compares the metric and
backend with both the manifest and the source lock. It can run before
any candidate exists. It supplies no release lineage for new circuits.
[Frozen inputs](evidence/aggregate36-20261126/degree35-plan-freeze.json)

The score budget tool accepts two known costs and reports the exact
remaining component ceiling as a fraction. For a missing DQI component,
it can also price a declared width and failure count against the pinned
repetition rule. With all three costs, it reproduces the shared aggregate
and inclusive acceptance check. The existing strict score-35 and
score-36 release checks use the same cost-product helper.
[Budget calculator](../tools/degree35_budget.py)

The new checkpoint model extracts the root, exponent, remainder and
weighted word from the line-5856 live state. It validates the archived
coefficient words with the common fixed-point format and preserves
rounding of negative half ties toward positive infinity. The replay
checks the weighted-word quadratic at every legal input, including the
worst input and the exact phase64 margin. The staged-precision and
reciprocal models are separate formulations and remain in their original
drivers. This replay executes a partial assembly and an integer oracle.
Its result cannot price a reversible correction emitter.
[Checkpoint model](../src/qcompile/invsqrt/checkpoint_model.py)
· [Replay driver](../tools/invsqrt_checkpoint_replay.py)

## Google Cloud results

Google Cloud Shell passed 20 development tests after the first upload
was supplemented with the repository test fixtures. Pyright passed on
the changed Python files. The checkpoint replay matched the earlier
numerical receipt with zero failures across 3,133,452 inputs, 85.1363%
worst tolerance use at input 1,411,872, and a minimum margin of
137,540,132 phase64 units.
[Checkpoint receipt](evidence/aggregate36-20261126/invsqrt-checkpoint-model-replay-cloud.json)

| Inverse-square-root cost | Chemistry cost | DQI cost ceiling at score 35 | DQI ceiling with the plan's 5% cost-product margin |
| ---: | ---: | ---: | ---: |
| 56,000 | 230M | 308.412B | 292.991B |
| 58,000 | 230M | 297.777B | 282.888B |

Against the 305.779B published DQI projection, the 56,000 pair clears
the inclusive threshold by about 0.85% of the allowed product. The
58,000 pair needs a lower DQI price even for the inclusive threshold.
Both pairs need a lower DQI price to satisfy the plan's development
margin at these companion costs.
[56,000 budget receipt](evidence/aggregate36-20261126/degree35-budget-56k-cloud.json)
· [58,000 budget receipt](evidence/aggregate36-20261126/degree35-budget-58k-cloud.json)
· [Public component comparison](degree35-v227-resource-comparison-30-11-2026-03-52-03.md)

| Chemistry table | One-body residual (Ha) | Two-body residual (Ha) |
| --- | ---: | ---: |
| v227 control, 127 rows per group | 0.02000000 | 0.02000000 |
| One merge per group, 126 rows | 0.25735280 | 0.05288237 |
| Same 126-row words, unrestricted span | — | 0.02107098 |

The unrestricted calculation allows any two-body coefficient matrix in
the decoded span. Its residual exceeds 0.020 Ha in working precision.
The bounded coefficient solver therefore used zero evaluations. The
126-row layout also retains eleven address bits.
[Merge pilot and cloud evidence](degree35-chemistry-projector-merge-30-11-2026-04-17-19.md)

## Research after the screens

- **Chemistry.** Low et al. jointly optimize projector directions,
  coefficients and normalization, and report sensitivity to initialization
  and rank. The 126-row span result gives a deterministic rejection test
  before each constrained fit on quantized words. A fixed-rank follow-up
  can use the residual outside that span to choose which projector
  directions to move, then require the decoded accuracy gate and reprice
  ANGLE transitions. At v227's width and normalization, a 230M result
  needs about 1,003 fewer charged gates than the 13,108-gate control.
  [Low et al., § IV.1 and Appendix C](https://arxiv.org/html/2502.15882v1)
  · [Control price](degree35-v227-resource-comparison-30-11-2026-03-52-03.md)
- **Inverse square root.** The measured prefix plus return costs 627.25
  mean Toffoli-like gates at width 39. At the reproduced margin, ten
  fine rotations consume about 67.34 charged equivalents. A 56,500
  component price then leaves 754.13 equivalents for correction and
  cleanup at width 39, or 683.46 at width 41. These allowances assume
  an unchanged prefix and return and zero additional T-like gates. The
  plan separately calls for a roughly 500-equivalent engineering screen.
  The 49-qubit, 1,740-gate measured divider is already outside both gates.
  [Measured return](degree35-invsqrt-checkpoint-return-27-11-2026-03-24-19.md)
  · [Native divider and source research](degree35-invsqrt-reciprocal-research-27-11-2026-04-04-28.md)
- **DQI.** The archived 900-qubit source profile reconciles all 15 stages
  to the complete executed totals on both 256-shot panels. Its top three
  stages account for 86.84% of charged execution. This receipt identifies
  the Tony Li build by its complete circuit hash. The v227 comparison
  selects a different DQI member, which needs its own full profile.
  The bespoke serial route already fails the plan's independent raw
  extraction screen. The measured nine-pair prefix costs 218,856 gates
  across both directions at 891 qubits, before chart selection. This
  exceeds the 20,000-gate limit for extraction and cleanup at 888 qubits.
  A new extraction architecture needs a symbolic price before emission.
  [Archived stage profile](evidence/aggregate36-20261126/dqi-source-stage-execution.json)
  · [Blocked extraction](degree35-blocked-extraction-27-11-2026-01-15-15.md)

The work covers the input freeze, score budget, one of the saved
checkpoint models, and the merged-table chemistry screen. Low-rank
checkpoint search and emission, the full resource-aware chemistry
optimizer, DQI stage optimization and the paired archive verification
remain open. The best complete measured cloud comparison remains
33.20483975. The v227 composition remains a 33.28695 projection.
