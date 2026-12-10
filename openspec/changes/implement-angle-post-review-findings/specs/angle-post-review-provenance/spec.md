## Purpose

Make review inputs, primary evidence and future execution dependencies inspectable and distinguish recovery of historical bytes from new experiments.

## ADDED Requirements

### Requirement: Hash-bound review intake and execution source

The system SHALL retain the final report and audit identities separately from the actual execution revision and SHALL reconcile relevant source differences before reusing evidence.

#### Scenario: Later implementation revision

- **WHEN** execution uses a commit later than the reviewed baseline
- **THEN** both identities and the relevant difference are recorded, without attributing historical runs to the new source

### Requirement: Exact primary-input recovery

The system SHALL recover historical primary inputs only after matching their original hashes. Relocated inputs SHALL retain original identity/location and a separately recorded new locator.

#### Scenario: Missing positive completion receipt

- **WHEN** a recorded completion algebra or decoded JSON remains unavailable
- **THEN** the original positive narrative remains historical evidence and new actual-input validation stays blocked at the affected stage

#### Scenario: Fresh regeneration differs from historical bytes

- **WHEN** a new execution produces different bytes or a new receipt
- **THEN** it is retained under a new registration and is not labeled recovery of the missing original

### Requirement: Complete relevant dependency identity

Future execution registrations SHALL bind the relevant source tree or a validated dependency closure, including imported pricing modules, newly imported compiler code, official sources/constants and frozen locks.

#### Scenario: Previously omitted pricing module changes

- **WHEN** portfolio.py or reference/scoring.py changes after a registration is frozen
- **THEN** affected evidence cannot be reused under the unchanged execution identity

### Requirement: Inspectable support and search provenance

The system SHALL retain sufficient actual endpoint/support/coefficient data and complete bounded basis/attempt artifacts to reproduce its table, relation and search claims. Digests alone SHALL NOT satisfy inspectability.

#### Scenario: Summary claims a reproduced basis without its bytes

- **WHEN** the basis or required attempt ledger is absent despite a recorded digest
- **THEN** reproducibility remains blocked and no actual quotient-coverage or missed-witness claim is inferred

### Requirement: Stage-local blocker propagation

The system SHALL distinguish portable implementation from actual-table, decoded, native and release evidence, propagating each unavailable identity only to the stages that need it.

#### Scenario: Native backend missing during compiler integration

- **WHEN** canonical compiler and finite synthetic fixtures are available but the pinned native backend is not
- **THEN** portable implementation may complete while native phase, width and family gates remain explicitly open
