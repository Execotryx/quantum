# Degree-35 compact ANGLE selection and cache limits

## Native selection and source probes

The B128 fold maps its one-body header to parent 15 and the nine paired
body groups to parents 0–8. The address change `p ^= (p & 1) * 6`
permutes body parents 0–7, leaves parent 8 fixed, and moves the header to
parent 9. Two CNOTs implement this transform on the parent register.
Applying it again recovers the prior basis. Permuting the logical table
in the same basis preserves the physical angle words at every address.
The **1,228** reachable folded addresses form a contiguous prefix.
WSL and Cloud Shell passed **9,520** address, scratch and phase trajectories
at **16** charged gates per round trip and **19** standalone qubits.
The padded NPZ is byte-identical to the previous version.
[Compact source](../tools/chem_b128_pad_address.py) ·
[Cloud replay](evidence/aggregate36-20261126/chem-b128-compact-header-cloud.json)

The held-companion release budget remains **1,303** ANGLE gates per
pass. The five address round trips use 80, leaving 1,223 for word
writing and cleanup. Two bounded probes reused the ThemBones compiler
with the same seven-bit words and 15-word packet size.

| Source probe | Width or cache result | Charged scope |
| --- | --- | --- |
| Five low bits at positions 2–6 | The direct compiler wants 57 high cache positions and sees 10 available | With a relaxed width, its selected decomposition uses 3,806 mixed gates over five slots, before 415 separate side preparations |
| Six low bits with the compact header | Ten affine-zero word coordinates leave six low-cache positions after 14 high values. Allowing repeated ancestors enables 14 phases at the planned 128 physical wires | Slot 0 emits 2,421 mixed and 94 side-preparation gates, before routing. This single slot exceeds the full-pass budget |

The six-bit accounting checks the serialized CCX count. A repeated
monomial is charged at every creation. Its measurement phase is repaid
using the same controls. Pure low corrections contribute once per
invocation. The source probe stops before composing and simulating the
whole ANGLE slot.
[Five-bit receipt](evidence/aggregate36-20261126/chem-b128-source-five-bit-cloud.json) ·
[Six-bit receipt](evidence/aggregate36-20261126/chem-b128-compact-six-cloud.json)

## Exact synthesis screens

The fixed-endpoint screen checks every one of the 2,380 legal addresses
at both ends of each ANGLE slot using the original folded wire basis.
Its first product control can use any
single live wire or XOR of two live wires, with either polarity. Its
second control can use any affine combination of live values. Neither
that family nor XOR pairs from **27,606** distinct literal-product truth
functions contribute a new direction in the required delta span.
Five stable word directions survive at each later slot. On the four
tested partitions, their affine span adds zero pure high or low functions
beyond the existing address functions. These checks allow free affine
corrections and arbitrary target fanout. They cover the fixed endpoint
states and leave nonlinear intermediates open.
[Endpoint product replay](evidence/aggregate36-20261126/chem-b128-endpoint-controls-cloud.json)

The Astra interval check groups adjacent high-bank differences that
have the same address XOR. A common affine-high contribution cancels
in the resulting graph-rank bound. All 21 five-low-bit subsets miss
the target in the original parent order, with **1,334** gates even when
successive slots choose different cuts. The compact parent order lowers
the bound to **1,289** on five local low bits and **1,067** on the
natural six-bit split. These compact-order bounds leave 14 and 236
gates, respectively, above the floors. The separate ordered
clean stripe schedule needs **1,252** gates for word writing alone,
against 1,223 available. Its two required high-feature spans have
dimensions 33 and 29. Retaining at most 21 features across the stripe
boundary forces at least 41 high-feature creations in each slot.
[Interval certificate](evidence/aggregate36-20261126/chem-b128-high-interval-wsl.json.gz) ·
[Transposed interval certificate](evidence/aggregate36-20261126/chem-b128-transposed-interval-wsl.json.gz) ·
[Compact-order interval replay](evidence/aggregate36-20261126/chem-b128-compact-interval-wsl.json.gz) ·
[Stripe and header lifetime certificate](evidence/aggregate36-20261126/chem-b128-lowfive-header-wsl.json)

The compact six-bit monomial layout has 19 full banks and 12 further
legal header rows. At six low-cache positions and 14 fixed high
features, the summed mixed-coefficient ranks and the lifetimes of
unrepeated monomials force at least **1,315** gates including routing.
On the 19 complete banks, all **262,143** nonzero high contractions in
each slot have rank 57 after removing the free affine low functions.
Thus every nonzero low dual direction requires rank 18 across the high
banks. The **1,305** full-bank floor extends to any fixed independent
basis of 57 separately prepared low functions in the six-slot cache.
Allowing a seventh low position gives a **1,180**-gate floor when high
eviction and rebuilding are granted for free. A materially different
scheme can stream high predicates while building low predicates across
multiple intervals. Any high-cache eviction must prove its factors are
available for repayment and exclude intervening uses. Price both
preparation and reload before testing the composed slot.
[Compact lifetime certificate](evidence/aggregate36-20261126/chem-b128-six-cache-lifetimes-wsl.json) ·
[Exhaustive low-basis certificate](evidence/aggregate36-20261126/chem-b128-six-low-rank-cloud.json)

## Same-loader shape control and research sources

The paired B126 fit can merge its nine sibling groups back into the
original `(9,127,45)` v245 lookup addresses. Its decoded metrics remain
valid and its existing loader charge gives **247.143M**, compared with
**249.216M** for B126 at the same assumed charge. A finite-field rank
certificate rules out reaching **216.044M** by remapping the original
v245 Gram while holding the measured loader bytes and addresses fixed.
The cheapest shape covered by that certificate has a **243.828M** floor.
An altered physical Gram or a changed loader remains necessary.
[Repack and pricing](evidence/aggregate36-20261126/chem-b128-same-loader-repack-wsl.json) ·
[Same-loader bound](evidence/aggregate36-20261126/chem-b128-same-loader-bound-wsl.json)

Meuli et al. relate XOR–AND logic and reversible pebbling to the
space–operation trade-off. Soeken demonstrates exact SAT synthesis for
small Boolean cuts. The lookup screens here use whole legal endpoints
and affine cofactors to specify smaller candidates before attempting
that synthesis. The open controls remain Google Quantum AI's verifier,
Ertuğrul Özer's v245 factorization, maoxin123's loader family, and the
ThemBones compiler. The previous report records the full loader and
companion lineage. [XOR–AND and reversible pebbling](https://arxiv.org/abs/1908.01609) ·
[Exact SAT synthesis for small cuts](https://arxiv.org/abs/2005.01778) ·
[Circuit credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md) ·
[Replay source bundle](evidence/aggregate36-20261126/degree35-b128-cache-replay-sources.tgz)

The best complete cloud comparison remains **33.20483975**. The padded
layout has no qualifying full ANGLE family or score-35 archive.

Thirteen focused tests passed in E-backed WSL. Pyright and Ruff passed.
Both active score-35 OpenSpecs passed strict validation. The cached
endpoint projection reproduces the direct calculation's ranks for all
five slots.
