# Design and experimental limits

## Boundary and motivation

[Five-layer results](../../../docs/dqi-five-layer-14-12-2026-05-23-18.md) rule out the previous 38+2 selection family. The ordinary-suffix proof also excludes five products confined to the same four coordinates for those 71 groups. The [pilot](../../../docs/evidence/score338-20261213/five-to-three-pilot.md) replaces one more original and allows three products from several planes. It establishes selection counts only. The proposed study is bounded by that dictionary and by the budgets below. Previously capped cases do not become exclusions.

Keep tools offline. Reuse the 2,187-call and 1,308-call frame conventions from `tools/dqi_product_frame.py` and the controls from `tools/dqi_patch_product.py`. Use the locked Python 3.13 environment in Ubuntu-Quantum-E, a dependency-free Rust search executable and the existing isolated solver if constructive search is reached. Keep runs under a new directory on the E-backed disk. Do not consume verifier salts.

## Stage 1 – immutable registration

Check [inputs.json](inputs.json) by file bytes before using its contents. Record the actual source revision, lockfile, commands, tool versions, policy, queue identity and available backend inventory. The base ID identifies the checkout before the new research files. Package the listed local evidence with the registration. Do not reconstruct missing evidence by silently replacing its hash. Every checkpoint key includes the registration digest, candidate indices, role of each seed, coordinate maps, cutoff, and traversal policy. Write a new attempt on policy changes.

Require the two original 42-product controls, their inverse maps and transfer to match all 144 binary basis products and both direct formula lists. Replay the 71 closed groups with zero audit caps. Test the 500 tiny circuits against exhaustive search, a planted multilayer circuit, one corrupted output, an over-demanded cut, and a forced limit that keeps the branch. Fail closed on a disagreement. Keep a separate positive case that requires a shift in each control position.

## Stage 2 – reconstruct the dictionary

1. Take the ordered pairs list in alternatives.json for the 2,187-call frame. Entry (i,j,u,u,w,w) defines parity(u AND (x XOR y)) times parity(w AND (x XOR y)). Ignore i,j for eligibility. Assert 54 distinct unordered pairs of forms and transfer the masks into the second frame before using symmetry.
2. Form every unordered triple of different entries. For each, enumerate the image of the six controls on one operand and add its kernel dimension to the span rank of zero addresses. Require rank 12 on both axes. This forces zero affine readout. A rank mismatch invalidates the registered family and stops the run.
3. Build the ordered support bank from all 4,096² input pairs. On each nonaxis row the target is the XOR of the active original labels. Take all five-element subsets of the indices whose singleton rows are completely covered by the triple. Require coverage on every row with original support contained in those five indices. Retain the measured 88,128 choices, including the 120 negative controls. Recompute the rank histogram using the pilot's weight-five cutoff. Missing observations stay unresolved.
4. Verify the order-three action on input masks, output labels and all 54 entries. Keep the lexicographically smallest sorted omission/triple tuple in each orbit. The expected queue contains 29,376 eight-byte records with no delimiter. Demand both pilot hashes. Preserve the three original IDs and second-layout permutation per representative. Check the second list independently. Neither transformation equates native execution cost.

## Stage 3 – last replacement and suffix feasibility

For each representative, consider each of its three replacement products as the last such gate. Call it k. Every later gate is one of the 37 retained originals. A network realizes at least one of those orders. On rows with every replacement seed off and ordinary support inside a proposed suffix S, earlier gates vanish. Use those rows for suffix feasibility. At the stopping cut also consider rows with only k active among the replacements and ordinary support contained in S. The first active gate there is k. It has one constant value. Target differences must be supplied by S. Private axis rows have zero target.

Build a candidate's bank by querying original support masks consisting of a retained mask plus any subset of the five omissions. Filter by the actual three product predicates. Cache the base bank once per frame. Keep an explicit tag bit distinguishing the two classes. Do not substitute the preceding four-coordinate plane for the zero predicates. Do not assume every output label is determined by a singleton.

Grow suffix sets from empty, adding one ordinary gate before a retained suffix. Check every proper suffix with no last-gate demand. Only at a potential stopping cut apply the private-row difference span for k, including the actual suffix activations. Use the recorded column-space procedure. For n signals, r observed output dimensions and joint dimension d including the demand, allow signal rank up to n − (d − r). On selected rows the required output columns must lie in the signal span. Memoize by remaining gates and canonical prefix span within one fixed row set. Merge only when every future shift remains available. Recheck any surviving stop using both classes joined, with the tag as a forced first signal. Permit arbitrary control XORs from that signal and a common output matrix on both classes. Keep a positive stopping cut as evidence for synthesis only. A missing private class, unfinished frontier or cap can never certify impossibility by itself.

Treat a representative as excluded only after every possible last gate fails and the intermediate frontier empties. Distinguish an admitted stopping cut, proven exclusion, exhausted resource budget and invalid evidence. Report the actual reason per branch. A capped intermediate state may be conservatively retained and excluded by later exhaustive contradictions. A cap on a stopping cut stays open until independently resolved.

## Stage 4 – proposed budgets and stopping policy

These are proposed engineering ceilings, independent of historical registrations.

- Start with the twelve pinned examples in inputs.json, one per rank profile. Keep pilot exclusions as controls. Use one worker and deterministic ordering. For each representative allow 60 seconds, suffix sizes through 10, at most 128 sampled rows per check and 1,000,000 shift trials per intermediate set or 10,000,000 per stop. A row subset can support an exclusion but cannot establish a witness. Repeat decisive exclusions with reverse selection and independent enumeration of small states.
- Proceed to the remaining queue only if the controls pass and the calibration produces at least one independently replayed exclusion beyond the pilot or one consistent tagged stop. If neither happens, publish the unresolved bottleneck and stop. Process the queue by decreasing minimum demand rank, then lexicographic indices. Use at most four workers, one task per orbit, the same per-case limits, and a two-hour wall limit across the first campaign including setup and calibration. Record unstarted and interrupted cases separately. An incomplete run leaves the family open.
- Reserve up to four best tagged stops, preferring fewer gates in the suffix, then fewer free directions and lexicographic indices. Allow ten minutes per constructive solve within the same campaign ceiling. Reconstruct the original 40 seeds and require one acyclic order, common shifts, common output labels and zero affine map. Introduce counterexample rows until full-domain verification passes or a limit is reached. Never reject a whole orbit from one infeasible ordering. Preserve a complete witness before native work. If time runs out, record a separate continuation proposal.

## Stage 5 – correctness and physical cost

Use an independent evaluator over every ordered 24-bit input, including zeros, diagonal inputs and swapped operands. A basis-only check misses nonlinear errors. Compare with the pinned field multiplication transported to each layout. Reject a differing bit and store the input. For a Boolean match, provide a reversible schedule on the two 12-bit operands and arbitrary dirty 12-bit accumulator. Trace each stored product, reset, inverse, phase repair and borrowed wire. The existing direct-product lowerer cannot assume nonlinear intermediates are free. A Boolean witness with no legal schedule stays a Boolean result.

Require native serialized replay in both layouts on at least 144 basis pairs plus 112 seeded dirty-output cases, nontrivial phase probes and second-application restoration. Require all operand, output, inverse, scratch and phase checks separately and at most 40 charged products with no added wires on the candidate path. Report CX and charged counts independently. Do not splice a decoder in this change.

Compare measured component cost with the original 42 products. Project only observed eligible call coverage, including 2,187-only, 1,308-only and combined scenarios when appropriate. Reuse the pinned cost product and worse companion prices at zero, one and two DQI errors. At full coverage the hypothetical Q900 two-error result remains below 33.8. A score claim requires a separate full release procedure.

## Deliverables and review

Retain controls, queue, per-case ledger, timings, first counterexamples, code and input digests and independently replayable results. Include weighted totals per layout, wall limits, unknowns, before/after measurements and the next decision in a dated report. Update the README comparison only after a measured implementation campaign. No automatic publication, cloud execution or archive generation follows from this plan.
