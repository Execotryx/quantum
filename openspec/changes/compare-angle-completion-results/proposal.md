# Compare the ANGLE completion factorial and gate its continuations

**2026-12-12 historical-plan notice.** The A–D comparison, robustness and separate selector evidence are merged through PRs #9–15. The unchanged best body failed family entry. The [successor plans](../../../docs/angle-research/endpoint-successor-experiments-12-12-2026.md) govern any new selector-family or BASE experiment; they do not upgrade this historical result.

## Why

The proposed four-cell pilot tests two declared factors: off-support completion and top-bit decomposition. The review found opposing cofactor effects, so neither literal ANF size nor a result from one decomposition establishes an extension-wide execution benefit. A comparison needs immutable complete schedules, matched source identities and explicit treatment of unfinished cells.

This is a planning-only change. No experiment, emitted candidate, native verification or winner is claimed.

## What Changes

- Import the four original-lane slot-zero receipts by content hash and verify their common experimental base, dependency closure and fixed settings.
- Compare alternate-minus-zero scheduled body costs within Shannon and positive Davio, their interaction, and the best verified cost per extension.
- Deduplicate identical rewritten graphs only when the complete scheduler context also matches, preserving each cell's provenance and correctness obligations.
- Represent timeouts and incomplete schedules as censored observations. Record exact ties as zero measured benefit.
- Gate a separate completed-lane robustness branch and a separate five-member family branch. Preserve the same selected recipe within each family.
- Require fresh selected integration against the latest main only after a recorded decision and any necessary drift-triggered reruns.

## Capabilities

### New Capabilities

- angle-completion-comparison: evidence-scoped factorial analysis, immutable branch imports and gated robustness, family and integration continuations.

### Modified Capabilities

None. Native, source, portfolio and release gates retain their existing authority.

## Impact and dependencies

Depends on prepare-angle-completion-comparison and the four run-angle-completion-* plans. The common scientific and reporting contract is [completion-factorial-contract.md](../../../docs/angle-research/completion-factorial-contract.md); the supporting review is [the retained priority review](../../../docs/evidence/angle-completion-factorial-review-20261211/review.md).

Future analysis belongs on codex/angle-completion-comparison, created cleanly from the frozen EXPERIMENT_BASE_SHA. It imports evidence from the independent cell branches by hash; it does not merge their circuit implementations. Proposed analyzer integration with python -m tools.chem_angle_completion_compare is unimplemented. This plan adds no callable command.
