## ADDED Requirements

### Requirement: Joint DQI recovery
A repair SHALL derive its decisions from circuit data and restore syndrome, scratch, masks and raw phase under the original measurement branches for the claimed class.

#### Scenario: Correct values with a latent phase defect
- **WHEN** a repaired lane returns correct values but its raw phase disagrees
- **THEN** reject the repair and record the affected lane, seed, phase and class

#### Scenario: Restoration changes the measurement sequence
- **WHEN** a source change adds or erases a measurement
- **THEN** verify the outcome map, readers and conditional signs independently of final value equality

### Requirement: Joint cost accounting
Arithmetic substitutions SHALL preserve the corrected reference and count only surviving disjoint savings at the complete declared width.

#### Scenario: Overlapping substitutions
- **WHEN** a removed triple call is also selected for shortening
- **THEN** reject the overlap before pricing the combined candidate

#### Scenario: Changed failure penalty
- **WHEN** the width or disjoint error count changes
- **THEN** recompute the mean gate ceiling from the component costs and repetition factor

### Requirement: Paired cloud comparison
The score decision SHALL require two distinct registered salts, two fresh extractions of one ZIP, complete pinned metric receipts and both scores at least 33.6 by the exact product test.

#### Scenario: Incomplete or subthreshold role
- **WHEN** either role is missing, incomplete, inconsistent or below threshold
- **THEN** withhold the 33.6 decision and preserve the observed evidence without replacing a completed draw
