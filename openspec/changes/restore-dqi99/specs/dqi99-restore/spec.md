## ADDED Requirements

### Requirement: Pinned restoration
The builder SHALL reconstruct the repaired reference and verify every member before accepting a submission file.

#### Scenario: Parent or member mismatch
- **WHEN** a digest differs from the registered input or output
- **THEN** the builder fails without replacing an existing archive

#### Scenario: Submission tracking
- **WHEN** the archive is sent to Kaggle
- **THEN** the record binds the prepared hash and label to the returned submission and records its observed status

### Requirement: Paired optimization evidence
The comparison SHALL separate public component selection, an original optimization and the actual submitted score.

#### Scenario: A measured reference improvement
- **WHEN** both private runs finish
- **THEN** use each run's measured component costs and distinct salt to test the exact threshold, with one decoder result shared by that run's four component combinations

#### Scenario: Another public decoder is compared
- **WHEN** the decoder has a different digest
- **THEN** record it separately and distinguish changes to classical masks from errors in the syndrome, scratch qubits or phase
