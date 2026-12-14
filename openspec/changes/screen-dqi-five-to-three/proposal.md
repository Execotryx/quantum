# Test 37 retained products and three replacements

**Research update 14-12-2026-05-49-28.** The [independent challenge](../../../docs/dqi-five-to-three-14-12-2026-05-49-28.md) adds arbitrary-depth and three-layer exclusions. Retain the full registered queue for replay and keep the conditional results separate. This research leaves the campaign tasks open.

## Why

The [five-layer investigation](../../../docs/dqi-five-layer-14-12-2026-05-23-18.md) excludes all 71 remaining groups of the four-omission family at arbitrary acyclic depth. Restricting replacements to the old four-coordinate plane also fails. The next bounded family omits five of the 42 original gates and selects three distinct replacements independently from the existing 54 XOR products. A pilot found 88,128 common-zero covers per layout and 29,376 representatives under a verified order-three action. These are candidates for testing. No implementation of the 40-product multiplier is known.

## What Changes

- Freeze the five-omission queue, both coordinate maps, the control product, pruning evidence and score inputs before screening.
- Test each possible last replacement using the actual zero predicates for that triple. Retain capped cases and distinguish a necessary suffix from a complete network.
- Synthesize only after a compatible suffix exists. Require exact all-input equality, then independently check physical feasibility and charged cost in both dirty layouts.
- Publish a per-orbit decision ledger, reproducible negative results and a comparison to the unchanged 42-product reference.

## Capabilities

### New Capabilities

- `dqi-five-to-three` — reproducible dictionary selection, suffix screening, conditional synthesis and validation for a 37+3 multiplication template.

### Modified Capabilities

None. This change does not modify historical registrations, the official verifier or prior certificates.

## Impact

Proposed offline tools and tests reuse the existing field frames and native replay interfaces. The full decoder, cloud execution, certification and submission stay outside this experiment. Review [design](design.md), [inputs](inputs.json) and [tasks](tasks.md) before starting.
