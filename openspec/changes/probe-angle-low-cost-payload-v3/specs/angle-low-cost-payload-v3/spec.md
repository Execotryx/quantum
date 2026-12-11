## ADDED Requirements

### Requirement: Frozen source and bounded admission

The implementation SHALL follow the reviewed report, algebra appendix and numeric policy, commit a clean implementation closure before registration, and use separate new clean implementation, screen, pilot, family and robustness branches. It SHALL record approved implementation identity, actual execution commit/closure, registration digest and later evidence commit separately, preserve historical identities and require the new capability before actual-input screening.

#### Scenario: Only historical selector capability is available

- **WHEN** the old mostly-affine 94-coordinate fixture passes but the new direction-aware full-rank fixture has not passed
- **THEN** the new actual-input screen SHALL remain blocked until its own capability is verified.

### Requirement: Full physical values and constant quotient

The system SHALL form products from full endpoint values, then apply paired difference and the registered constant quotient. It SHALL expose and physically verify invariant payload coordinates, using selector correction when a quotient-null relation has actual discrepancy one. Raw q7 SHALL be excluded from all parity variables and gates.

#### Scenario: Quotient-null relation has constant difference one

- **WHEN** a newly materialized payload parity differs by one on every pair
- **THEN** the emitted affine closure SHALL correct it with the preserved selector and verify zero difference before protecting it.

#### Scenario: Product of differences replaces difference of products

- **WHEN** the implementation ignores nonzero endpoint baselines in a product differential
- **THEN** independent full-value replay SHALL reject the operator or witness.

### Requirement: Complete fixed-left directional feasibility

For every registered left parity the system SHALL solve the complete joint homogeneous right-parity/discrepancy system and use the two-map criterion from the appendix. A negative SHALL carry an independently checkable complete certificate. A positive SHALL produce a mutable rowspace direction satisfying homogeneous control-derivative and rank-loss conditions.

#### Scenario: Zero particular solution is unhelpful

- **WHEN** the homogeneous system's zero solution fails both nonzero-map conditions
- **THEN** the oracle SHALL inspect a complete nullspace basis and construct a witness directly or by XORing the two required basis witnesses, or prove one map vanishes identically.

#### Scenario: Affine control evaluation gives a false invariance condition

- **WHEN** a proposal uses L(d)=0 instead of the homogeneous derivative condition
- **THEN** the direction verifier SHALL reject the incorrect proof even if the finite fitting equation holds.

### Requirement: Restored one-CCX directional implementation

An admitted G1 transition SHALL have a versioned proof for its full directional map, exact sparse parity-conjugation tape with one CCX, restored protected controls and work, explicit invariant exposure and an independently measured rank decrease of one. The old fixed-physical-target validator SHALL retain its original contract.

#### Scenario: Span membership without reversible direction

- **WHEN** a product differential lies in the current discrepancy span but also lies in the span of its two control differentials
- **THEN** the one-CCX directional proposal SHALL be rejected as lacking the required rank-reducing reversible direction.

### Requirement: Restricted jointly solved two-product grammar

G2 SHALL enumerate the registered target/pair order and solve all 315 formal coefficients over GF(2), normalize Boolean squares and cancellations, and verify a target-free global shear with actual charge at most two CCX and rank decrease one. It SHALL distinguish this literal-left-pair subgrammar from all rank-four quadratics.

#### Scenario: Products are useful only jointly

- **WHEN** neither individual product differential belongs to the useful discrepancy span but their registered sum and affine correction solve the target equation
- **THEN** the joint candidate MAY proceed to complete normalized-polynomial, emitted-tape and boundary verification.

#### Scenario: Resource stop during the census

- **WHEN** G2 stops before its registered systems are covered and has no verified witness
- **THEN** it SHALL record censorship rather than a complete grammar inconsistency or universal no-solution result.

### Requirement: Fixed-prefix family intake

Before G1/G2 the system SHALL freeze all five original canonical-particular q22 prefix rules, collect their tapes and independently verify each physical support in separate bounded phases. It SHALL set ell_i=max(decoder_floor_i,c_i+r_i), require all five proofs and sum(ell_i)<=585, and set C0=min(225,585-sum(later ell_i)). Missing, changed, invalid, inconsistent or censored evidence SHALL block this registration without fallback to 225. Intake SHALL run no later payload search.

#### Scenario: Later fixed prefix strengthens its floor

- **WHEN** a later independently verified c_i+r_i exceeds its decoder floor 90
- **THEN** the larger bound SHALL reduce C0 and later member allowances; the bounds SHALL be combined by maximum rather than addition.

#### Scenario: Family prefix floor lies at the boundary

- **WHEN** all five verified floors sum to 585 or 586
- **THEN** 585 SHALL pass only this necessary gate, while 586 SHALL stop the fixed-prefix route before G1/G2; neither result SHALL be presented as a global endpoint theorem.

#### Scenario: A prefix proof is missing or its tape changes

- **WHEN** even one prefix is censored, unverified or replaced after its bound was recorded
- **THEN** the registration SHALL stop with the precise scope and retain a closeout receipt; no old bound or generic 225 fallback SHALL admit the search.

### Requirement: Explicit candidate verification ownership

G1 and G2 SHALL have separate nontransferable reservations and distinct coverage statuses. Each search phase SHALL pay for local equation/tape/endpoint/rank checks and stop after two distinct local-pass candidates. The independent phase SHALL reopen saved bytes without refill. Any local/independent disagreement SHALL block the registration.

#### Scenario: Independent proof contradicts a local pass

- **WHEN** reopened saved bytes fail an independent block obligation
- **THEN** the registration SHALL stop with the discrepancy recorded; it SHALL NOT discard that candidate and refill from an unregistered search.

### Requirement: Positive cheap-witness gate

Only an independently verified one- or two-CCX rank-reducing transition satisfying c0+block_CCX+post_block_rank<=C0, together with the five-prefix gate, SHALL admit a new sequential pilot. Results SHALL not imply a matched comparison between the grammars, an optimum representative, or a complete writer.

#### Scenario: One grammar is censored and another yields a proof

- **WHEN** a candidate has a complete independent block proof while another grammar's census is incomplete
- **THEN** the candidate MAY seed the registered pilot only if its prefix/rank bound fits C0 and all five prefix proofs pass, with the incomplete grammar still censored and complete-body cost still null.

#### Scenario: Correct component is unaffordable under fixed-prefix floors

- **WHEN** a valid two-CCX first block gives 13+2+93=108 but C0=107
- **THEN** the component SHALL remain verified but budget-ineligible and SHALL NOT open the pilot.

### Requirement: Current-support bounded continuation

The pilot SHALL refit each query on the actual transformed support, enforce the frozen cheaper-first grammar ladder and all beam/state/query/elimination/node/phase caps, and preserve the append-only prefix assumption. The 377-state cap SHALL count retained/stored distinct search states rather than every transient proposal; all transient work SHALL count toward query, elimination, time, event, memory and artifact caps. Literal-anchor negatives SHALL apply only to their bound supports.

#### Scenario: A later support differs from the diagnostic cut

- **WHEN** an accepted transition changes the endpoint support
- **THEN** the next state's literal and weight-two anchor search SHALL use the new support and SHALL NOT reuse the old literal-negative result as an exclusion.

### Requirement: Applicable canonical budget and full family proof

Canonical admission SHALL require verified actual-cut rank premises, restored boundaries, fixed wrappers, literal inverse and same-member paired visits. It SHALL enforce e0<=C0<=225, B0<=2*C0<=450, reuse the exact fixed prefixes, subtract ell_j for unbuilt later members, and require all five actual encoders summing to at most 585 and the exact rational family allowance. It SHALL verify serialized complete members and actual ten-visit composition with consumer handoffs.

#### Scenario: Completed pilot uses two CCX per payload reduction

- **WHEN** the retained label plus 94 such reductions costs 201 encoder CCX
- **THEN** the report SHALL label 24 as the surplus above the weaker decoder-only later floors, apply the possibly tighter fixed-prefix C0, and SHALL NOT infer complete-family affordability; the prefix gate can reject 201.

#### Scenario: Prefix budget is checked

- **WHEN** the paid prefix and exact remaining rank are combined
- **THEN** their sum SHALL be compared with the total member ceiling, with the prefix counted once and no unbuilt member assigned a measured floor cost.

### Requirement: Reproducible evidence, attribution and qualification

Every admitted circuit SHALL bind its actual gate tape, paid-event ledger, work/phase/proof scope, source and registration identities, circuit/method/software authors, adoption roles, versions and licensing. Component, encoder, portable, native, family, budget, source, portfolio and release qualifications SHALL remain separate. Optional completed-lane robustness SHALL use its own inputs and separately registered circuit.

#### Scenario: Correct component has no complete body or native receipt

- **WHEN** reporting that component
- **THEN** complete-body price and unsupported later qualifications SHALL remain unset or false, while the verified component evidence is retained with its precise scope.
