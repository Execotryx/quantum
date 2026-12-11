## Purpose

Create a common, reproducible full-table compiler and reversible scheduler for
the ANGLE completion-by-factoring comparison while preserving old evidence.

## ADDED Requirements

### Requirement: Independent clean branches from one frozen source

The system SHALL implement the common harness on a new clean scaffold branch
from updated main, then freeze its reviewed main commit as EXPERIMENT_BASE_SHA.
Every A–D run SHALL start in its own new clean branch and worktree from exactly
that SHA. Experimental implementation or execution SHALL NOT occur on main.

#### Scenario: Main advances after the first cell starts

- **WHEN** another commit reaches main before a later cell is created
- **THEN** the later cell SHALL still start at the frozen common base
- **AND** a deliberate source update SHALL create a new comparison round instead

#### Scenario: A requested worktree or branch already exists

- **WHEN** a cell's intended branch/path exists or its source status is dirty
- **THEN** the runner SHALL refuse reuse and preserve the existing work
- **AND** a new registered branch/path SHALL be used without reset or force push

### Requirement: Noncircular execution and evidence identities

The system SHALL commit executable source before externally generating its
registration and bind source/dependency closure independently of later evidence
commits. A registration or manifest SHALL NOT contain its own digest or future
commit SHA. The historical zero-extension contract SHALL remain unchanged.

#### Scenario: Evidence is committed after a completed run

- **WHEN** a branch gains a receipt-only commit
- **THEN** its receipt SHALL retain the actual clean execution-source SHA
- **AND** the evidence commit SHALL be recorded separately

### Requirement: Distinct full-table completion identities

The system SHALL freeze and hash all 2,048 entries for both extensions,
independently of the legal-transition identity, and verify exact equality on
all 1,228 legal folded addresses. Physical lane and extension SHALL be separate
fields with fixed encoding, wire order and physical support.

#### Scenario: A candidate changes only off-support values

- **WHEN** legal deltas are unchanged but any other full-table entry differs
- **THEN** the candidate SHALL have a new completion identity
- **AND** a historical full-table receipt SHALL NOT qualify it

### Requirement: Controlled factoring and exact confluence

The system SHALL build distinct initial Shannon mux and positive-Davio roots,
then use identical common synthesis/sharing/rewrite policies. Shared execution
SHALL require exact canonical graph identity and identical scheduler context,
including seed, output/work mapping and scheduling allowance.

#### Scenario: Both frontends rewrite to the same graph

- **WHEN** graph and complete scheduling context are identical
- **THEN** one verified execution MAY serve both cells through explicit bindings
- **AND** both treatment identities SHALL remain without independent-run claims

#### Scenario: Equivalent truth tables have different scheduled graphs

- **WHEN** two cells have equal truth tables but different canonical graphs or scheduler context
- **THEN** functional equality alone SHALL NOT permit execution deduplication

### Requirement: Complete static scheduling under actual ownership

The primary system SHALL emit static X/CX/CCX tapes using at most the 21 proved
clean work wires and preserving raw child, address and the public endpoint
interface. Every CCX creation, recomputation and uncomputation SHALL be paid.
Dirty outputs SHALL NOT be treated as free clean workspace.

#### Scenario: A node is recomputed after its cached value was erased

- **WHEN** the emitted schedule evaluates the same Boolean product twice
- **THEN** both executed evaluations and their required cleanup SHALL appear in the ledger
- **AND** unique graph-node count SHALL remain a separate measurement

### Requirement: Full dirty-output proof and independent endpoint replay

The system SHALL prove the claimed arbitrary-output XOR interface formally or
compositionally, verify every frozen table row and independently replay all
4,760 physical endpoint cases with restored work and raw aliases. Boolean,
phase, native and complete-family admission SHALL be separate statuses.

#### Scenario: Clean-output and sampled dirty-output tests pass

- **WHEN** the implementation lacks a complete dirty-output independence proof
- **THEN** arbitrary-output verification SHALL remain unproved
- **AND** the sampled checks SHALL be retained only with their actual coverage

### Requirement: Fair bounded execution and truthful cost observations

The system SHALL preregister equal separate construction/rewrite, scheduling,
verification and closeout limits and enforce process-tree/resource caps.
Incomplete results SHALL have no complete numerical cost. A complete body
above 810 MAY remain a comparison observation but SHALL NOT enter the fixed
symmetric family expansion.

#### Scenario: One graph builds faster than another

- **WHEN** graph construction finishes early in one cell
- **THEN** it SHALL NOT receive extra scheduling search time from that saving

#### Scenario: A run times out after an expensive prefix

- **WHEN** the complete schedule or verification is unavailable
- **THEN** the result SHALL record its timeout and any separately justified prefix bound
- **AND** it SHALL NOT be assigned a complete cost or treated as a measured loss

### Requirement: Actual circuit and software attribution

Every retained tape SHALL bind its exact bytes to the actual circuit/method,
full author names, source/catalog hashes, implementation/build/patch versions
and applicable licenses and notices. Comparison-only citations SHALL remain
distinct from implemented methods or adapted code.

#### Scenario: A correct tape lacks its adopted backend lineage

- **WHEN** a tape lacks required author, source-role, build or catalog bindings
- **THEN** attributable checkpoint acceptance SHALL fail
- **AND** the missing provenance SHALL NOT be filled by an unrelated historical citation

### Requirement: Noncircular capability-gap closeout

A reviewed availability-only scaffold MAY freeze a source base for a separately
registered selector probe when the XAG backend is unavailable. It SHALL retain
that unavailable status and leave A–D blocked with incomplete tasks open. A
later working backend SHALL start a new primary base and comparison round.

#### Scenario: The XAG availability gate fails

- **WHEN** intake and provenance are usable but no reproducible XAG compiler/scheduler is available
- **THEN** a qualified partial checkpoint MAY support a selector probe that does not use that backend
- **AND** it SHALL NOT be described as a completed XAG foundation or an executed A–D experiment
