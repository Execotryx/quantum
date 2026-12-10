# Degree-35 constrained chemistry pruning

## Decoded result

The v245 control and its exact `(18,127,23)` split both reach
**0.019999990 Ha** in each decoded residual. Each paired child starts
with the same 127 decoded orbital projectors. During a deletion, the
surviving child's weights absorb the deleted row's contraction with the
native identity offsets. The refit stays in the corresponding null space.
It minimizes the full shifted two-body residual with analytic quartic
line searches and checks every accepted step by direct reconstruction.
The stored `H2_I` equals the native offset plus the retained channel sum.
[Driver](../tools/chem_v245_b64_constrained_prune.py) · [Split seed](degree35-b64-continuation-10-12-2026-09-16-17.md)

The fixed channel split preserves the one-body contraction to within
`6.67e-16`. Its two-body residual falls from **0.027283940** to
**0.023341699 Ha** after 12 accepted steps. The first decoded gate fails
at 126 projectors, ending this registered screen. E-backed WSL and
Cloud Shell produced byte-identical registration and screen receipts.
[Registration](evidence/aggregate36-20261126/chem-v245-b64-constrained-prune-registration.json) · [Screen](evidence/aggregate36-20261126/chem-v245-b64-constrained-prune-cloud.json)

The separate Gauss–Newton lane uses a balanced orthogonal channel
rotation before deletion. It checks four outer iterations with up to
24 conjugate-gradient iterations each. All fits retain the pinned
seven-bit words for the surviving projectors and preserve the original
one-body contraction and gap. The normalization tangent moves on the
same constrained surface and limits its step by the exact two-body
residual polynomial.

| Fit | Projectors per child | One-body error (Ha) | Two-body error (Ha) | Effective normalization | Decoded check |
| --- | ---: | ---: | ---: | ---: | --- |
| Exact split control | 127 | 0.019999990 | 0.019999990 | 46.86149 | Pass |
| Fixed split and projected gradient | 126 | 0.019999990 | 0.023341699 | 46.87078 | Miss |
| Changed gauge and Gauss–Newton | 126 | 0.019999990 | 0.019903431 | 47.42217 | Pass |
| Normalization tangent | 126 | 0.019999990 | 0.019999980 | 47.38744 | Pass |
| Changed gauge and Gauss–Newton | 125 | 0.019999990 | 0.020314134 | 47.50665 | Miss |
| Changed gauge and Gauss–Newton | 124 | 0.019999990 | 0.020924005 | 47.69125 | Miss |

The passing pre-normalization checkpoint has more residual margin.
The 125- and 124-projector traces are still decreasing at their four-step
cap. The measured gap stays at **3.914898005 Ha** throughout. Both B126
checkpoints sit outside the engineering interior of 0.0195 Ha residuals
and a 3.916 Ha gap.
Cloud Shell loaded both exact passing WSL checkpoints and re-evaluated
their seven-bit words against the pinned decoded verifier. The residuals
matched within `3e-16 Ha` and both checkpoints passed.
An isolated Cloud Shell rerun also regenerated all three Gauss–Newton
checkpoints and the normalized checkpoint with identical hashes. The
final collection command was retried against the completed outputs after
a carriage return broke the first tar command.
[Gauss–Newton trace](evidence/aggregate36-20261126/chem-v245-b64-gauss-newton-wsl.json) · [Normalization trace](evidence/aggregate36-20261126/chem-v245-b64-normalization-wsl.json) · [Cloud decoded comparison](evidence/aggregate36-20261126/chem-v245-b64-decoded-checkpoints-cloud.json) · [Cloud regeneration hashes](evidence/aggregate36-20261126/chem-v245-b64-regeneration-cloud.json)

A separate replay combines the paired B126 dictionaries in the original
v245 row order. It retains all 127 original projectors per parent and
reproduces the pre-normalization decoded metrics with the original
angle table. Exact integer arithmetic on the stored binary weights
finds only one zero off-diagonal Gram pair per parent among **72,009**
pairs checked. A further exact rotation to B125 would need four cross
zeros per parent when it retains the full projector union. This rules
out rotation alone for that Gram and leaves a refit that changes the
Gram within the error allowance open.
[Dyadic Gram and resource receipt](evidence/aggregate36-20261126/chem-v245-b64-held-companion-resources-wsl.json)

## Resource comparison

The exact `optimization-v2` budget fixes the public Q36 price and the
96-draw projection for Tony Li's twice-rebuilt DQI. It allows
**216,043,941.5244** for chemistry at release and **205,241,744.4481**
with the 5% development reserve. The table uses the pinned official
PREPARE model, seven-bit words, five-word packets and the measured
126-projector effective normalization. It assumes the verified v245
charge of **3,223 ANGLE gates per pass** at every shape for comparison.
[Budget](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md) · [Measured v245 control and circuit credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

| Shape | Modeled width | Fixed gates | Max ANGLE per pass for release | Max ANGLE per pass for development | Projected chemistry cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| `(18,126,23)` | 406 | 6,498 | 2,365 | 2,084 | 249.034M |
| `(18,109,23)` | 406 | 6,050 | 2,589 | 2,308 | 240.414M |
| `(18,65,23)` | 406 | 5,134 | 3,047 | 2,766 | 222.791M |
| `(18,64,23)` | 390 | 5,115 | 3,287 | 2,995 | 213.660M |
| `(18,63,23)` | 387 | 4,691 | 3,544 | 3,250 | 204.241M |

For comparison, the native v245 chemistry cost is **244.221M**. At the
assumed loader charge, B64 would project to **35.12969** with the held
companions. Its decoded fit and actual ANGLE price remain open. The B63
projection would meet the development margin. All 1,143 original
projector rows have nonzero native identity contraction, with a minimum
absolute value above **0.0700**. Two 63-row children cannot retain all 127
row contractions per parent. That shape needs a change to the projector
dictionary or a refit that checks the actual one-body error.

Three-word packets give another resource target. At the pre-normalization
B126 value, a B79 layout allows **3,229 ANGLE gates per pass** and would
cost **215.787M** at 3,223. The previous separated three-word loader bound
was 3,850 gates on the original v245 table. B79 therefore needs an accurate
changed table and a newly priced three-word family.
[Three-word bound](degree35-phase-and-angle-resource-bounds-10-12-2026-07-33-00.md)

## Research decision

The DFTHC formulation treats shared orbital directions, their channel
weights and the sum-of-squares normalization jointly. Symmetric tensor
Gauss–Newton methods give a precedent for refining shared directions with
a locally projected solve. The measured gain here comes from changing
weights on a fixed quantized dictionary. A cheaper shape still needs
groupwise projector updates and a refit against the full tensor. A loader
redesign can instead change how it trades temporary wires for lookup
gates. It must price its own address transform, cleanup and ANGLE cases.
[DFTHC formulation](https://arxiv.org/abs/2502.15882) · [Symmetric tensor Newton methods](https://arxiv.org/abs/2003.01469) · [SelectSwap lookup](https://arxiv.org/abs/1812.00954)

The source-qualified portfolio gate remains open. The best complete cloud
comparison remains **33.20483975**.

## Reproducibility

```bash
export PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
vendor/linux-env/bin/python -B -m tools.chem_v245_b64_constrained_prune \
  runs/aggregate36-public-v245/chemistry/b64-parent-embedding-wsl.npz \
  runs/b64-constrained-pruning-replay
```

The exact input hash is `d3a90202987a0d33f92c1ae658b62d6fc7a5577db8cb5e8b67cf08b820360329`.
The WSL normalization checkpoint hash is
`5c3235cfe7c8d21f70be9b43b45fcefc5b5b0f9d4ae0150e98d3549d2cccedf3`.
The saved Python recipes include the gauge initializer, numerical refits,
exact Gram test and resource comparison. The starting Gauss–Newton
factorization with its pinned tree has hash
`9dc02cb5cec6b4cf48e7547189d6489ac6d6839eab4903471507e44872f340ff`.
[Replay source and gauge receipt](evidence/aggregate36-20261126/chem-v245-b64-constrained-replay-sources.tgz)

Eleven focused tests passed in E-backed WSL. Pyright, Ruff and strict
validation of both score-35 OpenSpecs passed.
