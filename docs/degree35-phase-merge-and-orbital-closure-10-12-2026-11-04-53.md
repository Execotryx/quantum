# Degree-35 phase merge and orbital closure

## Inverse-square-root phase merge

The rebuilt Q37 control has 33 fine rotations. Holding all other angles
fixed, replacing two with one needs a phase64 margin of at least 22,274,309
at the projected 60,798.66 budget and unchanged arithmetic charge. For
each pair, the screen finds inputs that cannot emit zero at that margin.
Each such input imposes a closed interval on the replacement angle. An
empty intersection excludes every Boolean predicate for the tested pair.

Of the 528 pairs, 527 fail this necessary test on 32,811 selected inputs.
The pair at native lines 13,699 and 17,682 has a full-domain intersection
of `[-1198589716, -681823958]` phase64 units across all 3,133,452 legal
inputs on the fixed-zero measurement branch. Within this interval,
322,631 inputs require one and 286,833 require zero for any chosen
angle. All 16 Boolean functions of the two discarded rotation controls
fail. No affine predicate at any of the 2,791 scanned spans implements
the required labels. With one or two mean operations charged, neither
original cut supplies a predicate consisting of an affine form XOR a
single live wire times an affine form. The history witness excludes
free XORs of native historical products and all endpoint quadratic forms.
A 9,308-input parity witness further excludes every sum of products
between any native-history affine form and any endpoint or rotation
predicate affine form, even with temporal access and cleanup free. Four
charged operations are already beyond the modeled allowance for every
Boolean control at fixed remaining angles. This leaves the numerical
merge open to a phase schedule that changes the other rotations or the
class of generated products. The screens emitted no circuit.
[Cloud phase merge](evidence/aggregate36-20261126/invsqrt-q37-rotation-merge-cloud.json) · [Cloud affine-cut replay](evidence/aggregate36-20261126/invsqrt-q37-rotation-merge-cuts-cloud.json) · [History and endpoint witness](evidence/aggregate36-20261126/invsqrt-q37-rotation-merge-history-wsl.json) · [Mixed-history witness](evidence/aggregate36-20261126/invsqrt-q37-rotation-merge-mixed-wsl.json) · [Q37 sources and credits](degree35-q37-routing-and-chemistry-shapes-10-12-2026-10-48-18.md)

The two guarded return groups use 28 operations on their shared half
branch. On genuine shared legal words, the three audited chart pairs
have affine rank distances of 18, 16 and 18. A chart-controlled rank-one
operation can distinguish at most two of the three pairs, so a schedule
in that class needs at least 26 operations across both groups. The
corresponding mean saving is at most 1.00. The separate s15 search on
53,248 first-chart schedules excludes dropping a published product and
changing all remaining chart selectors and the full XOR input readout
within that topology.
[Return lower bound](evidence/aggregate36-20261126/invsqrt-q37-return-cut-bound-wsl.json) · [Legal-word overlap](evidence/aggregate36-20261126/invsqrt-q37-return-actual-overlap-wsl.json) · [s15 search](evidence/aggregate36-20261126/invsqrt-q37-s15-fresh-readout-wsl.json)

## Chemistry

For a d-dimensional orbital group, the d coordinate projectors and
the d(d−1)/2 projectors along normalized pair sums can represent any
symmetric channel supported on that group. A signed-filter witness
gives a working-precision residual floor of 0.10914679 Ha for channels
of rank at most nine. A partial-trace witness gives 0.09192100 Ha for
a combined orbital support of at most 75. Both exceed the 0.020 Ha
limit. The Schmidt-number literature supplies the rank-restricted
norm framework for the signed-filter bound.
[Cloud support and rank replay](evidence/aggregate36-20261126/chem-local-symmetric-closure-cloud.json) · [Schmidt-number norms](https://arxiv.org/abs/1304.2328)

| Layout `(R,B,C)` | Modeled cost at v245 normalization and loader price | Best continuous residual |
| --- | ---: | ---: |
| `(10,55,29)` | 190.364M | 8.818717 Ha |
| `(10,91,29)` | 212.058M | 8.706743 Ha |

Each explicit dictionary reproduces its supported channel matrices to within
`8e-16`. The balanced spectral initializers discard too much of the target
when they project into the chosen subspaces. The two environments matched
all reported bounds and residual traces exactly. Both starts failed the
0.1 Ha admission threshold, so their proposed quantized words, one-body
error and native loader costs remain unmeasured.
[Chemistry replay sources and commands](evidence/aggregate36-20261126/chem-local-symmetric-closure-replay.tgz)

## Public-source check

The v248 catalog adds two chemistry families and leaves the DQI and
inverse-square-root member sets unchanged. Its best chemistry family
reports 244,111,283.61 at 405 qubits and 12,862 total charged gates, an
improvement of 0.0447% against the measured v245 component. The refitted
weights come from goodpjw2008. The 3,220-charge loader family uses six
maoxin123 loaders and nine of Aaron Flouro's, in Syed Asad Ali's compiler
lineage. Kaliden Aiarys produced the alternate offset refit. The inspected
notebooks reuse existing compiled loader bytes, leaving complete generator
reproduction open. Substituting the best catalog price into the held Q36
and Tony Li DQI projection gives 33.60364. The best complete cloud
comparison remains 33.20483975.
[Catalog receipt](evidence/aggregate36-20261126/score35-catalog-v248-review.json) · [v248 catalog](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/248) · [Weight refit](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200) · [Loader report](https://www.kaggle.com/code/maoxin123/qcc-33-632-3-220-ccx-chemistry-loader) · [Offset refit](https://www.kaggle.com/code/kalidenaiarys/vqcc-apex-chemistry-offset-refit)

[Additional replay sources](evidence/aggregate36-20261126/degree35-phase-merge-replay-sources.tgz)
