# Degree-35 packet ordering and source-model alignment

## v245 chemistry packet ordering

The December 10 handoff proposed legal commuting Givens moves and separate
free-cell assignments. This screen pins the published v245 factorization,
the official angle decoder, and the ThemBones compiler. It checked thirteen
legal adjacent swaps across packet boundaries and two 1,600-proposal searches.
Each order moved the matching word columns and reproduced the same prepared
vectors on all 1,219 addresses. The best proxy rank was **5,775**, equal to
the original. [Registration](evidence/aggregate36-20261126/chem-v245-j5-packet-order-registration-cloud.json)
· [Screen](evidence/aggregate36-20261126/chem-v245-j5-packet-order-cloud.json)

The published two slots use a low-three address split. The available source
compiler requires 144 high cache functions at the first affected slot with
that split, while 82 cache slots are available. The matched source experiment
used the compiler's supported low-four split, seed 534, and effort 2.

| Slots 0–1 | Charged CCX gates per pass |
| --- | ---: |
| Published maoxin123 loader pair | 485 |
| ThemBones source control on the original words | 533 |
| Changed order from seed 36191 | 536 |
| Changed order from seed 36197 | 535 |

The compiler emitted both changed pairs inside the 128-wire cap and checked
their XOR transitions. Both miss the published cost and the matched source
control. The three free-cell fills raised the low-four mixed-rank proxy from
**5,775** to **7,004**, **6,749**, and **6,765**. The previous-packet fill cut
**8,085** toggles while increasing rank. These rank and toggle observations
cover decoded tables. No packet reorder or free-cell fill was admitted to a
complete native chemistry comparison.
[Driver](../tools/chem_v245_packet_order.py)
· [Published component, source and credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

## v245 terminal product deletion

Slot 14 uses **128 wires** and **199 CCX gates**. The value replay covers
**2,438** endpoint rows and restores clean scratch. The screen identifies
**242** free angle words and **82** protected products whose effects reach a
downstream control, measurement, phase repair, or non-word output. The other
**117** products agree across the two original endpoint families. Each is
indispensable in the relaxed forward test, even with 93 free pure-address
columns. The scoped ceiling is zero deletions at this fixed decomposition.
Changing the controls or moving which products are live requires separate
phase and resource checks. The historical v221 adapter reproduced all of its
original scientific fields after the common replay was extracted.
[Terminal replay](evidence/aggregate36-20261126/chem-v245-terminal-free-cells-cloud.json)
· [Earlier v221 test](degree35-terminal-loader-deletion-27-11-2026-05-21-26.md)

E-backed WSL and Google Cloud Shell produced identical chemistry receipts.
The native v245 component comparison remains **244,220,532.92**, and the
best complete cloud comparison remains **33.20483975**.

## Q36 family-C correction map

The alignment compares the published Özer circuit with ThemBones' separate
m7 family-C integer model. At KMX instruction entry on lines **6,477** and
**23,814**, `q26` agrees with `y[19]` for all **3,133,452 legal input values**
with fixed zero measurement outcomes. At the return anchor, `q15` through
`q21` match divisor bits 1 through 7, and `q32`, `q33`, and `q28` match the
three normalization exponent bits in increasing order. The sign of `delta`
differs from `q26` on **349** inputs, and `q14` disagrees with `y[18]` on
**6,622** and **6,621** inputs across the two cuts. The circuit restores the
input and clears its scratch on the full replay. A separate **8,440-input**
sample uses seeded measurement outcomes. These results identify a named
source boundary and leave the full physical correction word unresolved.
[Full replay](evidence/aggregate36-20261126/invsqrt-v245-q36-h1-alignment-cloud.json)
· [Seeded sample](evidence/aggregate36-20261126/invsqrt-v245-q36-h1-alignment-random-wsl.json)
· [Driver](../tools/invsqrt_q36_h1_alignment.py)
· [ThemBones' source model](https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators/versions/2)

The exact guard-weighted cost between the two mirrored cuts, including the
central phase window, is **544.625 mean Toffoli-like gates**. The short
interval at lines 23,333–23,813 uses **10.25**. With Q36 and unchanged fine
rotations, the conditional 230M chemistry ceiling requires a net reduction
of **85.63** gates at ideal margin or **101.35** at the observed margin.
That is **15.72%–18.61%** of the full bracket. ThemBones' source wire-lending
optimization saved **1.125** mean gates on its own Q39 circuit. A complete
replacement needs the actual Q36 state encoding, guard values and cleanup
costs before a splice can be priced against this budget.
[Exact resource profile and companion budget](degree35-companion-resource-gates-10-12-2026-06-42-00.md)
· [Published Q36 lineage and phase audit](degree35-q36-creative-review-10-12-2026-08-12-00.md)

Cloud Shell reproduced the full E-backed WSL replay byte for byte. Its
SHA-256 is `38dcc7361c2f82250ca195545aa52ba5c1af5288a8a984c07c4eaedbdf0eaef2`.
From the project root, the following commands reproduce the screens with
the pinned local inputs and Python 3.13 environment.

```bash
export PYTHONPATH=src:.
assets=runs/aggregate36-public-v245/chemistry
core=runs/aggregate34/intake/thembones-v2/chem/tools/chem_loaders_core.py
vendor/linux-env/bin/python -m tools.chem_v245_packet_order \
  "$assets/submission.npz" "$core" vendor/official/verifiers runs/v245-packet-order-replay
vendor/linux-env/bin/python tools/chem_v245_terminal_free_cells.py \
  "$assets/angle_k_14.kmb" "$assets/submission.npz" vendor/backend.json runs/v245-terminal-replay.json
vendor/linux-env/bin/python -m tools.invsqrt_q36_h1_alignment --full runs/q36-h1-replay.json
```
