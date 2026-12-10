# Seven-bit chemistry angle lattice

The opening v227 experiment checked the derivative at the control but
overshot the descent region at its fixed step sizes. This continuation
backtracks the same eight-row update by powers of two. It also examines
the legal angles directly, using independent evidence for the
continuous and discrete decisions.

The lattice screen constructs ±1 modulo 128 neighbors of all 75 angle
columns on eight residual-ranked rows. First-order descent per squared
orbital displacement shortlists up to 16 neighbors per row. The
exact fixed-weight Gram displacement then scores up to 128 candidates
per poll. A direct tensor reconstruction checks the best neighbor
before acceptance. The poll refreshes the residual after each accepted
edit, visits each selected row at most once, and stops after four
updates or when its best shortlisted neighbor fails the descent test.

The decoded complete candidate is evaluated twice, using the original
physical weights and a bounded coefficient refit. The identity
coefficients may be rescaled to target a gap of 3.916 by searching
within two percent of the original offsets. The one-body table is
regenerated and checked against the pinned verifier. The exact
numerical acceptance and interior margin remain in force.

## Google Cloud results

The continuous trial first decreased the two-body residual at
**0.0005 radians**, reaching **0.01997652 Ha**. The steps at 0.002
and 0.001 radians exceeded 0.020 Ha. The lattice poll accepted four
single-word edits on four different two-body rows. The packed delta
matched the direct tensor reconstruction at each accepted edit.

| Candidate | One-body residual (Ha) | Two-body residual (Ha) | Energy gap | Effective normalization | XOR transition bits |
|---|---:|---:|---:|---:|---:|
| v227 control | 0.02000000 | 0.02000000 | 3.914898 | 46.91066 | 323,952 |
| Four word edits, original weights | 0.01925361 | 0.01999927 | 3.916000 | 46.91681 | 323,912 |
| Four word edits, coefficient refit | 0.01994951 | 0.01992778 | 4.076073 | 47.87306 | 323,908 |

Both snapshots passed the decoded numerical limits. Each missed the
0.0195 Ha two-body interior margin. The refitted snapshot also missed
the one-body margin, and the bounded uniform offset search found no
bracket to retarget its gap. The original-weight snapshot improved
the one-body residual by 3.73% after gap retargeting and one-body
regeneration. Its two-body slack is about **0.00000073 Ha**.

At the incumbent Q405 and 13,108 charged equivalents, the
original-weight snapshot projects to **249.069M** versus **249.036M**
for v227. It needs to save at least **1,004 charged equivalents** at
that width to reach 230M. The proxy decreased by 40 bits. Actual
native loader resources and complete archive scoring still require
separate measurements.

The cloud run took 40.0 seconds and peaked at 1,046,656 KiB process
RSS with two BLAS threads. Eight focused tests passed locally and in
the cloud. The downloaded report matched its remote digest, both
source digests and both snapshot digests.
[Cloud receipt](evidence/aggregate36-20261126/chem-resource-v227-lattice-cloud.json)
