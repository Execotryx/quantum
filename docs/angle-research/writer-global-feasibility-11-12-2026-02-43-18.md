# ANGLE global witness and certification screen

The 11 December 2026 02:43:18 Asia/Qyzylorda registration used clean source
`12bd666db43e2d148e6ce9e2640062c9aac077b8`. The branch was created from
`fc7421958d42e95a6b9208bc3fad30fb486b1efa` after the reviewed P0–P3
checkpoint merged into main. All six Ubuntu, macOS and plugin checks
eventually passed on that checkpoint. The main publication workflow also
completed its check with no certified config present.
[P0–P3 PR](https://github.com/Execotryx/quantum/pull/4) ·
[Main publication check](https://github.com/Execotryx/quantum/actions/runs/48653097161)

The one registered probe reached its first valid witness on banks 1 and 3,
at the first row-space direction and eighth raw vector. Seven earlier
vectors within that direction failed the four-partition crossing check.
The low masks are `[1, 2, 4, 5, 6, 8, 9]` and the physical output
direction is `0x4eaa5610cd75d9e5`. Independent rank calculations verify
63→62 in each affected slice. The shared term, centered residual and
explicit pure components reproduce all 2,048 words.

| Algebraic completion | Baseline terms | With the shared term |
| --- | ---: | ---: |
| Independent slices | 1,953 | 1,952 |
| Equality-coalesced slices | 1,260 | 1,259 |
| Canonical triples | 1,260 | 1,259 |

These are separately identified exact constructions for original affine
slot 0. The allowance applies to all five members and both visits. The
specified equality-coalesced completion already consumes a minimum of
`2 × (1,259 + 16) = 2,550` charged gates for slot 0's two visits.
That exceeds the exact family allowance of about **2,500.725** before
preparing the factors or counting the other members. The registered
gate rejected that recipe before residual circuit emission. A different
completion needs its own reconstruction and count.

The isolated term used four ordinary clean wires, q117–q120, and eight
charged gates for preparation, the output update, and cleanup. It
passed 8,192 folded dirty-output and raw-child cases and both visits at
all 2,380 physical addresses. The primitive charge excludes the wrapper
and residual. Full candidate native verification, independent source
qualification and paired portfolio certification remain open. A later
research continuation needs a substantially smaller exact completion
or a separately specified mechanism, plus a new bounded registration.

## Validation and evidence

The locked Ubuntu-Quantum-E Python 3.13 environment passed 33 focused
tests, changed-file Ruff and Pyright, and strict OpenSpec validation.
The 60-second probe completed in 0.77 seconds. The worker completed in
33.87 seconds with 247,376 KiB peak RSS and retained 325,228 bytes in
24 files. The execution digest is
`92cf0628dd33bb22a4a1a39e9bfeae2d9c567305d60ea13b19df4c90d1006457`.
The evidence ZIP SHA-256 is
`d51cf3ee99d447de89b1a9f180667751fc527e680384c0ef4acbba5054545107`.

The `tools.chem_angle_global_witness` CLI uses `register` with
`--fixture-root` and `--asset-root`. Pass the resulting registration,
its SHA-256, an unused output path and the same two roots to `run` in the
locked environment. Use the same one-thread environment and hard
`prlimit --as=1073741824:1073741824` as the first checkpoint.
[Closeout](../evidence/angle-writer-global-feasibility-20261211/final.json) ·
[Witness](../evidence/angle-writer-global-feasibility-20261211/witness.json) ·
[Isolated primitive](../evidence/angle-writer-global-feasibility-20261211/primitive.json) ·
[Payload hashes](../evidence/angle-writer-global-feasibility-20261211/manifest.json) ·
[Complete replay evidence](../evidence/angle-writer-global-feasibility-20261211/witness.zip)
