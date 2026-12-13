# Investigate bounded DQI multiplication synthesis

## Why

The [33.8 analysis](../../../docs/score338-research-13-12-2026-07-01-44.md) prices a two-product saving at 3,495 unconditional field sites. The [independent challenge](../../../docs/score338-challenge-13-12-2026-15-19-09.md) leaves 28 eight-triplet selections per template. Nine per template have only 36 admissible output labels at cost 22. A rank-feasible list for mask 4066 violates an exact inverse-pairing condition. Establish whether bounded constructive synthesis can realize a saving before changing the decoder.

## What Changes

- Register the immutable inputs, budgets and ordered cases before solving. Recover a held-out component of both 42-product controls. Test the transported controls on the pinned native backend.
- Search the small selections first for 22 products, then 23 as an intermediate result. Probe the larger selections separately. Reject impossible labels before constructing endpoint pairs.
- Independently check the entire Boolean product and test qualifying formulas in both accumulator layouts. Report sensitivity to coverage, width and errors alongside every stop reason.

## Capabilities

### New Capabilities

- `bounded-dqi-synthesis` — reproducible mixed-input synthesis, exact validation and physical product checks.

### Modified Capabilities

None.

## Impact

Add local research tools, tests and receipts. Use existing dependencies and the isolated solver. Keep historical evidence immutable. A full decoder rewrite, paid cloud run, submission and certification require separate qualification after a verified saving. This investigation cannot promote an archive.
