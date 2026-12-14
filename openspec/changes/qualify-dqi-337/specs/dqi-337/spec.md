## ADDED Requirements

### Requirement: Bind the candidate queue and distinguish search limits

The implementation SHALL verify the prior ledger and input identities, retain missing labels and order restrictions, and separate an exhausted relaxation from an interrupted search.

#### Scenario: A missing observation

- **WHEN** the readout of a gate is unconstrained by singleton rows
- **THEN** retain its feasible placements or mark the case unresolved

#### Scenario: Limited solver run

- **WHEN** a bounded construction reaches a limit
- **THEN** retain the candidate as unknown and record the limit

### Requirement: Exclude only supported physical circuits

The physical check SHALL use both actual layout dictionaries and prove a private activation within the span fixed by the surrounding reversible computation. It SHALL distinguish this result from unrestricted Boolean synthesis and measurement-based schedules.

#### Scenario: An additional gate may interfere

- **WHEN** one further normalized gate is allowed
- **THEN** test every restriction of one control on the image and justify the independent-control case before excluding it

### Requirement: Require complete verification at 33.7

The release check SHALL compare both exact cost products to the 33.7 ceiling and bind each result to the same frozen ZIP and full coverage.

#### Scenario: One role misses

- **WHEN** either role exceeds the ceiling
- **THEN** withhold target certification and label any independently verified fallback with its measured scores

#### Scenario: Changed member or receipt

- **WHEN** a receipt or submission digest is inconsistent
- **THEN** stop before producing the archive
