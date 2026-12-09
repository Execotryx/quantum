# Exact v227 DQI return rewrite screen

The v227 three-anchor decoder return accounted for about 106,880 charged
gates per shot in the larger 256-shot development panel. The score-35
development budget requires a whole-decoder reduction of about 12,479
gates per shot at Q900 and the registered companion targets.
[Matched v227 stage profile](degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

The new screen binds the exact v227 KMB and the prior landmark receipt.
It exports the KMX with the same pinned backend and checks its SHA-256
before scanning from the decoder-return byte offset to the end of the
member. Instruction counts must match the measured interval.

The affine pair screen transports product controls and output directions
through Clifford value gates. The strict measured-bank screen preserves
the prior phase and guard fences. The relaxed variant grants free
phase and classical repairs, which lets the displacement subspace cross
phase-only and classical operations. A guarded quantum value operation
or measurement still ends the frame. The relaxed model screens which
unchanged output displacements can reach an unguarded HMR. Native savings
require an emitted phase repair and an outcome map.

## Result

Google Cloud Shell reproduced the WSL screen counts and circuit
identities. The measured-bank regression suite passed in both
environments.
[Cloud receipt](evidence/aggregate36-20261126/dqi-v227-return-screen-cloud.json)

The exact interval contains **19,804,637** native instructions and
**107,414** CCXs. The affine screen examined **107,037** CCXs without
inline conditions, including gates under nested classical conditions.
It found 135 possible same-direction pairs before control compatibility
and zero compatible fusions. The strict displacement screen also
found zero deletions.

The relaxed displacement screen counted **294** potentially deletable
CCXs after granting free phase and classical repairs. Even if all 294
executed on each trajectory and could be removed at zero cost, they
would account for only **2.36%** of the 12,479-gate gap at Q900 and
**6.97%** of the 4,217-gate gap at Q888. This closes the screened
return-only route as a way to meet either resource target. A wider
decoder redesign could still use individual sites as part of a larger
change.

## Root-scan research

Additive FFT and Chien evaluation of a variable locator at fixed field
points are both linear over GF(2) in the locator coefficients. Each
constant field multiplication can lower to XOR gates. Faster evaluation
in a classical operation-count model therefore gives no charged-gate
saving on its own. Under free coefficients, two distinct evaluation
points have independent field values because varying the constant and
linear terms gives an invertible two-by-two Vandermonde system. A
shared zero-test construction would need a stronger invariant on the
live locator than shared linear controls across two evaluations.
[Additive FFT](https://arxiv.org/abs/1802.03932)
· [Reversible DQI decoder](https://arxiv.org/abs/2510.10967v2)

Trace factorization could generate a sparse root list. A reversible
experiment would have to charge all variable-modulus reductions,
factor routing, and the coherent runtime-mask lookup at the recovered
addresses. The classical comparison of root-finding algorithms does
not price those operations. The existing supplied-residue scan is
a more direct comparator because it already charges the root tests and
the mask phase. A new complete decoder must also charge residue
preparation and inverse cleanup.
[Classical root-finding study](https://arxiv.org/abs/1702.07737)
· [Runtime-mask scan and residue cost](aggregate-above-36-dqi-residue-scan-26-11-2026-07-46-21.md)
