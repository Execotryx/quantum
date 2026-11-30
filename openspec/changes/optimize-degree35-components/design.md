# Design: measured component optimization toward score 35

## 1. Baseline, scope and non-goals

Pinned development base: [`7028d879d9bc9f54e94b101e364f2b1030f6f4be`](https://github.com/Execotryx/quantum/commit/7028d879d9bc9f54e94b101e364f2b1030f6f4be), branch `codex/invsqrt-chemistry`. Parent of foundation tranche: `d90ca4038482137926dd3906de879a2bef0e4bc5`. The inspected branch HEAD matches the foundation report. Recheck before implementation.

| Evidence class | Invsqrt | Chemistry | DQI | Aggregate |
|---|---:|---:|---:|---:|
| v227 component projection | 60,639.92 (Q37) | 249,036,492.05 (Q405; T13,108) | 305,778,717,495.14 (Q900; pooled estimate) | 33.28695 |
| Complete public cloud comparison | Use registered role costs, not the v227 mix | Same | Same | 33.20483975 |
| Independently rebuilt hybrid | Use its own registered costs | Same | Same | 26.78302388 / 26.78303192 |

Do not present the first two rows as an own-source certified release. Public v227 members are controls only until their source, license, independent build receipts and actual prices are established. Reproduce the exact historical controls independently; do not infer missing cost fields from rounded aggregate scores. The source-built control Q39 inverse square root is approximately 61,696; it is not the selected Q37 public member. DQI Tony Li stage receipts are not the v227 Loose Goose stage profile.

Non-goals: no changes to official metric/verifier/backend, no relaxation of legal input domains or numerical constraints, no hidden postselection, no supplied quotient tape represented as complete decoding, no output-only public circuit copying, no re-running disproven local rewrites on unchanged bytes, no submission or cloud provisioning without the required authorization. Preserve `portfolio-v4` strict above-35 and `portfolio-v5` inclusive 35 semantics. Follow AGENTS.md, CLAUDE.md, source license policy and cloud preview rules. Native negative evidence is a legitimate development outcome, not a release success.

## 2. Dependency graph and execution control

```text
A0 preflight / source assets
  -> A1 freeze + A2 exact budgets + A3 OpenSpec coordination
  -> G0 foundations accepted
       -> B1 control replay -> B2 finite-width search -> B3 emitter -> B4 native
       -> C1 control and cost model -> C2 fixed shape -> C3 loader -> C4 optional shape
       -> D1 selected source acquisition/build -> D2 matched profile -> D3 rewrite
                                                -> D4 optional bespoke architecture
  -> E1 candidate ledger and coherent joint pricing
  -> E2 two independent source rebuilds and archive preflight
  -> E3 full official metric + fresh independent confirmation
  -> E4 release only if both roles meet 35
```

B, C and D may run independently after G0, but each uses its own immutable experiment registration and output directory. Parallel lanes must not share temporary KMX files, output names or salts. A source acquisition or native tooling blocker in one lane does not stop the others. Maintain a ledger for each lane: `planned`, `running`, `blocked`, `rejected`, `numerical_pass`, `native_pass`, `source_qualified`, `release_verified`; only claim the highest stage actually evidenced. Track task implementation completion separately from experiment outcome. Do not mark an unexecuted native test complete. Use atomic receipt writes; preserve failed artifacts and raw logs; never silently replace a run. Recompute the portfolio frontier after each measured result. If no lane meets its cost gate, close with a blocked/rejected development record; E2–E4 remain incomplete.

All caps, seed sets, tolerances and search sizes below are proposed engineering defaults, not official rules or previously observed performance. Record any deviations as a new preregistered lane before execution. Use seeds 61309 (existing precision control), 37109 (existing return control), 36071/36073 (existing DQI historical panels, only development), and proposed search seeds 35101–35104 for B/C, 35201/35203 for D, with a separate confirmation salt reserved only after candidate freeze. Never tune against official confirmation draws. Set a per-lane evaluation budget and resource cap in the registration, and stop at either. Start with one compute worker per large chemistry QR/optimization job, BLAS thread count recorded; do not assume Cloud Shell has unlimited RAM, disk, wall time or quota.

## 3. Stage A — foundations and budget

### A1. Harden the existing freeze rather than create a separate scoring implementation

Existing `tools/degree35_budget.py::verify_freeze` checks declared files but does not require the complete inventory or ensure that `controls_registration` is one of its pinned inputs. Existing manifest: `docs/evidence/aggregate36-20261126/degree35-plan-freeze.json`. Preserve its original bytes and historical behavior where required. Introduce a versioned *development* manifest (proposed `degree35-optimization-freeze-v1.json`), independent of the release schema. Retain the old manifest as an explicitly hash-bound historical input. Include every existing pinned entry plus the foundation receipts, selected v227 factorization and DQI source identity, actual source/build assets once legally acquired, the old DQI profile and return skeleton control, numerical model receipts and tools, environment lock, and any newly used official modules. External/binary assets not tracked in Git receive a separately hash-pinned acquisition inventory; fail closed if missing. The manifest's expected parent for this tranche is the pinned 7028d87 SHA, not the d90ca40 historical parent. Require an exact schema version, mandatory path set, positive complete baseline values and a known control-registration digest. Canonicalize paths and verify they remain below repository root (including symlinks); reject absolute paths, `..`, malformed digests, duplicate JSON keys, mismatched source paths or missing files. Do not rely on a caller-supplied manifest alone to declare its own trust anchor: bind the new registration hash to the run protocol and immutable commit. Validate required lock/contract/backend/metric entries independently, using `qcompile.io` and existing official checks. Record actual execution HEAD separately; do not require it equal parent after code is added. Explicitly allow legacy replay only as historical scope. Add tests for each mutation, including omitted manifest entry, substituted registration, lock/freeze mismatch, invalid baseline, and unchanged legacy receipt verification.

### A2. Extend exact score budgeting

Let reference costs be 2,076,774.233715282, 3,355,599,588.3155375 and 24,439,461,432,712.35 for inverse square root, chemistry, DQI. Source of truth is the pinned baseline registration, not these printed decimals. Preserve the existing Fraction semantics (`Fraction` of stored binary64 values); use `cost_product_ceiling` rather than introduce a decimal rounding mismatch. If baseline inputs are ever changed, reconcile against the unchanged verifier and explicitly version them. For target 35:

```
K = product(reference_costs) / 35**3 ≈ 3.9723446102471964e24
K_dev = Fraction(19,20) * K
cost_cap[i] = K / product(other_two_costs)
score = 35 * (K / product(candidate_costs))**(1/3)
```

The 5% cost-product margin corresponds to a projected score of about 35.604, not 35.05 or a 5% score gain. Exact inclusive acceptance remains `product <= K` for each full role; `K_dev` is only a conservative development promotion target. Compute inclusive and margin caps for all three components, costs with evidence class, control IDs, remaining fractional headroom and projected score. Preserve current CLI flags and add an optional proposed `--margin` (default 1/20), `--shots` (default 102400, validated) and a versioned registration selector. Distinguish estimated mean gate allowance from the exact component price. For DQI `R=ln(2)/[-ln(1/2+2 sqrt(epsilon_upper))]`, `C=R Q² mean_T`, use existing `cp_upper` and `repetition`. Reject nonfinite or invalid inputs, `epsilon_upper>=1/16`, noninteger shot/failure/width; don't price missing DQI with width belonging to a different circuit. Validate component keys even on the exact helper path; do not loosen legacy tier behavior. Add exact equality, one rational unit above/below, strict vs inclusive, failure-dependent allowance and invalid input tests.

| Invsqrt | Chemistry | Max DQI for 35 | Max DQI for 5% headroom | Score at unchanged v227 DQI |
|---:|---:|---:|---:|---:|
| 56,000 | 230M | 308.411849B | 292.991256B | 35.10018 |
| 56,500 | 230M | 305.682540B | 290.398413B | 34.99633 |
| 58,000 | 230M | 297.776957B | 282.888109B | 34.69200 |
| 56,000 | 249.036492M | 284.836670B | 270.594837B | 34.18201 |

With chemistry 230M and DQI 305.778717495B, inverse square root must be at most 56,482.23. Do not use 56,500 as a score-35 target with those companions. The 56k/230M/292.991B combination is the initial **joint development target**, not a claim that those components can be built. At Q900 and 102400 zero-failure shots, R=1.1912604648115832; the 292.991B cap permits approximately 303.6k mean charged DQI gates. A positive failure count tightens that cap. At the original v227 companions a single component would need approximately 13.9763% price reduction; recalculate with measured source costs. Maintain a Pareto frontier, not a mandatory three-way quota. At equal relative cost reduction, the score multiplier is the same for any component.

### A3. Coordination and G0

Apply `integration.md`; retain existing release spec. Run focused and full non-official tests with locked dependencies; run Pyright on changed modules and strict OpenSpec validation for both changes. Fix fixtures explicitly; never skip failing relevant tests. Record command, exit code, output, source revision and tool versions. No science lane may start before G0 unless it is read-only asset acquisition or inspection.

Existing commands (assets must be resolved from pinned inventory):

```bash
uv run --locked python -m tools.degree35_budget --invsqrt 56000 --dfthcsos 230000000 --width 900
uv run --locked python -m tools.degree35_budget --invsqrt 58000 --dfthcsos 230000000 --width 900 --failures 8
uv run --locked pytest -q tests/test_degree35_plan.py tests/test_chem_projector_merge.py
```

## 4. Stage B — inverse-square-root native correction

### B1. Reproduce the actual checkpoint contract

Reuse `src/qcompile/invsqrt/checkpoint_model.py`, `fixed.py`, `direct_screen.py`, `costmodel.py`, `scratch.py`, `rounded_product.py`, `signed_row.py`, `unlookup.py`; inspect actual interfaces before extending. Use existing tools `invsqrt_checkpoint_replay.py`, `invsqrt_checkpoint_joint.py`, `invsqrt_checkpoint_precision.py`, `invsqrt_checkpoint_return.py`. The 39-wire incumbent divider cut is line 5856, suffix begins after 18900; bridge `X q28`, removed prefix rotation line 177 in the zero-phase skeleton. Reproduce prefix and suffix with original native and simulator evidence. Eight clean wires at the checkpoint are not automatically available at later cuts: build an interval/liveness map including all classical bits and measurement outcomes. The saved weighted-word model reads root `(22,15..21)` XOR 1, scale `(23,24,34,35)`, 13-bit remainder `(2..14)` truncated to 10 bits, word `(28,27,26,25,0..14)` XOR 1 minus 1. Coefficients are signed 44-bit words, fraction 40; products round negative half ties toward positive infinity, not the default nearest-even `Format`. Keep phase64 wrap explicit. Verify remainder/word correlation from actual checkpoint states, not hypothetical independent ranges. Prove intermediate integer ranges or use a big-integer oracle for adversarial cases; NumPy int64 overflow is not an allowed rounding mode.

Replay the saved weighted-word result exactly: 3,133,452 legal inputs, zero fails, worst x 1,411,872, worst fraction 0.8513628828833051, minimum margin 137,540,132 phase64 units. Reproduce staged-precision and rounded direct division using their original drivers and compare to their own archived receipts (do not hardcode a guessed number). If a driver needs an unavailable asset, preserve the original receipt as historical only and record blocker. Before selection, compare models on same legal set and phase convention. Validate zero and randomized measurement replay, including removed quarter-turn and any classical guard inputs consumed by suffix. Source phase simulator is not full official verifier. Use original control first in every lane.

### B2. Resource-constrained model search (proposed tools and interfaces)

Propose `src/qcompile/invsqrt/checkpoint_search.py` and `tools/invsqrt_checkpoint_search.py` rather than duplicating the saved replay. Model interface: immutable `CheckpointConfig` (format for each coefficient/product, basis sharing/segment count, remainder width, signed rounding, phase construction, width budget, seed, control hashes), `evaluate_phase64(states)`, `interval_bounds()`, `estimate_schedule()` returning component charge breakdown and live scratch high water. Persist coefficient tables as deterministic JSON with SHA-256, not a pickle. Group across root address using piecewise/low-rank bases: constant table plus shared linear/quadratic slopes; alternatively affine root parameter and shared curvature; try a shared reciprocal recurrence only if estimated loading + routing beats previous probes. A numeric low-rank factorization is not automatically cheaper: charge materialization, controlled operations and inverse.

Suggested bounded search (not a full Cartesian grid):

| Round | Variables | Budget / selection |
|---|---|---|
| B2a controls | Original weighted word; staged precision; rounded division | 3 controls, no refit |
| B2b table sharing | 32/64/128/256 root segments; shared curvature strides 2/4/8; exact table fallback | At most 48 deterministic configs, use measured candidate profiles to choose |
| B2c width/precision | remainder 8/9/10/11/13; coefficient frac 24/28/30/32/36/40; phase slice 24/28/32/36 where legal | At most 64 variants from best 8 structural configs |
| B2d loading schedule | stream groups; signed digit; factorized/shared table; phase accumulation | At most 12 schedule prototypes from top 6 exact passes |

Use a deterministic training subset of up to 200k points for fitting (historical seed 61309); include endpoints, all root/scale transitions, worst historical point, rounding ties and legal extreme inputs; never substitute training accuracy for the exhaustive oracle. Freeze each candidate before evaluating full domain. Reproduce exact integer rounding at every product, coefficient selection and exponent alignment. Rank by predicted complete cost only after numerical feasibility. Zero legal failures mandatory; preferred numeric fraction <=0.90, engineering screen <=0.95 (new defaults). If margin gets tighter, recalculate rotation synthesis charge; cannot inherit old margin. Test Python arbitrary precision vs vectorized evaluation on extremes and randomized data; exact full-domain equivalence on selected configurations. Do not repeat the already failed 107-wire arithmetic-only slice, 37-wire 128-rotation reciprocal, 39-wire 3528-gate streaming or Q49 1740-gate divider without a quantitatively different schedule.

### B3. Native prototype and cost gate

Propose `src/qcompile/invsqrt/checkpoint_emit.py` with explicit `emit_correction(config, allocator, phase_sink)` returning native builder operations and manifest of wire leases, classical bits, rotation parameters and exact inverse/measurement repay obligations. Reuse existing native builder and serialization from repository (discover actual API, do not invent a second KMX parser). Integrate through proposed `tools/invsqrt_checkpoint_emit.py`. Use frozen prefix/return from `invsqrt_checkpoint_return.py`; validate bridge identity and phase baseline for the **new** correction. Candidate must implement the entire phase function, not merely a coefficient lookup. Construct with clean scratch: load/shared address computation -> signed product/round -> accumulate or phase-kick -> erase scratch/recompute/measurement cleanup -> original suffix. If borrowing dirty data, prove restoration for all legal states and outcomes. Compare one reversible schedule that materializes product chunks and one streaming phase schedule; use local truth-table/bitwise proofs before building whole circuit. A fragment may reject an architecture if its charged lower bound already exceeds the complete ceiling; otherwise it only advances as a fragment.

Full-cost formula with pinned `rotation_price`:

```
C_inv = Q * (mean_Toffoli_like + direct_T/4 + sum(rotation_T_charges)/4)
allowance_correction = C_target/Q - measured_prefix_return - direct_T/4 - rotation_charge/4
```

Here the last term denotes total rotation T-equivalents divided by four; avoid double charging. Use exact margin in turns from the candidate's phase64 scan; use official rounding/aggregation for qualification. Measured prefix + return is 627.25 mean Toffoli-like gates at Q39. At historical margin and 10 fine rotations, charge ≈67.34 equivalents, so remaining correction budget for 56k is ≈741.31 at Q39 or ≈671.26 at Q41, assuming no additional direct T and unchanged return. Engineering screen ≈500 correction/cleanup equivalents; Q39 preferred, Q41 exploratory, wider only with demonstrated complete cost under allocation. Target complete cost <=56k preferred, <=58k conditional on companions. Also accept a genuinely cheaper source-qualified candidate for the Pareto frontier even if it misses the aspirational target; record it as incremental, not joint success. Compare with Q39 source control and Q37 public control separately. Use the actual declared Q, not peak allocator occupancy. Include all phases, table load/unload, correction, return, rotations, classical guards and backend pricing.

Prototype cap: at most 6 complete native emissions, advance at most 2 to full native development panel. If all exceed cost or no passing model exists, produce the best complete price, bottleneck breakdown and rejected schedules; no unbounded precision sweep. Prefer a different decomposition or move compute to C/D when the observed lower bound is over budget.

### B4. Verification ladder

1. Unit tests for signed rounding, coefficient bit widths, wire overlap and release, phase wrap, reversible product/lookup and impossible resource configs. Compare forward/adjoint value maps and phase fingerprints with known reduced-register exhaustive cases. Exercise each guard and measurement branch; ensure no missing correction on inactive outcomes.
2. Full-domain integer phase scan (all 3,133,452) with exact worst input and margin. Native reduced-width / directed panel including domain endpoints and previous worst x; assert original input unchanged, scratch zero, phase correct, classical bits well scoped.
3. Native serialized whole-component matched development screen with controls, fixed seeds and actual executed gate counters; use native verifier's supported shot and batch settings. Then full official component evaluation (64 trajectories per legal input where required; 200,540,928 trajectories) only for candidates within measured resource allocation or justified incremental gain. Preserve source, emitted bytes and raw output; do not equate 2-shot return replay with official evaluation.
4. Independent reconstruction of the accepted complete source candidate; two builds match exact member bytes before E. A native correctness or cost rejection leaves prior incumbent untouched.

## 5. Stage C — chemistry resource-aware optimizer

### C1. Reproduce and price the exact control

v227 `(R,B,C)=(9,127,46)`, 76 orbitals, 113 electrons; seven-bit words, 75 Givens columns, 76+9*127=1219 addresses and 11 address bits. Source NPZ digest `cb4ff0b9874b5939800771691cd546242d4df2ac81f90697ded147ac30461dcf`. Preserve tree edges, official fixed symmetry shift and reference integrals. The v227 report states 13,108 charged gates, Q405, 249.036492M. Reproduce decoded residuals (both ~0.020 Ha), exact normalization/gap and native control cost; derive fixed gates and per-pass ANGLE charge from the pinned PREPARE model, not an earlier v222 receipt. Existing `tools/chem_shape_resource_budget.py` pins v222: extend to accept registered v227 input while retaining v222 regression. Do not silently substitute factors or a different loader family. Rebuild/admit v227 source subject to provenance; if only public NPZ and output are available, limit this to a labeled public numerical/control comparison.

Existing building blocks: `factorization.py` (`shifted_target`, `svec`, `joint_residual`), `smooth_objective.py` (`smooth_terms`, `augmented_objective`), `fixed_dictionary.py::FixedDictionaryGram`, `refit.py::FixedWordRefit`, `loaders.py`, `representation.py::batch_words`, `offset_restoration.py`, `precision.py`, `angle_gauge.py`, `angle_order.py`; `tools/chem_refit.py`, `chem_shape_resource_budget.py`, `chem_shape_search.py`, `chem_projector_merge.py`, `chem_projector_cost_search.py`. Reuse these, extend instead of rewriting official mathematics. Use deterministic NPZ serialization `qcompile.artifacts.deterministic_npz`, `allow_pickle=False`, validate shapes and finite data with chemistry schema.

### C2. Fixed-shape residual-guided optimization

Propose `src/qcompile/chemistry/resource_opt.py` + `tools/chem_resource_search.py`. Use a candidate record including `(R,B,C,brot,batch,bank)`, angle words, weights, offsets, tree edges, objective history, numerical constraints, source hashes and both estimated and native resource records. Keep immutable source control and candidate snapshots. First optimize at `(9,127,46)`, seven bits. The prior 126-row pilot reached two-body 0.05288237, one-body 0.25735280, unrestricted span residual 0.02107098, zero constrained evaluations. It is a useful rejected initializer, not evidence that every 126-row table fails. Do not re-run the same coefficient-only fit. Start from full-rank original words to create physical accuracy slack for later loader changes.

Let `p_rb = svec(u_rb u_rb^T)`, `g_rc = sum_b W_rbc p_rb`, `M = sum_rc g_rc g_rc^T`, shifted target `H`, residual `E=M-H`. For fixed decoded feature span with orthonormal basis U, `||H-U(U^T H U)U^T||_F` is an unrestricted lower bound. If rank deficient, use rank-revealing SVD/QR with registered tolerance and report singular values and uncertainty; near 0.020 use higher precision or a numerical guard (proposed 1e-8 Ha with conditioning check), not a spurious hard proof. Use the official packed convention; compare full evaluator to incremental calculations. The unrestricted span allows coefficients more general than physical grouped PSD structure, so passing the bound does not establish feasibility. Derivative wrt g for symmetric E is `4 E g`; propagate to W and u via the svec adjoint and normalize u. Reuse existing `joint_residual` and `augmented_objective`; verify directional finite differences on small synthetic and reduced real fixtures before using gradients. Move on the unit-sphere tangent, not arbitrary non-unit orbitals. Use residual outside the current span to rank directions when dictionary rank changes.

Continuous objective: existing smooth effective normalization with augmented constraints on two-body residual, Lambda and gap, plus a resource surrogate used for **ranking only**. Resource proxy can be a changed-word/XOR transition census for each packet or a differentiable approximation; do not claim that Hamming count equals native gate count. Explicit outer loop alternates:

```text
reproduce control and objective -> rank residual-sensitive rows/channels
-> propose tangent step or small block update -> normalize
-> encode seven-bit words -> decode -> recompute features/span
-> reject impossible dictionaries -> refit W and offsets with constraints
-> regenerate one-body eigenvectors/quantized words from exact candidate
-> pinned decoded evaluation (both residuals, Lambda, gap)
-> if feasible estimate full PREPARE + ANGLE cost and retain Pareto points
-> compile/priced native loader for bounded top candidates
```

Do not keep old one-body words after changing physical weights except as explicitly labeled initializer diagnostic. Use `smooth_objective` existing defaults (residual target .019, Lambda floor 49.05, gap floor 3.916) as proposed interior targets, and additionally require one-body <=.0195 and two-body <=.0195 for preferred development margin. Official limits remain <=.020 each, Lambda>49, gap>3.914898 and `0<gap<2Lambda`. The exact decoded evaluator always decides; a passing candidate on the official boundary can be retained as fragile for further work. Objective should minimize `sqrt(gap*(2Lambda-gap))*T_tot*Q_tot`, not residual or Lambda alone. Rank only by surrogate until complete native cost available. Record acceptance/rejection per step, max gradients, condition and normalization, no unsupported interpolated score.

Proposed fixed-shape lanes: 4 seeds 35101–35104 (one unperturbed); move 8/32/128 highest-sensitivity rows per selected block, step sizes 0.002/0.01/0.05 radians or equivalent tangent norm; use a bounded staged selection, not Cartesian explosion. Cap 12 initial runs of 20 outer updates, each <=32 inner refit evaluations; retain at most 8 feasible non-dominated decoded snapshots. After each accepted direction update, optionally try +/-1 modular angle word at top sensitivity positions (<=128 discrete proposals per retained snapshot). Freeze candidate snapshots before loader pricing; stop early after 5 iterations without meaningful decoded/cost progress or any invalid numeric state. Compare unperturbed control, continuous-only, quantize/refit, and resource-aware variants to isolate gains. Full QR and tensor allocation require memory checks; choose chunked/incremental residual operations and exact periodic rebuilds, do not allocate massive per-row dense Gram tensors unnecessarily. Record BLAS threads, peak memory and runtime.

### C3. Loader optimization and native cost

With current Lambda_eff and Q405, 230M requires ~1,003 fewer total charged gates than v227. At analytical floor Lambda_eff≈46.78617, optimistic `T_total*Q_total<=230M/46.78617 ≈4.916M`; reject shapes even their fixed costs cannot fit. Never mix normalization from one NPZ with loaders from another. For top 8 decoded feasible candidates, run shape/preparation resource screens and compare existing packet layout J=5 against supported J=3,7 and banked/delta/shared-subtree variants (<=24 layout estimates, <=4 emitted complete families). Inspect actual `chem_refit.py build`/banked loader source before selecting supported arguments. Exact coverage uses all legal addresses and shape-derived loader count `ceil(75/J)`; ensure final partial packet. All ANGLE circuits <=128 qubits, task Q uses PREPARE and concurrent persistent lifetimes, not the sum of widths across sequential loaders. Include forward and inverse price, address/cache preparation, phase repayment, guards and cleanup. Replay every legal address and both endpoints; use backend's exact native checks. Reprice the same NPZ, angle table and loader-family hashes. Do not rerun previous affine/deletion, unused-angle or commuting-swap screens on unchanged controls unless a new structural witness demonstrates sufficient upper-bound savings.

### C4. Optional changed ten-bit shape

Only after C2/C3 establishes a working optimizer and native pricing, attempt `(9,126,46)`, `(9,119,46)`, `(9,113,46)`, `(9,105,46)`, as a continuation chain. 105 rows gives 1021 addresses (10 bits); 126 still gives 1210 (11 bits). Do not use fixed-dictionary pruning; weighted joint bound already excludes reaching 105 rows in both pinned dictionaries at working precision. Use improved residual-guided merge proposals and allow other directions and offsets to relax between stages. Start from the best feasible prior shape, not the failed frozen 126 table. Widen pair shortlist from 8 to at most 32 per group only on changed words; choose by decoded loss and resource bound. Full retained-span check at each balanced shape, then physical refit and exact one-body regeneration. At most 2 restarts per shape, 20 outer iterations each; if 126 fails, stop continuation instead of pruning down blindly. Test synthetic 10-bit loader layout independently only as compiler fixture, not as a physically feasible factorization. At Q405 and the normalization floor, 105-row shape allows roughly 3048 optimistic per-pass ANGLE gates for 230M; existing unchanged charge would cost about 240M. A shape reduction alone is insufficient. Report verified complete cost, or negative witness tied to exact dictionary. Preferred chemistry price <=230M; retain valid incremental gains if target missed, reprice joint frontier.

## 6. Stage D — source-specific DQI optimization

### D1. Identity, provenance and source reproduction

Selected public record `6f292c66cf0b` (The Loose Goose, [source notebook](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051)); catalog v227 [manifest](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/227). Record ID is not a full assembly SHA-256. Acquire exact licensed source dependencies; a merge notebook may contain only downloaded members, so trace each generator upstream. Reuse repository `third_party/` policy with licenses, attribution, source revision, exact environment and two independent source builds. If only output assembly is available or license unclear, label public control only, block source promotion and switch to Tony Li or another already source-qualified candidate with recalculated budgets. Do not copy KMX and call it source synthesis. Check exact GF(2^12) basis modulus 0x1053, primitive 2, m4095, n70, b12, radius35, syndrome840 bits and mask49140 ordering against pinned contract/verifier; preserve source input and all scratch, phase parity including exceptional cases. Decode radius is not aggregate target. Existing Tony Li complete assembly SHA starts `1d5e4bfbedd0`, previous 15-stage profile 86.84% top three, not the v227 profile. Keep it as a separate fallback/control.

### D2. Profile exact regenerated bytes

Existing `tools/dqi_executed_stages.py` hardcodes Tony Li source/build hashes and seeds; `tools/dqi_stage_profile.py` instruments reference builder marks. Extend with a registered `profile` adapter or a proposed `tools/dqi_selected_profile.py`. Do not loosen existing hardcoded audit by substituting different bytes in an old receipt. Mark source generator's actual stage boundaries or derive contiguous regions with a source mapping: input prep, locator forward, evaluation/scan, inverse/return and cleanup where applicable. These are candidate labels, not guaranteed v227 implementation stages. Prove concatenated instrumented serialization equals original circuit bytes or use an exact read-only boundary map and verify its complete digest. Include instructions, static and executed charged gates, unconditional/conditional counts, guard scopes, measurements/resets, classical writes, declared width and live width, and stage runtime. Run full circuit on same raw-syndrome/mask inputs, with same seed and backend. Match total stage counts to complete gate counter for every panel, not just mean. Compare complete value/phase/scratch and per-shot accounting if supported. Test nested guards and unsupported op boundaries; no unaccounted instruction or hidden double count.

Preflight: existing 256-shot development panel seeds 36071/36073 where compatible; then two shared 4096-shot panels proposed 35201/35203, same matched control and candidate inputs. Use fixed targeted syndrome fixtures (zero, weights 1/34/35 and intermediate, exceptional pivots/degree drops, zero divisor heads, repeated roots or invalid chart conditions within legal contract, orientation, mask parity extremes). Preserve existing historical six batches where repository policy applies. A control that cannot be executed or a stage reconciliation mismatch blocks optimization claims. Record failures separately; use max panel mean for conservative development screen and actual official draws for final price. Do not treat 256 or 4096 development shots as full DQI confidence evaluation. Full metric uses its registered 102400-shot draw and role-specific failure count.

### D3. Optimize measured hotspots only

Build budget table from actual measured companion costs and selected declared width. At joint 56k/230M target and Q900, zero failures, development DQI target ~292.991B (roughly 303.6k mean); compared with 305.779B v227 estimate this is ~4.18% cost reduction. If inverse square root/chemistry have not improved, recompute stricter ~263.042B single-component allowance using public projections; source-qualified companion budgets may differ. Do not confuse these two gates. For each hot stage, compute whole-circuit potential `delta_T`, actual `delta_Q`, and new R; check `C_new/C_old = (R_new/R_old)*(Q_new/Q_old)^2*(mean_T_new/mean_T_old)`. Only emit when an optimistic stage bound can justify the cost or a meaningful Pareto improvement. Q840 input lower bound limits pure width optimization.

Select at most 3 stage opportunities by measured executed share, with explicit mechanism and proof plan. Examples conditional on real profile: (i) share nonlinear GF multiplications and use linear constant products as CNOT where controls truly constant; reuse validated tower/subtower/bilinear modules and verify all 4096 inputs for unary field maps, bilinear basis and targeted full pairs for multiplication; (ii) structurally fuse forward/inverse locator or scan arithmetic with retained operands, register lifetime coloring and early cleanup, including complete guard/measurement phase repayment; (iii) optimize repeated evaluator/Forney scan update or value representation with exact mask-address mapping. Do not blindly repeat Tony Li pair-fusion or return-measurement screens (previous compatible pairs zero, eligible CCXs zero) unless changed selected-source evidence establishes a new structure. A reduction in static gates is not sufficient. No implicit classical decoder for coherent input, no dropping rare chart paths. Validate all reversibility, phase correction and zero/nonzero branches on a reduced exact fixture before full emission. Test source-transplanted arithmetic in both directions and with phase fingerprints, preserving bit order and representation. Use same inputs and measurement policy for matched control; candidate cannot avoid work by skipping failure cases.

At most 3 prototypes per selected stage, 2 complete candidate builds after reduced native screen; stop if structural upper bound falls short or any guard/phase proof fails. Use native matched panels; require no new failures on targeted and shared panels, lower conservative complete measured cost (initial engineering promotion >=1% improvement, smaller savings retained only if meaningful for frontier with evidence). If official error rate changes, reprice R and reject if actual role violates cost or failure threshold. Full fresh official draws only on immutable qualified candidates, retaining all original source builds and raw receipts. Do not claim zero failure probability from finite trials.

### D4. Optional bespoke degree-35 extraction path

Existing supplied-tape phase stage Q888/T248941 is not raw-syndrome decoding. Nine-pair blocked extractor costs 109428 per direction at Q891, 218856 round trip before chart selection. Existing source-companion allowance 274327.64 leaves ~25387 for extraction plus exceptional recovery; plan's stricter 20k extraction/cleanup engineering cap at Q888 leaves margin. That serial route is rejected. Reopening requires a materially new mathematical schedule (e.g. fused locator extraction/phase rather than serial tape, different low-width recurrence or sharing), precise raw-syndrome interface, symbolic full forward + inverse + cleanup + exceptional chart bound and peak declared width. At most two symbolic alternatives in this tranche; do not emit any if full bound exceeds `min(20000, actual_joint_allowance - remaining_complete_stage_charge)` or Q888 for this architecture; if the allocation is nonpositive, lane immediately stops. If changing whole architecture rather than appending to supplied-tape stage, register a new complete cost model with a comparable conservative margin; no free extraction assumptions. Derive and verify invariants for every pivot, degree, zero head, reverse chart and fallback; preserve coherent chart predicate and erase it only after reconstruction. Supplied tape experiments remain scoped research, never qualify as full decoder. Optional lane is not a blocker for D1–D3 or E if an eligible complete decoder exists.

## 7. Stage E — promotion, portfolio qualification and release

### E1. Candidate ledger and resource gates

Proposed `tools/degree35_candidate_ledger.py` / manifest schema (extend existing registration infrastructure if it provides equivalent capability). Every receipt includes schema, lane/task, commit, registration SHA, source/control/asset/environment hashes, exact inputs and seeds, declared domain, raw log hashes, value/phase/scratch/residual outcomes, measured vs estimated cost, width, counters, parent candidate and failure reason. Distinguish component costs derived from official receipts vs static screens vs public pooled estimates; include verifier role and sample size. Use exact pinned baseline. Keep compatible tuples only: backend/metric version, task contract, factorization/loader member family and decoder source lineage consistent. A source-ineligible public component cannot enter release tuple. Compute `P/P_old`, exact inclusive and margin headroom, and Pareto frontier; don't sum percentage savings or mix two observations of same component. Prefer <=0.95K with qualifying component measurements. If exact product is <=K but >0.95K, record fragile candidate; require explicit documented approval of the risk before expensive paired qualification (not a new official gate). If >K, no expensive score-35 full archive campaign; keep improving or stop. Compare public development score and source-built baseline separately.

### E2. Reproducible source assembly and preflight

Follow existing `qualify-degree35-portfolio` workflow and CLI; use `uv run --locked qcompile --help` and inspect actual subcommand options instead of guessing registration flags. Use `--at-least-35` on existing registration path per current design. Require exact member hashes, source manifests, license and two distinct fresh build receipts per benchmark, regenerated independently; archive byte identities and paired inventory path protocol per AGENTS.md. Keep exact chemistry NPZ and loader pairing. Verify stored ZIP/deflate requirements and pinned Python/zlib where applicable, structural preflight and complete archive extraction, ANGLE serialization temporary filesystem capacity, all official assets and registered backend. Freeze immutable candidate, two role salts separate and fresh, before any execution; no reuse of prior selection results as confirmation. Cloud actions preview by default; require configured authorization and resource checks; preserve account secrets and do not place credentials in tool args. If infrastructure retry required, follow existing receipt/salt protocol without reselecting candidate; do not count failed infrastructure as a successful run.

### E3. Paired verification

Run complete extracted-archive official metric and independent confirmation on same registered archive bytes with fresh extractions. Use role-specific actual metrics and exact product; each role must satisfy `P<=K` and all individual correctness gates. Require no missing member or evidence hash; preserve raw logs and independent receipts. Do not average scores, substitute a projected cost or certify on one role. Keep failed candidate and previous release untouched. Re-run only on newly registered candidate after real source changes or a documented allowed infrastructure retry. Certify via existing `verified_at_least_35` path, no new certificate schema. E4 publishes README comparison with exact component prices and source status; deliver archive to drive E as existing requirement only when accessible and authorized, otherwise report blocker, no pretend delivery. No automatic external submission.

## 8. Proposed file map and CLI contracts

| Path | Action |
|---|---|
| `tools/degree35_budget.py`, `tests/test_degree35_plan.py` | Extend manifest validation, margin outputs and CLI, test mutation/boundary/shot cases |
| `src/qcompile/portfolio.py` | Reuse exact helper; only modify validation if regression tests for all legacy tiers pass |
| `docs/evidence/aggregate36-20261126/degree35-plan-freeze.json` | Read-only historical input |
| `src/qcompile/invsqrt/checkpoint_model.py`, `tools/invsqrt_checkpoint_replay.py` | Extend or adapt for explicitly scoped models and range checks, keep legacy replay stable |
| `src/qcompile/invsqrt/checkpoint_search.py`, `checkpoint_emit.py` | Proposed model/config search and reversible correction emitter |
| `tools/invsqrt_checkpoint_search.py`, `tools/invsqrt_checkpoint_emit.py` | Proposed registered experiment CLI |
| `src/qcompile/chemistry/resource_opt.py`, `tools/chem_resource_search.py` | Proposed outer-loop residual/resource optimizer; reuse smooth objective and refit |
| `tools/chem_shape_resource_budget.py`, `tools/chem_projector_cost_search.py` | Generalize registered input without discarding v222/v227 historic pin checks; factor feasibility helper |
| `tools/dqi_executed_stages.py`, `tools/dqi_stage_profile.py`, `tools/dqi_selected_profile.py` | Preserve historical profile; add selected-source adapter and exact reconciliation |
| `third_party/<eligible-source>/`, selected generator | Source provenance and minimal independently buildable rewrite only if eligible |
| `tools/degree35_candidate_ledger.py` | Proposed typed evidence/frontier adapter if not already covered by release tooling |
| `tests/test_invsqrt_checkpoint_search.py`, `test_invsqrt_checkpoint_emit.py`, `test_chem_resource_opt.py`, `test_dqi_selected_profile.py`, `test_degree35_candidate_ledger.py` | Proposed focused regression/negative tests |
| `openspec/changes/qualify-degree35-portfolio/tasks.md`, `design.md`, `README.md` | Coordination and measured milestone documentation |

Proposed CLI interfaces (NOT present at base; implement and document first, use `--help` to reconcile actual names):

```bash
uv run --locked python -m tools.invsqrt_checkpoint_search --plan <registered-B.json> --output <new-B-dir>
uv run --locked python -m tools.invsqrt_checkpoint_emit --candidate <frozen-model.json> --output <new-native-dir>
uv run --locked python -m tools.chem_resource_search --plan <registered-C.json> --output <new-C-dir>
uv run --locked python -m tools.dqi_selected_profile --plan <registered-D.json> --output <new-D-dir>
uv run --locked python -m tools.degree35_candidate_ledger --plan <frozen-ledger.json> --output <new-E-dir>
```

The actual existing replay command uses five positional paths:

```bash
uv run --locked python tools/invsqrt_checkpoint_replay.py <assembly> <simulator> <coefficients> <old-scan-receipt> <new-output.json>
uv run --locked python -m tools.chem_projector_merge <v227-factorization.npz> <new-merge.json>
uv run --locked python -m tools.chem_projector_cost_search <v227-factorization.npz> <exact-registered-merge.json> <new-refit.json>
```

The latter refit tool currently pins the original merge receipt; do not pass a new byte-different receipt to it without a new registration/adapter. Historical replay is not a new experiment. Use actual repository job runners and native verifier CLI discovered from their source; placeholders are intentional, not executable paths. Run targeted tests, full non-official suite, Pyright on changed Python, lint as applicable, both OpenSpec strict validations; report any blocked official tests separately rather than marking them passed. Use fixture acquisition from repository instructions and immutable local assets. Commit implementation in stages only when authorized; never modify baseline evidence to make tests pass.

## 9. Milestone definition and rollback

G0: foundations validate, score budget exact, OpenSpec coordination correct. G1 per lane: reproduced control with hashes and correct evidence identity. G2: numerically feasible candidate plus credible full cost schedule, or documented bounded rejection. G3: complete native candidate passing value, phase, scratch and resource checks (chemistry also decoded physics and loader completeness). G4: source qualification and exact independent builds. G5: coherent portfolio product <=K (prefer <=.95K), with actual measured compatible component costs. G6: both complete full official roles pass exact 35 and existing certificate path succeeds. The task checklist marks implementations and actual executions separately; rejected candidates cannot be promoted. Rollback by retaining the incumbent, discarding candidate selection only, not deleting failed receipts. If none meets G3, report measured negative results; if none meets G5, report best compatible frontier and remaining gap; if G6 fails, no new release. No claim that 35 is assured.

## 10. Repository evidence and decisions

All paths below refer to the inspected pinned commit. Use pinned links, not moving branch contents, for historical claims:

- [Foundation report](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/docs/degree35-plan-foundations-30-11-2026-04-28-50.md)
- [Public v227 resource comparison](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/docs/degree35-v227-resource-comparison-30-11-2026-03-52-03.md)
- [Projector merge](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/docs/degree35-chemistry-projector-merge-30-11-2026-04-17-19.md)
- [Ten-bit dictionary bound](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/docs/degree35-chemistry-ten-bit-address-bound-30-11-2026-04-09-04.md)
- [Checkpoint return implementation](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/tools/invsqrt_checkpoint_return.py)
- [Checkpoint numerical model](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/src/qcompile/invsqrt/checkpoint_model.py)
- [Chemistry smooth objective](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/src/qcompile/chemistry/smooth_objective.py)
- [Historical DQI executed-stage tool](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/tools/dqi_executed_stages.py)
- [Existing OpenSpec requirements](https://github.com/Execotryx/quantum/blob/7028d879d9bc9f54e94b101e364f2b1030f6f4be/openspec/changes/qualify-degree35-portfolio/specs/degree35-portfolio/spec.md)

The proposed engineering caps, seeds, file names and execution order are planning decisions, not observed performance or user-provided constraints. The official assets, licensed upstream sources, full cloud transcripts and circuit builds have not been independently executed during plan preparation. The native compiler API and precise cloud registration commands must be checked in the checkout. The plan is intentionally conditional on source availability and measured feasibility.
