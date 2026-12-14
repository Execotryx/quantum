# Inverse-pairing feedback comparison

The follow-up uses the same [experiment contract](design.md), full job sequence, native controls and seeded objectives as [the first campaign](../../../docs/evidence/score338-20261213/bounded.json). Keep the original receipt immutable. Treat this as a search informed by earlier results. Within a job, seed the integer model with the previous verified contradictions, plus the known 4066 control for the smaller 22-product search. Include each newly verified contradiction in all remaining rounds of that job.

## Soundness condition

Let m be the integer vector of label counts. For selector s, use its binary activation row H_s and define slack d_s = H_s m − rank(M_s). All d_s are nonnegative integers. A conflict support S contains the tight selectors that restricted the endpoint space and those giving an inconsistent inverse pairing. On that space the XOR of an odd number of inverse matrices vanishes. If all selectors in S remain tight, no direction firing on all of S can be present. The same implication holds when the common image is empty.

For every dictionary direction j active on all selectors in S, impose

`m_j ≤ cap_j × sum(d_s for s in S)`.

Use the existing proven multiplicity bound cap_j. Zero slack forces the label absent. One unit of slack restores its original bound. One cut can exclude multiple impossible lists without banning the label globally. Retain each selector used to shrink the image even if it cancels from the odd XOR. Check the conflict algebra and the original 24-term patch before installation. Recheck rounded proposals against installed rows, including limit incumbents.

## Acceptance

Reconstruct the control, every seeded contradiction and every newly learned support from the pinned inputs. Compare the same template, mask, size and dictionary. Report new lists, duplicates, old contradictions that recur, solver limits with and without proposals, exact rejections and native qualifying products. Distinguish search coverage from score change. No claim of full dictionary exhaustion follows from bounded proposals or solver status.
