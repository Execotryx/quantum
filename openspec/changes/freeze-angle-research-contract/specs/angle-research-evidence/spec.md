## Purpose

Provide identity-bound, stage-aware experimental evidence for ANGLE research and prevent unsupported promotion of partial results.

## ADDED Requirements

### Requirement: Identity-bound research registration

The system SHALL bind each ANGLE experiment to the reviewed baseline, actual execution source, exact input artifacts and an independently trusted registration. It SHALL preserve historical registrations and receipts.

#### Scenario: Unrecorded source or table change

- **WHEN** an execution source, table or control differs from its registered identity
- **THEN** the affected experiment is blocked before candidate execution and the mismatch is retained

#### Scenario: Later implementation commit

- **WHEN** the execution commit differs from the review base but is separately recorded and its relevant changes are reconciled
- **THEN** the system retains both identities without treating the new commit as historical evidence

### Requirement: Stage-specific prerequisite reporting

The system SHALL report missing prerequisites by stage and SHALL distinguish portable checks from real-table, decoded and native evidence.

#### Scenario: Native assets absent

- **WHEN** portable fixtures are available but the pinned native backend is missing
- **THEN** portable checks can complete while native execution remains blocked with the missing identity recorded

#### Scenario: Missing candidate table

- **WHEN** the required padded NPZ cannot be found or fails its hash check
- **THEN** the system does not substitute a different table or claim the predicted candidate ranks were measured

### Requirement: Paired endpoint contract

The system SHALL require the same circuit program to exchange both legal endpoint families while preserving selection, correct word values, clean scratch and the specified phase at each visit.

#### Scenario: Forward-only candidate

- **WHEN** a candidate passes its forward mapping but requires a different program for the return mapping
- **THEN** the paired endpoint gate rejects it

#### Scenario: Specialized legal endpoint oracle

- **WHEN** a candidate satisfies the pinned legal endpoint contract but lacks a generic arbitrary-target XOR guarantee
- **THEN** the result records the exact proven scope and does not invent the stronger contract

### Requirement: Measurement cleanup evidence

The system SHALL bind measured cleanup to its original factors, outcome guards, later readers and phase repayment. Boolean agreement SHALL not be labeled native phase verification.

#### Scenario: Changed factor before repayment

- **WHEN** an intervening operation changes a factor needed by a pending phase correction
- **THEN** the candidate is rejected unless a proved replacement recovers the required factor semantics

#### Scenario: Boolean-only router result

- **WHEN** a router passes exhaustive classical replay without native or branch-phase evidence
- **THEN** the receipt records portable evidence and leaves native qualification open

### Requirement: Independent implementation and experiment states

The system SHALL keep implementation progress, experiment outcome, evidence level and promotion eligibility separate. It SHALL preserve rejected, blocked and capped results without labeling them scientific passes.

#### Scenario: Completed negative search

- **WHEN** a bounded search completes without an admitted candidate
- **THEN** its receipt records the negative outcome and cannot be promoted solely because the process exited successfully

#### Scenario: Resource cap reached

- **WHEN** a search stops at its registered time, memory or candidate limit
- **THEN** the result is budget_limited rather than an unrestricted impossibility claim

### Requirement: Complete resource scope

The system SHALL price the complete declared circuit and its forward and reverse behavior. It SHALL bind lower bounds to their table, architecture and assumptions and SHALL distinguish the per-member cap from full chemistry width.

#### Scenario: Unrelated lower-bound model

- **WHEN** a candidate changes its table or construction class
- **THEN** the system requires new applicable bounds before using them to reject or admit the candidate

#### Scenario: Measurement-dependent cost

- **WHEN** forward and reverse mean charges differ
- **THEN** the model uses their actual combined charge rather than an assumed equal integer count
