## Purpose

Define Cell B, alternate extension with Shannon factoring, as an independently registered configuration of the single completion/factoring experiment, with complete correctness, physical scheduling, attribution and reviewable evidence.

## ADDED Requirements

### Requirement: Common frozen base and clean execution identity

The cell SHALL use a new clean worktree on `codex/angle-completion-b-alternate-shannon` at post-foundation `EXPERIMENT_BASE_SHA`, with unchanged code and primary fixtures. Its external registration SHALL contain only treatment declarations and hashes binding `execution_source_sha`, common configuration and full source dependency closure. Later documentation/receipt commits SHALL preserve the execution identity and SHALL NOT alter executables.

#### Scenario: A cell starts from a sibling result

- **WHEN** its worktree begins at another cell's commit or an unpinned later `origin/main`
- **THEN** the registration fails and cannot enter the aligned comparison

#### Scenario: Evidence publication changes the branch head

- **WHEN** a later commit adds only receipts and the dated report
- **THEN** the run keeps its original execution SHA and records the evidence commit separately

### Requirement: Exact Cell B mathematical identity

The cell SHALL use the original physical lane, slot zero, and the registered alternate completion on all 2,048 folded inputs. It SHALL preserve every legal value on `0..1227`, retain the forced ANF coefficients and set the unforced coefficients to zero in the fixed mask order. It SHALL initialize Shannon factoring at `h = a_10` over the lower ten bits as `((NOT h) AND L) XOR (h AND H)`.

#### Scenario: Alternate completion is confused with a physical lane

- **WHEN** the run substitutes the completed physical-data lane for the original lane because its extension is labelled alternate
- **THEN** the input registration fails even if the table has the expected dimensions

#### Scenario: A legal output or free coefficient is changed

- **WHEN** the reconstructed extension changes a legal output or retains an unregistered unforced ANF coefficient
- **THEN** it fails Cell B's frozen completion identity before synthesis

#### Scenario: The common rewrites recover Davio

- **WHEN** the registered Shannon graph is transformed into the same canonical graph as Cell D
- **THEN** its Shannon initialization remains recorded and any execution reuse follows the full deduplication contract

### Requirement: One frozen compiler and resource policy

The cell SHALL use the foundation's unchanged executable code, primary fixtures, compiler configuration, output/address encoding, rewrite policy, seed, scheduler, work map and numerical stage-cap policy. It SHALL block when a required backend, input or cap is unavailable and SHALL NOT add per-cell code or fixtures, privately change algorithms, tune a stage or weaken the legacy comparison validator. Any code or fixture fix SHALL require a new common foundation round.

#### Scenario: A cell receives a private optimization

- **WHEN** this cell alone adds a synthesis library, rewrite pass, changed seed or larger resource cap
- **THEN** it is ineligible for the registered matched comparison unless all affected cells are re-registered under a common revised foundation

### Requirement: Full-table arbitrary-dirty-output XOR proof

The cell SHALL prove the actual tape implements `(a,y,0_work) -> (a,y XOR F(a),0_work)` for every arbitrary output word `y` using a formal or compositional argument, and SHALL independently check all 2,048 entries against the exact frozen table identity.

#### Scenario: Exhaustive addresses with only zero output

- **WHEN** tests cover all addresses but initialize the output only to zero and supply no proof for arbitrary output variables
- **THEN** the dirty-output XOR claim remains unproved and the cell cannot report a qualified complete result

#### Scenario: Correct values belong to a different extension

- **WHEN** a tape matches all legal folded rows but differs at an off-support row of its frozen table
- **THEN** the full-table claim fails even though physical endpoint replay may pass

### Requirement: Complete physical endpoint and cleanup coverage

The cell SHALL replay both endpoint alternatives for all 2,380 physical addresses, yielding 4,760 cases including every alias. It SHALL verify the same body in both directions, actual physical outputs, preserved address/selection and exact restoration of all required work and leases. Portable replay SHALL remain distinct from native phase and cost qualification.

#### Scenario: A folded test omits an alias

- **WHEN** all 1,228 folded rows pass but one physical alias or endpoint alternative is untested
- **THEN** complete endpoint coverage fails

#### Scenario: One final work bit remains nonzero

- **WHEN** output values are correct but a required clean boundary has nonzero work
- **THEN** the complete-body correctness gate fails

### Requirement: Complete paid schedule within the work bound

The cell SHALL bind graph/schedule/tape hashes to an identity-matched complete deterministic static X/CX/CCX schedule using at most 21 work wires. It SHALL pay every CCX execution, including uncomputation, and all preparation, root control, output updates, recomputation and cleanup. It SHALL report unique AND nodes separately from executed AND evaluations and exclude measured erasure, `INIT_AND`, `DEL_AND`, free deletion and adaptive execution.

#### Scenario: A graph count is substituted for execution

- **WHEN** a report omits repeated AND evaluations, root-controlled gates or cleanup from the declared body cost
- **THEN** it fails complete accounting regardless of its unique-node count

#### Scenario: A cheap schedule exceeds work capacity

- **WHEN** a complete candidate needs 22 work wires under the frozen map
- **THEN** it is not admitted under the registered scheduler/workspace contract

### Requirement: Explicit graph confluence and execution reuse

The cell SHALL deduplicate only equal canonical graphs with equal actual scheduler inputs: configuration, seed, output order, physical/work map, table/lane context and shared complement/constant semantics. Initial Shannon/Davio declarations SHALL remain separate provenance, without an equality requirement. Both records for a reused execution SHALL share schedule, tape and proof references and SHALL NOT count as independent evidence.

#### Scenario: Equal graphs have different work maps

- **WHEN** two canonical graphs match but their scheduling context differs
- **THEN** graph equality alone does not permit execution deduplication

#### Scenario: Both initializations converge completely

- **WHEN** the canonical graphs and complete scheduling context are identical
- **THEN** one execution may serve both labelled cells with shared artifact references and an explicit confluence finding

### Requirement: Exact gate scope and honest censoring

The 810 gate SHALL apply only to complete, correct symmetric static slot-zero bodies and gate family expansion. The cell SHALL continue fixed-cap scheduling even after crossing 810. The exact `Fraction` allowance, wrappers=160 and five-body sum <=1170 SHALL remain later gates. Incomplete, timed-out, unlowered or unproved cells SHALL retain null qualified complete cost and censored status, never an assigned loss.

#### Scenario: A complete body costs 810

- **WHEN** a verified body costs exactly 810
- **THEN** it may be considered for later-member expansion while family feasibility and every later qualification gate remain open

#### Scenario: The scheduler reaches a cap

- **WHEN** no complete schedule exists at the registered stop point
- **THEN** the receipt preserves partial diagnostics, its stop reason and null complete cost without ranking the cell as slower or more expensive

### Requirement: Source attribution and isolated review checkpoint

The cell SHALL bind every emitted tape to actual circuit/backend authors, exact source/dependency versions, license and modification records through the existing circuit source catalog. It SHALL publish its external registration and immutable evidence manifest by committing and pushing `codex/angle-completion-b-alternate-shannon` and creating its PR checkpoint, while keeping the cell unmerged until `compare-angle-completion-results` evaluates the aligned evidence.

#### Scenario: Only the current implementer receives credit

- **WHEN** the tape inherits upstream circuit or backend work without corresponding source and author bindings
- **THEN** source qualification fails until the provenance is complete

#### Scenario: A blocked experiment reaches closeout

- **WHEN** execution cannot start because the reproducible backend or actual assets are missing
- **THEN** the branch checkpoint records that blocker with no invented tape, price or success claim and remains suitable for the shared comparison's availability assessment
