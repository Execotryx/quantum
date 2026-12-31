## ADDED Requirements

### Requirement: Pinned restoration
The builder SHALL reconstruct the repaired reference and verify every member before accepting a submission file.

#### Scenario: Parent or member mismatch
- **WHEN** a digest differs from the registered input or output
- **THEN** the builder fails without replacing an existing archive

#### Scenario: Submission tracking
- **WHEN** the archive is sent to Kaggle
- **THEN** the record binds the prepared hash and label to the returned submission and records its observed status
