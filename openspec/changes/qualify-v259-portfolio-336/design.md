# Design for a paired 33.6 attempt

## Context

Base commit `69d0ce498bd915734df4b41e51e9a67a7b519da4`. The source investigation is *Routes to 33.6 after the Q36 carry experiment*, 13 December 2026. [Input lock](research-inputs.json) records the baseline evidence, local audit and 18 control hashes separately. Treat the hash of the audit ZIP as transport metadata. Verify individual records regardless of their packaging. Obtain missing large members independently. No notebook execution is required.

| Evidence | What it establishes | What remains open |
|---|---|---|
| [Original comparison](../../../docs/evidence/dqi-triple-fusion-20261212/development-comparison.json) and [confirmation](../../../docs/evidence/dqi-triple-fusion-20261212/confirmation-comparison.json) | Paired v245 prices with one value error per role | Prices on new draws |
| [Carry experiment](../../../docs/q36-carry-12-12-2026-23-37-34.md) and `sign-bound.json` | 13 cheaper rows, expensive restoration, restricted lower bound | Affordable reversible recovery |
| `assembly.json`, `component.json`, `cross.json` | v259 component passes, partial table mixtures fail | A cheaper coherent family |
| `relations.json`, `live-all.json`, `c44.json` | No direct live substitutions, failed fixed-table truncation | New product schedule or better fit |
| [Root probes](../../../docs/dqi-root-invariants-12-12-2026-22-56-16.md) and `dqi-replay.json` | Different failure signatures persist in the cheaper decoder | First loss and a deployable correction |

## Goals and non-goals

The target is an inclusive 33.6 in **each** fresh full local-metric role on one archive. Also report whether the historical DQI defects have been corrected, scoped to the tested inputs. A component result, estimate or public score cannot establish either decision. No private leaderboard prediction, fixture-conditioned circuit, change to official scoring, or unapproved cloud job is part of the experiment.

## Decisions

### 1. Register the comparison before searching

Implement `tools/v259_portfolio.py` with intake, screening, freeze, role execution and replay modes. Share small pure functions for coverage, prices and admission with tests. Keep `tools/dqi_triple_portfolio.py` and `tools/dqi_triple_compare.py` usable on legacy files. Their hard-coded companion hashes and legacy pilot predicates belong to that experiment.

Resolve the following identities under separate roots. Reject unexpected paths, duplicate keys, mismatched file bytes, source families or slot indices. Report missing local inputs by relative path. A missing optional comparator blocks only that lane.

- `repository` resolves against the base commit. Validate both complete requests, comparison files and registrations through the legacy checker. Distinguish its backend inventory hash from the canonical path-independent backend identity and contract hash.
- `audit` resolves against the prior audit directory. The manifest, family assembly and decoded table bind the original 15 ordered slots and NPZ. Verify all bytes against `comparison_control`. Reproduce the numerical receipt with the official evaluator.
- `comparison_control` names the archive-relative entries of the new **control**. A candidate manifest records changed slots and parent hashes separately. Never infer a new member hash from its catalog label.

Record authors, upstream credits, URLs, exact versions, license evidence, derivation and SHA-256 in every member record. Start from [Márcio Santos](https://www.kaggle.com/code/mos3santos/quantum-ai-vqcc-33-62344) for Q36, the retained triple build for Q900, [Sargis Khachatryan](https://www.kaggle.com/code/avazaku/gauge-prox-sign-copy-qrom) for the NPZ and [maoxin123](https://www.kaggle.com/code/maoxin123/qcc-33-632-3-220-ccx-chemistry-loader) for the loaders. [Vladislav Lavrentev](https://www.kaggle.com/code/lightningv08/bezout-schur-5-word-qrom) supplies the optional decoder. Exclude the inaccessible Q899 lead pending verifiable provenance, terms and bytes. Keep compiled imports distinct from generated members. Admit vendored source only under `third_party/` with license and hashes. Require source reconstruction where applicable before release.

### 2. Make price headroom observable

Use `cost_product_ceiling(baselines, 1) / Fraction("33.6") ** 3` and multiply the three verifier costs using the existing exact numeric conversion. Equality passes. Compare the product before formatting the score. Fail on missing, nonpositive or nonfinite values. For each role store its own inputs, observed and modeled failure counts, product, ceiling and headroom. Compute displayed scores through the existing aggregate function.

For a fixed Q36 width, 33 fine rotations, unchanged predicates and tolerance use, project `I' = I_role - 36 * net_equivalents`. Reprice the entire circuit for other changes. Use `C = Q * (T_fixed + T_forward + T_return) * lambda_eff` with measured charges. For DQI use declared width squared times mean executed Toffoli-like count times the official repetition factor at 102,400 shots and log2 delta −128. Sum the disjoint value and phase counters. Recompute the confidence bound for zero through three failures. Never replace one role's observations with the other role's.

| Development scenario | Projected score | Interpretation |
|---|---:|---|
| v259 chemistry, retained Q900 and Q36 | 33.57994040 | Rebased control |
| Three Q36 equivalents saved | 33.60006966 | Only about 1.97 mean DQI gates of headroom |
| Four Q36 equivalents saved | 33.60679015 | Preferred margin |
| Six charged gates to recover the sign | 33.60511 | 9.75 gross minus 6 |
| Two Q36 equivalents and five gates per ANGLE pass | 33.60207 | Mixed route |
| Public DQI at zero / one / two errors | 33.63236 / 33.58103 / 33.53759 | Sensitivity from inferred public mean |

With one error and fixed normalization, Q36 savings of 0, 1, 2 and 3 require respectively 12, 8, 4 and 0 fewer gates **per ANGLE pass**. Compute the smallest integer satisfying both product inequalities. Recalculate for unequal passes, changed width, rotation price, penalty or normalization. A DQI-only change at Q900 needs about 566 fewer mean gates after rebasing chemistry. The older 708 figure belongs to v245. Retain all these figures as regression cases with their stated assumptions.

### 3. Search Q36 first

Extend the proof and lowering boundaries of `tools/invsqrt_q36_carry_proof.py` and `tools/invsqrt_q36_carry_loan.py`. Identify the exact assembly and check lines 12,996 through 20,528 before using any offset. Keep the original 1,433.25 and the rejected 1,490.50 whole-member means as controls.

1. Replay all 3,133,452 legal values, including 1 through 63. Prove key and sign independence of earlier measurement outcomes and unchanged keys at the repayment cut. Index by q15 through q21, least significant first, then q30. Require a unique sign on 191 keys. Preserve the 65 unobserved keys as don't-cares for the sign fit only.
2. Reproduce degree-four rank 163 and the zero hits across 97,155 reduced-echelon five-dimensional subspaces. Reduce each product of five linear forms against the masked degree-four span. This excludes at most four products under that key model and three once-computed temporary products with quadratic output. A changed input basis or additional observable needs a new bound.
3. Encode a topologically ordered XOR–AND graph with affine factors over constants, keys and previous products, and affine output. Canonicalize factor order, avoid duplicate products where no recomputation is needed and retain explicit replay operations. Use XOR-aware SAT or counterexample-guided refinement. Check every solution on the full observed domain and add the first failing key. Block an infeasible schedule only for the rejected realization. Preserve solver versions, constraints, witness and proof or termination status.
4. Lower while tracking q22, q27 and q34, q35's measured sign and every live affine operand. Allow recycling or invertible in-place coordinates with explicit restoration. Preserve fresh classical identities beginning at b2142, all readers, the seven incoming phase masks and guard stack. Repay each temporary measurement on its live factors, including linear phase terms, and repay the original sign before the first retained q35 read. Include recomputation, controlled operations and cleanup in the Syed price.
5. If neither budget yields a useful standalone schedule, enumerate three-wire carry schedules without borrowing q35. Key states by row frontier, live carry identities, free slots and outstanding conditional signs. Charge every replay and discharge. Prune only equal semantic states with a dominated price. Preserve the high update. Do not assume q29 is clean at small inputs or a direct Q37 affine splice exists.

Use the same correctness gate for both routes. Check all 256 key assignments for internal cleanup and phase relative to the synthesized value. Compare the original sign on every reachable key. For every row compare all 131,072 data assignments, the eight original branch paths and all replacement branches with symbolic external masks. A schedule changing branch counts needs an explicit outcome correspondence or a branch-independent proof. Replay the whole legal domain at fixed-zero outcomes for restored input, clean scratch, fine predicates and 128-bit phase. Run native randomized panels and carry/phase mutations separately. A fixed transcript alone cannot discharge a measurement proof.

### 4. Synthesize only the chemistry shortfall

Reproduce shape (9, 127, 45), batch 5, seven-bit words, 15 loaders, 405 total qubits, 6,422 fixed and 3,220 charged gates per pass, normalization 46.862249670642115 and cost 244,110,613.38183853. PREPARE sets 287 temporary qubits. A smaller ANGLE scratch allocation alone saves no width. Keep both errors under the official 20 mHa tests and use the exact gap and normalization checks. The two residual margins are about 5 × 10⁻¹⁰ Ha. Use unrounded decoded values.

- Reconstruct sequential XOR transitions. Confirm 743 changed words in 20 one-body rows, unchanged 1,143 two-body rows and tree, and changed slots 0, 1, 5, 7 and 11. Replay 32 subsets against both NPZ files. Only the two controls and the old full table with new weights passed numerically.
- Reproduce all 3,220 independent full-endpoint products and 40 two-body-only relations across 713 participating sites with zero live target-excluded affine substitutions. Seed new schedules from relation supports. Search alternate product order and alternate address factors, tracking live inputs, output directions, target exclusion, classical guards, measured masks and subsequent observers. Charge low-address corrections and the inverse explicitly.
- Preserve both two-body endpoints exactly. Propagate each proposed transition through every later XOR, reconstruct all one-body rows, and refit one-body coefficients and offsets against the decoded table with physical two-body data frozen. Recheck both residuals, normalization and gap before ranking. Revalidate each retained slot on its new entry and exit words even when its bytes match. Require clean scratch, selection, phase and 128-qubit loader cap at all boundaries and full 78,016-shot component evaluation.
- Treat rank 44 as a separate contingency. The 31-sweep truncation reached 20.57225 mHa, above tolerance. The 12.99484 mHa relaxation supplies no feasible factorization. Require a distinct method and a new passing physical witness before any loader generation. Refit identity and one-body terms and reprice the entire shape. The modeled 81-gate gain assumes unchanged table and normalization. Do not add it to an unrelated loader estimate.

### 5. Isolate decoder failure separately

Run alongside Q36 once controls are pinned. Reuse `tools/dqi_restoration_replay.py`, `tools/dqi_root_invariants.py` and `tools/dqi_scan_polynomial.py`. Replay original inputs, masks, historical batches and passing controls. Verify that unmodified probes reproduce the serialized outcome. Compare syndrome, scratch, mask, raw phase and outcome readers individually. Distinguish input alignment from measurement-stream alignment when instruction streams differ.

| Case | Discriminating intervention | Required countercheck |
|---|---|---|
| Development, weight 30 | Trace the eight-site residue back to the first lost invariant | Recompute forward from valid live operands and undo the change |
| Confirmation, weight 30 | Locate selection of repeated padding `X(X²+X+3431)²` | Test distinct root-free factors in both banks and check original scale and inverse |
| Earlier weight 33 | Recover the distinct discrepancy pattern | Test against held-out amplitude and position perturbations |
| Weight 17 cases | Start from correct support and trace the first wrong inverse update | Replay from the same forward state across multiple measurement outcomes |

Intervene at one boundary at a time. Require both polynomial remainders to vanish before changing padding, factors disjoint from the finish modulus, a coherent retained predicate, and restoration before uncomputing it. Include the zero position's separate block. Keep forced diagnostics outside production. Recheck passing controls, invalid/rejected inputs, mask perturbations, phase-sensitive seeds, weights 0–35, poles and all registered historical batches. Report a partial repair by failure class.

Benchmark the public Q900 separately. Its matched mean reductions of 29.85986 and 28.49146 do not fix the four failures. Its 132,045,839 instructions versus 69,730,976 require runtime and memory measurements. A combined transformation must be emitted and measured as a whole. Admit Q899 only after every rank-900 cut and restoration fits the declaration. The local field-3 saving alone leaves Q900. The projected 136.56 extra gates at Q899 assumes one error and unchanged companions.

### 6. Select once, freeze once, verify twice

Use the [experiment policy](experiment-policy.md) for budgets and tie-breaking. Retain complete ablations for each component and measured combination. Mark historical failures explicitly even if the score clears the target. A negative screen ends with diagnostics and no reservation.

For a winner, bind source and dependency versions, two independent builds of generated members, independent hash checks for retained bytes, all 18 entries, complete deterministic ZIP digest, profile, contract, backend, coverage, target and the two role reservations. Validate the inventory before reserving salts. Use a fresh extraction for each role and `verify_candidate` with `candidate-v1`. Require full coverage and independently replay the requests through `review_verification_request` and `has_full_hybrid_coverage`. Recompute both exact decisions. Preserve raw failed attempts. No role substitution, reselection or rounding up.

## Risks and rollback

If a pin drifts, a proof is incomplete, a numerical margin disappears or runtime exceeds the registered limit, quarantine the affected result and retain its evidence. An unresolved DQI issue leaves the retained comparator available with its historical warning. Keep immutable evidence directories and the prior archive as the fallback. Do not update any released pointer automatically. Publish limitations and source credits even when the screen stops early.
