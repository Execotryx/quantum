## Purpose

Close the identified semantic and artifact-identity gaps in the existing ANGLE consumers without inventing native or source qualification.

## ADDED Requirements

### Requirement: Stage-specific semantic dependency validation

The system SHALL derive promotion eligibility from supported dependency schemas, actual outcomes, scope and exact identities for the requested stage. Evidence levels SHALL NOT be treated as a total order or validated solely by labels and hashes.

#### Scenario: Correctly hashed portable records relabeled as native

- **WHEN** the real check-receipt CLI receives the retained native-fragment envelope referencing capped portable CEGIS records
- **THEN** it rejects the semantic gate even though attachment hashes match, while preserving the original records and the invalid-identity versus semantic-failure exit distinction

#### Scenario: Failed prerequisites behind a positive family summary

- **WHEN** a family summary is positive but a required decoded, member, endpoint, phase or resource attachment fails or has an unsupported schema
- **THEN** family admission rejects the claim after validating each stage-specific prerequisite

#### Scenario: Valid narrow fragment

- **WHEN** a valid router fragment has its required native and phase evidence but no decoded chemistry result
- **THEN** the checker evaluates that fragment's own prerequisite matrix and does not invent a family-level requirement

### Requirement: Actual measured-family artifact identity

The measured-family consumer SHALL establish real artifact shape, complete ordered membership, serialized layout/width, physical coverage and official submission identity through shared producer validation or an explicitly verified artifact record bound to the same inputs and validator.

#### Scenario: Fabricated member bytes and self-consistent metadata

- **WHEN** arranged summaries describe non-NPZ/non-KMB bytes, a false width/address count, inconsistent members or a copied positive official summary
- **THEN** the consumer rejects the artifacts regardless of internally matching supplied hashes

#### Scenario: Pinned parser unavailable

- **WHEN** the native parser or an exact required artifact is unavailable
- **THEN** the affected validation is blocked with its identity reported and portable doubles are not accepted as native artifact evidence

### Requirement: Verified source eligibility and separate release authority

The system SHALL require validated source and independent-build evidence before source eligibility is derived. It SHALL retain the existing separate portfolio source/build/metric/confirmation authority.

#### Scenario: Arbitrary digest-shaped build labels

- **WHEN** a caller supplies two different digest-shaped strings without matching independent build records and complete members
- **THEN** the entry cannot become source qualified solely through constructor labels

#### Scenario: Research checker asked for release acceptance

- **WHEN** source_qualified or release_verified is requested through the research receipt adapter
- **THEN** it delegates to the existing authorized qualification workflow rather than manufacturing release evidence

### Requirement: Historical evidence and corrective task scope

The system SHALL preserve historical receipts and supported formats with their original scope. The new corrective gate SHALL explicitly qualify the old stage-promotion task's completeness without rewriting historical checklists or source records.

#### Scenario: Historical positive control lacks a new field

- **WHEN** a supported historical control is inspected after the repair
- **THEN** its original result remains readable through an explicit adapter and any unmet stronger gate remains unqualified rather than retroactively editing its evidence
