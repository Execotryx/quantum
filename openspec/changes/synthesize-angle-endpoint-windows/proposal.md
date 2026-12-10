## Why

The current B128 writer emits 2,515 charged gates in its first slot before routing. The endpoint-control searches exclude specific shallow product families, while the seven-cache floor is an optimistic lower bound with no attaining construction. The next useful evidence is a cheaper complete circuit window whose nonlinear representation and physical schedule are synthesized together.

This change uses the paired reachable endpoint support to search small windows. It preserves the same-program return convention, all live observers, and quantum phase. It does not interpret solver timeouts or failed restricted searches as universal circuit lower bounds.

## What Changes

- Extract source-bound real circuit windows and their complete reachable boundary support.
- Define a bounded XOR–AND synthesis grammar with newly created nonlinear intermediates and explicit wire lifetimes.
- Use counterexample-guided search, full-support checking and scope-bound proof records.
- Emit only candidates whose complete interface, cleanup, width and charge beat the matched window.
- Hand complete native candidates to qualify-angle-portfolio-frontier.

## Capabilities

### New Capabilities

- angle-endpoint-synthesis: bounded paired-endpoint window synthesis with physical scheduling, observer preservation and scoped verification.

### Modified Capabilities

None. The pending degree35-component-optimization and degree35-portfolio capabilities retain their requirements. This companion supplies evidence for their existing gates.

## Impact

Proposed implementation areas: src/qcompile/chemistry/endpoint_synthesis.py, tools/chem_angle_window_synthesis.py, focused tests and separately registered experiment receipts. Reuse existing endpoint masks, native builders, wire accounting and serialization. A solver dependency requires a pinned environment and provenance record; no solver is selected implicitly.

Dependencies: freeze-angle-research-contract; native execution also requires repair-angle-execution-preflight. Native frame composition uses the qualified endpoint_frames.py interface owned by reuse-angle-router-workspace, or an equivalently qualified adapter; portable window analysis does not require the seven-cache experiment to succeed. Candidates may use either the original table or an admitted complete-b128-zero-weight-rows table, but each table has a separate identity and bounds. Shared evidence and execution rules are in docs/angle-research/.
