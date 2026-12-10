# Seven-bit projector merge pilot

The weighted omission bound rules out obtaining the ten-bit address
layout by deleting rows from the frozen v227 dictionary. This pilot
changes the dictionary while keeping all nine groups and 46 channels.
It starts with one merge in each group, moving from 127 to 126 rows.
[Weighted omission bound](degree35-chemistry-ten-bit-address-bound-30-11-2026-04-09-04.md)

For old orbitals `u,v` with channel weights `a,b`, the least-squares
weight of the new projector on unit orbital `x` is
`a*(x dot u)^2 + b*(x dot v)^2`. The code maximizes the squared norm of
that weight over the two-orbital plane by checking the stationary points
and coordinate endpoints. It shortlists eight pairs per group using the
error of keeping the better original projector. It then encodes each
continuous proposal with the existing seven-bit tree and refits the
merged channel row for the decoded orbital.

The pilot chooses among these eight proposals by the actual packed
shifted-target residual after each merge. A rank-six update gives the
candidate residual without rebuilding the full tensor each time. It
checks the final residual against the pinned official decoded evaluator.
The one-body word rows, native offsets, and all other channel weights
stay fixed. This is a deterministic initializer screen and supplies no
claim about the optimum over all changed bases or a full coefficient
refit. The 126-row stage also keeps eleven address bits.
[Driver](../tools/chem_projector_merge.py)

The cloud pilot reproduced the v227 two-body residual of
**0.01999999975 Ha**. The first selected merge raised it to
**0.02356297 Ha**. After one merge in each group, the 126-row table gave
**0.05288237 Ha** two-body and **0.25735280 Ha** one-body residual with
the retained weights and one-body words. The packed and official decoded
calculations agreed within `1e-9` Ha. Both focused cloud tests passed.
The follow-up projected the shifted target into the span of the exact
decoded projectors. Its unrestricted two-body residual is **0.02107098 Ha**
in working precision, so coefficient refitting was skipped. The span
result applies to the tested words and leaves other changed bases open.
[Merge receipt](evidence/aggregate36-20261126/chem-projector-merge-v227-cloud.json)
· [Span receipt](evidence/aggregate36-20261126/chem-projector-refit-v227-cloud.json)
