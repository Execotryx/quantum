## ADDED Requirements

### Requirement: Reconstruct the chemistry family

The chemistry driver SHALL verify the factorization, table, ordered XOR transitions and both endpoint families before considering changes.

#### Scenario: Control reconstruction

- **WHEN** the v259 assembly is replayed
- **THEN** recover 15 loaders, 3,220 gates per pass, 405 task qubits and 78,016 verified trajectories

#### Scenario: Partial transplant

- **WHEN** a proper nonempty subset of the five changed transitions is combined with either registered NPZ
- **THEN** reproduce its numerical failure and exclude it from native promotion

### Requirement: Reschedule with live operands

A synthesis candidate SHALL implement its products on available wires, preserve both two-body endpoints and include all address corrections, guards, measurements and phase repayment.

#### Scenario: Pooled relation

- **WHEN** a two-body relation uses a product that is unavailable at the proposed replacement
- **THEN** refuse free deletion and require an emitted schedule with explicit recomputation

#### Scenario: Reused loader

- **WHEN** an earlier transition changes an incoming one-body word for a retained slot
- **THEN** recheck both endpoints and all observers on the changed inputs even when the loader digest is unchanged

### Requirement: Gate fit and resource claims

The chemistry driver SHALL evaluate decoded residuals, normalization and gap at full precision and measure the whole shape before admitting a candidate.

#### Scenario: Borderline fit

- **WHEN** either residual fails its official predicate before display rounding
- **THEN** reject the fit before full loader generation

#### Scenario: Conditional rank reduction

- **WHEN** the only rank-44 result is the 20.57225 mHa truncation or a lower bound
- **THEN** close that contingency without crediting the modeled 81 gates

#### Scenario: Changed projectors

- **WHEN** a distinct rank-44 witness passes the physical residual gate with changed projectors
- **THEN** require fresh word decoding, loader synthesis and complete evaluation before cost credit
