# Prepare a reproducible ANGLE completion/factoring comparison

## Why

The earlier XAG/BASE comparison froze the full zero extension, while the new
alternative completion changes off-support values without changing legal
endpoints. Its lower literal ANF cost is not an optimized shared circuit cost.
A new controlled experiment needs a full-table-aware successor, a reproducible
backend and a clean common source base before comparing four independent arms.

The planning baseline is main `2e29752ad93772c6edcab675107f1004a489b264`, whose
tree equals the reviewed `bfd82080a7404b5183b2a9109f23818353364ce8`. The
[retained review](../../../docs/evidence/angle-completion-factorial-review-20261211/review.md)
contains the verified inputs and the scope of the existing exclusions.

## What Changes

- Add a separately versioned completion/factoring registration and table-aware
  oracle/composition checks, preserving historical zero-extension receipts.
- Implement both distinct initial top-bit front ends and one common shared
  XAG compiler, static X/CX/CCX scheduler, 21-work-wire policy and cost ledger.
- Freeze canonical inputs, complete implementation/dependency closure, author
  attribution, phase-specific resource bounds and truthful receipt statuses.
- Provide exact graph/scheduler-context confluence detection and the four-cell
  execution interface without running a broad campaign during tool selection.
- Deliver a reviewed scaffold commit on main as the immutable base for four
  new clean experiment branches.

## Scope and impact

This change owns the shared implementation only. A–D execution belongs to the
four `run-angle-completion-*` changes; comparison and continuation have their
own owners. Use `codex/angle-completion-scaffold` from fresh main. Do not
implement on main, reuse the old endpoint branch, or tune one arm separately.

Reuse existing intake, PreparedSlot binding, physical composition, bounded
recording and source-attribution owners. The planned new owner is
`src/qcompile/chemistry/completion_factorial.py`, with CLI
`tools/chem_angle_completion_compare.py`. These paths are proposed, not
implemented commands. Keep public plugin catalogs aligned if the eventual
implementation exposes a new supported command.

Read [design.md](design.md), [tasks.md](tasks.md), the
[requirements](specs/angle-completion-comparison-foundation/spec.md), and the
[shared contract](../../../docs/angle-research/completion-factorial-contract.md).
