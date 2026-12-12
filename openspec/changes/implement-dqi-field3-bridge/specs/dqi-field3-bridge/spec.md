## ADDED Requirements

### Requirement: Source-bound phase-safe field-3 splice
The build tool SHALL bind the source, backend, and cuts, verify the clean loan positions, and preserve original register ordering and the phase semantics of the window.

#### Scenario: An input pin or clean loan check fails
- **WHEN** an input digest differs or a planned loan lacks an unconditional reset at its cut
- **THEN** the build rejects the splice

#### Scenario: The packed window is embedded
- **WHEN** the source preconditions hold
- **THEN** the build emits a packed window and a complete KMB and records their distinct widths and layout maps

### Requirement: Measured bridge admission
The result SHALL report matched error and gate counts against an outcome-aligned control and keep full-strength DQI verification separate from portfolio qualification.

#### Scenario: DQI passes but the complete width gate fails
- **WHEN** full DQI verification passes and the complete artifact exceeds Q895
- **THEN** the result records the full-strength component pass and the closed portfolio admission gate
