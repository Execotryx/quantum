# Score-35 in-place checkpoint curvature and phase rounding

The previous numerical model rounded the weighted-word and curvature
products separately. The new oracle keeps both dyadic products exact in
phase64 units. It also screens rounding the sum once before applying
the stored scale exponent. All rows use the same frozen Q28 coefficients
and cover 3,133,452 legal inputs.

| Numerical lane | Failed inputs | Worst tolerance use | Minimum phase64 margin |
| --- | ---: | ---: | ---: |
| Previous separate rounding, five-bit split | 0 | 86.8666% | 117,006,827 |
| Exact products, five-bit split | 0 | 83.9012% | 151,024,121 |
| Exact products, six-bit split | 0 | 97.6027% | 23,604,176 |
| Five-bit split with final rounding at bit 27 | 0 | 89.2391% | 98,387,426 |
| Five-bit split with final rounding at bit 28 | 0 | 94.0813% | 47,605,704 |
| Five-bit split with final rounding at bit 29 | 36 | 109.1146% | −145,733,583 |

Bit 28 is the coarsest passing final round in the seven-cut screen.
It also fits the plan's 95% numerical screen. The six-bit exact-product
lane misses that engineering margin.
[Cloud phase replay](evidence/aggregate36-20261126/score35-curvature-phase-once-cloud.json)
· [Numerical model](../src/qcompile/invsqrt/checkpoint_search.py)

## Workspace and native arithmetic

The 31 active wire columns at the divider cut have affine rank 31.
A search over 465 raw control pairs and 122,295 control pairs involving
two-wire parities used a 1,088-input filter. All surviving candidate
identities were checked over the full domain. None clears another
active wire by applying a single product plus affine gates. The eight
original clean wires were reproduced at every input with both forced-zero
and seeded random outcomes.
[Cloud workspace receipt](evidence/aggregate36-20261126/score35-curvature-workspace-cloud.json)

The emitter instead consumes the original five low remainder wires
after the weighted-word term, retaining the high five-bit word.
Descending controlled additions map `b` to `(2h+1)b` in eleven bits.
The largest row writes into clean padding and can use measured AND
preparation and deletion. The square stage adds `32h²` in the same
word expanded to 15 bits. It orders the square monomials against an
explicit partial-sum ceiling. Wires above that ceiling lend clean
workspace to the increment. Dirty wires are restored within each gate
construction. The inverse first removes the square, then returns the
original low remainder and clears its extension.

| Serialized arithmetic | Declared qubits | Forward gates | Inverse gates | Round-trip gates |
| --- | ---: | ---: | ---: | ---: |
| In-place odd product | 39 | 109 | 104 | 213 |
| Complete unbiased curvature word | 41 | 162 | 157 | 319 |

Each direction covers all 1,024 high/low word pairs with 16 trajectories
and mixed spectator values. The checks cover the complete output
word, every spectator, the cleared extension on inverse entry to the
return, and zero phase. Local and cloud runs use the pinned binary.
Independent local and cloud serialization produced the same four KMB
hashes. Cloud Shell passed the five checkpoint tests, and E-backed
Ubuntu passed 25 focused regressions. Changed-file Pyright, Ruff and
strict validation of both OpenSpec changes passed.
[Cloud native arithmetic receipt](evidence/aggregate36-20261126/score35-curvature-native-cloud.json)
· [Emitter](../src/qcompile/invsqrt/checkpoint_emit.py)

## Complete circuit budget

The measured prefix and return consume 627.25 mean Toffoli-like gates.
At Q41 a bit-28 canonical binary phase uses 33 fixed fine sites below
the eighth-turn lattice. Charging those sites at the measured
47,605,704-unit margin and including the 319 arithmetic gates leaves
**182.35 charged equivalents** under the 56,000 target for coefficient
lookup, products, phase-word construction, routing and remaining cleanup.
The byte-bound arithmetic result contains none of those operations.

Astra's source replay also rejected separate direct phasing of the 55
monomials. The active exponent-zero inputs expose at least 135 distinct
coefficient residues per term. Even with free selection and Clifford
phases, a separately phased term needs at least eight fixed fine sites
to encode its coefficients. The resulting 440-site floor applies to
that architecture. A shared accumulator can reuse rotations across terms.
Creative Investigator's account usage limit prevented an independent
external report this turn. The implemented arithmetic and numerical
scans have separate pinned cloud receipts.

The best complete cloud comparison remains 33.20483975. A native
phase correction that includes every cost and an exact source-qualified
portfolio at or above 35 are still required for paired certification.
[Previous checkpoint results](score35-openspec-implementation-30-11-2026-13-37-46.md)
