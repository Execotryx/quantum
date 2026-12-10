# Codex execution guide

This is the implementation order for the eight proposed changes. The specification package itself implements none of the new scientific tools. Use the repository's current AGENTS.md, existing CLI/plugin conventions and the [shared evidence contract](evidence-contract.md).

## 1. Entry checks

Work in an isolated branch or worktree that preserves user edits. Read the current repository instructions and both pending parent changes before changing code:

- optimize-degree35-components;
- qualify-degree35-portfolio.

Compare the checkout to the reviewed commit f44a665641ca8962cac0b7382ee0900d1b82e3ce. If it has advanced, inspect relevant differences and record a new execution inventory. This package's historical hashes are review anchors, not a demand to undo later work. Audit and reuse already implemented helpers and evidence before adding a duplicate.

Inspect the current checkout and preserve local work when adopting the research changes. Bind the execution revision and source inventory in the registration. Use each installed command's `--help` to verify its arguments.

No experiment outcome is promised. The intended useful deliverable from an implementation pass is working code, tests, bounded receipts and precise next-stage blockers or measured results.

## 2. Execution order and optional inputs

| Stage | Changes | Completion needed to advance |
|---|---|---|
| Foundation | freeze-angle-research-contract; repair-angle-execution-preflight | Common identities/statuses and working portable preflight; native stages additionally require actual native assets |
| First concrete representation test | complete-b128-zero-weight-rows | Exact zero rows, deterministic all-column fill, reconstruction, real-table rank and decoded checks |
| Physical workspace test | reuse-angle-router-workspace | Comparator lifetime/phase proof, emitted common encoding and measured physical map/width |
| Bounded alternatives | recover-angle-nonlinear-coordinates; synthesize-angle-endpoint-windows | Full paired-support witnesses, complete local emission, honest scope and net-price checks |
| Cost-gated alternative | screen-angle-bank-local-frames | Coherent common physical coordinates with encoding/decoding overhead priced before writer work |
| Complete integration | qualify-angle-portfolio-frontier | Complete native family, exact qualified frontier and handoff to existing release owner |

All research lanes need the shared evidence contract. Algebraic work on nonlinear recovery, synthesis or bank frames can proceed independently of the router implementation. Their native composition uses the qualified shared endpoint-frame interface or an equivalently qualified adapter.

The padding completion is optional input to the other lanes, not a mandatory prerequisite. Keep original-table and completed-table campaigns separate. Do not wait for a speculative lane to finish before preserving a useful result from another. The frontier's arithmetic and source-eligibility work can proceed early; its native and release tasks require complete evidence.

## 3. Initial resource registration

These are conservative engineering defaults for the first development campaign, not claims about required research compute. Record the actual chosen limits before starting. A later increase is a named continuation with new limits and preserved previous outcomes.

| Resource or lane | Proposed first limit |
|---|---|
| Concurrent heavy searches | One on a 16 GiB development machine; raise only after measuring headroom |
| Per-process search memory | 4 GiB; include child solver processes in enforcement |
| Threads | One deterministic worker by default; record any alternative |
| Retained search output | 2 GiB per initial lane, excluding separately acquired official assets and final native archives |
| Padding | One unchanged control and one deterministic completion; no randomized or coefficient-refitting sweep |
| Router | Existing schedule and proposed retained-factor schedule, both compact/header modes; no unrestricted allocator search |
| Nonlinear recovery | All five slots; 20 minutes per slot; up to 4,096 relation combinations when not exhaustive; retain at most four witnesses per slot, at most two native single-coordinate prototypes |
| Window synthesis | Use the exact finite window, node, solver, refinement and time caps in its design; no automatic whole-family SAT escalation |
| Bank-local frames | Five slots, 32-row partition, three strategies, up to 64 deterministic tie choices per slot; 20 minutes per slot; retain two plans per slot and at most two native encoding prototypes |
| Complete native families | Respect the existing parent task 3.9 cap of at most four complete families unless a separately registered continuation changes it |
| Frontier | At most sixteen nondominated entries per component in each evidence class, retaining compatibility distinctions |

The output cap is not a universal native serialization disk minimum. Before native execution, observe the actual target filesystem and expected artifacts; preserve the existing temporary-file diagnostics. The earlier 128 KiB free-space incident supplies a failure example, not a sizing rule.

Do not silently oversubscribe memory by running five 4 GiB slot searches together. Poll or checkpoint long work so progress, cancellation and limit enforcement remain effective. A resource limit produces budget_limited, not an impossibility claim.

## 4. Scientific admission and stopping rules

### Padding first

Acquire the exact padded NPZ through existing authorized provenance channels. Compare its digest to the recorded control identity. Confirm exact zero coefficients in every channel of both sibling copies for each selected row, derive the address map, and apply the deterministic 75-column fill. Fail closed if a selected row is only approximately zero or is exclusive to one sibling.

Reconstruct normalized vectors with the ordered official Givens convention, preserve all protected arrays, verify the unchanged control and candidate numerically, and recompute actual ranks/certificates. If assets are unavailable, finish pure implementation and synthetic negative controls, then report table/decoded tasks as blocked. Do not invent a successful rank-9 real-table run.

### Router and actual encoding

Use the retained comparator factors only while their original controls and complement frames remain valid. Erase the borrow predicate, then clean comparator work before lending the wire. Measure peak and serialized width, including the temporary overlap with the parent adder.

The target of 16 charged operations per round trip is a hypothesis for the modified native schedule. Do not assume it follows from the Boolean replay. Emit the real common endpoint E/E-inverse gates and full physical map before claiming a seventh usable low-cache wire.

### Nonlinear and bank alternatives

Require full paired-endpoint identities, target-independent recovery and jointly recoverable omitted coordinates. Price frame entry/exit, nonlinear factor preparation and any changed writer. For bank-local frames, clear the same physical coordinates coherently on every legal bank, including the partial header. Charge bank control and controlled affine operations.

Reject an encoding whose complete overhead rules out a net improvement under compatible bounds. A local dimension count or a cheaper abstract graph alone is not a slot improvement.

### Synthesis

Begin with small real windows and a phase-safe grammar, as specified by synthesize-angle-endpoint-windows. Include both outward and return reachable cut states, all suffix observers and any guards. Independently validate each solver witness over the complete registered support, then emit and compose it.

Use completed attainable cost plus compatible remaining lower bounds to prune. If the table or architecture changes, recalculate the lower-bound terms. An exhausted solver time budget is budget_limited; scoped UNSAT needs a checked proof for that grammar and budget.

### Full family and portfolio

Run the complete family on all 2,380 physical addresses and 64 official shots, with both family traversals inside each address-shot. Report 152,320 address-shots and do not multiply that count again by five slots or two directions. Confirm each boundary, the final zero words and matching decoded chemistry.

Price actual forward and reverse charge, whole-task Q and current compatible companion evidence. Do not spend confirmation data selecting candidates. A source-ineligible or projected frontier remains exploratory even if arithmetic crosses 35.

## 5. Verification commands and environments

The following commands already exist at the reviewed source, but use an installed environment and current help to confirm details:

~~~bash
python -m tools.degree35_budget --help
python -m tools.degree35_budget --registration optimization-v2
python -m tools.hybrid_preflight --help
python -m tools.chem_angle_research --help
python -m tools.chem_angle_frontier --help
python -m tools.chem_angle_quadratic_recovery --help
~~~

`chem_angle_research preflight` accepts the new registration path and an
independently recorded `--expected-sha256`. `check-receipt` also needs an
independent digest and evaluates the requested evidence level. Source
qualification and release continue through the existing portfolio lineage
and paired auditor. New output locations are reserved before writing.

Do not append --registration angle-research-v1 to the existing budget command unless its parser is deliberately extended and tested. The research registration can be an adapter input while the existing authoritative budget selector remains optimization-v2.

For development, use focused tests that substantiate each acceptance criterion, plus the required Ruff, Pyright and repository gates. Do not broaden an expensive test campaign without a concrete unresolved risk or existing gate. The source proposal supplies negative controls; it is not an instruction to mirror implementation details in tests.

Portable checks can run on a supported Python environment. The supplied native binary requires its pinned Linux x86-64/CPython 3.13 environment. Keep the existing dependency locks and plugin environment separate. Do not substitute a newer backend or a macOS native expectation merely to obtain a green job.

Full official metric and confirmation runs remain under the existing complete-strength protocols, not reduced development samples. Public CI's expected missing-assets result remains an explicit contract test.

## 6. Closeout for each Codex pass

Update only task checkboxes supported by actual evidence. Report changed files and commit, commands/tests executed, immutable receipts, measured versus inferred findings, resource use, and exact open task numbers. Keep the best unchanged incumbent available.

If work is blocked, explain the missing file/environment identity and what can run next without it. If the registered search finishes negatively, state the excluded candidate or grammar and preserve counterexamples/proofs. If a candidate succeeds, state the strongest achieved evidence level and remaining qualification gates.

No successful OpenSpec validation, local fixture or model projection closes the existing release tasks. Only the complete source/build/metric/confirmation chain can do that.
