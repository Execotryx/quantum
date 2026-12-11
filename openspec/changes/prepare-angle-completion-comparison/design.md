# Common implementation design

## Source and branch lifecycle

Read the [coordinator](../../../docs/angle-research/completion-factorial-implementation-plan-11-12-2026.md)
and [contract](../../../docs/angle-research/completion-factorial-contract.md).
Create a new clean scaffold worktree from updated main. Inspect relevant drift
from the planning anchor and bind any changed scientific inputs explicitly.
Commit executable code before generating registrations; keep fixtures and run
outputs outside source. Do not hash a registration into itself or mistake a
later evidence commit for the source that executed.

After focused checks and PR review, merge the shared harness and freeze that
main commit as EXPERIMENT_BASE_SHA. The four cell branches independently fork
from this SHA. A compiler/scheduler fix requires a new common round; it is not
permitted as a hidden treatment-specific patch. Native asset availability is
recorded separately from portable compiler/scheduler availability.

If the reproducible XAG backend/scheduler is unavailable, an availability-only
checkpoint may still be reviewed and merged with its intake and provenance
checks. It may freeze a probe base with `primary_backend_status=unavailable` for
the conditional selector, leaving A–D blocked and unimplemented tasks open. A
later available backend needs a new common primary base/round. This is a partial
capability closeout, not successful implementation of the compiler/scheduler.

## Ownership and adapter boundary

Reuse `recover_intake`/`prepared_lanes` from the existing endpoint-budget intake,
`PreparedSlot.binding()` for legal physical identity, `GateEvent`/`GateTape`
for the emitted representation, and `compose_member`/`verify_member` for public
boundary checks. Validate their assumptions at the execution revision.

The existing `tools/chem_angle_comparison.py` is a historical zero-extension
contract; its folded checker and sampled dirty-word checks must not silently
become proof of a new completion's arbitrary-dirty interface. Add an explicit
successor adapter whose table identity is independent of the legal transition
hash. Preserve old parsers, schema versions and stored receipts.

Proposed new owners are `completion_factorial.py` for immutable table/front-end
records and verified graph/schedule adapters, and
`tools/chem_angle_completion_compare.py` for registration, cell supervision and
report collection. The implementation must document actual CLI syntax; none
is claimed available by this plan.

## Exact tables and distinct initial graphs

Construct zero and alternate tables exactly as the shared contract specifies.
Verify all 1,228 legal values and hash all 2,048 entries. Preserve address and
95-bit active-output order. Reproduce the high-cofactor and eight-input Davio
observations without treating them as costs.

Build Shannon's initial root from complementary h-controls on separately
synthesized L/H. Build positive Davio from L/D and hD. Use the same lower-order
synthesis policy and global cross-output sharing/rewrite pass. Common rewrites
may conflate the graphs; preserve the initial graph identity and disclose
confluence. Only canonical graph equality plus full scheduler-context equality
permits shared execution. Truth-table equality cannot justify deduplication.

## Backend selection and reversible scheduling

Select exactly one reproducible backend/scheduler pair for a round. Restore
archived software only if source/build/patch identities can actually be checked;
otherwise name a new baseline. Use small semantic smoke cases and availability
checks before freeze, rather than choosing a backend from unreported A–D wins.
The existing source catalog supplies candidate tool pins and authors; validate
the actual adopted identities and applicable licensing policy.

The initial tape grammar is static X/CX/CCX. Schedule shared products using the
real 21-clean-wire interior allocation and count every recomputation and
uncomputation. Do not treat 95 dirty outputs or raw child q7 as spare work.
Maintain explicit creation/use/uncompute lifetimes and output order. Common
parity preparation, root controls and cleanup are fully priced.

Keep construction/rewrite and scheduling budgets separate so a faster graph
build does not increase its scheduling search allowance. Use the shared
contract's finite defaults and reserve recording/closeout capacity. A missing
backend or unschedulable bounded graph is a precise outcome, not a zero cost.

## Proof, measurement and receipts

Prove arbitrary-output XOR by checked address-only/write-only-output discipline
or complete formal equivalence. Exhaustively verify the selected full table,
then independently replay all 4,760 actual endpoint cases through the physical
member verifier. Track primitive proof, body proof, native verification and
family qualification independently.

Canonical receipts bind source, registration, table, graph, scheduling context,
tape, attribution, full counters and limits. Completed body cost is null when
unavailable; a partial over-budget certificate has a separate field. Attempt a
complete bounded cost even after 810 to permit matched comparisons, while
blocking that body's family expansion. A deduplicated cell retains its own
identity and refers to the verified shared execution without fabricating a run.

All attribution records identify actual authors/source roles and retain
licenses, NOTICE and exact code/build/tape/catalog hashes. Preserve historical
catalog bytes when creating a successor implementation catalog.
