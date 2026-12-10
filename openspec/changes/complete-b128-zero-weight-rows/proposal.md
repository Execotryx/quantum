## Why

The frozen compact B128 table duplicates an existing angle row into the 128th position of each of nine sibling pairs. The padding source leaves all channel coefficients of that row zero in both siblings. These nine rows are legal lookup inputs, but their declared angle words can be chosen differently without changing the exact weighted projector sums.

The review derives a deterministic XOR completion that would reduce the full-degree low-address coefficient rank from 18 to 9 in all five packet differences. Under the recorded rank assumptions, a recomputed six-cache relaxation gives 1,300 gates instead of 1,315. No completed table, native family or achievable 1,300-gate schedule has been established on the actual pinned NPZ.

## What Changes

- Discover and verify the exact zero-weight support from the real padded asset and physical/folded address maps.
- Implement the one deterministic completion, preserving all other words, coefficient arrays, symmetry constants, tree and physical shape.
- Reconstruct only the changed declared vectors with the pinned angle decoder, and reproduce decoded chemistry.
- Recompute exact GF(2) coefficient ranks, common paired-endpoint affine relations and table-specific lower bounds.
- Produce an immutable candidate handoff for loader synthesis, with explicit rejection and missing-input outcomes.

## Capabilities

### New Capabilities

- b128-padding-completion: verified deterministic completion of zero-weight B128 rows with physical, algebraic and evidence-preserving handoff checks.

### Modified Capabilities

None. This companion does not modify the pending degree35-component-optimization or degree35-portfolio requirements.

## Impact

Proposed implementation: a pure completion module, a staged command, focused mathematical/property tests and new receipts. Reuse tools/chem_b128_pad_address.py, tools/chem_b126_paired_channels.py, existing deterministic NPZ serialization, official vector reconstruction and the registered budget implementation. Names in the design are proposed until implemented.

Depends on freeze-angle-research-contract. The parent optimization tasks 3.8, 3.9 and 3.12 remain the complete layout, native-family and qualification gates. Successful completion here admits a table to those gates; it does not close them.
