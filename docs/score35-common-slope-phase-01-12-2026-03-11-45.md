# Common-slope checkpoint phase

The standalone lookup budget rules out a full ordinary coefficient
load for the registered 39-qubit correction. This experiment factors
the refitted phase through its common slope and measures the numerical
effect of a narrower curvature multiplier.
[Lookup and phase budget](score35-checkpoint-lookup-budget-01-12-2026-03-03-00.md)

Let `p` be the low root-code bit, `w` the saved weighted word and
`T'` the 14-bit curvature less eight. The refitted fields `A,B,C`
use 28, 20 and 13 bits. Define

```text
D = A - (256 + 2p) B
E = C - floor((3 B + 256) / 512)
rho = 256 - ((3 B + 256) mod 512)
```

The exact pre-exponent phase in phase64 units is then

```text
B ((256 + 2p) 2^26 + w 2^7 + 3 T' 2^3)
+ D 2^26 + (512 E + rho) T' 2^3
```

Cloud replay compares this expression against the original unrounded
expression for every legal input. The table now carries `B,D,E`.
Their respective ranges are `519188..1044462`, `384..18247`, and
`12..60`. Fixed offsets bring the encoded width to **41 bits per row**
instead of 61. The affine rank over the root rows also falls by 20.

## Removing the rounding residue

Dropping `rho` reduces the second multiplier to six bits. It can change
which bit-28 rounding bin an input enters. Exact intercept windows left
seven root codes outside the 95% guard. Allowing a bounded curvature
residual change reduced that count to four. A final integer fit changes
the common slope at only those four codes and enforces the existing
20-, 15-, and 6-bit field limits. Exact integer rechecks are required
for every solver proposal.

The first cloud search hit its five-second solver limit at root code 89
and left three tolerance failures. The passing local search supplied
four fixed integer offset triples. The cloud replay verifies those
triples against the storage limits and all phase windows before scanning
the entire domain. This makes replay independent of solver timing.
[Frozen integer offsets](evidence/aggregate36-20261126/score35-common-slope-offsets.json)

| Bit-28 phase model | Failed legal inputs | Worst tolerance use | Minimum phase64 margin |
| --- | ---: | ---: | ---: |
| Previous 61-bit table | 0 | 94.9954% | 35,833,745 |
| Common slope with six-bit curvature correction | 0 | 94.7815% | 35,833,745 |

The final version passes all **3,133,452 legal inputs**. The refitted
intercept residual remains within `384..17871`. The table retains its
41-bit layout. [Cloud comparison receipt](evidence/aggregate36-20261126/score35-common-slope-phase-cloud.json)

The storage reduction applies to the table encoding. Native routing,
accumulation and cleanup still need pricing. In particular, six
of the wires needed by the weighted word are overwritten by the
curvature handoff. A combined emitter must capture their contribution
before the overwrite or derive it from a reversible encoding.
The same optimistic SelectCopy screen prices ordinary loading of the
41 bits at 1,610 forward gates, so the smaller word still needs a fused
or table-specific construction.
The best complete cloud comparison remains **33.20483975**.
