# Degree-35 return products, wire recovery and free-cell caches

## Guarded Q36 return products

The Q36 audit transports the toggle from one omitted CCX through affine
value operations and resets using the exact classical outcome guards.
A retained nonlinear value operand or rotation consuming the toggle
ends the test for the affected branch. A 256-instruction limit leaves
some paths open. Exact weights reconcile with Syed Asad Ali's guard
counter. [Transport driver](../tools/invsqrt_q36_phase_transport.py)
· [Cloud receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-phase-transport-cloud.json)

| Return category | Mean Toffoli-like gates |
| --- | ---: |
| Partially active CCX total | 133.250 |
| Toggle reaches a retained nonlinear operand | 70.875 |
| Toggle clears without reaching a retained nonlinear operand | 45.875 |
| Open at the instruction or branch-rank limit | 16.500 |
| Partially active explicit CCZ | 2.500 |

With phase repayment free, every open branch granted, and all explicit
CCZs removed, the ceiling is **64.875** mean gates for independent
phase-only replacements that preserve retained operand values. It falls
**20.755** short of the ideal-margin **85.63** requirement at Q36 with
230M chemistry. A rewrite that changes several data products together
can alter which downstream controls they reach.

Astra 6.2 proposed a separate legal-input check. For each of the **1,003**
positive-cost return gates, one active fixed measurement transcript over
**4,605** legal inputs excludes an instruction-local Clifford replacement
on the existing live wires. The driver tests affine span for CCX and
controlled-swap value changes and quadratic span for CCZ phase changes.
The result includes all **415** partially active gates and covers
**723.75** mean charge. A guard-specific replacement can retain the
original gate on an obstructed transcript.
[Witness driver](../tools/invsqrt_q36_return_witness.py)
· [Witness receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-return-witness-cloud.json)

Khoruzhii, Gelß and Pokutta minimize CCZ count by decomposing cubic
diagonal phases transported into a common affine frame. Applying this
to Q36 requires a phase group with a common branch, compatible live
operands and a complete account of later observers. Amy and Ross's
measurement-assisted termination and Gidney's temporary logical AND
specify the phase debt arising when computed values are measured.
[Tensor decomposition](https://arxiv.org/abs/2602.15285v2)
· [Phase/state duality](https://arxiv.org/abs/2105.13410v2)
· [Temporary logical AND](https://quantum-journal.org/papers/q-2018-06-18-74/)

With native rotations retained, the two arithmetic sides of the measured
correction bracket cost **480.625** mean equivalents. A replacement needs
a paired cost at or below **394.995** at ideal margin or **379.275** at the
observed margin. A source rewrite needs the native value and phase
interfaces and every classical result read by the suffix.
[Family-C boundary evidence](degree35-v245-packet-order-and-q36-alignment-10-12-2026-08-25-20.md)

## Q36 width barriers

The replay checks invertible affine relabelings of the live wires
followed by dropping an affine coordinate and recovering it with a
quadratic Boolean polynomial. A recovered coordinate implies a vanishing
quadratic relation with a direction whose derivative is constant one.
For a quadratic, this direction belongs to the radical of the polar
form. The driver enumerates the small relation spaces and tests all
radical basis directions.
[Width driver](../tools/invsqrt_q36_affine_quadratic_width.py)
· [Cloud receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-width-barriers-cloud.json)

On all **3,133,452** legal values with fixed zero outcomes, the relation
space at native line **12,016** contains three nonzero quadratics. All
three have polar rank two and zero derivative on the radical.
Line **12,031** has **667** independent constant, linear and quadratic
columns, so its relation space is empty. Three earlier gates within
the rotation window also block this form of Q35 recoding. Applying
this decoder class across those cuts requires changing the native trace.
The 128 three-bit quadratic fixtures agree with exhaustive Boolean
evaluation.

## Emitted 35-wire bridge

The bridge omits `q35` at entry to line 12,016 and encodes its value
into `q18` and `q19` by XOR. The omitted bit has a one-AND formula
before the first CCX and a two-AND cubic formula after it. Both CCX
instructions at lines 12,016 and 12,031 operate directly on the
encoded state. Eleven affine updates carry the direction between
them. The three original phase reads combine into the encoded
phase and a single residual product with the omitted bit.

The emitted KMX uses five extra charged gates for that residual
when `b533` is active. The dirty loan on `q0` is restored. The exact
guard probability is one half, so the added mean count is **2.5**.
The bridge reproduced the physical output projection and the exact
phase on **512** Boolean fixtures, covering both guard and dirty bit
values. Both decoder cuts matched all **3,133,452** legal values on the
fixed-zero measurement branch and **8,434** inputs on each of eight
seeded shared transcripts.
[Bridge implementation](../tools/invsqrt_q36_cubic_bridge.py)
· [Cloud KMX](evidence/aggregate36-20261126/invsqrt-v245-q36-cubic-bridge-cloud.kmx)
· [Bridge receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-cubic-bridge-cloud.json)

The encoded interval has supplied entry coordinates and a retained
classical bit. The transported omitted direction reaches the measured
`q20` at line **12,125**. Complete width reduction would require
bridging that measurement, surrounding phases and the other width
barriers. At the observed margin even a zero-overhead Q35 schedule
would need roughly **56.53** mean equivalents of further savings to
fit the conditional 230M chemistry budget.

## v245 free-cell cache

The chemistry driver checks 31 nonempty word-support sets per packet at
both published address splits, low-three and low-four. It gives each
exactly free angle word an arbitrary fill and allows any low-only XOR
correction. The projected high-address functions add **zero nonlinear
rank** in all fifteen packets at both splits. A planted nonlinear cache
is detected by the same calculation. This rules out keeping an
otherwise unchanged nonlinear cache as a single affine word parity at
these boundaries.
[Chemistry driver](../tools/chem_v245_free_cell_cache_bound.py)
· [Cloud receipt](evidence/aggregate36-20261126/chem-v245-free-cell-cache-bound-cloud.json)

The disjoint group split to shape `(18,64,23)` projects **211.289M**
at v245 normalization and 3,223 loader gates per pass. It has a modeled
width of 390 and a fixed count of 5,115. Those resources would fit the
chemistry-only ceiling of **216.044M** under the twice-rebuilt DQI
projection. The three tested 63/64 frozen-projector splits fail the
accuracy screen. Their best 16-sweep fit reached **1.04981 Ha** in the
unrestricted symmetric-block relaxation, above the **0.020 Ha** accuracy
gate. The working-precision lower bound for that partition is about
**0.01249 Ha**, which leaves the optimum unresolved. Overlap changes the
width allowance sharply because the number of row address bits grows
at 65. Each revised basis and layout needs its own bound and decoded
accuracy check.
[Split driver](../tools/chem_v245_balanced_group_split.py)
· [Numerical split receipt](evidence/aggregate36-20261126/chem-v245-balanced-group-split-cloud.json)

The best complete cloud comparison remains **33.20483975**. These
structural screens do not change either component's measured price.

## Reproducibility

The return, width, cache and bridge receipts matched between Cloud Shell
and E-backed WSL byte for byte. The bridge KMX also matched byte for byte
and the pinned Cloud Shell kickmix binary preserved all 35 declared
quantum wires through KMB serialization and reload. The numerical split
replay selected the same partitions and matched numerical fields within
`1e-11` relative or absolute tolerance. The 13 focused tests, changed-file
Pyright and Ruff checks, and both strict OpenSpec validations passed.

```bash
export PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
inv=runs/aggregate36-public-v245/invsqrt/19ac00a3612d.kmx
chem=runs/aggregate36-public-v245/chemistry/submission.npz
py=vendor/linux-env/bin/python
"$py" -B -m tools.invsqrt_q36_phase_transport "$inv" runs/q36-return-transport.json
"$py" -B -m tools.invsqrt_q36_return_witness "$inv" runs/q36-return-witness.json
"$py" -B -m tools.invsqrt_q36_affine_quadratic_width --stride 10000 --sample 4096 \
  --refine 11125 11131 11481 12012 12013 12014 12015 12016 12017 12018 12019 12020 12021 12031 12093 \
  -- runs/q36-width-barriers.json
"$py" -B -m tools.invsqrt_q36_cubic_bridge "$inv" runs/q36-bridge.json runs/q36-bridge.kmx
"$py" -B -m tools.chem_v245_free_cell_cache_bound "$chem" runs/chem-v245-cache-bound.json
"$py" -B -m tools.chem_v245_balanced_group_split "$chem" runs/chem-v245-group-split.json
```
