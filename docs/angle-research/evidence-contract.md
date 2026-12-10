# Shared ANGLE research evidence contract

Status: proposed implementation contract, 10 December 2026. This document defines the interfaces to implement; it is not an experiment receipt. Read the [source audit](source-audit.md), [execution guide](execution-guide.md) and each change's requirements together.

## 1. Identity and authority

The reviewed baseline is Execotryx/quantum commit f44a665641ca8962cac0b7382ee0900d1b82e3ce on codex/invsqrt-chemistry. The registration named angle-research-v1 is proposed. It must reference the unchanged optimization-v2 registration and its verified digest, then separately bind actual execution inputs.

Maintain two inventories:

- reviewed_baseline: historical commit, contract, source lock, original table, original evidence and companion observations used to derive this plan;
- execution_inputs: generator revision, actual source hashes, environment and dependency locks, official assets, chosen control/candidate table, requested stage and registered limits.

A later implementation commit is expected. Do not require its HEAD to equal the historical review commit. Review relevant drift, record it, and regenerate affected evidence. Conversely, an unchanged branch name alone does not establish input identity. Deliberately admitted dirty source needs a complete source digest and must meet existing source qualification rules before promotion.

Use the repository's existing trusted registration and archive utilities. Verify an inventory against its established trust anchor; never let a substituted manifest certify itself. Reject duplicate JSON keys, unsupported schema versions, unexpected path escapes, incompatible layouts, missing required hashes and unbound runtime assets. Preserve existing source-license and nonredistribution rules.

The package's source-inventory.json is an audit inventory for this specification. It is not a new official runtime trust anchor.

## 2. Stage-specific prerequisites

| Requested stage | Required evidence or assets | What it can establish |
|---|---|---|
| portable | Source/contract inspection and deterministic reduced fixtures | Implementation behavior or mathematical construction on explicitly synthetic data |
| table | Exact registered real NPZ, ordered tree, words, physical/folded mapping | Actual-table algebra and recomputed table-specific certificates |
| decoded | Table inventory plus pinned official decoder, references and fixed shifts | Actual numerical acceptance and transformation comparison |
| native fragment | Pinned Linux native backend/configuration, complete fragment boundary and branch proof | That fragment under its named context and coverage |
| native slot | Complete router, emitted encoding, writer, inverse encoding and restored selection | One complete same-program paired-endpoint slot |
| native family | Every member, matched NPZ and full official address-shot schedule | Complete native family correctness and measured resources |
| source qualification | Existing lineage rules and two independent matching source builds | Eligible component artifacts, subject to existing benchmark qualification |
| release | Existing complete metric and independent confirmation protocols | Only the exact registered portfolio and role observations |

These are capabilities with explicit prerequisites, not a promise that every lane runs every row. A router fixture does not need a chemistry decoder. An unchanged chemistry receipt may be inherited only under existing exact-identity rules. The external ThemBones core is required only for a lane that actually uses it.

Missing assets block the affected stage. Finish independent portable work, retain its evidence, and list the exact absent prerequisites. A skipped native test is neither a failure of the mathematics nor a native pass. Portable progress does not close a parent native gate.

## 3. Shared physical and endpoint contract

For the recorded B128 layout, derive and check N=76, shape=(18,128,23), brot=7, J=15, five slots, 105 named word bits and 12 physical selection bits. There are 2,380 physical legal inputs and 1,228 distinct compact rows. The compact domain is an internal representation. Legal zero-weight padding addresses remain part of the official domain.

For slot k, the same serialized circuit C_k must satisfy both legal endpoint mappings, with required phase and clean scratch:

~~~text
C_k(a, W_(k-1)(a), 0) = (a, W_k(a), 0)
C_k(a, W_k(a), 0)     = (a, W_(k-1)(a), 0)
W_-1(a) = 0
~~~

The return traversal uses the same member programs in reverse family order. A separately generated inverse is not a substitute. Inspect the pinned official recovery source before native admission; the project loader fixture and endpoint tools corroborate this convention. An arbitrary-target XOR test is stronger than the mandatory endpoint contract and must be labeled accordingly.

Words are unsigned little-endian integers. The angle in radians is pi*word/2^(brot-1). Derive register names, ordered Givens-tree conventions, header behavior, partial packet handling and invalid-input obligations from the pinned contract. Do not assume unused binary inputs are official legal inputs or omit legal padded ones.

Every frame or writer exports a physical wire map, live-variable ownership and clean-wire leases. A lease records the physical wire, interval, original value or zero proof, any classical observers, and its restoration obligation. The proposed endpoint_frames.py interface is first owned by reuse-angle-router-workspace; later encodings extend that interface. A table transform or virtual allocator does not establish that physical encoding gates exist.

Every serialized member declares at most 128 qubits. Full chemistry Q_total follows the official maximum-temporary-workspace formula and may exceed 128. Saving one local wire only changes Q_total if the relevant maximum changes.

## 4. Measurement, phase and proof scope

For each measured product, retain its original factor functions, outcome readers, guard expression, live physical operands and matching phase correction. Measuring c=ab in the X basis produces an outcome-dependent factor (-1)^(mab); repayment must use the original factors or a proved equivalent expression at that point.

A sufficient local branch certificate on legal support is K_m Pi = c_m V Pi, where c_m is independent of the input and the squared magnitudes sum to one. This is one permitted proof method, not a requirement to construct an exponentially large global matrix. Symbolic gadget proofs and complete small-window checks can establish composition assumptions; pinned native tests check lowering and register/guard behavior.

Boolean replay checks values. It cannot alone certify measurement guards, branch probabilities, relative phase or coherent clean workspace. Native sampled verification has its own declared coverage and also is not a universal proof over all possible quantum branches.

## 5. Receipt fields and canonical statuses

Implement a small typed adapter around existing records. The following field groups are normative; exact JSON nesting may follow repository conventions if the semantics and validation remain explicit.

| Group | Required contents |
|---|---|
| Identity | schema_version, receipt_id, change_id, registration identity/digest, reviewed baseline, actual source revision/digest, run_id, attempt_id |
| Inputs | Exact control and candidate hashes, NPZ/word/tree/mapping identities, official/runtime/lock identities, inherited receipt references |
| Scope | Requested stage, slot/window/table model, legal support, both endpoint directions, protected observers and measurement proof scope |
| Execution | Actual command, working directory, environment identity, seeds/salts with roles, start/end timestamps, limits and observed resource use |
| Result | implementation_status, outcome, diagnostic_code, evidence_level, evidence_claims, blockers, counterexamples or proof references |
| Resources | Actual declared width and complete charge when measured, original numeric representations, whole-task model inputs, bound identity and assumptions |
| Qualification | Decoded metrics/slack, source eligibility, exact threshold/reserve flags, required promotion-gate results and reason |
| Attachments | Raw stdout/stderr, solver proof/counterexamples, array/member inventories and hashes, linked prior attempts |

implementation_status is planned, in_progress or complete. It describes the implementation task, not whether an experiment succeeded.

outcome is one of:

- planned: registered but not started;
- running: a live or recoverable attempt, never a final pass;
- blocked: a required asset, identity, environment or inherited prerequisite is unavailable;
- rejected: a counterexample, numerical/resource failure or checked scoped exclusion rules out this candidate or registered grammar;
- budget_limited: a time, memory, node, candidate or refinement cap prevented completion of the requested search;
- completed: the requested operation completed and its detailed evidence is recorded.

Use diagnostic_code for narrower meanings, such as verified_window, unsat_scoped, rejected_semantics, rejected_resources, missing_padded_npz or no_candidate_in_exhausted_finite_search. If a finite restricted enumeration finishes without a witness, record its scope; it cannot establish a broader exclusion. A timeout is budget_limited, never unsat_scoped.

evidence_level is one of none, portable_algebra, decoded_pass, native_fragment_pass, native_slot_pass, native_family_pass, source_qualified or release_verified. These labels are not a total order. For example, a native router fragment need not imply decoded chemistry. evidence_claims and their hash-bound dependencies determine exactly what is established. A check-receipt --require-level operation must validate that level's actual prerequisites, not compare enum positions.

An actual-table algebra pass uses portable_algebra plus scope.data_kind=registered_table and its exact table hash. Synthetic fixtures use scope.data_kind=synthetic. Neither may be silently substituted for the other. A highest evidence label never erases a subsequent rejection or blockage.

promotion_eligible is derived from validated evidence and a named gate policy. It is not caller-set authority. completed with evidence_level=portable_algebra is useful research and not release eligibility.

For newly introduced runner commands only:

| Exit code | Meaning |
|---:|---|
| 0 | Requested operation completed and wrote a valid receipt; this can include a properly recorded negative research outcome |
| 2 | Invalid command, registration, schema or input identity |
| 3 | Requested stage blocked by an unavailable prerequisite |
| 4 | Unexpected execution error; preserve raw logs and any partial attempt record |
| 5 | Explicitly requested evidence/promotion gate not satisfied |

Preserve all existing CLI exit conventions. Adapters translate their meaning into the new receipt without changing historical behavior. Process success must never be treated as candidate qualification.

## 6. Numeric and lower-bound discipline

Use tools/degree35_budget.py and src/qcompile/portfolio.py as authoritative implementations. Preserve receipt_cost's Fraction(value) behavior for the original JSON numeric type, including existing float-to-Fraction behavior. Do not rewrite all costs through their decimal display strings, round a failure into acceptance or floor a fractional measured charge.

Every lower bound identifies the table hash, endpoint frame, variable order, basis, cache counts, router cost, lifetime/phase model and proof or rank source. A changed table, nonlinear representation or different scheduling class requires recomputation or a valid transfer proof.

The padding result of 1,300 and the seven-cache result of 1,180 are lower bounds under stated assumptions. They are never emitted family costs. The 359 complete-slot /343 writer cutoff applies only when the four unfinished slots retain their original 236-per-slot model and the held allowance is 1,303.

For the existing portfolio-v5 gate, exact component product <=K establishes the threshold; product <=19K/20 establishes the five-percent cost-product reserve. Keep source eligibility and both complete metric roles separate. Existing task 5.3 controls a threshold-only development-risk disposition; respect current session authorization instead of adding or repeating an approval.

Chemistry residual thresholds are inclusive <=0.020 Ha. Lambda and gap floors are strict >49 and >3.914898 Ha, with the remaining domain/positive-cost conditions in the pinned contract. Record the evaluator's raw values and slack. The review's tiny margins are arithmetic observations, not probabilities.

## 7. Persistence, retries and task completion

Write a new immutable run directory and an atomic final receipt. Refuse accidental overwrite. An interrupted attempt can have a linked continuation with a fresh attempt identity and preserved inputs. An infrastructure-only retry retains candidate bytes, development salt and the original failure; changed bytes create a new candidate. Reusing an attempt is not an independent confirmation or rebuild.

Mark an implementation task complete only after its stated tests/evidence exist. Mark an actual-asset or native execution task complete only after it ran. A valid negative experiment may complete a search task, while its candidate promotion and release tasks remain open. Record exact blocked task numbers and the next executable step. Do not archive an incomplete change or rewrite existing parent checkmarks merely because these specifications validate.
