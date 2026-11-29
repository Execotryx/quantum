# Weighted omission screen for the 10-bit chemistry address

The 105-row layout is the largest uniform nine-group dictionary that
fits a 10-bit ANGLE address. It has 1,021 legal addresses, 405 total task
qubits, and 6,042 fixed charged gates in the five-word layout. At the
normalization floor, the 230M component budget allows about **3,048**
ANGLE gates per pass. Reducing the frozen 127-row dictionaries to this
shape requires **22 omissions per group**. The earlier unweighted joint
screen first excluded 26 omissions with its eligible-pool restriction.
[Unweighted bound and resource model](degree35-chemistry-joint-bound-30-11-2026-04-01-20.md)

The follow-up scales each normalized residual witness by
`1 / sqrt(max(h_i, t))`, with `t` the lower quartile of the positive
witness charges in the current row pool. Here `h_i` is the loss fixed
by a single omission. A witness contributes `h_i / max(h_i, t)` to the
group-count numerator, and the same scaling is applied to both axes of
the witness Gram. The scaled absolute row-sum bound supplies the
denominator. Changing the scales preserves the exact frame inequality.
The cloud implementation compares unweighted and weighted bounds over
all rows and over rows that pass the singleton cutoff separately.
[Implementation](../tools/chem_fixed_dictionary_prune.py)

| Frozen table | Prior all-row bound at 22 omissions | Weighted all-row bound | Weighted cutoff-specific bound |
| --- | ---: | ---: | ---: |
| v222 | 0.01845058 Ha | 0.02118524 Ha | 0.02153789 Ha |
| v227 | 0.01845271 Ha | 0.02118406 Ha | 0.02153994 Ha |

Google Cloud Shell reproduced the controls. The bound exceeds 0.020 Ha
for every uniform 105-row subset of either table even with arbitrary
coefficients in the retained spans. The unconditional calculation first excludes
**20 omissions per group**, so either frozen dictionary needs at least
**108** rows per group in working precision. The result closes uniform
deletion as a route to 10 address bits on these tables. Changed orbital
projectors remain outside the bound. The cloud regression suite passed
all seven tests, and Pyright passed.
[v222 cloud receipt](evidence/aggregate36-20261126/chem-shape-weighted-v222-cloud.json)
· [v227 cloud receipt](evidence/aggregate36-20261126/chem-shape-weighted-v227-cloud.json)
