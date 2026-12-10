# Design: a common evidence contract for ANGLE experiments

## Context

Research base: f44a665641ca8962cac0b7382ee0900d1b82e3ce on codex/invsqrt-chemistry. See docs/angle-research/source-audit.md and the machine-readable source inventory. The current table is B128 with shape (18,128,23), 76 orbitals, 75 Givens columns, seven-bit words, J=15 and five slots. There are 2,380 physical addresses and 1,228 distinct compact rows. The compact prefix is an internal representation; official coverage remains physical.

The existing optimization-v2 verifier distinguishes portable inventory checks from native asset checks. Reuse that behavior and its trust anchor. The current workspace lacks the padded NPZ and supplied native backend. A stored pin supplies an identity, not proof that the file is available.

## Goals / Non-Goals

Provide one boundary contract and result vocabulary for all eight changes. Preserve existing scalar cost semantics, source eligibility, paired release gates and historical receipts. Avoid a second official evaluator, a replacement scoring implementation or a new generic workflow framework.

Portable fixture work can proceed after its own source and schema checks. It does not close an existing native or parent G0 task. A real-table run additionally requires the exact source table; decoded verification requires the official evaluator; native emission and simulation require the pinned native environment.

## Decisions

### Reuse existing trust and separate historical from execution identities

Add an independently hash-bound angle-research-v1 registration referencing optimization-v2 by its unchanged digest. The registration SHALL have separate reviewed_baseline and execution_inputs inventories. The former identifies original evidence at the reviewed commit; the latter records the actual generator revision, dirty-source digest if deliberately admitted, environment and candidate controls for this run. After an implementation commit, execution HEAD must not be required to equal the historical review base.

Resolve cost observations through verify_current_freeze and receipt_cost. Preserve Fraction(value) behavior for the original JSON numeric type; do not convert every float through its printed decimal string. The review's decimal examples are explanatory fixtures.

Mandatory native inputs include the official metric, verifier helpers, PREPARE model, backend binary and backend configuration with their original hashes. The external ThemBones core is required only for lanes actually using it. It is not a dependency of pure algebra or an independent synthesis implementation. Follow existing source license and provenance rules.

Canonicalize paths using current helpers. Reject missing identities, duplicate keys, unexpected schema versions, untrusted manifest substitution and unintended path escape. Never make a registration its own unverified trust anchor.

### Bind the actual endpoint relation

For every slot k, the same circuit bytes must implement both legal endpoint mappings with clean scratch and the required phase:

C_k(a,W_(k-1)(a),0) = (a,W_k(a),0)
C_k(a,W_k(a),0) = (a,W_(k-1)(a),0).

W_-1 is zero. At each visit preserve selection, correct words and clean temporary wires. Re-read the pinned official recover_words_from_circuits source before native admission; the project fixture and endpoint tools corroborate the same-program convention. A generic arbitrary-target XOR fixture is stronger than the endpoint contract and must not automatically reject a legitimate specialized candidate. A separate forward circuit and its adjoint do not satisfy the paired-program requirement.

Names, endian order and word units come from contracts/contract.json and the official register layout. Record raw selection, compact selection, retained raw-child bit, borrow flag, word and scratch maps. Handle the partial header and any padded final words using the declared layout, not assumed zero defaults.

For measured cleanup, require original factor functions, outcome readers, guard expressions and exact phase repayment. A sufficient local branch certificate on legal support is K_m Pi = c_m V Pi with input-independent c_m and sum |c_m|^2=1. Use a tractable symbolic/gadget proof where possible plus native checks of lowering. Record the proof scope; whole-domain Boolean agreement alone is not quantum phase evidence.

### Result and receipt shape

Implement the shared fields in docs/angle-research/evidence-contract.md. Prefer a small typed dataclass/JSON adapter around existing receipts. Include registration and control hashes, source revision, exact artifact identities, stage, outcome, evidence level, candidate table identity, cost semantics, raw logs, resource limits, limit reason and blocked prerequisites.

Write receipts atomically into a new run directory. Refuse an existing output directory unless a separately documented, hash-checked resume operation is explicitly selected. Interrupted execution may append a new continuation record; it must not rewrite prior outcomes or relabel historical development salts.

Keep implementation completion separate from experimental outcome. A completed command with a rejected candidate is a legitimate research result, not promotion.

### Stage and resource admission

Pure fixture -> real-table algebra -> decoded pass -> native fragment -> native slot -> native family -> independent source builds -> existing paired portfolio verification.

Not every lane needs every stage: the router does not change chemistry, and a cost-frontier replay needs no native assets. Each receipt names the precise prerequisites it used. A stage may inherit unchanged evidence only through exact hashes and existing allowed lineage.

Before a search starts, freeze candidate count, solver timeout, memory cap, thread count and output budget. Defaults are documented proposals in each lane. A cap produces budget_limited; an exact exhausted grammar can produce rejected with a proof. Missing external files produce blocked. Never treat a skipped test as a pass.

Use declared serialized width <=128 per member. Model full chemistry width with the official maximum-temporary-workspace expression, which can exceed128. Price actual forward and reverse charges independently when measurement dependent.

## Proposed interfaces

These interfaces do not yet exist:

- AngleExperimentRegistration: immutable input inventory, scope, limits and companion observation IDs.
- EndpointContract: layout plus both endpoint tables and protected observers.
- ResearchReceipt: result fields, raw-output references and evidence level.
- check_prerequisites(stage): returns verified inventory and missing prerequisites.
- tools/chem_angle_research.py preflight --registration PATH --stage portable|table|decoded|native --output NEW_DIR.
- tools/chem_angle_research.py check-receipt PATH --require-level LEVEL.

Use the current repository CLI/plugin mechanism if these commands become user-facing. Keep plugin catalog and CLI synchronized as required by AGENTS.md; do not add a second background job controller.

## Tests and verification

Mutation fixtures cover wrong table hash, wrong branch/source identity, missing native asset, wrong measurement guard, changed register map, stale lower-bound table, altered companion identity and premature promotion. Check that portable fixtures can finish with explicit native blockers. Check that a valid rejection receipt cannot become native_family_pass through exit-code interpretation.

Reproduce the exact existing budget using optimization-v2. Confirm that read-only replay leaves all original input and evidence hashes unchanged. Use reduced paired-endpoint fixtures with a deliberately broken reverse mapping and a deliberately broken phase correction.

## Risks / Trade-offs

- A large common schema can duplicate existing records -> store references and adapters, not copied scientific results.
- Source drift can invalidate a prediction -> compare relevant diffs, register the new lineage and regenerate affected bounds.
- Missing runtime assets can stall native work -> finish portable implementation and retain a specific acquisition blocker.
- Stronger local tests can accidentally narrow the official contract -> label generic XOR tests separately from mandatory legal endpoints.

## Migration Plan

Add the adapter and registration without changing old formats. Introduce it first in one portable lane, validate failure semantics, then reuse it in the remaining lanes. Integration and parent-task mappings are in docs/angle-research/integration.md. A research completion does not close a release task.
