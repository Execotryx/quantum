# ANGLE post-review execution evidence

The [dated implementation and comparison](../../angle-research/post-review-implementation-10-12-2026-19-31-00.md)
describes the tested scope. The [historical review delivery](../angle-post-review-20261210/README.md)
and [OpenSpec task list](../../../openspec/changes/implement-angle-post-review-findings/tasks.md)
retain the plan and open gates.

| Artifact | Scope |
| --- | --- |
| [Intake](post-review-intake.json) | Audited the 177 ZIP members and selected 60 fixtures by SHA-256. |
| [Recovered inputs](primary-recovery.json) and [raw receipts](recovered/) | Historical bytes, original locators, and observed digests. The additional reference registration in `recovered/` matches the historical banked family. |
| [Execution registration](post-review-execution-final.json) | Exact execution revision, input roles, source closure, and stage-specific blockers. |
| [Historical source reconciliation](source-reconciliation.json) and [planning CI](planning-ci.json) | Separate source and job-level observations for the reviewed and planning states. |
| [Table replay](post-review-table-final.json) | Coefficients, ranks, membership and decoded metrics for the exact padded and completed NPZs. |
| [First recovery search, original](recovery-original-folded/result.json) and [completed](recovery-completed-folded/result.json) | Complete per-slot gzip ledgers and basis artifacts alongside each result. |
| [Compact continuation, original](recovery-original-folded-compact/result.json) and [completed](recovery-completed-folded-compact/result.json) | Replays ordered factors for all 40,960 attempted masks. Uses the [compact execution registration](post-review-execution-compact.json). |
| [Recovery comparison manifest](recovery-compact-comparison.json) | Initial and compact counts, witness schedules, and exact file identities. |
| [Slot-0 common recovery](common-slot0/) | Portable audit of every subset of the admitted witnesses in each table. The receipts bind the source script, registration, support and five stage tapes. |
| [First recovery compiler source](first-recovery-compiler-source.tar.gz) | Five exact sources from the original registration. These precede the compact ledger continuation. |
| [Original selected560 tapes](selected560-original.zip) and [completed selected560 tapes](selected560-completed.zip) | Each ZIP contains a registration, result and all ten portable gate tapes for matched comparison. |
| [Native reference comparison](post-review-native-comparison.json) | Both lanes, each with full member hashes, output identity, widths, gate means and repricing. |
| [Original native control](native-original/) and [completed native control](native-completed/) | Original producer receipt, family registration and official verifier output. |
| [Exact development budget](post-review-budget-initial.json) | Measured Q37/DQI companions, exact allowance and reserve, and an unequal-direction check. |

Historical replays use execution HEAD
`e77135d01f2693a06563ead5bd992ba6e4619939`, the file bytes pinned by the
registration, and the original repository-relative inputs. To reproduce
the first run in a separate checkout, overlay this branch's implementation
and the five frozen source files, then check the source closure. Restore
each receipt and registration to its registered locator, including
`runs/post-review-execution-final.json` and `runs/post-review-intake.json`.
Place the two B128 tables and official assets at the paths and hashes in
the primary recovery manifest. The compact continuation uses its own
execution registration and new output directories.

Use a Python 3.13 environment from the frozen lock and `PYTHONPATH=src:.`.
`python -m tools.chem_angle_post_review replay-table` takes the execution
registration, its trusted digest and a fresh output path.
`python -m tools.chem_angle_quadratic_recovery verify` takes the lane
registration and digest, then the result and digest. Preserve the gzip files
beside the result. `python -m tools.chem_angle_post_review compare-native`
takes the execution registration and digest, the two family receipt paths
and their digests, then a fresh output path. Native replay also needs the
registered serialized members and official-schema NPZ beside each receipt.
The family registration and receipt files give their hashes.

The common-map audit is reproduced by running
`python docs/evidence/angle-post-review-execution-20261210/common-slot0/check_slot0_common_recovery.py <new-output-dir>`
from the execution checkout after restoring the compact registrations and
slot-0 ledgers to their registered paths under `runs/`.

The native comparison is a development reference measurement. The
portable reports give endpoint and gate evidence for the specified writer.
The qualification authority remains the existing complete archive, metric
and independent confirmation workflow.
