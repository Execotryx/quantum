# Independent chemistry offsets after lattice refitting

The coefficient refit from the four-edit v227 lattice candidate improved
the two-body residual and raised the energy gap from 3.916 to 4.076073.
A bounded uniform rescale of the identity offsets could find no bracket
for returning the gap to 3.916. This experiment varies the identity
offsets independently while holding the refitted physical factors fixed.

The gap as a function of the offsets is the trace norm minus the trace
of an affine symmetric matrix, plus one half of the squared offset
norm and a fixed constant. Smoothing each absolute eigenvalue by
`hypot(eigenvalue, 1e-8)` lets a bounded gradient search approach its
minimum. One-strong convexity gives a lower bound from the endpoint
value minus one half of the squared gradient norm. Subtracting the
number of eigenvalues times the smoothing parameter gives a bound for
the original gap at working precision. This bound applies to the
unchanged physical factors.

When the search brackets 3.916, the solver uses the unsmoothed gap to
find the crossing along the segment from the original offsets. The
screen then regenerates the one-body words and checks both residuals,
the gap and the normalization with the pinned evaluator.

## Result

| Candidate | Gap with existing offsets | Gap at search endpoint | Working-precision lower bound |
|---|---:|---:|---:|
| Four word edits, original weights with uniform retargeting | 3.916000 | — | — |
| Four word edits, residual-only coefficient refit | 4.076073 | 4.062671 | 4.042300 |

The original-weight lane already reached the gap target with its
uniform rescale. The independent solver did not find a crossing for
the residual-only refit. Its lower bound exceeds the target by
**0.12630**, so an offset-only continuation cannot recover the target
gap for those physical factors at working precision. The returned
snapshot retains the verified starting offsets.

The verifier-wide lower bound of **559.13247315** on
`2*Lambda - E_gap` then puts this refit's effective normalization
at **47.54 or higher** for any offsets, above v227's **46.91066**.
At Q405 and the current 13,108 charged equivalents its cost floor
is approximately **252.38M**. Even at that floor, reaching 230M
requires at least **1,163 fewer charged equivalents**.
[Complementary factor bound](degree35-chemistry-gram-bound-27-11-2026-15-00-55.md)

The Cloud Shell replay reproduced the local gap values exactly, ran in
41.8 seconds and peaked at 1,050,492 KiB process RSS with two BLAS threads.
Ten focused tests passed locally and in Cloud Shell. Pyright passed.
Both snapshot hashes matched the earlier lattice run.
[Cloud receipt](evidence/aggregate36-20261126/chem-resource-v227-independent-offsets-cloud.json)

## Astra review and next resource gates

At the universal normalization floor, Q405 and 13,108 charged equivalents
still cost **248.376M**. At the four-edit candidate's normalization,
reaching 230M requires at most **2,802 ANGLE gates per pass**, down from
3,304. This favors screening a cheaper loader family first, checking its
decoded projector span, and spending joint refit effort only where the
resource cutoff and the residual bound both admit it. A continuous weight
continuation needs an upper bound on the attainable minimum gap in
addition to the verifier's lower gap floor.

The parallel DQI opportunity is to attribute execution to the actual v227
member. The historical 86.84% concentration was measured on a different
circuit. The initial paired 256-shot panels should reconcile per-stage
counters with complete execution before proposing rewrites. The development
ceiling of **292.991B** assumes the 56,000 inverse-square-root and 230M
chemistry targets. With the projected v227 companions the standalone
ceiling is **263.042B**.
[DQI and chemistry budgets](degree35-v227-resource-comparison-30-11-2026-03-52-03.md)

## Selected v227 DQI artifact

The version 4 public dataset contains the earlier three-anchor DQI
file. Its compressed download was **37,394,072 bytes** with SHA-256
`4b9ab9d56397aa71073bec700637ca5464b52ba4692352944c81d132fefef058`.
Streaming XZ decompression established the full KMB SHA-256
`6f292c66cf0b24c0c462aafbb499e050c5dd45274fa712bdcdcb59eb6679c03e`.
The original builder credited by the upstream Apache-2.0 NOTICE is
Syed Asad Ali. The public notebook attributes the adapted decoder to
Tony Li and the selector revisions to The Loose Goose.
[Pinned dataset and NOTICE](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi/versions/4)

The current merge notebook assembles a later six-anchor circuit
`3fb3bafb` and identifies `6f292c66` as its three-anchor predecessor.
The pinned dataset provides serialized artifacts. The generator and
byte-identical independent rebuilds of the selected predecessor
remain open. Its acquired bytes are eligible for a separately registered
public diagnostic replay.
[Public merge notebook](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051)
