# Degree-35 phase and angle resource bounds

This checkpoint tested two ways to reduce complete component cost while
preserving the incumbent phase or chemistry data. The best complete cloud
comparison remains **33.20483975**. The component allowances below use the
source-built DQI estimate from Tony Li and the registered companion budget.
[Score-35 budgets and source evidence](degree35-companion-resource-gates-10-12-2026-06-42-00.md)

## The original Q36 predicates require all 33 fine rotations

The bit-sliced replay checks all **3,133,452** legal values on the all-zero
measurement branch of Ertuğrul Özer's public Q36 circuit. It restores input and
scratch and recovers the phase with 128-bit accumulation before applying the
official rounding. The control's minimum phase margin is **58,803,256** units
of `2^-64` turns. The proof uses the phase-polynomial view with the weight of
each rotation attached to the Boolean predicate that actually controls it.
[Pinned circuit and credit](degree35-companion-resource-gates-10-12-2026-06-42-00.md#q36-stage-profile-and-phase-band)
· [Phase-polynomial background](https://arxiv.org/abs/1712.01859)
· [Replay driver](../tools/invsqrt_q36_predicate_screen.py)

For each of 30 sites, the replay found two inputs whose patterns differ only at
that site. Their accepted phase intervals are disjoint within the same eighth
turn. Deleting the site gives them identical phase modulo an eighth turn,
regardless of the remaining coefficients. The other three sites have integer
witnesses. Each witness combines a few signed input phases so every retained
predicate cancels. Its weighted tolerance interval misses the eighth-turn
lattice even after allowing the verifier's rounding uncertainty. A refit was
used to select the rows, while rational elimination and integer interval
arithmetic certify the results. The smallest certified interval distance was
over **3.0 × 10¹⁴** units of `2^-65` turns for a single deletion.
[Exact modular witness driver](../tools/invsqrt_q36_modular_witness.py)
· [Registration](evidence/aggregate36-20261126/invsqrt-v245-q36-predicate-registration-cloud.json)
· [Cloud replay](evidence/aggregate36-20261126/invsqrt-v245-q36-predicate-cloud.json)
· [Cloud modular witnesses](evidence/aggregate36-20261126/invsqrt-v245-q36-modular-cloud.json)

The registrations, search receipts and integer witnesses matched byte for
byte between E-backed WSL and Google Cloud Shell. The all-33-site cost
floor with the original arithmetic and an ideal margin is **59,562.12**.
Even at chemistry **230M**, reaching the source-DQI companion ceiling of
about **56,479.32** now requires roughly **85.63** fewer mean arithmetic
equivalents at Q36, a lower width, or different rotation predicates.
This bound uses the pinned trace and permits arbitrary new coefficients on
the retained sites. A newly synthesized predicate schedule needs its own
phase and cost verification.
[Exact arithmetic and ideal-margin prices](evidence/aggregate36-20261126/invsqrt-v245-band-profile-cloud.json)

## v245 chemistry lookup width and cost

For the exact v245 angle words, the local analysis counted binary dimensions
of the fully legal address rectangles. Each separate high- and low-address
product contributes one rank-one matrix to the mixed output. Pure-address
functions can use affine controls for free. Each independently generated
nonlinear feature still needs a gate. The one-word result considers all 330
four-of-eleven partitions and permits a different split in each ANGLE loader.
The two- and three-word bounds below use the better of the two contiguous
splits. These bounds apply to separated precomputation and rank-one products.
The dirty-ancilla Select–Swap construction and reversible lookup literature
motivate comparing complete time–space costs for any different schedule.
[Side-rank receipt](evidence/aggregate36-20261126/chem-v245-angle-side-rank-wsl.json)
· [Select–Swap time–space tradeoff](https://arxiv.org/abs/1812.00954)
· [Multiplicative complexity and reversible oracles](https://arxiv.org/abs/1908.01609)

| Words per ANGLE load | Separated-design floor per pass | Allowance per pass at 230M |
| ---: | ---: | ---: |
| 1 | 6,075 | 3,298 |
| 2 | 5,852 | 3,179 |
| 3 | 3,850 | 3,065 |
| 4, fixed low four bits | 3,059 | 2,954 |

For four words, each of the 19 slots has a 75-dimensional mixed slice space
whose nonzero matrices have rank at least three. In a rank-one spanning basis
of size `n`, its basis elements must occupy distinct nonzero cosets modulo
that space. A shared coset would give a nonzero matrix of rank at most two.
Thus `n <= 2^(n−75) − 1` requires at least 82 products per slot, seven above
the unfolding rank. Adding these products to the side-creation floor gives
**3,059**. The tested ThemBones-derived four-word compiler can pair mixed
products and falls outside that bound. Its emitted 19-slot family used
**4,472** gates per pass, including **1,520** to generate its dictionary.
The compiler's legal-word checks passed and the resulting price models
**286.589M** at Q398. A full native verifier run was outside this resource
screen.
[Rank-three certificate](evidence/aggregate36-20261126/chem-v245-j4-minimum-rank-wsl.json)
· [Paired compiler emission](evidence/aggregate36-20261126/chem-v245-j4-paired-emission-wsl.json)
· [Control factorization and loader credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

At the shipped five-word layout, the exact-word address shears could not
improve even one of the selected native slots. The best alternate source
projection used **3,774** gates per pass against the shipped **3,223**.
Invertible output bases selected by high-address parity retained the
same mixed-rank floor. The cache test also found zero nonlinear high-address
functions in the invariant combinations of existing endpoint words. Future
exact-word savings need a different product basis or reversible lifetime
schedule that covers both legal endpoints.
[Address charts](evidence/aggregate36-20261126/chem-v245-angle-shears-wsl.json)
· [Output parity charts](evidence/aggregate36-20261126/chem-v245-angle-parity-wsl.json)
· [Endpoint cache test](evidence/aggregate36-20261126/chem-v245-angle-endpoint-cache-wsl.json)
