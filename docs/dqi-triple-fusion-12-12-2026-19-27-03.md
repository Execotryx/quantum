# DQI forward triple compilation

12 December 2026, Asia/Qyzylorda. The [OpenSpec](../openspec/changes/implement-dqi-triple-fusion/tasks.md) follows the [product audit](dqi-product-audit-12-12-2026-17-41-03.md) and [joint analysis](dqi-joint-12-12-2026-18-02-59.md).

The builder processes nine disjoint forward triples. It checks the unmodified assembly and control KMB, tests commuting cancellations, schedules dependencies and shares XOR fanouts with restored pivots. Products are interned by their exact input expressions. The proof checks final values, measured and reset expressions, destination bits and event order. The separate paired comparison uses a public Q36 circuit and all sixteen public chemistry files. A lower CX count alone carries no DQI score credit.

## Source comparison

Two separate invocations produced identical [build records](evidence/dqi-triple-fusion-20261212/build.json) and the same serialized decoder, SHA-256 `ed4acd2f02b136dcc762cd7ab0f3c905e64139ca7c7979135c086b203c63c30f`. The record is stored once. The original circuit is [Tony Li and Areeb Ali’s v2 decoder](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2). The assembly digest covers all fifteen fragments. The other members are Márcio Santos’s Q36 inverse square root, Ertuğrul Özer’s factorization and maoxin123’s fifteen loaders. See the [v245 sources and upstream credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md).

| Complete decoder | Original | Compiled |
|---|---:|---:|
| Qubits | 900 | 900 |
| CX | 38,856,018 | 38,804,806 |
| Static CCX + CCZ | 318,972 | 318,972 |
| Mean charged gates, seed 36071 | 316,123.482910 | 316,123.482910 |
| Mean charged gates, seed 36073 | 316,114.655029 | 316,114.655029 |

Both [matched panels](evidence/dqi-triple-fusion-20261212/matched.json) used 4,096 shots per circuit. No value, phase, scratch or mask errors occurred. The saving of 51,212 CX operations produces **0% matched DQI cost improvement**. The 1% gate failed. In the largest triple the operation count fell from 145,784 to 134,510 but the 4,158 CCXs remained, above the 3,570 pilot limit. Across all nine triples the charged count stayed at 567 × 42. No saving is credited to the return path.

## Why a wider algebraic change is needed

The [additional control audit](evidence/dqi-triple-fusion-20261212/control-rank-v2.json) uses the two hash-pinned 1,536-shot snapshot streams from the joint analysis. It independently replays each window to all 900 output wires, collects the 124 reset and measurement values, and records both operands of each middle-layer CCX. Group consecutive sets of 42 CCXs by the original field call. Compute GF(2) ranks modulo a constant and the window inputs.

For the largest triple, the outputs and reset transcript add 804 directions. The first operand bank contributes zero more. The second adds 384. A full field multiplication supplying only its 12 output coordinates can increase the span by at most 12 dimensions. Retaining all middle operands therefore forces at least (804 + 384) / 12 = **99 calls**. Every one of the nine windows attains its original call count under this constraint.

Omitting any single middle group still leaves 384 extra directions. Each further omission can remove at most 12. A budget of 85 calls allows at most 1,020 new directions, so at least 168 must disappear. Consequently **at least 15 of the 33 second-operand groups must change**. This is a necessary condition. It provides no construction. The result assumes fixed affine value maps between whole products with the same endpoints and measured values. Individual AND outputs, history-dependent maps and different representations may evade the bound. The sample certifies a lower bound because any exact implementation must work on these inputs too.

Prioritize a two-output recurrence that bypasses the first intermediate and changes at least those 15 groups. Identify the actual source maps before assuming polynomial recurrence relations. Reject formulas above 85 products or Q900. Preserve the 48 ordered measurements, ordinary reset values and classical readers, then test raw phase and scratch separately. A second route is asymmetric or incomplete-orbit multiplication with at most 41 terms. The [orbit exclusion](dqi-joint-12-12-2026-18-02-59.md) applies only to the complete-orbit symmetric family.

## Verification protocol and reproduction

The [registration](evidence/dqi-triple-fusion-20261212/registration.json) fixes a stored ZIP of 624,308,062 bytes, its 18 members, the backend, two fresh salts and the 33.6 floor. The archive digest is `53e79b1f7962a78d2cd599e50eb3ca651323157e3f32a08848d8a575bca818b4`. Full-strength metric v10 runs use separate extractions, with 200,540,928 inverse-square-root inputs, 102,400 DQI shots and 78,016 chemistry trajectories each. Both roles must independently reach 33.6. No alternate salts are selected after observing a score.

An initial local run exhausted WSL memory. Further WSL interruptions yielded no benchmark receipts. On the two-core Google Cloud VM, the first setup omitted baseline provenance files and the next preflight could not serialize an ANGLE circuit on the full disk. Restoring the existing provenance paths and supplying a private memory-backed `/tmp` resolved both issues. A private mount preserved the registered backend paths. The same frozen ZIP and salts were retained throughout. Temporary transfer compression was reversed and the archive hash checked before extraction.

The VM ran the pinned metric in Python 3.13.14 with NumPy 2.3.5, pandas 2.2.3 and SciPy 1.17.0. It used a source export without a Git directory, so its environment record reports a dirty tree and no revision. The transfer bundle SHA-256 was `5d8b1a91a769545459780d01d8f641921185655e47cc275b46e73ccf7e767064`. All 137 tracked files in the export matched Git objects at `26daf02206275e7f66a765fb79afb8f1698a1580`. The six additional files were packaging metadata in `src/qcompile.egg-info`. This is a paired full metric comparison. Public binary companions lack source qualification for a formal release. No external submission was made.

To regenerate, use the frozen Python 3.13 environment with `PYTHONPATH=src:tools`. Use `dqi_executed_stages.stages` with the absolute v2 source directory and an empty staging directory. Supply the verified Q900 KMB as `CONTROL`, the root containing the pinned vendor inventory and v245 inputs as `ASSETS`, and a new directory as `WORK`.

```bash
python tools/dqi_triple_fusion.py "$STAGED" "$CONTROL" "$ASSETS/vendor/backend.json" "$WORK/a"
python tools/dqi_triple_fusion.py "$STAGED" "$CONTROL" "$ASSETS/vendor/backend.json" "$WORK/b" --build-only
python tools/dqi_triple_portfolio.py "$WORK" "$ASSETS" freeze
python tools/dqi_triple_portfolio.py "$WORK" "$ASSETS" development
python tools/dqi_triple_portfolio.py "$WORK" "$ASSETS" confirmation
```

A new freeze draws new salts. To audit the published scores without generating new observations, run `python tools/dqi_triple_compare.py docs/evidence/dqi-triple-fusion-20261212`. The audit checks both request hashes, disjoint extraction paths, role and salt, contract and backend identity, benchmark coverage, member hashes, score and the exact product threshold. The optional control audit takes the retained stage and two binary snapshot streams from the earlier joint analysis. These large local inputs are identified by hash and excluded from Git.

## Development failure

[Development comparison](evidence/dqi-triple-fusion-20261212/development-comparison.json) · [Full receipt](evidence/dqi-triple-fusion-20261212/development-verification.json) · [Native replay](evidence/dqi-triple-fusion-20261212/development-replay.json)

The development draw scored **33.57490173**. The DQI verifier accepted one value error and zero disjoint phase errors. The diagnostic replay regenerated all 400 candidate batches with the original simulator and input seeds. In batch 17,152, lane 254, both decoders changed the same 427 bits across all 70 syndrome words. Neither had a raw phase, scratch or mask mismatch. This is an inherited restoration failure on the tested input. It provides no evidence of a systematic change in failure rate.

Reproduce the diagnostic with `python tools/dqi_triple_replay.py "$ASSETS/vendor/backend.json" "$WORK/a/dqi.kmb" "$CONTROL" "$WORK/replay.json" development` using the candidate and control hashes in this report. The role uses the published registration. Checkpoints are local to the diagnostic. The original decoder is run only on flagged batches, using the candidate’s exact seeds to avoid a different draw.

The error occurs at weight 30. The two [earlier field-3 failures](evidence/dqi-field3-bridge-20261212/failure-replay.json) at zero-based shots 67,820 and 74,639 have weights 17 and 33. Recover each weight by repeating the first 256-way choice from the verifier’s `sample_shots` with its batch input seed and indexing the failed lane. Do not assume the three failures have the same cause. Trace the original and compiled forward and return stages on these batches, comparing with a mathematical decoder and passing lanes at each weight. Locate the earliest broken invariant before changing arithmetic. Include the original measurement branches and phase at every repair.

At the measured development companion costs and repetition penalty, a Q900 decoder needs **707.90 fewer mean charged gates** to reach the score threshold. Seventeen net 42-gate products would suffice for this draw with only about six gates of overhead available. Width alone requires Q898 or below. Eliminating the single error while holding the gate count and companions fixed would project to **33.62622**. This sensitivity calculation leaves both the probability of another failure and the cost of a repair open.

## Paired decision

**33.6 was missed on both full draws.** Each benchmark passed its own acceptance checks. The [confirmation comparison](evidence/dqi-triple-fusion-20261212/confirmation-comparison.json) binds the [confirmation receipt](evidence/dqi-triple-fusion-20261212/confirmation-verification.json) to the same ZIP. The [development request](evidence/dqi-triple-fusion-20261212/development-request.json) and [confirmation request](evidence/dqi-triple-fusion-20261212/confirmation-request.json) record the independent extraction paths and salts.

| Metric | Development | Confirmation |
|---|---:|---:|
| Score | 33.57490173 | 33.57497245 |
| Shortfall | 0.02509827 | 0.02502755 |
| DQI value / phase errors | 1 / 0 | 1 / 0 |
| DQI mean charged gates | 316,131.52133 | 316,129.51259 |
| DQI cost | 306,442,885,057.34 | 306,440,937,879.94 |
| Inverse square root cost | 60,127.76805 | 60,127.77014 |
| Chemistry cost | 244,220,532.92 | 244,220,532.92 |
| Fewer mean gates needed at fixed width and penalty | 707.90 | 705.90 |

The [Q900, Q37 and v245 projection](evidence/dqi-field3-bridge-20261212/qualification.json) was 33.47322183 on a zero-error DQI draw. Both new measurements use Q36 and different draws, so the increase cannot be attributed to triple fusion. The older [33.20483975 full comparison](evidence/aggregate34-20261126/public-cloud/comparison.json) also used different companions. The matched panels are the direct test of the rewrite and show zero charged improvement. Keep the incumbent. No 33.6 certificate or release promotion follows.

The paired checker reproduced both scores and the negative decision. Pyright, Ruff, the focused tests including altered-archive and incomplete-coverage cases, and strict OpenSpec validation passed.
