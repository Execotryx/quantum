## Purpose

Screen bank-local affine redundancy and coherently multiplex compatible endpoint encodings while accounting for all charged control operations, restoration and physical workspace.

## ADDED Requirements

### Requirement: Exact local paired-domain analysis

The system SHALL derive banks from the bound physical-to-folded map, analyze both endpoint families with exact GF(2) ranks, and distinguish word relations from address-only relations, including incomplete banks.

#### Scenario: A full 32-address bank is analyzed

- **WHEN** its address matrix has rank six and its paired table has at most 64 rows
- **THEN** the analysis verifies at least 47 word-coordinate relations without claiming a native resource saving

#### Scenario: The final bank is partial

- **WHEN** fewer than 32 legal folded rows remain
- **THEN** its actual support and address rank are used and no nonexistent legal rows are introduced

### Requirement: Invertible aligned local frames

The system SHALL construct invertible word transformations and align a common set of cleared physical coordinates across every legal bank while preserving the original selection interface.

#### Scenario: A nullspace basis is incomplete

- **WHEN** selected relations do not yet define an invertible word transformation
- **THEN** they cannot be emitted as a qualified frame until a valid completion is verified

#### Scenario: Banks clear different wire positions

- **WHEN** local frames expose different physical coordinates without a coherent alignment
- **THEN** those coordinates cannot be treated as a common clean pool

### Requirement: Coherent multiplexer correctness

The system SHALL emit one quantum bank-controlled frame and its inverse, establish cleanliness across all legal address branches, and preserve paired endpoint, phase and scratch behavior.

#### Scenario: A wire is clean on one branch only

- **WHEN** a candidate measures or globally borrows it before establishing cleanliness on the other legal branches
- **THEN** the candidate is rejected

#### Scenario: Only a classical input-conditioned model exists

- **WHEN** the planner evaluates the correct E_h without emitting its quantum controls
- **THEN** the result remains algebraic planning evidence

### Requirement: Complete charged-control pricing

The system SHALL charge selector preparation, controlled affine gates and permutations, flag erasure, restoration and temporary workspace, and SHALL measure native declared width before claiming admissibility.

#### Scenario: An unconditional cost is assigned to a controlled gate

- **WHEN** a quantum bank condition changes the native operation class
- **THEN** the actual controlled lowering is priced instead

#### Scenario: Encoding alone exceeds the budget

- **WHEN** routing and encoding/decoding exceed the complete allowance even with zero writer charge
- **THEN** that frame plan is rejected before writer synthesis

### Requirement: Scoped search and fresh bounds

The system SHALL register finite basis-search limits and bind every resource certificate to the changed representation. A previous separated-cache bound SHALL not be transferred without a valid proof.

#### Scenario: The search limit is reached

- **WHEN** unsearched bases remain
- **THEN** the result records the examined scope and remains inconclusive outside it

#### Scenario: The table or frame changes

- **WHEN** a new plan alters writer functions or the bank partition
- **THEN** its applicable ranks and resource bounds are recomputed or explicitly left unknown

### Requirement: Net complete-family improvement

The system SHALL compare complete composed candidates to a matched control and retain rank, frame, slot and family evidence separately before entering the existing portfolio qualification workflow.

#### Scenario: The local rank count improves

- **WHEN** no complete width-admissible circuit with lower cost has been demonstrated
- **THEN** the result cannot be reported as a native optimization or score gain
