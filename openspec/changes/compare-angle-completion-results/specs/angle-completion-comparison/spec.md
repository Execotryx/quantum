## Purpose

Compare the four registered ANGLE completion/decomposition cells using complete immutable evidence and gate independent continuations.

## ADDED Requirements

### Requirement: Immutable common-base comparison

The analyzer SHALL import artifacts by content hash from branches descending from one frozen EXPERIMENT_BASE_SHA and SHALL verify the complete source, dependency, table, frame, price, scheduler, seed and resource identities. All four cells SHALL use identical executable source and primary fixtures; only external registrations SHALL select the completion and decomposition treatments. Analyzer source changes SHALL be separate from circuit sources.

#### Scenario: A later cell inherits an earlier cell implementation

- **WHEN** a cell starts from a different base or contains an undeclared compiler, scheduler or price patch
- **THEN** the analyzer SHALL exclude it from matched contrasts and require a common-base rerun before a controlled claim

#### Scenario: An evidence commit follows execution

- **WHEN** receipts are committed after a run
- **THEN** the analyzer SHALL retain the clean committed execution_source_sha separately from evidence_commit_sha and verify independently digested registration and outputs produced outside the execution worktree

### Requirement: Complete matched factorial contrasts

The analyzer SHALL compute B-A and D-C only for complete semantically verified matched schedules and SHALL compute (D-C)-(B-A) only when all four required rows qualify. It SHALL rank original-lane slot zero first and SHALL report coverage-qualified best verified results for each extension.

#### Scenario: One paired cell has no complete schedule

- **WHEN** one cell times out or ends with an incomplete schedule
- **THEN** its complete cost and every dependent contrast SHALL remain unavailable
- **AND** the analyzer SHALL NOT assign infinity, a numerical loss or a winner to that censored observation

#### Scenario: A complete pair has equal charges

- **WHEN** the matched complete body costs are equal
- **THEN** the comparison SHALL record zero measured benefit as a tie rather than a correctness failure
- **AND** operational selection SHALL use the preregistered order of complete verified cost, peak live work and lexicographic cell ID without claiming cost superiority from the tie-break

### Requirement: Exact execution evidence

Complete body costs SHALL come from all paid emitted events with disjoint accounting for preparation, recomputation, output updates, correction and cleanup. The initial grammar SHALL be static X/CX/CCX with every compute, recompute and uncompute CCX charged.

#### Scenario: Only graph size exists

- **WHEN** a receipt contains an AND count without the required complete schedule
- **THEN** the analyzer SHALL retain it only as partial structural evidence and SHALL NOT price it as a complete candidate

#### Scenario: A bounded pilot schedule exceeds 810

- **WHEN** a slot-zero schedule can still finish within its frozen phase limits
- **THEN** it SHALL continue to obtain a complete cost for comparison
- **AND** only that candidate's family expansion SHALL be blocked by the 810 threshold

### Requirement: Complete oracle proof and independent qualification

Each address-only XOR claim SHALL have formal or compositional arbitrary-dirty-output evidence against its own full table and independent complete physical endpoint/alias replay. Boolean, phase and native qualification SHALL remain separate. Native asset absence SHALL NOT block portable completion.

#### Scenario: Only sampled dirty-output tests exist

- **WHEN** a receipt contains sampled dirty-output replay without the required complete guarantee
- **THEN** the analyzer SHALL retain it only as partial evidence and SHALL NOT admit it as a complete candidate

#### Scenario: Native assets are unavailable

- **WHEN** a complete portable proof and replay pass but native execution is blocked
- **THEN** portable completion SHALL remain eligible for the pilot comparison
- **AND** native qualification SHALL remain unestablished

### Requirement: Context-aware graph deduplication

A reused schedule SHALL have an identical canonical graph and complete scheduling context, including ordered ports, scheduler/backend revisions, configuration, seed, work/lease map, price and resource policy. Each referencing cell SHALL still pass its own table and endpoint obligations.

#### Scenario: Equal graphs have different work policies

- **WHEN** rewritten graph hashes match but scheduling context differs
- **THEN** the analyzer SHALL require separate schedule evidence

#### Scenario: Two frontends converge completely

- **WHEN** graph and scheduling context match and one tape satisfies both registered semantic identities
- **THEN** the analyzer SHALL preserve both provenance records, reuse the verified receipt and count the schedule once as independent evidence

### Requirement: Separate completed-lane robustness

Robustness SHALL run on clean codex/angle-completion-robustness from EXPERIMENT_BASE_SHA using the frozen original-selected configuration, seed and resource policy. It SHALL compile and verify the completed lane's own table and frame into a lane-specific circuit.

#### Scenario: The completed lane has a different frame

- **WHEN** the robustness inputs differ from the original lane
- **THEN** the implementation SHALL emit and verify a separately bound circuit
- **AND** it SHALL NOT pool winners or mix members across lanes

### Requirement: Separate exact family continuation

Family expansion SHALL use clean codex/angle-completion-family from EXPERIMENT_BASE_SHA and SHALL begin only from a complete compatible symmetric original slot-zero body with charge at most 810. The family SHALL keep one selected recipe and lane, fixed wrappers and the same serialized member at both visits, and SHALL satisfy the exact held allowance with F = 160 + 2*sum(B_i) and sum(B_i) <= 1170.

#### Scenario: The slot-zero body costs exactly 810

- **WHEN** the pilot reaches 810 under the applicable unchanged-boundary premises
- **THEN** expansion MAY be registered
- **AND** admission SHALL still require complete later bodies jointly costing at most 360

#### Scenario: Different cell winners minimize different members

- **WHEN** a proposed family combines primary-cell winners per slot
- **THEN** the comparison SHALL reject it as an unregistered mixed family

#### Scenario: Only a partial family is cheap

- **WHEN** a counted subset is below the allowance but any body remains incomplete
- **THEN** family budget admission SHALL remain false or unknown

### Requirement: Attribution and independent qualification

Each emitted tape SHALL bind its generating source, full relevant circuit/method authors, source IDs, source-catalog hash, actual adaptation roles and applicable licenses/notices. Reports SHALL distinguish portable correctness, coherent phase, native cost/width, economics, source qualification, portfolio certification and release verification.

#### Scenario: A source is cited only for comparison

- **WHEN** a paper or tool is not actually used in the emitted circuit
- **THEN** attribution SHALL retain its comparison-only role and SHALL NOT imply implemented lineage or author endorsement

### Requirement: Fresh selected integration

Selected integration SHALL follow a recorded decision on a fresh branch from the latest main. A relevant dependency-closure change SHALL trigger fresh applicable verification and matched reruns before old claims are carried forward. The analyzer SHALL NOT automatically release a candidate.

#### Scenario: Main changes a pricing dependency

- **WHEN** selected integration encounters a changed pricing or scientific dependency
- **THEN** the original receipts SHALL remain immutable and dependent claims SHALL remain stale until their required reruns pass
