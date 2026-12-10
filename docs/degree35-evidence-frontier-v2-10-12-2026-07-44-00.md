# Degree-35 evidence registration and remaining cost gap

The v2 registration starts from the handoff's research base `528d87a` and
the measured state at `7d60603`. The calculator reads its full-cost inputs
from pinned receipts. It checks the v2 and original v1 digests independently
of the input records. The historical CLI still reproduces the v1 budget.
[Registration](evidence/aggregate36-20261126/degree35-optimization-freeze-v2.json)
· [Calculator](../tools/degree35_budget.py)

| Tuple | Score | Evidence | Cost-product decrease still needed |
| --- | ---: | --- | ---: |
| Complete public cloud comparison | 33.20483975 | One complete cloud comparison | 14.61% |
| Historical rebuilt archive | 26.78302388 / 26.78303192 | Full metric and independent confirmation | 55.19% in either role to displayed precision |
| Public v245 combination | 33.59920070 | Reported Q36, catalog DQI estimate, measured chemistry | 11.53% |
| v245 with twice-rebuilt Tony Li DQI | 33.59861305 | Reported Q36, catalog DQI estimate, measured chemistry | 11.54% |

For the twice-rebuilt DQI projection, holding two component prices fixed
allows **53,190.63** for inverse square root, **216.044M** for chemistry, or
**270.514B** for DQI. The 5% development reserve reduces that DQI ceiling to
**256.988B**. Two equal improvements in the deterministic components would
each need to save about **5.95%** with DQI fixed. The output preserves each
component's source status and the evidence behind its price.
[Cloud report](evidence/aggregate36-20261126/score35-frontier-v2-cloud.json)
· [Historical paired certificate](evidence/d4-open-successor-20261116/aggregate20/certificate.json)

The catalog extract retains the exact cost strings and full circuit hashes.
Tony Li's **305.794457805B** comes from the same **96-draw sweep** as the
**305.778717495B** three-anchor price. Acceleratorer's external report for
the Tony Li bytes recorded a **102,400-shot** pass with zero value and phase
errors and a **305.041647011B** default-salt price. The local project records
two matching source builds and development panels. Source qualification
under the project's full verifier remains open.
[Pinned catalog extract](evidence/aggregate36-20261126/degree35-catalog-v245-costs.json)
· [Build receipts](evidence/aggregate34-20261126/tonylica-builds.json)
· [External full component observation](https://github.com/Acceleratorer/quantum-circuit-compilation-clean/blob/main/evals/2026-11-26-exp074-source-built-v20-chemistry.json)

Run the portable report with the locked project Python. Add `--verify-runtime`
when checking the local inventory. The portable report ran in Cloud Shell and
matched the WSL version byte for byte. The native inventory check verified all
25 pinned paths in E-backed WSL, including the chemistry family, the catalog,
the two Q36 members, and the rebuilt DQI bytes. `optimization-v1` reproduced
its original allowance. Both existing score-35 OpenSpecs passed strict
validation, Pyright and Ruff passed, and 24 focused tests passed.

```bash
PYTHONPATH=src:. vendor/linux-env/bin/python -m tools.degree35_budget --registration optimization-v2
PYTHONPATH=src:. vendor/linux-env/bin/python -m tools.degree35_budget --registration optimization-v2 --verify-runtime
```

## Structural stops that informed the frontier

The Q36 arithmetic screen analyzed all **1,754 CCX and controlled-swap**
sites in the published Ertuğrul Özer circuit. No independently movable pair
fused, and none of the **3,928** triples that reached a common cut with
mutually unchanged controls could be represented by two products. The
screen granted affine and phase repairs for free and validated planted
pair and triple reductions. Data-dependent carry updates and changes to
measurement cleanup remain candidates for this arithmetic schedule. An
improvement must be priced against the **85.63**-mean arithmetic gap at
230M chemistry if it preserves the existing Q36 rotation predicates.
[Nonlocal gate screen](evidence/aggregate36-20261126/invsqrt-v245-q36-nonlocal-gates-wsl.json)
· [Q36 cost floor](degree35-phase-and-angle-resource-bounds-10-12-2026-07-33-00.md)

For the three highest-charge v245 ANGLE slots selected for endpoint
conjugation, the screen checked **1,081** first-control forms per slot,
every affine second control via quotient elimination, and constant target
fanout. None lowered mixed-output rank on the 1,216-address complete legal
rectangle. This applies to a single conjugating product with one or two live
bits in its first control. New shared product bases and multi-gate conjugation
have a separate resource question. No candidate reached the native chemistry
admission gate in these screens.
[Endpoint conjugation screen](evidence/aggregate36-20261126/chem-v245-j5-endpoint-conjugations-wsl.json)
· [Factorization and loader credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)
