## Why

A global common endpoint frame exposes ten affine-zero word coordinates. A full bank of 32 folded addresses has at most 64 paired endpoint rows, so a bank-local affine frame can expose at least 47 coordinates among 105 word bits. The unresolved issue is the cost of coherently selecting and undoing those frames. Existing stripe and shallow conjugation screens do not price a general multiplexed word frame.

## What Changes

- Compute exact bank-local paired-endpoint nullspaces, including the partial header.
- Select local bases jointly to favor a shared sparse frame and cheap differences.
- Emit a coherent multiplexer that clears the same physical word coordinates on every legal address branch.
- Reject expensive encodings before writer synthesis and promote only complete net improvements.

## Capabilities

### New Capabilities

- `angle-bank-frames`: exact local coordinate analysis and cost-screened coherent endpoint-frame multiplexing.

### Modified Capabilities

None. The 128-wire cap, paired endpoint behavior and existing portfolio gates remain unchanged.

## Impact

Proposed implementation areas are src/qcompile/chemistry/bank_frames.py and tools/chem_angle_bank_frames.py. Reuse the qualified endpoint_frames.py emitter from reuse-angle-router-workspace. Pure rank screens depend only on freeze-angle-research-contract and actual bound words; native composition requires that emitter or an equivalently qualified adapter. Completed padding is an optional separately bound input.
