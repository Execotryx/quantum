# Research-investigator challenge of the 232-gate encoding claim

Date: 2026-12-10. Repository: `Execotryx/quantum`, branch `codex/angle-research-foundation`, reviewed head `bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf`; scientific implementation `ddac86856c92cf0560e6c03219800a93636920be`.

## Conclusion

**The numerical saving survives the challenge and now has stronger evidence: the five retained corrections can be composed into complete portable five-member families with an exact 232-CCX encode/decode subtotal per traversal.** This was checked for both original and completed endpoint tables. The independent probe reconstructed each complete `2380 × 75` angle-word array and matched its retained array hash, cleared all eleven leased coordinates per member, checked both visits of the same member, and restored zero words after all five forward members and the same five members in reverse order. This closes the earlier uncertainty about portable endpoint composition. It does not provide native phase qualification or recover the original NPZ containers. [Composition results](../composition/composition-232-results.json)

**The saving still does not make either tested writer competitive.** The prefix family costs 24,882 per traversal and 49,764 combined; the paired-child diagnostic costs 6,467 and 12,934. Both remain 232 per traversal more expensive than their affine-only controls, which do not pay for an unused recovered coordinate. The actual sum allowance is approximately 2,500.7248883577037. A cheaper encoding is useful only when its consumer benefits enough to pay for it. [Composition results](../composition/composition-232-results.json) · [Independent audit](audit-232-results.json)

**One important conclusion changes:** the selected560-specific, preparation-free lower bound of 2,560 cannot exclude these new maps. Their actual legal projected ranks remain 1,033 per original-table member and 1,024 per completed-table member, but disjoint encoding plus routing falls from 640 to 312. At eight caches, the new preparation-free combined floors are 1,924 and 1,904. Under a separately imposed requirement for 57 low and fourteen high first creations in every member, the floors are 2,634 and 2,614, which still exceed the allowance. These are different conditional models, not contradictory findings. [Independent audit](audit-232-results.json)

## 1. Methods and competing explanations

The `research-investigator` skill selected strong inference and model-based reasoning. The explicitly requested bisociation and trisociation skills were also loaded and applied. The investigation used the retained primary artifacts and bounded computation; it did not run a new search campaign or native backend.

The rival explanations were:

| Explanation | Discriminating prediction | Result |
| --- | --- | --- |
| The 232 arithmetic omits charged recoding, frame, cleanup, or scratch work | Fresh physical forward/inverse emission exceeds 232 CCX or requires additional clean ancillas | Not observed; both direct and composed paths reproduce 232 without extra clean scratch |
| Individually valid relations fail actual endpoint composition | An endpoint, alias, projection, inverse-entry lease, or five-member return check fails | Not observed on either complete hash-matched word array |
| The wrapper saving is real but the tested writers cannot use it | The recovered lease is unused and body charge remains 4,914 or 1,231 per member | Observed |
| The selected560 preparation-free exclusion transfers unchanged | The actual new-map ranks and new overhead still give a combined floor above the allowance | Not observed; fresh eight-cache mixed-only floors are 1,924/1,904 |

The hypothesis record and script preserve the tests and exact outputs. The focused bounded audit independently rebuilt all ten `FramedRecovery` objects from their source ledgers, matched each newly compiled schedule hash to the retained schedule, and replayed 364 states per map: zero, all ones, each retained single bit, and 256 deterministic random states. These states lie in the affine chart and extend beyond the endpoint relation. Every emitted forward/inverse matched its logical map, preserved the raw-child wire, and used no external scratch. This is a supplementary compiler check, not a substitute for the complete endpoint probe. [Hypotheses](pretest-hypotheses.json) · [Audit script](audit_232.py) · [Audit results](audit-232-results.json)

## 2. What is being compared

### The 560 and 232 quantities have the same charged boundary

The selected specialized encoding costs `[32, 62, 62, 62, 62]` per application across the five members. The retained quadratic alternatives cost `[12, 26, 26, 26, 26]`. Each traversal applies its encoding and decoding once per member:

\[
2(32+4\cdot62)=560,\qquad
2(12+4\cdot26)=232.
\]

The saving is 328 charged gates per traversal, or 656 across both directions. Affine frames and direction recodes use X/CX. The quadratic compiler prepares control parities using existing nontarget wires, applies one CCX per factor, and reverses the parity preparation. The inverse emits the reverse schedule. Quotient lifting does not introduce an uncounted charged gate or ancilla. These statements were checked against emitted gates, not inferred only from the ledger's `total_ccx` field. [Audit results](audit-232-results.json) · [Compiler source](https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/quadratic_compiler.py) · [Framed recovery source](https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/recovery_quotient.py)

The narrower charged comparison is not concealing a larger wrapper X/CX count. Including both affine frames and both directions of all five member wrappers gives:

| Table | Wrapper | CCX | CX | X |
| --- | --- | ---: | ---: | ---: |
| Original | Selected560 | 560 | 42,076 | 416 |
| Original | Direct `FramedRecovery` | 232 | 40,022 | 6 |
| Original | Composed `CommonRecovery` | 232 | 40,426 | 6 |
| Completed | Selected560 | 560 | 41,992 | 432 |
| Completed | Direct `FramedRecovery` | 232 | 40,034 | 4 |
| Completed | Composed `CommonRecovery` | 232 | 40,176 | 4 |

The `CommonRecovery` adapter absorbs the direction recode into a re-synthesized affine frame, which adds some CX relative to direct emission while preserving the charged subtotal. The complete composed tapes use that adapter, so their exact all-gate counts must use the composed rows. No claim about a physical machine's runtime or error rate follows from these counts alone. [Audit results](audit-232-results.json)

### What the search did and did not reject

The four 26-CCX minima were retained as `over_charge`, not as failed algebraic recoveries. The source constructs a valid `WordRecovery`, wraps it in a `FramedRecovery`, and only then chooses `admitted` or `over_charge` using the 12-CCX threshold. Thus the threshold rejected admission, not correctness. The later complete probe supplies the endpoint/composition evidence that the status label alone could not supply. [Search source](https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/src/qcompile/chemistry/recovery_search.py) · [Composition results](../composition/composition-232-results.json)

The vector `[12,26,26,26,26]` is the minimum among retained attempts in each slot. It is not a global optimum over all quadratic relations, directions, encodings, or writer compositions. The bounded searches reached their attempt caps. Likewise, there are five per-member maps, each exposing one new coordinate alongside ten affine-clean coordinates. These are not five simultaneous extra leases in one member. Different physical target wires across members are compatible because every member decodes to the canonical packet before the next member begins. [Retained witness extraction](../../evidence/cheapest-witnesses.json) · [Composition results](../composition/composition-232-results.json)

## 3. A real failure mode: changing the map requires changing the writer table

A low-cost invertible encoding is not sufficient to justify wrapping an old writer table unchanged. A four-variable toy model demonstrates the error exactly. Let the word bits, in low-to-high bit order, be `x,y,z`; an unused address bit is preserved. Let the endpoint words be 000 and 111, and use the relation

\[
p(x,y,z)=x\oplus yz=0.
\]

One CCX clears `x` on both endpoints. The encoded endpoints are integer words 0 and 6, so the required encoded delta is 6. Reusing the original raw delta 7 and then decoding produces word 6, not the required word 7. With the regenerated delta 6, the same member exchanges the two endpoints correctly in both directions. The focused script executes this counterexample. [Exact counterexample](audit-232-results.json)

The actual 232 probe avoided this failure: it derived ten new encoded transition tables and emitted each complete member from its own map and table. It did not simply subtract 328 from a previous total. That distinction is why the result can now be promoted from a promising subtotal to a portable composition result. [New encoded tables](../composition/encoded-232-deltas.json) · [Probe source](../composition/probe_232.py)

## 4. Bisociation: representation changes meet a topology-limited consumer

The first frame is algebraic: an invertible address-preserving map changes word coordinates and exposes a zero coordinate. Its actors are endpoint words, relations, and retained coordinates; its constraint is lossless recovery of both endpoints.

The second frame is a lookup graph: the writer builds address-prefix flags and uses them to fan out word deltas. Its actors are nonzero address leaves and their prefix paths; its charged constraint is the number of flags it creates and repays. Word fanout is CX under the held metric.

The intersection is the nonzero transition support. At a fixed address, an injective map sends unequal endpoint words to unequal encoded words. Because all omitted coordinates are zero at both endpoints, projecting away those coordinates cannot turn a nonzero encoded transition into zero. Therefore an address-preserving invertible word recoding preserves the set of nonzero writer leaves.

**Prediction:** the charged prefix topology will remain unchanged even when the encoded word bit patterns and target wires change. The fresh tapes confirm all 1,228 nonzero leaves, 4,914 prefix-body charged gates per member, and 1,231 paired-child body gates per member. The new recovered coordinate is unused by both consumers. [Composition results](../composition/composition-232-results.json)

**Falsifier:** the connection would fail for a writer that changes the address chart, coalesces equal nonzero deltas, shares output expressions across leaves, or consumes recovered coordinates to alter its charged graph. It would also fail if the purported map were not injective on the endpoint support. None of those changes occurs in the two tested lookup consumers.

This yields a concrete selection rule: choose an encoding together with the writer that will consume it. For either insensitive consumer here, affine-only dominates the 232 wrapper in charged cost:

| Consumer | Affine-only per traversal | With 232 wrapper | Wrapper increment |
| --- | ---: | ---: | ---: |
| Current prefix writer | 24,650 | 24,882 | 232 |
| Paired-child diagnostic | 6,235 | 6,467 | 232 |

A new consumer should demonstrate an actual reduction in its charged events when given the additional lease or altered coefficients. A standalone 12-CCX admission threshold cannot express that benefit. This is a testable design implication, not evidence that a particular responsive writer already exists. [Composition results](../composition/composition-232-results.json) · [Prior writer audit](../../emission/writer-emission-results.json)

## 5. Trisociation: algebra, resource lifetime, and whole-family economics

The three frames make distinct necessary contributions:

1. **Boolean endpoint geometry** supplies a map that is invertible, clears the desired coordinate, and defines the correct new transition table.
2. **Reversible resource lifetime** connects the symbolic coordinate to a physical wire, preserves the raw child and addresses, exposes eleven simultaneous clean words per member, and repays every lease before inverse entry.
3. **Whole-family economics** charges encoding, decoding, routing, writer preparation, and repayment in both directions under the same sum allowance.

The connecting mechanism is a complete member: route, map, write the map-specific delta, invert the map, and unroute. The same five emitted members are used forward and in reverse member order. Each frame changes the conclusion if removed:

| Removed contribution | Lost guarantee or prediction |
| --- | --- |
| Endpoint geometry | The cheap wrapper may act on the wrong support, or the writer may retain an incorrect old delta; the toy counterexample fails exactly this way |
| Resource lifetime | A symbolic zero does not establish a clean physical lease, legal wire allocation, or correct inverse entry; adding five independent witnesses need not give five simultaneous reusable wires |
| Whole-family economics | A valid 232 subtotal can be mistaken for a 232-cost writer or a competitive family, hiding the unchanged 24,570/6,155 writer-body traversal costs |

All three removals matter, so this is a useful three-way combination rather than a relabeled two-frame analogy. Its feasibility check was executed: complete physical tapes, full endpoint replay, both visits, full forward/return chain, and complete event counts. The result supports the encoding and rejects competitiveness of the two tested consumers. It leaves native qualification and a genuinely responsive writer unresolved. [Composition results](../composition/composition-232-results.json)

## 6. Fresh lower bounds: what reopens and what remains excluded

The focused audit independently recomputed the projected ranks from the new emitted deltas, using direct subset sums and GF(2) elimination. It used only legal addresses: high rows 0–18 contain all 64 low addresses; high row 19 contains only low addresses 0–11. The partial row is included only when every low subset needed for a coefficient is legal. No invented off-domain word values support the bound.

Every original-table member has `7 × 19 + 50 × 18 = 1,033`; every completed-table member has `7 × 19 + 49 × 18 + 9 = 1,024`. The zero-extended rank sums 1,140/1,131 are different quantities and must not be substituted into this legal-domain argument. [Rank witnesses and results](audit-232-results.json)

For eight natural low caches, fixed output direction per counted mixed event, these exact maps and chart, compatible unconditional accounting, and a disjoint 312 overhead, the preparation-free completed-table floor is

\[
T_f+T_r\ge 2\left(312+5\left\lceil\frac{1024}{8}\right\rceil\right)=1904.
\]

This is below the held sum allowance and does not prove feasibility. Adding separately imposed first-creation requirements changes the model:

| Eight-cache preparation assumption | Original combined floor | Completed combined floor | Excludes 2,500.724888…? |
| --- | ---: | ---: | --- |
| All preparation free | 1,924 | 1,904 | Neither |
| 57 required low first creations per member; high preparation free | 2,494 | 2,474 | Neither |
| Also fourteen required high first creations per member | 2,634 | 2,614 | Both |

The actual portable members enforce cleanup at member boundaries, which rules out silently carrying their temporary caches through those boundaries. **Cleanup alone still does not establish the 57/14 creation requirements.** A transferred theorem must additionally prove the required cache contents are materialized in the target grammar, their first creations are charged, and those events are disjoint from mixed writes and the separately added encoding/routing work. The implemented specification explicitly preserves this distinction. A fused writer, a different cache basis, or a different schedule cannot inherit the full-creation floor just from being clean at exit. [Bound cases](audit-232-results.json) · [Premise-bound specification](https://github.com/Execotryx/quantum/blob/bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf/openspec/changes/implement-angle-post-review-findings/specs/angle-eight-cache-composition/spec.md)

Thus two statements can both be correct: the preparation-free exclusion no longer applies, while an explicitly stronger natural-cache model remains excluded. There is no emitted near-budget writer between those lower bounds and the actual 6,467 diagnostic cost.

## 7. Defensible wording and remaining falsifiers

Suggested replacement for the selected passage:

> The retained search contains per-member corrections costing `[12,26,26,26,26]`; four exceed its historical 12-CCX admission threshold. A fresh portable composition now verifies all five maps on both complete endpoint tables and reproduces an exact 232-CCX encode/decode subtotal per traversal, down from 560. This is a valid wrapper saving, but the tested writers do not use the extra recovered coordinate: the complete prefix family still costs 24,882 per traversal, and the paired-child diagnostic 6,467. Their affine-only controls are cheaper by 232. The lower bound tied to selected560's 640 overhead does not transfer: fresh actual-map ranks give a completed-table eight-cache mixed-only floor of 1,904 combined; the separately assumed full first-creation model gives 2,614. Native phase qualification and a consumer that benefits from recovery remain open.

The most material ways this conclusion could be overturned are specific:

- A native replay of these same emitted members finds phase or backend semantics that the portable Boolean/repayment checks do not capture.
- A complete width-compatible writer demonstrably uses the new lease or changed coefficients to save more than its 232 wrapper charge relative to an otherwise matched affine control.
- A valid proof establishes, or a counterexample refutes, the separately stated first-creation requirements for a proposed new writer grammar.
- A different searched relation or compiler produces a cheaper complete writer composition; the retained minima are not global optima.

No repository changes, new native families, or broad recovery campaigns were performed by this focused challenge. All focused scripts and results are retained alongside this report.
