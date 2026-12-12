## ADDED Requirements

### Requirement: Verified forward triple
The builder SHALL preserve the bound source outside the chosen windows and prove value and measurement equivalence within each window.

#### Scenario: Changed measured expression
- **WHEN** a rewritten measurement sees a different value or writes a different bit
- **THEN** the builder rejects it even when all final values match

### Requirement: Paired score comparison
The comparison SHALL require identical archive bytes, fresh extractions, full benchmark coverage and two distinct salts for the 33.6 target.

#### Scenario: One score below target
- **WHEN** either complete score is below 33.6
- **THEN** report a target miss and retain both observations separately
