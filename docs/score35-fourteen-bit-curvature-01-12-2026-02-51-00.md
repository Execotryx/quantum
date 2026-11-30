# Fourteen-bit checkpoint curvature

The six-bit split keeps four high remainder bits in `h` and consumes six
low bits in `b` after the weighted-word term. The unbiased curvature is
`64h² + (2h+1)b`. Its maximum is 16,353, so the existing six low wires
and eight clean checkpoint wires hold the full result at 39 qubits.
The five-bit split needs 15 output bits while preserving five high
controls and therefore uses 41 qubits in this layout.

The new emitter reuses the measured-AND top row and in-place descending
ripple. It adds the shifted square with a partial-sum bound starting
at 30. A fixed monomial order leaves an upper clean suffix during the
early increments. The inverse reverses the order before restoring the
low input word. The experiment follows the same general storage tradeoff
as in-place reversible multiplication. Its gate costs come from the
emitted circuits. [In-place arithmetic preprint](https://arxiv.org/abs/2611.26605)

| Unbiased curvature | Declared qubits | Forward gates | Inverse gates | Round trip |
| --- | ---: | ---: | ---: | ---: |
| Five-bit split | 41 | 162 | 157 | 319 |
| Six-bit split | 39 | 164 | 160 | 324 |

Each direction checks all 1,024 remainder patterns across 16 trajectories
with varied spectator registers. The checks cover the product or restored
input, all spectator bits, and zero phase. Independent local and cloud
builds produced the same eight KMB hashes. The four five-bit hashes
also agree with the historical native receipt.
[Cloud native receipt](evidence/aggregate36-20261126/score35-fourteen-bit-native-cloud.json)

## Numerical selection

Replacing just the lowest low-slice bit by its midpoint with the five-bit
table failed 459 legal inputs before final rounding. Omitting more low
bits produced additional failures. The new lane therefore keeps the
whole remainder and changes the split.

The six-bit split with the old Q28 table consumed 97.60% of tolerance
before final rounding. Exact integer window intersection tests whether
one intercept shift per root can meet the 95% guard. The six-bit split
has one infeasible root code with exact products, two at bit 27,
and eight at bit 28. At least 253 root codes fail the same intercept-only
test for the seven-bit split. At each input the driver pulls the
scale-exponent-adjusted tolerance through the final rounding lattice.
It then intersects the allowable intercept shifts by root code.

The follow-up fits slopes and curvatures only for the failed root codes
and preserves the existing 28-, 20-, and 13-bit coefficient storage
limits. An integer solver proposes offsets and the exact phase64
inequalities must independently accept each proposal. The numerical
receipt records all offsets and runs the final model over every legal
input. [Cloud numerical receipt](evidence/aggregate36-20261126/score35-fourteen-bit-phase-cloud.json)

| Six-bit fit | Unresolved root codes at the 95% guard | Failed legal inputs | Worst tolerance use | Minimum phase64 margin |
| --- | ---: | ---: | ---: | ---: |
| Final rounding at bit 27 | 1 | 0 | 95.1781% | 43,692,547 |
| Final rounding at bit 28 | 0 | 0 | 94.9954% | 35,833,745 |

The bit-28 fit adjusts 18 of 256 table rows. The bit-27 search
left one code unresolved under its existing coefficient-width and
solver limits. The bit-28 result meets the engineering guard on all
3,133,452 inputs. Local and cloud runs reproduced every table
offset and phase metric. Cloud Shell passed five checkpoint tests.
E-backed Ubuntu passed 25 focused regressions, changed-file Pyright
and Ruff passed, and both OpenSpecs validated in strict mode.

## Resulting budget

The earlier 41-qubit, bit-28 result left 182.35 charged equivalents
after the measured prefix, return and curvature arithmetic. With an
assumed final width of 39, the new arithmetic and 33 fine rotations at the
new margin leave **245.51 equivalents** under the 56,000 target.
The extra 63.15 equivalents still have to cover coefficient loading,
both phase products, the shared accumulator, exponent routing and
cleanup. The 14-bit word uses all eight original clean wires, so the
complete schedule must also account for their lifetimes.

The best complete cloud comparison remains 33.20483975. The native
arithmetic and full-domain numerical phase have separate receipts.
Paired score-35 certification still requires a complete native
component and a source-qualified portfolio that meets the cost gate.
