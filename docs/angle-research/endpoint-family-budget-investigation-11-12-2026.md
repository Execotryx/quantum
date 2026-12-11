# Endpoint cache: a route toward the complete ANGLE family allowance

**11 December 2026, Asia/Qyzylorda.** Investigated main:
[`d23a6cbecba7b76e1b0d65c6701b11d91bf9b91f`](https://github.com/Execotryx/quantum/commit/d23a6cbecba7b76e1b0d65c6701b11d91bf9b91f).
Planning branch: `codex/angle-endpoint-family-budget`, created directly
from that updated main. The implementation is specified in
[synthesize-angle-endpoint-budget](../../openspec/changes/synthesize-angle-endpoint-budget/proposal.md).

## Finding

The merged two-gate cache improvement cannot be scaled to the target by
searching more predicates or reserving more caches in the same emitter.
Its replacement rule has only five eligible product intervals per writer.
A new circuit must stop materializing most of the old unary selection
functions.

There is a concrete positive result: endpoint orientation is feasible.
A five-bit OR distinguishes slot zero's alternatives on every legal row.
Full word-only quadratic classifiers distinguish every later slot without
an address-offset lookup. These witnesses reopen a measured endpoint
design, but do not pay for phase repair, value changes or reload.

The OpenSpec therefore prioritizes reversible endpoint-coordinate
transformations with a new residual circuit. Selective erasure is a
separately gated track. No complete family below the allowance was
constructed during this investigation.

## 1. The merged result and audit

PR #6 selected the endpoint-cache research checkpoint. The per-visit
slot-zero body changed from 1,231 to 1,229 in both lanes; its complete
member charge is 1,245 including a 16-charge wrapper. The selected cache
copies the folded address bit q11 into q127, replaces two product
intervals and restores q127. It does not yet exploit live word data.

The counted two-slot-zero-body subtotal plus all ten wrappers is 2,618.
It exceeds the exact family cap before any writer body for slots 1–4 is
included. The historical 12,470 control covers the complete family; the
2,618 partial subtotal is not a new complete-family price.

Sources: [merged checkpoint](endpoint-cache-checkpoint-11-12-2026-03-40-38.md),
[selection report](endpoint-cache-selection-11-12-2026-04-42-42.md),
[terminal receipt](../evidence/angle-endpoint-cache-20261211/final.json).

Independent checks in this investigation verified all 68 archived payload
sizes/hashes and all 387 declared source files at their actual execution
commit `fa951e48f55fcd792f3a43ef8a51a3d9b5d93a00`. The declared source
closure matched. Eight focused endpoint tests passed. These checks do not
claim that the source closure contains every possible external dependency.

The later independent classifier replay covered 4,912 folded cases and
9,520 physical cases per quadratic circuit: both endpoints, both initial
flag values and every physical alias. The words and every nonflag wire
were restored, repeated classification was identity, and post-exchange
flag cleanup passed against an ideal endpoint exchange. The OR5
temporary-AND fixture passed all 512 input/flag/measurement-outcome
branches with zero residual phase coefficients and clean helpers.

This is portable circuit and ideal primitive evidence. No adaptive writer,
conditional reload, full-family native phase or new portfolio qualification
was executed here. The prior native ABI probe serialized and reopened
instructions; its executed-counter claim relied on a docstring check.
The new plan requires actual forced-guard counter calibration.

## 2. Why extending the current cache search cannot solve the budget

### Five eligible intervals

The old writer contains 1,231 charged INIT_AND operations. However,
`lower_stable_cache` only replaces product intervals whose truth function
at creation equals its truth at repayment. There are exactly five such
intervals per member, in three truth classes. Even an oracle offering all
five truths at zero preparation cost could reduce a body only to 1,226.

Thus its slot-zero counted subset is at least

`2*1226 + 160 = 2612`,

and the complete same-rule family is at least

`12470 - 10*5 = 12420`.

Both exceed the approximately 2,500.725 allowance. This is a scoped
exclusion of the current tape and replacement rule. It does not exclude
changing cache transport, interval decomposition or the writer itself.

### The broader old-control inventory also fails

The writer updates output words using 1,228 distinct scalar control
functions. Their rank modulo all live incoming physical wire functions
and the constant is 1,216 for slot zero and 1,211 for each later slot,
in both lanes.

In a static X/CX/CCX/INIT_AND/valid-DEL_AND model, a charged nonlinear
operation adds at most one new scalar truth function to that span. Any
rewrite that still exposes all those controls therefore costs at least

`2*(1216 + 4*1211) + 160 = 12280`.

This remains true with ideal sharing or unlimited cache space. It does
not apply to a different circuit that produces the same output without
forming those controls. Recoding outputs while retaining the same unary
table walk does not remove this obstruction.

These ranks were recomputed on all 4,760 actual physical endpoint cases
per member, including q7. Every folded address has a q7=0 representative:
76 have only that value and 1,152 have both values. No folded row was
introduced by an invalid child assumption.

## 3. The tested search was much narrower than its names suggest

The retained 64 stable predicates are eleven address literals and 53
nontrivial address products. Only q11 is profitable under the current
replacement rule. No retained witness includes an active word wire.

The literal-pair screen tests 3,072 of 5,565 possible pairs: all 55
address-address pairs, all 1,045 address-word pairs, and 1,972 of 4,465
word-word pairs. It leaves 2,493 word-word pairs untested.

The orientation screen's first 32 distinct quadratic features are exactly
q0*q22 through q0*q53. No word-word product enters that feature set.
The failure is therefore a failure of that feature prefix, not an
exclusion of quadratic orientation. Expanding it can find orientation,
as shown below; expanding it cannot overcome the five-interval ceiling
without replacing the old emitter.

## 4. New full-support orientation witnesses

### Slot zero: five-bit OR

On all 1,228 folded rows and all 2,380 physical aliases in both lanes,
the encoded before word is zero and the after word is nonzero on at
least one of physical q22–q26. Therefore

`g(w) = w10 OR w11 OR w12 OR w13 OR w14`

is an exact absolute orientation predicate, where indices 10–14 refer
to the global 105-bit encoded word. The current address-affine offsets
are zero; a changed frame must recheck that fact.

An explicit unitary OR circuit uses seven CCX per computation and three
clean intermediates plus the orientation flag. A temporary-AND variant
uses three INIT_AND, one root CCX and three DEL_AND, totaling four
charged operations. Each helper is repaid before any of its word
controls changes, so its outcome-phase coefficient is exactly zero.

After the endpoint exchange, X the orientation flag and recompute g on
the final word to clear it. This costs 14 unitary CCX per visit, or eight
charged operations with the qualified temporary-AND implementation.
The label must remain coherent through the body; it cannot be measured
to choose a classical forward/return implementation.

### Every slot: absolute quadratic classifiers

The complete word-only quadratic solve produced exact classifiers
g(B)=0 and g(A)=1 for every slot and both lanes. Each endpoint pair is
noncoincident. The chosen polynomials factor as follows:

| Slot | Polar rank | Products of linear parities per computation | Compute and clear per visit |
| --- | ---: | ---: | ---: |
| 0 | 26 | 13 | 26; use the cheaper OR5 instead |
| 1 | 60 | 30 | 60 |
| 2 | 60 | 30 | 60 |
| 3 | 60 | 30 | 60 |
| 4 | 60 | 30 | 60 |

Each product is emitted by preparing two parities on word anchors,
applying a CCX to the separate flag, and restoring the anchors. It needs
no additional clean helper beyond that flag. Exact factor certificates
include the Boolean diagonal corrections; independent gate replay
validated the full schedules.

The easier difference-only equation g(B) XOR g(A)=1 has retained
13-product solutions in all slots. Later before-endpoint offsets are
nonzero on about half the rows. They cannot be treated as free absolute
labels. Conversely, a static selector-flip normal form can use relative
labels without ever forcing an absolute zero value.

The new classifier flag initially uses q127, colliding with the merged
cache-1 owner. The implementation must reassign/drop that cache and
count the change; the two components cannot simultaneously claim it.

## 5. The proposed static architecture and its narrow budget window

Seek a reversible transformation S such that

`S(a,B(a),0) = (a,c(a),b(a),0)` and
`S(a,A(a),0) = (a,c(a),b(a) XOR 1,0)`.

The same selector X exchanges these representations, and S inverse
returns the opposite endpoint. The payload c(a) is invariant but may be
nonzero. The label baseline b(a) may depend on address. Requiring b(a)=0
would unnecessarily exclude useful static circuits or introduce an
address-offset lookup.

The search operates on target-free nonlinear shears and their exact
current care sets, using low-rank quadratic representatives, shared
nonlinear work and bounded multilevel enabling moves. A partial transform
needs a complete new residual circuit. It does not inherit selector-only
costs, and keeping the old unary controls remains excluded.

For a literal equal-cost unitary encoder/decoder pair, with decoder
charges D_j, total family cost is `4*sum(D_j)+160`. The exact budget
requires `sum(D_j) <= 585`.

At the canonical cut only the label differs, by one. The final word
differences have ranks 95, 90, 90, 90, 90 modulo the constant. Since
each scalar nonlinear decoder operation adds at most one difference
function, the decoder sum is at least 455. This gives a **1,980**
family floor and leaves at most **130** decoder charges above that floor.
Slot zero must have a decoder of at most **225** charges even if the
other four reach their rank floors.

These bounds are necessary tests, not evidence that such decoders exist.
A measured encoder does not acquire an inverse by reversing DEL_AND
instructions; it needs separate encoder and decoder implementations,
costs and phase proofs.

The general static endpoint delta bound is weaker: 1,070 combined and a
necessary slot-zero body ceiling of 810 when the other bodies each have
rank floor 90. Its proof is new to the paired physical support and is
distinct from earlier address-only XAG bounds. Adaptive means and other
gate models require their own applicability argument.

## 6. Selective erasure: useful prerequisite, unresolved economics

The orientation circuits allow a serious selective-erasure test. For
erased word subset E, orientation o and X-measurement outcomes m, the
phase is

`m·B_E(a) XOR o*(m·(A_E(a) XOR B_E(a)))`.

Both terms must be repaired. The first vanishes in slot zero, but
generally not later. Surviving coordinates, phase-reader lifetimes,
retained-output updates, reload and flag cleanup must all be explicit.
Classical measurement outcomes do not make coherent address-dependent
phase computation free.

Using the observed four-charge OR and 30-product later classifiers,
orientation costs 496 across ten visits. With wrappers, 656 is already
spent. The remaining exact allowance is approximately **1,844.725** for
every phase repair, value update, reload and additional operation.
The all-unitary OR variant leaves approximately 1,832.725.

The plan begins with fixed subsets of one, two or four erased coordinates
and a matched no-erasure control. Erasing all 95 words and attaching a
generic clean loader is not assumed to be economic. A useful erasure
must remove more real work than its full correction/reload schedule adds.

## 7. Implementation order and acceptance

The OpenSpec first reproduces the certificates, owns the orientation
circuits and calibrates the actual native counter. It then tests the
new reversible-coordinate architecture under a tight slot-zero gate.
The selective-erasure track requires a complete resource sketch and
supported phase semantics before emission. Later synthesis is gated by
a viable original-lane slot-zero result; the completed lane remains a
separate robustness result.

All research uses finite registered limits: one worker/thread, 1 GiB,
64 MiB retained output, a 600-second two-lane pilot and a 5,400-second
campaign. The exact five-member forward/return family determines the
economic result. Numeric cost, symbolic phase, native verification,
source qualification and paired portfolio/release gates remain separate.

The statement “only 118 more charges are needed” would be misleading:
removing 118 from the 2,618 partial subtotal leaves no integer body
allowance for the four unpriced writers. The new implementation must
solve the family allocation, not only that displayed deficit.

## 8. Investigation methods and attribution

The research-investigator used **bisociation**, **trisociation**,
**strong inference** and **structure mapping**. The useful intersection
was reversible synthesis with classification of promised endpoint states;
the third necessary element was factorization plus physical lifetime and
phase accounting. Explicit full-support tests distinguished intrinsic
impossibility from the old feature-order restriction. A separate Astra
review derived the static and decoder bounds, then corrected the proposed
static form to accept relative rather than mandatory absolute labels.
An independent audit replayed the actual new gate schedules.

Temporary logical-AND credit remains with **Craig Gidney**, *Halving the
cost of quantum addition*, including the **Cody Jones** lineage in
*Novel constructions for the fault-tolerant Toffoli gate*. QROAM/unlookup
credit belongs to **Dominic W. Berry, Craig Gidney, Mario Motta, Jarrod R.
McClean and Ryan Babbush**. **Danial Motlagh and Matthew Pocrnic** are
credited for the SelectCopy comparison, not for an implemented ANGLE
writer. The new witness discovery and endpoint synthesis proposal are
project-specific work, with no endorsement claim.

[Temporary logical AND](https://doi.org/10.22331/q-2018-06-18-74) ·
[Toffoli lineage](https://doi.org/10.1103/PhysRevA.87.022328) ·
[QROAM unlookup](https://doi.org/10.22331/q-2019-12-02-208) ·
[SelectCopy comparison](https://arxiv.org/abs/2605.20334v1) ·
[existing full source catalog](circuit-sources.json)

## Evidence

The [research evidence directory](../evidence/angle-endpoint-budget-review-20261211/README.md)
contains the compact findings, independent replay receipts, complete
rank/classifier data, source hashes and a manifest-bound audit archive.
The archive includes exact parity masks, gate schedules and reproduction
scripts. Measurements in these records describe bounded planning probes,
not an implementation of the proposed full writer.
