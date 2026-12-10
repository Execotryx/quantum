## Purpose

Make ANGLE execution readiness and optional native serialization observable without conflating infrastructure checks with circuit qualification.

## ADDED Requirements

### Requirement: Consistent plugin environment

The workflow SHALL install and invoke plugin tools from one resolved environment path while retaining the plugin's distinct lock and runtime requirements.

#### Scenario: Project-relative installation

- **WHEN** the plugin is synchronized with a selected project and checked from the repository root
- **THEN** each tool invocation resolves to the same installed environment and the executable exists

#### Scenario: Independent scientific environment

- **WHEN** plugin dependencies are installed
- **THEN** the main scientific environment and its pinned dependency identities remain separately identified

### Requirement: Optional native serialization preflight

The standalone preflight CLI SHALL expose the existing native serialization check and SHALL preserve the prior default when the option is omitted.

#### Scenario: Serialization requested

- **WHEN** the caller supplies the serialization option with valid pinned inputs
- **THEN** preflight exercises the native ANGLE temporary-file path and records whether the check completed

#### Scenario: Legacy invocation

- **WHEN** the caller uses the existing positional arguments without the new option
- **THEN** the command preserves the previous structural-preflight behavior

### Requirement: Distinct infrastructure failures

The system SHALL report serialization and environment failures with their original inputs and diagnostic origin. It SHALL not label an incomplete or failed preflight as scientific qualification.

#### Scenario: Native temporary storage failure

- **WHEN** native ANGLE serialization fails through its temporary storage path
- **THEN** the attempt retains an attributable error record and produces no success claim

#### Scenario: Successful serialization only

- **WHEN** structural checks and native serialization succeed
- **THEN** the result remains preflight evidence and leaves phase, chemistry and full-family gates open

### Requirement: Immutable infrastructure retries

The system SHALL preserve the original failed receipt and candidate identity when retrying an unchanged candidate after an infrastructure repair.

#### Scenario: Storage-only retry

- **WHEN** only the temporary storage location changes
- **THEN** the new attempt links the original failure, preserves candidate bytes and the development salt, and is not classified as fresh confirmation

#### Scenario: Candidate bytes changed

- **WHEN** a proposed retry changes the source or serialized circuit
- **THEN** the system registers a new candidate instead of overwriting the original attempt

### Requirement: Truthful portable CI

Portable CI SHALL retain its missing-official-assets guard and SHALL report native checks as blocked or skipped when their prerequisites are unavailable.

#### Scenario: Public checkout without native assets

- **WHEN** portable tests pass while official runtime files are absent
- **THEN** CI reports its portable result and does not infer a native circuit or release pass

#### Scenario: Lint blocks later tests

- **WHEN** a lint gate fails before tests execute
- **THEN** the result identifies the unexecuted tests rather than reporting them as passed
