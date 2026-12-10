## Purpose

Use a canonical emitted representation for quadratic recovery, affine quotient search and replayable bounded discovery.

## ADDED Requirements

### Requirement: Canonical restored quadratic compilation

The compiler SHALL validate its square-free Boolean polynomial and physical target/control domain and SHALL produce a deterministic restored unconditional X/CX/CCX schedule using the established polar-rank construction. It SHALL retain both expanded and emitted costs without asserting global optimality.

#### Scenario: Dense product of two parities

- **WHEN** the valid sixteen-expanded-product correction is compiled
- **THEN** the emitted one-CCX plus twelve-CX map clears the target on its declared support, restores controls and agrees with its complete forward/inverse fixture

#### Scenario: Malformed polynomial or physical alias

- **WHEN** a duplicate, square, target-containing, out-of-range or non-Boolean term violates the declared canonical API, or physical operands alias illegally
- **THEN** compilation rejects the input instead of silently changing its Boolean meaning

### Requirement: Consistent emission and admission objective

WordRecovery emission, direction selection, witness ranking and search admission SHALL use the same validated compiled representation and cost semantics. Expanded monomial count SHALL remain diagnostic only where factored emission is selected.

#### Scenario: Existing admission threshold and cheap factor schedule

- **WHEN** the production search evaluates the retained sixteen-product example under its twelve-charge limit
- **THEN** it uses the emitted one-CCX price and the recorded schedule identity consistently at every ranking/admission step

### Requirement: Defined affine representative and direction transport

Quotient search SHALL use a verified address-preserving frame and canonical clean-coordinate restriction, or an equivalently proved representative-selection procedure. It SHALL preserve word-only tangent directions and price the representation actually emitted.

#### Scenario: Equivalent support polynomials differ globally

- **WHEN** q=t+ab, q+zt and q+zc are searched on affine support z=0
- **THEN** canonical reduction produces one class and compatible emitted correction while retaining the distinction from their direct ambient constructor behavior

#### Scenario: Constraints cannot all become clean words

- **WHEN** the selected affine constraints lack the required word-coefficient rank
- **THEN** the implementation rejects that clean-word claim and does not silently discard address information

#### Scenario: Variable model changes

- **WHEN** a search moves from 117 to 116 declared variables with ten independent affine constraints
- **THEN** it derives the respective 1125 or 1115 identity-space dimension from that model and requires explicit physical coordinate transport

### Requirement: Complete replayable bounded-search records

The search SHALL retain full relevant bases, reductions, every attempted combination, canonical class, disposition, schedule/price and actual stop reason. Its frozen policy SHALL declare coverage and resource limits; outcome and candidate validity SHALL be separate.

#### Scenario: Witness found before a cap

- **WHEN** a bounded search finds a witness and then reaches its registered cap
- **THEN** it retains the witness's evidence while reporting search outcome budget_limited without a completeness claim

#### Scenario: Correctly rehashed ledger tampering

- **WHEN** a basis vector, combination mask, reduced class, emitted price or claimed exhaustion is changed and outer hashes are recomputed
- **THEN** semantic replay rejects the result rather than trusting its summary

#### Scenario: Limited historical coverage

- **WHEN** the new policy exercises nonsingleton combinations beyond the first twelve positions
- **THEN** it records the new coverage under a new policy/attempt and does not rewrite or invent the historical search ledger
