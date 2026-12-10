## ADDED Requirements

### Requirement: Complete immutable development registration

The system SHALL validate a versioned development registration against a mandatory input inventory, expected parent commit, canonical repository-relative paths, SHA-256 digests, pinned source lock, contract, backend, metric, baseline registration and selected control identities before computing budgets or running experiments. Registration and receipt records SHALL distinguish public projections, public measurements, independently rebuilt source candidates and release certifications.

#### Scenario: Missing or substituted control

- **WHEN** a mandatory input is omitted, the registration path is not hash-bound, a control digest differs, a path escapes the repository, or the declared parent is not the expected pinned base
- **THEN** the development command rejects the registration before candidate execution

#### Scenario: Historical evidence remains immutable

- **WHEN** a new development registration is created
- **THEN** the historical registration and receipts retain their original bytes and the new record references them by digest

### Requirement: Exact joint component budgets

The system SHALL compute the exact rational product ceiling for an inclusive score of 35 and SHALL separately expose the proposed 95 percent development cost-product ceiling. It SHALL calculate remaining component budgets from identified companion costs and distinguish hypothetical, estimated and measured inputs. DQI allowances SHALL use declared circuit width, shot count and failure-dependent repetition.

#### Scenario: Boundary behavior

- **WHEN** the three costs have a product equal to the exact score-35 ceiling
- **THEN** the inclusive development comparison passes and the strict above-35 comparison does not pass

#### Scenario: Insufficient development headroom

- **WHEN** a projected portfolio meets the inclusive threshold but exceeds 95 percent of the ceiling
- **THEN** the result records the inclusive pass and the development-margin failure separately

### Requirement: Bit-exact inverse-square-root model search

The system SHALL bind the checkpoint assembly, simulator, coefficient words, rounding rules, wire layout and return contract. It SHALL reproduce retained controls and screen proposed finite-width models across every legal input before native emission. It SHALL record numerical failures, maximum tolerance use, minimum phase margin and explicit overflow checks.

#### Scenario: Model violates arithmetic or phase bounds

- **WHEN** a proposed coefficient model overflows its declared intermediate format or fails any legal input
- **THEN** it is rejected before native promotion and its counterexample is retained

#### Scenario: Numeric result without native circuit

- **WHEN** a model passes the exhaustive integer oracle but has no complete serialized implementation
- **THEN** it remains a numerical candidate and is not recorded as a measured component improvement

### Requirement: Complete reversible inverse-square-root candidate

The system SHALL generate a complete native circuit for an admitted model, preserving input, restoring all work wires and satisfying the pinned phase and measurement contracts. It SHALL charge declared width, executed Toffoli-like gates, direct T gates, all fine rotations, routing, phase repairs and cleanup. It SHALL compare against matched control results under the pinned backend.

#### Scenario: Cheap fragment but expensive complete circuit

- **WHEN** the correction fragment passes its isolated budget but the complete component exceeds the registered resource allowance
- **THEN** the component is not promoted and the complete resource rejection is retained

#### Scenario: Native correctness failure

- **WHEN** any value, scratch, phase or measurement-path verification fails
- **THEN** the candidate is rejected even if its estimated cost is lower

### Requirement: Resource-aware decoded chemistry optimization

The system SHALL optimize candidate projector directions, coefficients, offsets and supported loader layout choices using the pinned shifted target and verifier. It SHALL evaluate the exact quantized candidate, both residuals, gap, normalization, per-loader width and complete component cost. The optimizer SHALL distinguish smooth objectives, optimistic cost bounds, decoded accuracy, native measurements and official prices.

#### Scenario: Infeasible exact dictionary

- **WHEN** the unrestricted retained-span residual of a particular quantized dictionary exceeds the official limit by more than the registered numerical guard
- **THEN** the system rejects coefficient-only fitting for that dictionary, without asserting that all changed dictionaries are infeasible

#### Scenario: Quantization destroys feasibility

- **WHEN** a continuous factorization meets its optimization constraints but the decoded quantized table fails an official residual, normalization or gap constraint
- **THEN** the candidate is not admitted for native promotion

#### Scenario: Loader mismatch

- **WHEN** an emitted ANGLE family does not cover the exact factorization and shape-derived legal addresses, or a load/unload endpoint fails value, phase or scratch checks
- **THEN** the candidate is rejected regardless of its surrogate objective

### Requirement: Source-bound DQI profiling and optimization

The system SHALL identify and independently regenerate the selected decoder from eligible source, bind the complete circuit hash, stage boundaries and execution inputs, and reconcile stage counters to complete executed costs. It SHALL optimize only stages with measured resource opportunity and preserve the original raw-syndrome interface, value, phase, scratch, guard semantics and mask ordering.

#### Scenario: Profile belongs to another decoder

- **WHEN** the source, complete circuit, backend or stage inventory hash differs from the selected control
- **THEN** the profile cannot justify optimization or promotion of the selected decoder

#### Scenario: Incomplete or exceptional decoder path

- **WHEN** a candidate relies on supplied quotient data, an unhandled exceptional chart or a suppressed phase without a correct fallback
- **THEN** the candidate remains a research fragment and cannot qualify as a complete decoder

#### Scenario: New extraction route exceeds budget

- **WHEN** the full symbolic extraction and recovery round trip cannot fit the registered gate and width allowance
- **THEN** the optional bespoke route is stopped before expensive native compilation

### Requirement: Bounded candidate promotion and joint qualification

The system SHALL register bounded experimental lanes, retain controls, record failure or rejection reasons and compare complete candidate costs against measured compatible controls. It SHALL use only source-qualified independently rebuilt components for release registration and recompute the joint product from actual role costs. The existing `portfolio-v5` lineage and paired full-cloud requirements SHALL remain unchanged.

#### Scenario: Projection without source qualification

- **WHEN** a candidate or public mix projects at least 35 but lacks source lineage, two exact builds or complete verifier evidence
- **THEN** it remains a projection or development comparison and is not certified

#### Scenario: One verification role misses 35

- **WHEN** either fresh full official metric role on the registered archives has a cost product above the exact inclusive ceiling
- **THEN** certification is rejected, even if the other role passes or their average exceeds 35

#### Scenario: No lane succeeds within its budget

- **WHEN** all registered optimization lanes exhaust their limits or fail their gates
- **THEN** the tranche records the best retained control, measured negative results and remaining blockers without claiming a score increase or weakening the release gate
