# ANGLE completion and factoring: Codex implementation plans

**Date:** 11 December 2026, Asia/Qyzylorda (UTC+05:00).  
**Planning baseline:** main `2e29752ad93772c6edcab675107f1004a489b264`, which merged PR #7.  
**Research anchor:** `bfd82080a7404b5183b2a9109f23818353364ce8`. Its complete tree equals the planning baseline's tree.  
**Status:** plans only; every new implementation task is open. The four-cell synthesis experiment has not run.

## Objective and entry point

Implement one controlled test of whether the alternative off-support completion
improves a shared, scheduled ANGLE writer, and whether that improvement depends
on the top-bit decomposition. Start with original-lane slot zero. The primary
deliverable is four attributable, comparable, complete-cost observations, or
precisely recorded incomplete outcomes. An under-budget circuit is a possible
outcome, not a promised result.

Read the [shared contract](completion-factorial-contract.md),
[planning registration template](completion-factorial-registration-template.json),
and [retained investigator/Astra review](../evidence/angle-completion-factorial-review-20261211/review.md).
Then implement the foundation before any experimental cell. Existing source,
native, portfolio and release gates remain applicable.

## Plan and branch map

Every row names a **new clean branch and separate worktree**. The plans are on
main; implementation and experiments MUST run on the listed branches, never on
main or on the completed `codex/angle-endpoint-family-budget` branch. Branch
names are initial names: if one already exists, preserve it and use a new
registered round suffix instead of resetting or reusing its worktree.

| Stage | OpenSpec change | Execution branch | Entry condition |
| --- | --- | --- | --- |
| Common harness | [prepare-angle-completion-comparison](../../openspec/changes/prepare-angle-completion-comparison/proposal.md) | `codex/angle-completion-scaffold` | Fresh updated main, clean checkout |
| A: zero / Shannon | [run-angle-completion-a-zero-shannon](../../openspec/changes/run-angle-completion-a-zero-shannon/proposal.md) | `codex/angle-completion-a-zero-shannon` | Frozen common harness SHA |
| B: alternate / Shannon | [run-angle-completion-b-alternate-shannon](../../openspec/changes/run-angle-completion-b-alternate-shannon/proposal.md) | `codex/angle-completion-b-alternate-shannon` | Same frozen common harness SHA |
| C: zero / positive Davio | [run-angle-completion-c-zero-davio](../../openspec/changes/run-angle-completion-c-zero-davio/proposal.md) | `codex/angle-completion-c-zero-davio` | Same frozen common harness SHA |
| D: alternate / positive Davio | [run-angle-completion-d-alternate-davio](../../openspec/changes/run-angle-completion-d-alternate-davio/proposal.md) | `codex/angle-completion-d-alternate-davio` | Same frozen common harness SHA |
| Compare | [compare-angle-completion-results](../../openspec/changes/compare-angle-completion-results/proposal.md) | `codex/angle-completion-comparison` | Immutable cell receipts, including incomplete ones |
| Completed-lane robustness | Same comparison change, separate stage | `codex/angle-completion-robustness` | Original configuration selected before inspecting this lane |
| Five-member expansion | Same comparison change, separate stage | `codex/angle-completion-family` | Verified complete original body at most 810 |
| Conditional selector probe | [probe-angle-relative-selector](../../openspec/changes/probe-angle-relative-selector/proposal.md) | `codex/angle-relative-selector` | Recorded XAG availability gap or bounded primary closeout |
| Deferred BASE study | [probe-angle-completion-base](../../openspec/changes/probe-angle-completion-base/proposal.md) | `codex/angle-completion-base` | Reproducible, fully priced BASE backend and new registration |

The selector and BASE plans are conditional follow-ups. Do not start them
automatically or report them as additional cells in the factorial comparison.
Their different implementation classes need their own complete-cost evidence.

## 1. Build and freeze the common implementation

Fetch main, inspect relevant changes since the planning baseline, and create
the scaffold branch from that updated main. Preserve all existing local work.
The foundation owns intake, completion identity, both initial factorizations,
one selected shared XAG backend, one reversible scheduler, validation,
attribution, resource supervision and receipt serialization. Use the existing
recovery/composition owners; do not modify the old zero-extension comparison
to accept a different input silently.

Select the backend through reproducible availability and semantic smoke checks.
Use the reviewed source catalog and verify the actual adopted version, authors
and license classification. Historical XAG/BASE summary counts are background
information, not a replayable control. An unavailable shared compiler/scheduler
is a valid capability result; it is distinct from missing official native
assets, which can still leave portable A–D execution available.

Commit and push the focused scaffold, open its PR, resolve relevant checks and
merge through the authorized repository workflow. Record the resulting main
commit as `EXPERIMENT_BASE_SHA` in the external round registration. Freeze the
scientific inputs, code/dependency closure, gate grammar, resource policy,
configuration and seed at that point. All four cells start from this exact SHA,
even if main advances later. No cell may start from another cell's branch.

If no reproducible XAG compiler/scheduler can be admitted, preserve a reviewed
availability-only scaffold checkpoint containing the working intake, provenance
and recorded gap. It may supply a frozen `EXPERIMENT_BASE_SHA` for the separately
registered selector probe with `primary_backend_status=unavailable`. Keep A–D
blocked and their backend/scheduler tasks open. Do not mark the full foundation
implemented merely to merge this partial checkpoint. A later working backend
requires a new frozen base and primary round; this avoids making the fallback
depend on the capability whose absence triggered it.

The initial primary grammar is static `X/CX/CCX`. All CCX creation,
recomputation and uncomputation is paid. A temporary-AND/measurement variant
would require another common registration, outcome-phase proof and native
calibration; it is not an unannounced per-cell optimization.

## 2. Run the independent cell plans

For each cell, create a new worktree and branch from `EXPERIMENT_BASE_SHA`.
Require a clean status including untracked files before execution. Use the same
code and dependency closure; only completion and top-level decomposition vary.
Keep raw fixtures, registration and generated outputs outside all source
worktrees. Commit executable code before registration, bind its actual SHA and
closure, then write/hash the registration externally. An evidence commit made
after a run is not the execution-source commit.

These are branch-management examples, not experiment commands. Fill the three
environment variables with the frozen SHA, chosen new branch and unused path:

```bash
git fetch origin main
git cat-file -e "$ANGLE_EXPERIMENT_BASE_SHA^{commit}"
git worktree add -b "$ANGLE_CELL_BRANCH" "$ANGLE_CELL_WORKTREE" "$ANGLE_EXPERIMENT_BASE_SHA"
git -C "$ANGLE_CELL_WORKTREE" status --porcelain --untracked-files=all
git -C "$ANGLE_CELL_WORKTREE" rev-parse HEAD
```

The status must be empty and HEAD must equal the frozen SHA. Refuse an existing
branch/path, dirty source, missing commit or mismatch. Do not use reset, force
checkout, force push, or a cell-to-cell merge to obtain a clean run. If a common
code defect is found, repair the scaffold on a new branch, freeze a new round
base, and rerun affected cells under the same replacement closure. Preserve
earlier observations under their original round.

Run heavy cells serially by default. After each run, preserve its full manifest
and receipts, make a focused evidence/task-status commit on that cell's branch,
push it and open a PR checkpoint. Keep the four cell branches unmerged until
the comparison is recorded. Do not manually improve one cell's implementation
or increase its limits and still present the results as the same matched round.

The proposed runner is `python -m tools.chem_angle_completion_compare`; it does
not exist at this planning baseline. Implement and document its actual parser
in the foundation, then check `--help` before using it. This plan deliberately
does not present invented subcommands or flags as available commands.

## 3. Compare, then choose the next stage

The comparison branch imports results by immutable commit/path and file hash,
without merging a cell's changes into another. Check shared identities before
calculating `B-A`, `D-C` and `(D-C)-(B-A)`. Report the best completed result per
extension with its configuration. Timeouts, missing schedules and failed
validation have no complete numerical cost. A shared graph/schedule execution
retains all cell identities but is not independent replication.

Do not terminate an otherwise bounded slot-zero run merely when the paid count
passes 810: a complete over-budget cost can still answer the comparison.
The 810 threshold stops **family expansion**. If an explicitly registered
partial bound stops execution, retain the bound separately and leave complete
cost null. Do not substitute it into the factorial contrasts.

Run completed-lane robustness in its own new branch from the same frozen base,
using the selected original-lane method/configuration, seed and limits on that
lane's own table/frame. Compile a separate circuit; never reuse an original
tape unchanged or select an original winner using completed-lane outcomes.

Only a completely verified original-lane slot-zero body costing at most 810
opens five-member work. Use a further clean family branch and a separately
registered finite continuation. Require the exact held Fraction, five complete
bodies with sum at most 1,170, all ten visits, the fixed wrappers, original
physical boundary/width obligations, and distinct phase/native qualification.
The original and completed lanes remain separate families. A complete body of
810 leaves no margin above the four later 90-gate rank floors.

## 4. Attribution, validation and closeout

Every adopted circuit and software component needs full author names, method
and version, exact source/build/patch identities, role and license/NOTICE
preservation. Bind actual circuit bytes and source-catalog bytes to every
retained tape. Preserve existing sources and create a versioned successor
catalog when adding actual implementation roles. A comparison citation is not
an implemented construction. The contract lists the existing XAG and BASE
author entries to carry forward when applicable.

Validate each new OpenSpec change strictly, then test only meaningful semantic,
accounting, provenance and supervision risks of changed implementation code.
Use the repository's required Python/Ruff/Pyright gates for Python changes.
Do not mark unchecked tasks complete because a plan validates. Native assets,
source eligibility, complete portfolio pricing and release remain their own
gates; missing native assets do not invalidate a passing portable result.

After comparison, commit/push its evidence and PR. A selected integration starts
on a fresh branch from current main, imports only reviewed changes, resolves
conflicts and reruns the necessary checks. If compiler/scheduler dependencies
changed, re-register and revalidate the candidate before transferring costs.
No experimental result authorizes rewriting old receipts or claiming release.

## Evidence basis and limits

The retained review supports a scoped 1,070 family floor, an 810 symmetric
slot-zero ceiling, a 1,170 five-body allowance, and the alternative-completion
structural observations. It does not contain a newly synthesized affordable
writer. The 8,474/8,463 values are literal residual costs. The historical 2,502
XAG prefix and BASE summaries lack recovered underlying receipts in that
review; none is a universal lower bound on the new experiment.

The primary selection rule is complete scheduled cost with correctness and
workspace obligations. Rank, ANF size, essential-input count, tensor rank and
unique AND nodes remain explanatory measurements with their own scopes.
