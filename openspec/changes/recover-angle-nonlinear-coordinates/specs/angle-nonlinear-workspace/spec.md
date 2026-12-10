## Purpose

Discover and price common nonlinear recoveries of ANGLE word coordinates while preserving the complete paired endpoint contract and every required phase and cleanup obligation.

## ADDED Requirements

### Requirement: Complete paired support identity

The system SHALL bind recovery analysis to the exact table, physical address mapping, variable order and both complete endpoint families. Sampled or fixed-measurement evidence SHALL remain explicitly scoped.

#### Scenario: An identity misses one endpoint

- **WHEN** a recovery formula is valid only on the previous or next packet
- **THEN** the shared endpoint encoding rejects it

#### Scenario: Actual words are unavailable

- **WHEN** the pinned actual table cannot be loaded
- **THEN** actual-table analysis is blocked and synthetic tests cannot stand in for it

### Requirement: Full-domain quadratic relation derivation

The system SHALL refine sampled relation bases using their complete paired-domain residual kernel or directly compute the complete-domain nullspace, and SHALL retain an exact zero-residual witness for every admitted relation.

#### Scenario: Individually failing basis relations combine to an identity

- **WHEN** a linear combination has zero full-domain residual
- **THEN** the refinement can retain that combination rather than discarding it solely because its basis members failed separately

#### Scenario: A sampled relation has a counterexample

- **WHEN** any legal paired state violates a proposed identity
- **THEN** that identity is rejected before physical wire pricing

### Requirement: Reversible word-only recovery

The system SHALL preserve selection, exclude the omitted target from its recovery controls, and establish an invertible word frame with a valid full-polynomial recovery condition.

#### Scenario: A direction changes selection

- **WHEN** a proposed recovery direction has a nonzero selection component
- **THEN** it is ineligible for this word-coordinate lane

#### Scenario: A control depends on the omitted target

- **WHEN** clearing a coordinate requires its own unavailable value
- **THEN** the candidate fails unless a separately proved reversible construction resolves that dependence

### Requirement: Joint recoverability

The system SHALL admit multiple omitted coordinates only when they are simultaneously recoverable from the same retained state and the projected paired states remain injective under the declared recovery.

#### Scenario: Two omissions form a cycle

- **WHEN** each reconstruction depends on the other omitted value without a valid joint inverse
- **THEN** the multiple-coordinate candidate is rejected

### Requirement: Physical restoration and net cost

The system SHALL emit encoding and decoding on explicit physical leases, restore borrowed coordinates before decoding, regenerate transformed writer functions and bounds, and measure complete width and charge against a matched control.

#### Scenario: An old floor is reused after nonlinear recoding

- **WHEN** the candidate copies a resource certificate for the original writer functions
- **THEN** the certificate is rejected until its assumptions are reproved for the recoded functions

#### Scenario: A loan increases complete cost

- **WHEN** the encoded writer fits but its full encoding, restoration and cleanup exceed the matched control price
- **THEN** the result records a valid recovery without claiming an optimization gain

### Requirement: Bounded search and scoped promotion

The system SHALL record finite search limits and distinguish exact exclusions from capped searches. Algebraic or native-frame evidence SHALL not qualify a complete family or portfolio.

#### Scenario: The relation-search cap is reached

- **WHEN** unsearched combinations remain at the registered limit
- **THEN** the result is budget-limited and does not claim that no recovery exists

#### Scenario: Only a local frame passes

- **WHEN** recovery emission passes without a complete eligible family
- **THEN** the parent family and release gates remain open
