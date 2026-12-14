# Experiment policy

These are proposed first-round limits. Record the adopted limits, ordering, solver versions, seeds, memory allowance and input hashes in a write-once registration before the first search. The limits bound research effort. They do not establish circuit lower bounds. Changing them after observing results requires a separately identified follow-up.

## Sequence and budgets

| Stage | Entry | Initial limit | Exit |
|---|---|---|---|
| A. Intake and economics | Locked inputs | One control reproduction per scope | Verified evidence or a named blocked dependency |
| B. Q36 | A passes for Q36 and pricing | Five then six products, one deterministic solver run each, up to 30 CPU minutes and 256 distinct schedule candidates per size | Positive validated gains or a scoped negative result |
| B2. Three-wire fallback | B lacks a standalone pass | One best-first traversal up to 100,000 distinct semantic states or 30 CPU minutes | Up to two schedules by total expected cost |
| C. ANGLE | Best eligible combination still misses or relies on less than four Q36 equivalents of margin-adjusted savings | Five slots × two search families × 64 distinct proposals. Retain at most two per slot per family. Evaluate up to 32 joint fits, at most 20 deterministic refit sweeps each | Up to two complete chemistry candidates by full projected cost |
| C2. Rank 44 | C misses and a distinct decoded physical witness exists | One separately named witness and one complete reprice | Eligible shape or documented rejection |
| D. DQI diagnostics | A passes for decoder | One public comparison and one intervention plus ablation for each of four defined failure classes | At most one complete repaired decoder and one public comparator |
| E. Composition | Eligible results from A and applicable lanes | Retain control plus up to two new members per benchmark. At most 27 explicit combinations | One preselected archive or no freeze |
| F. Verification | E admits an archive and execution is authorized | One development and one confirmation draw | Paired result, failure or incomplete evidence |

Run D independently of B. Use only completed lanes for the C entry decision and record their hashes. Include any later D result in E. Never block a sound retained-decoder comparison on discovering a repair. For each role let I, C and D be the original inverse-square-root price and the rebased chemistry and DQI prices at one error. Let P be the projected candidate product at one error. Express total saving as `(I - P / (C * D)) / 36`. Use the smaller saving across roles to decide entry to C. A candidate that clears the target but saves less than four equivalents remains eligible if C finds nothing better. Skip C when existing headroom is adequate. Stop optional lanes explicitly with a reason. Do not start F while any candidate selection is still open.

Solver seed 36071 and deterministic lexical ordering apply to bounded searches. Use one worker per solver for reproducibility. For independent ANGLE completion or factoring experiments, start separate clean worktrees on fresh branches from the same frozen post-scaffold main revision. Never run on main or inherit a sibling schedule. For B, record satisfiability and scheduling separately. For C, enumerate support size, slot number, then canonical product masks. Deduplicate by realized table and schedule hashes. Include single-slot proposals and joint schedules. Rank by complete estimated price after charged corrections, then maximum decoded residual and digest. Record the first rejected constraint. Stop a fit at the first unchanged iterate or the sweep cap. Preserve the best eligible iterate. Reject any unsupported claim of global optimality.

## Evidence format

Use a fresh run directory per registration. Hash canonical metadata separately from execution paths and runtime observations. All records include schema version, registration digest, tool revision, parent evidence and output hashes. Bind raw observations by digest. Prefer compact tracked summaries under `docs/evidence/`. Keep large assemblies, private paths, credentials and unused salt material outside Git.

| Proposed record | Required fields beyond common metadata |
|---|---|
| `control.json` | Source URLs, authors, permissions, origin class, member map, contract and backend identities, coverage, role costs and original scores |
| `screen/<lane>/<id>.json` | Search bounds, seeds, solver status, examined count, proofs, failing example or witness, stage costs, width, phase, runtime, peak memory and stop reason |
| `matched/<id>.json` | Candidate and control hashes, panel input digests, outcomes or alignment caveat, component counters, errors, mutation detections and larger panel mean |
| `selection.json` | Complete combination matrix, assumptions, admissibility, rejected combinations, four failure scenarios, role-wise margins, winner or stop decision |
| `freeze.json` | Two build/import records, selected 18 hashes, deterministic ZIP, coverage, contract, inventory, target and binding to both one-use roles |
| `<role>/{request,verification,comparison}.json` | Fresh extraction identity, role, seed policy, official completion, raw counters, costs, exact product and ceiling as rational pairs, displayed score and decision |
| `decision.json` | Evidence digests, paired status, historical repair status by class, remaining risks, reproducibility and publication eligibility |

Use `blocked` for missing inputs, `invalid` for failed invariants, `capped` for an exhausted budget, `excluded-in-model` only for replayable exhaustive evidence, `screened` for admissible projections and `verified` for complete official observations. A capped search may retain an independently checked witness. It cannot exclude other witnesses.

## Matched evidence and selection

1. Verify controls first. Use seeds 36071 and 36073 on separate 4,096-shot panels. Q36 panels contain 1,024 low, 1,024 high and 2,048 seeded random inputs. DQI uses its original panel generator, historical cases and separate targeted inputs. Preserve the exact batches, include raw phase and require zero new panel errors. Repeating identical panels on a second build checks reproducibility only.
2. Run the full native chemistry component check on each admitted family. For retained Q36 and DQI use historical role prices for projections. For changed Q36 use verified net deltas under unchanged rotation conditions. For changed DQI use the larger of the two complete measured panel means for screening, never the inferred public mean. Price the whole declared width and the scenario-specific penalty. Keep observed panel errors separate from modeled full-run counts.
3. Compute `margin = 1 - product / ceiling` for each role at each failure count. Reject a negative one-error margin in either role. Keep zero, two and three errors as sensitivity rows. Prefer the largest minimum one-error margin, then the largest minimum two-error margin, then the fewest changed entries and finally lexicographically smallest canonical member-map digest. Record the thin three-equivalent case explicitly. A 1.97-gate allowance is smaller than the historical 2.01-gate spread.
4. Verify member independence before using component measurements together. Regenerate and remeasure interacting rewrites. Include control, single-component and combined ablations when available. The final metric always runs on the full extracted archive.
5. Build the selected generated members twice in clean independent directories and require identical bytes. Independently recheck each retained import against its source. Check serialization, deterministic ZIP packing, exact entry names and hashes before reserving any role. Fail on duplicates, extra files, traversal, corruption or build drift. Discard an invalid freeze without switching candidates under the same registration.
6. Check existing authorization and available runtime before scheduling any billed execution. Use E-backed storage locally. If cloud execution is authorized, record its time limit and stop resources after collecting results. Do not infer permission from a previous campaign. Preserve failure records. Retry only demonstrable infrastructure interruptions under the same registration, bytes, inputs and role, following the existing replay policy. A completed adverse result stands.
7. Use fresh disjoint extraction directories and distinct one-use salts. Each full `candidate-v1` role requires divisor 1 and coverage of 200,540,928 inverse-square-root shots, 102,400 DQI shots and 78,016 chemistry trajectories for this layout. Re-derive coverage from any changed layout and require a new registration for incompatible dimensions. Verify raw component counters and final metric completion. Report both roles even when one misses. Never pool, round up, or reuse a development salt for confirmation.
