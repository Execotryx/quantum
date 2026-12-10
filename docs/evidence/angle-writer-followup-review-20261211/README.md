# ANGLE writer follow-up: review and Astra evidence

**Date:** 2026-12-11, Asia/Qyzylorda (UTC+05:00).

**Reviewed implementation:** `03de09aed31f3dd36a59a452f921d82a1eafb1b1`.

**Scope:** portable function, accounting and scoped algebraic results; planning inputs, not a new qualified writer or native result.

## Read order and precedence

1. Read the [Codex implementation plan](../../angle-research/writer-followup-implementation-plan-11-12-2026.md) and [input manifest](review-inputs.json).
2. Read the immutable [follow-up review](final-review.md) and [machine-readable findings](findings.json).
3. Read the additive [Astra review](astra-review.md), [Astra findings](astra-findings.json) and [final plan review](astra-plan-review.md).
4. Read the new [OpenSpec proposal](../../../openspec/changes/implement-angle-writer-followup/proposal.md), [design](../../../openspec/changes/implement-angle-writer-followup/design.md), [tasks](../../../openspec/changes/implement-angle-writer-followup/tasks.md) and five capability specifications.

The original review is retained byte-for-byte. The Astra review strengthens its next-step recommendation: product-specific low forms **confined to the frozen blocks** still fail the held budget. Its later **Executed one-witness probe** section also supersedes the earlier generic suggestion to emit that residual as a candidate. The known equality-coalesced completion already fails by count. The current plan therefore ports the witness and an isolated primitive, with an explicit stop before full residual/family emission or candidate-native qualification.

The planning review records three clarifications incorporated before publication: separate legal-projection certificates from candidate applicability, require one bounded P4 reproduction probe, and compare equal member/direction/cost scopes. It is a review of the plan, not an additional scientific campaign.

## Artifact identities

| Artifact | Contents and role |
| --- | --- |
| [research-audit.zip](research-audit.zip) | Original 24-payload audit, with unchanged reports, scripts, results and an internal manifest |
| [research-audit.manifest.json](research-audit.manifest.json) | Exact copy of the archive's original manifest |
| [astra-audit.zip](astra-audit.zip) | Eight scientific payloads: Astra report/findings, flattening/checker programs and data, and the witness program/data |
| [astra-audit.manifest.json](astra-audit.manifest.json) | Hashes and lengths for all eight Astra scientific payloads |
| [review-inputs.json](review-inputs.json) | Hashes of the readable copies, archives, manifests and pinned primary archive; scope and numerical contracts |
| [planning-validation.json](planning-validation.json) | Documentation/evidence publication checks, distinct from implementation tests |

The primary implementation campaign remains at [campaign.zip](../angle-writer-block-20261211/campaign.zip), SHA-256 `09eeaf954d530200a724f580fe60a2fafc225fd53271d39c3c5510a730bc9001`. It is not duplicated here. The original follow-up ZIP has SHA-256 `6df353e7f324eb8c5c14ec14f0b7f0528b2294bc57f5abe6f0605899a73e3a4f` and prefix `followup-review-20261211/`. The Astra ZIP has prefix `astra-followup-review-20261211/`; its hash is recorded in the input manifest. Manifests exclude themselves from payload counts and are checked separately against the declared archive member.

Source-relative links inside the immutable reports refer to their original extracted audit layout. Use the extracted ZIP for those links rather than rewriting the historical report. Its reported source and test environment remain historical evidence. Execution after this plan must bind its actual source, dependencies and assets through a new versioned intake; the predecessor schema is pinned to different review inputs.

## Decisive results and limits

| Result | Interpretation |
| --- | --- |
| 25,084 / 24,780 combined dictionary costs | Exact portable frozen-choice controls, still above paired-child 12,470 and held allowance |
| 12,670 / 12,580 fixed-common-basis floors | With fixed zero extension, exclude beating paired-child in that specific model |
| 11,500 / 11,410 legal-only common-basis floors | Exclude held, but do not prove failure against paired-child |
| 7,438 / 7,438 affine block-local floors | Broader legal-only obstruction even with a product-specific low form, under one-paid-product-per-block ownership |
| 1,070 global affine flattening floor | An inconclusive relaxation, not an achieved construction |
| 1,260 to 1,259 mixed products | One exact equality-coalesced independent-slice completion of the cross-block witness |
| `2 * (1259 + 16) = 2550` | That slot's two visits alone exceed the entire held family allowance before preparation |

The last result rejects only the specified completion recipe. Further dyad extraction, canonical factor merging, a new chart or a different grammar requires fresh reconstruction and counting. The block-sum argument is an event-ownership restriction, not a general tensor-rank direct-sum theorem. Legal-projection invariance does not permit stale full-candidate applicability receipts. A primitive passing portable replay establishes neither native phase correctness nor full-family qualification.

## Reproduce the Astra scientific fixtures

First verify the input hashes and every archived payload against `review-inputs.json` and the manifests, then extract both ZIPs into a temporary directory. The programs are immutable audit programs, not production APIs. They use the existing primary campaign; no native backend is needed for these algebraic checks.

From the repository root, with the frozen Python environment active and `ANGLE_FOLLOWUP_REVIEW_WORK` set to the temporary extraction directory:

```bash
python "$ANGLE_FOLLOWUP_REVIEW_WORK/astra-followup-review-20261211/flatten.py" \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/followup-review-20261211/root" \
  docs/evidence/angle-writer-block-20261211/campaign.zip \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/reproduced-flatten.json"

python "$ANGLE_FOLLOWUP_REVIEW_WORK/astra-followup-review-20261211/check_flatten.py" \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/followup-review-20261211/evidence/peer_review_basis_floor.py" \
  docs/evidence/angle-writer-block-20261211/campaign.zip \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/reproduced-flatten.json" \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/reproduced-wide.json"

python "$ANGLE_FOLLOWUP_REVIEW_WORK/astra-followup-review-20261211/witness.py" \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/followup-review-20261211/root" \
  docs/evidence/angle-writer-block-20261211/campaign.zip \
  "$ANGLE_FOLLOWUP_REVIEW_WORK/reproduced-witness.json"
```

The transpose checker independently reconstructs coefficients, uses a separate rank calculation and recounts wrapper events. The witness receipt contains elapsed time, so validate its mathematical fields and input identity instead of requiring a byte-identical elapsed-time field. Preserve original receipts and write reruns to new paths. Port the audited algorithms through the supported execution and accounting owners before treating their outputs as candidate admission evidence.
