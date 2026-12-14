## ADDED Requirements

### Requirement: Reconstruct the sign domain

The synthesis tool SHALL bind the original assembly and prove the borrowed sign and key relation at both cuts across legal inputs and prior measurement outcomes.

#### Scenario: Original trace

- **WHEN** the key order and cuts match the registered Q36 control
- **THEN** recover 191 keys, degree-four rank 163 and zero matching subspaces among 97,155

#### Scenario: Small input contradiction

- **WHEN** a proposed schedule treats q29 as clean for inputs 1 through 63
- **THEN** reject the assumption and retain a counterexample

#### Scenario: Changed domain

- **WHEN** an extra observable is introduced or a key has conflicting signs
- **THEN** invalidate the restricted bound for that model and require a new proof before pricing

### Requirement: Constrain reversible realization

The search SHALL distinguish Boolean solutions, physically scheduled solutions and priced emitted circuits. It SHALL retain termination reasons for five-product, six-product and fallback searches.

#### Scenario: Truth table only

- **WHEN** a solution needs an unscheduled auxiliary or has an unpaid measurement sign
- **THEN** reject the realization and retain its rejection reason

#### Scenario: Budget exhausted

- **WHEN** the solver hits a time or candidate limit
- **THEN** classify the remaining search as inconclusive and make no impossibility claim

#### Scenario: Useful partial saving

- **WHEN** a valid schedule has positive net savings below the standalone threshold
- **THEN** pass its actual whole-member price to the mixed comparison

### Requirement: Preserve all observed effects

The emitted Q36 circuit SHALL preserve input, sign, cleanup, every live classical reader, rotation predicates and phase under the registered exhaustive and native checks.

#### Scenario: Adversarial changes

- **WHEN** a carry update or final guarded phase repayment is deleted
- **THEN** the corresponding value, scratch or phase test detects each mutation

#### Scenario: All checks pass

- **WHEN** the candidate passes symbolic branches, complete fixed-outcome domain, native panels and independent rebuilds
- **THEN** publish its measured declared width, rotation charges and net price including the entire return
