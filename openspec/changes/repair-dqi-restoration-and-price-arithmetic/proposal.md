# Repair DQI restoration and price the remaining arithmetic

## Why

The two Q900 triple-fusion runs on main at 9065cb1 scored 33.57490173 and 33.57497245. Each had a value failure. Restoring just the syndrome can expose previously masked phase errors. The earlier compiler also preserved the original fault by construction. The [investigation](../../../docs/dqi-compatibility-12-12-2026-21-07-06.md) distinguishes low weights, support dependence and amplitude dependence.

## What Changes

- Reconstruct the exact failures, develop a reversible repair, and close the joint value, phase and scratch tests before treating it as the new reference.
- Independently redesign three-layer arithmetic, seek shorter asymmetric products and reduce executed cost. Compose only proven substitutions and count each gate once.
- Freeze the best complete source-built decoder with the original Q36 and v245 companions. Measure the same archive under two independent full cloud runs at the inclusive 33.6 threshold.

## Impact

Offline DQI compiler, diagnostics, native tests, cost accounting and paired verification evidence. Preserve prior receipts, release policy and official verifier sources. Publish the research and results without an external submission.
