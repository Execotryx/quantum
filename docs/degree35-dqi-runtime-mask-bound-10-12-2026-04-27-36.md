# Runtime-mask limits for the score-35 DQI scan

The published supplied-polynomial point body costs 23 charged gates,
including 11 for the locator zero test and 12 for the bilinear pairing.
It can skip a point when a syndrome-linear phase absorbs its full mask.
The competition verifier supplies 4,095 independent uniform 12-bit
mask words on each shot. The circuit can choose its correction after
seeing the mask. [Published point body](https://andigu.github.io/projects/uncompute/dqi-reed-solomon.html)
· [Verifier contract](../contracts/contract.json)

For any one syndrome-linear phase, the induced mask words are fixed.
The chance that its words match the runtime mask on a specified set
of (k) points is (4096^{-k}). There are at most (4096^{70})
syndrome-linear phases because the syndrome has 70 field words.
The probability that **any** such correction matches at least (k)
points is therefore at most
`binom(4095, k) * 4096**(70 - k)`. The union includes adaptive searches,
including interpolation and histogram selectors. It grants the
correction and the choice of skipped positions for free.

| Probability of reaching the threshold, at most | Match threshold | Gross 23-gate saving below threshold |
|---|---:|---:|
| 2⁻³² | 150 | 3,427 |
| 2⁻⁶⁴ | 154 | 3,519 |
| 2⁻¹²⁸ | 163 | 3,726 |

Saving 12,479 gates by this mechanism in the published 23-gate
point body would require at least **543 matches**, whose probability
is at most **2⁻³³⁷⁰**. These prices apply to that point body and grant
its full cost back at every skipped position. The measured v227
interval has a different native layout.

The resource screen also evaluated the bilinear pairing on every
12-bit mask. The zero mask gave rank zero. Each of the **4,095**
nonzero masks gave rank 12. For a nonzero mask's linear functional
`L` and a nonzero first operand `a`, multiplication by `a` is a
bijection, so some second operand `b` satisfies `L(a*b)=1`. Every
nonzero mask therefore has the same pairing rank in this model.
[Exact bound and rank computation](../tools/dqi_linear_mask_bound.py)

The WSL and Google Cloud Shell receipts matched byte for byte.
Pyright, Ruff and the reduced exact-arithmetic assertions passed.
[Cloud receipt](evidence/aggregate36-20261126/dqi-linear-mask-bound-cloud.json)

## Exact v227 root-phase interval

The WSL and Google Cloud replays also screened the exact native
field-2-to-root-1330 interval using its two pinned byte boundaries.
Its **9,093,395** instructions include **73,010** CCXs. The affine
pair screen found zero adjacent fusions and a **67-gate ceiling**
for equal control planes with different output directions across
the wider stretches. The measured-bank screen found zero candidates
even with free phase and classical repairs. Both environments
reproduced the same counts and identities.
[Native root-phase screen](evidence/aggregate36-20261126/dqi-v227-root-screen-cloud.json)
