## Purpose

Make the final writer investigation reproducible as planning input while preserving the distinction between historical, portable, native and qualified evidence.

## ADDED Requirements

### Requirement: Bound review intake and explicit evidence scope

The system SHALL verify the final report, findings, audit archive and payload identities delivered under `docs/evidence/angle-writer-review-20261210/`. It SHALL record reviewed and execution revisions separately, preserve historical receipts, and bind original and completed table lanes independently.

#### Scenario: Reconstructed arrays are available without original containers

- **WHEN** both reconstructed 2,380 by 75 angle-word arrays match their retained identities but original NPZ containers or factorization arrays are unavailable
- **THEN** portable endpoint work may proceed, exact angle-array recovery is recorded, and decoded/native stages requiring the missing assets remain explicitly blocked

#### Scenario: A planning result is presented as new execution evidence

- **WHEN** a historical portable result or post-run provenance sidecar is supplied for a new execution or stronger evidence stage
- **THEN** the consumer preserves its original scope and refuses promotion without that stage's actual inputs and receipts

### Requirement: Complete execution and pricing dependency identity

Every new execution SHALL bind the actual source tree or verified transitive closure, including imported address/shape constants, writer and recovery modules, pricing code, official dependencies and locks. Source relocation SHALL preserve original identities and add an explicit locator.

#### Scenario: An imported constant changes outside the old thirteen-file registration

- **WHEN** an executed dependency such as `chem_b128_endpoint_controls.py`, `chem_b126_paired_channels.py` or `chem_b126_fold_address.py` changes
- **THEN** affected execution reuse fails identity validation, even if the previously selected thirteen files are unchanged

### Requirement: Enforced cumulative recording budget

Each registration SHALL define the accounting domain and finite attempt, time, memory and output limits. The runner SHALL enforce one cumulative output allowance across all five slots in that domain, reserving terminal metadata before accepting further output. It SHALL retain every completed attempt and stop before committing a write that exceeds the allowance.

#### Scenario: Individually valid slot outputs exceed the parent allowance

- **WHEN** the next complete record would exceed the cumulative cap although its slot remains below its own cap
- **THEN** the runner stops as `budget_limited` with the output-limit reason, retained-byte totals and attempt coverage, without truncating the ledger or claiming exhaustion

