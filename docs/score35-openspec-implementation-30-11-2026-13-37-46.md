# Score-35 OpenSpec implementation and cloud development checks

The companion OpenSpec package is anchored to branch baseline
`7028d879d9bc9f54e94b101e364f2b1030f6f4be`. The release specification
retains the existing two-role score-35 gate, with the bespoke decoder
treated as optional. The optimization registration pins the legacy
registration, the numerical controls, the acquired v227 factorization,
the published control IDs, the official metric and backend, and the
dependency lock. It checks its digest against a trust anchor in the
driver. The historical calculator entry point still reads the old freeze.
[Companion specification](../openspec/changes/optimize-degree35-components/proposal.md)
· [Optimization registration](evidence/aggregate36-20261126/degree35-optimization-freeze-v1.json)

## Exact development budgets

| Inverse-square-root cost | Chemistry cost | DQI ceiling at score 35 | DQI ceiling with the 5% development margin |
| ---: | ---: | ---: | ---: |
| 56,000 | 230M | 308.411849B | 292.991256B |
| 58,000 | 230M | 297.776957B | 282.888109B |

Holding chemistry at 230M and DQI at 305.778717495B allows at most
56,482.23 for inverse square root. A 56,500 price gives 34.99633.
The calculator reports exact rational cost-product allowances. It
also reports a separate rotation-independent DQI mean gate estimate
at the supplied width, shot count and failure count.
[56,000 cloud receipt](evidence/aggregate36-20261126/score35-spec-budget-56k-cloud.json)
· [58,000 cloud receipt](evidence/aggregate36-20261126/score35-spec-budget-58k-cloud.json)

## Inverse-square-root checkpoint

Google Cloud Shell reproduced the saved control across all 3,133,452
legal inputs. With `r = 32h + b`, the candidate replaces the remainder
square by `1024h² + 64hb + 32b - 128`. The integer oracle factors out
32 before multiplication and applies the registered half-up convention
at the curvature product. It uses the saved table and the original
weighted-word term.

| Numerical model | Failed inputs | Worst tolerance use | Minimum margin in phase64 units |
| --- | ---: | ---: | ---: |
| Saved weighted word | 0 | 85.1363% | 137,540,132 |
| Five-bit split, Q40 coefficients | 0 | 83.8649% | 157,819,928 |
| Five-bit split, Q28 coefficients | 0 | 86.8666% | 117,006,827 |
| Six-bit split, Q28 coefficients | 1 | 101.9780% | -19,476,144 |
| Seven-bit split, Q28 coefficients | 60,969 | 152.3702% | -15,686,242,351 |

All twenty tested keys that retain only the high bits of both operands
have a same-key input pair whose permissible phase intervals are
disjoint. The full key is unique across the 2,084,877 checked inputs
at exponent zero. This excludes the tested truncations and leaves
designs that keep the original weighted-word information open.

The 3,133,388 beta-one acceptance intervals starting at input 65
are pairwise disjoint inside one eighth of a turn. An emitted
reversible classical circuit with fixed optional rotations has at
most two choices per fine rotation site modulo an eighth turn.
It therefore needs at least 22 static fine rotation sites. This
bound concerns fixed sites. Mean execution of classically selected
rotations still needs its own pricing. With 22 unconditional
rotations, the Q28 candidate's margin implies 152.37 charged
equivalents for rotations, leaving 656.28 for correction and
cleanup at width 39 or 586.24 at width 41 under the 56,000 cap.
The measured 627.25-gate prefix and return are included.

The earlier Astra review identified the five-bit split and the
fine-site bound. Materializing the unsigned 5-by-5 cross product
uses ten wires before charging a carry or coefficient wire. The
unbiased scaled curvature value needs 15 bits and cannot be held
at Q41 alongside the 31 live checkpoint inputs. A native schedule
must stream these terms or prove that it can borrow and restore
the necessary wires. The numerical improvement supplies no
complete native resource receipt.
[Cloud checkpoint receipt](evidence/aggregate36-20261126/score35-spec-checkpoint-search-cloud.json)
· [Measured prefix and return](degree35-invsqrt-checkpoint-return-27-11-2026-03-24-19.md)

## Chemistry

The pinned resource model reconciles v227 at 405 task qubits,
6,500 fixed gates and 6,608 loader gates across both directions,
for a cost of 249,036,492.05. The 105-row, ten-bit layout has
1,021 legal addresses and 6,042 fixed gates. At the optimistic
normalization floor, an unchanged loader would still cost
239,697,245.45. A 230M part therefore needs a lower loader charge
and an independently feasible decoded factorization.

The rank-aware span calculation reproduced the rejection of the
merged table. Its 1,134 projector rows have numerical rank 1,134
and an unrestricted residual of 0.02107098 Ha. The solver ran zero
refit evaluations against the 0.020 Ha limit. The fixed-shape
projector optimizer and the native loader families remain open.
[v227 resource receipt](evidence/aggregate36-20261126/score35-spec-v227-shape-cloud.json)
· [v227 retained-span receipt](evidence/aggregate36-20261126/score35-spec-v227-span-cloud.json)

## Qualification status

The v227 DQI catalog identifies the 900-qubit circuit, but the
published notebook could not be retrieved through the available
Kaggle notebook endpoint. Tony Li's separate source build and
stage profile remain the audited DQI control. The previous
218,856-gate extraction round trip still exceeds the bespoke
20,000-gate limit.
[v227 comparison and circuit attribution](degree35-v227-resource-comparison-30-11-2026-03-52-03.md)
· [Audited source-build comparison](aggregate-above-36-open-circuit-shortlist-26-11-2026-22-34-04.md)

The best full cloud comparison is still 33.20483975. The v227
component combination projects 33.28695. No new source-qualified
tuple meets the exact score-35 ceiling, so the two fresh
extractions and official verifier roles have not started.

Google Cloud Shell used CPython 3.13.9 and the locked development
dependencies. The initial 24 focused tests and the 25-test replay
with the rank regression passed. The local Ubuntu run passed 746
non-official, non-slow tests for the foundations and checkpoint
changes. Ruff, changed-file Pyright and strict validation of both
OpenSpecs passed. The cloud source bundle had SHA-256
`4b59cfab581417cf1e517e0fbb8802836abd0c0c2e5d54fa1294e8a6b78b4178`.
The chemistry follow-up bundle had SHA-256
`bdd16536a193a13a6fabccb5578df37890b4b405d1d8af36b5bc1258871df02`.
