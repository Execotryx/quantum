# ANGLE feasibility and experiment priority: investigator and Astra 6.2 review

**Date:** 11 December 2026, Asia/Almaty.  
**Repository:** [Execotryx/quantum](https://github.com/Execotryx/quantum).  
**Reviewed branch:** codex/angle-endpoint-family-budget.  
**Pinned commit:** [bfd82080a7404b5183b2a9109f23818353364ce8](https://github.com/Execotryx/quantum/commit/bfd82080a7404b5183b2a9109f23818353364ce8).

## Decision

The first selected point survives with a precise interpretation: the reviewed results have not excluded the whole compatible static endpoint class. The 1,070 family lower bound being below the allowance does not establish that an affordable circuit exists, that one is likely, or which synthesis route deserves priority.

The second point needs a correction to research priority. The alternative completion is already a materially changed input to an address-only compiler. The old XAG/BASE comparison froze all 2,048 table entries, including the off-support extension. Its failed bounded attempts cannot be transferred to the new extension without checking applicability. The alternative's 8,474/8,463 literal ANF prices reject that literal emission; they do not price a shared XAG or a fully prepared BASE circuit.

The separate Astra 6.2 reviews improved the recommendation further. One sharpened the budget and directionality distinctions. The other found a measurable structural tradeoff: the alternate completion simplifies the top-bit XOR difference to eight essential inputs but densifies the high cofactor. The most discriminating next pilot is therefore a controlled **completion × top-level decomposition** comparison inside one reproducible shared compiler and reversible scheduler. A direct relative-selector probe remains a separate hypothesis, and can precede this pilot if the required compiler/scheduler is unavailable. Neither route has demonstrated an under-budget complete writer.

## How the staged review was performed

The requested order was followed. First, research-investigator challenged both selected statements using bisociation, trisociation, multiple working hypotheses, and strong inference. It reread the primary comparison contract and repeated the completion checks and scoped certificates. Only after its memo was complete was it passed separately to two subagents explicitly configured as **gpt-6.2-astra**:

| Reviewer | Assigned point | Independent contribution |
| --- | --- | --- |
| Astra 6.2 feasibility reviewer | Meaning and scope of the 1,070 lower bound | Public-boundary accounting, directional physical rank calculation, inverse-tape deduction, and an exact excess-cost criterion |
| Astra 6.2 priority reviewer | Completion versus historical XAG/BASE results and selector priority | Actual cofactor structure calculation and a four-cell completion/factoring experiment |

The reviewers did not exchange opinions during their independent reviews. The primary reviewer then inspected their reports, reran both checkers, and corrected an ambiguity in the robustness protocol: each physical lane needs its own emitted circuit; only the compiler configuration, seed and resource policy are reused unchanged.

The source tree stayed clean. No new synthesis campaign, complete circuit, native candidate run, source edit, commit or push is claimed. Full individual memos and executable checks accompany this report.

## 1. Feasibility: non-exclusion is the warranted conclusion

The physical audit grants the constant and all 128 actual input-wire truth functions as free input. This includes the current data word and raw child q7. On every member, both endpoint alternatives and all physical aliases are present, giving 4,760 joint rows. All temporary and leased work starts and ends clean at the required boundaries.

The independently reproduced required-output quotient ranks are

\[
(r_0,r_1,r_2,r_3,r_4)=(95,90,90,90,90).
\]

The initial free span has rank 108; adjoining the deltas raises it to 203 for slot zero and 198 for later slots. A scalar CCX introduces at most one new truth function into the cumulative span. X/CX do not introduce a new function outside it. A legal known-product deletion does not enlarge it. Consequently each applicable static body costs at least its quotient dimension.

With 16 unchanged wrapper charges per visit and the same five bodies used twice,

\[
F=160+2\sum_i B_i\ge160+2(95+4\cdot90)=1070.
\]

This is a lower bound. It is not an encoder, an upper bound on the optimum, or an estimate of what a heuristic will find. The available evidence therefore supports an open feasibility question, not optimism derived from a numerical gap. Astra's first reviewer also observed that the original wording already expressly said no impossibility result had been established. It should be clarified rather than treated as a false numerical claim.

### Existing word information and persistent caches

The bound does not pretend that all data are reset between members. Required word values persist and may already be nonlinear functions of the address. They are explicitly credited in the next member's initial free span. Shared products within a body and current-word controls remain covered by this weak rank bound.

An extra cache carried across a boundary where scratch must be zero changes the contract. Likewise, a changed public word, changed input support, fused wrappers, or additional side information needs a new applicability argument. Per-member addition follows from the checked boundary states and disjoint literal execution, not an unproved assumption that every nonlinear value must be recreated.

### A more useful engineering criterion

The exact held cap is

\[
C=\frac{582742458555921292389229649440140519200791684070552548}
{233029415298307618550116011457479067038719762966125}.
\]

It is approximately 2,500.724888. For the fixed symmetric static family,

\[
\sum_i B_i\le\left\lfloor\frac{C-160}{2}\right\rfloor=1170.
\]

Equivalently, actual complete bodies may have at most

\[
\sum_i(B_i-r_i)\le1170-455=715
\]

paid gates above their individual rank floors. This is an exact rejection criterion, not a prediction that 715 extra gates suffice. Slot zero can cost at most 810 even if all four later bodies attain their rank floors. A complete slot-zero body costing 811 already forces an optimistic family total of 2,502. Passing 810 only opens the next family check; it does not prove the later minima attainable.

Primary sources: [budget intake](https://github.com/Execotryx/quantum/blob/bfd82080a7404b5183b2a9109f23818353364ce8/tools/chem_angle_endpoint_budget_intake.py), [member/family boundary verification](https://github.com/Execotryx/quantum/blob/bfd82080a7404b5183b2a9109f23818353364ce8/src/qcompile/chemistry/writer_composition.py), and the retained physical rank checkers.

## 2. Astra 6.2 sharpened the directional qualification

Astra's first reviewer projected the actual physical truth columns onto each directional half and repeated elimination. Both lanes give:

| Member | Joint paired quotient rank | Before-to-after rank alone | After-to-before rank alone |
| --- | ---: | ---: | ---: |
| Slot zero | 95 | 95 | 0 |
| Each later slot | 90 | 90 | 90 |

The return zero in slot zero is a weakness of that one-sided function-span test, not proof of free erasure. For clean, deterministic X/CX/CCX tapes, reversing a valid after-to-before circuit yields a same-charge before-to-after circuit. The known forward lower bound therefore also applies to any such return tape. This inverse argument preserves the 1,070 family floor even if separate static reversible tapes are used for the two directions, provided the exact boundary states and fixed wrappers remain those audited here.

The symmetric 810 conclusion is different. With distinct directional tapes, the combined slot-zero bodies may use at most 1,620 after reserving the later minima. At least one must then cost at most 810, but each need not. The current runner uses the same tape, making the costs equal and recovering 810 per visit.

This inverse-cost deduction is specific to a gate model whose inverse has the same charge. It does not automatically apply to measured erasure, differently priced inverse primitives, or adaptive expected costs. These need separate proofs. The directional JSON records every member and both lanes; the primary reviewer reran it and obtained identical results.

## 3. Which stronger exclusions remain relevant

| Class or construction | Established restriction | Scope that must remain attached |
| --- | --- | --- |
| Compatible general static scalar bodies | Family floor 1,070 | Audited boundary states, scalar paid-function model, and fixed wrapper accounting |
| Canonical encoder–single-selector-flip–literal-inverse | Family floor 1,980; encoder sum at most 585 | That canonical factorization and literal equal-cost inverse |
| Current stabilizing search and literal ANF compiler | Slot-zero body at least 5,181 | Current extension, depth at most 64 from 256 target trials, fixed address basis, current one-target grammar, separate ladders |
| Same bounded grammar and ladders with arbitrary off-support completion | Slot-zero body at least 2,608 | Fixed legal support/basis, same depth-64 cap and trial policy, separate-ladder pricing |
| Separate current absolute classifier followed by payload stabilization | Family floor 2,488 | Those explicit classifier constructions and separate-stage accounting |

The broader class includes mechanisms that do not satisfy all premises of the larger exclusions. Nothing inspected establishes that any such mechanism is economical. Conversely, a large floor for one compiler does not become a general circuit lower bound by comparison with the weaker scalar floor.

The 2,608 result remains decisive against a completion-only rescue of the current emitter. The changed-completion experiment proposed below also changes the lowering/scheduling architecture; it must not silently claim the current search's ledger admits its result.

## 4. The priority correction: the extension is already a changed input

The old comparison contract required XAG and BASE proposals to preserve all 2,048 entries of an immutable off-domain extension. It also required arbitrary-dirty-output XOR behavior. The endpoint option could instead prove the required exchange on the promised physical support. These distinctions are explicit in [the frozen comparison contract](https://github.com/Execotryx/quantum/blob/bfd82080a7404b5183b2a9109f23818353364ce8/docs/evidence/angle-main-three-plan-20261211/comparison-contract.md).

The new completion preserves all 1,228 legal folded outputs while changing values outside that set. It keeps every ANF coefficient forced by legal support and sets the unforced coefficients to zero. The repeated observations are:

| Physical lane | Zero-extension literal residual | Alternate-extension literal residual | Reduction |
| --- | ---: | ---: | ---: |
| Original | 16,398 | 8,474 | 7,924 |
| Completed | 16,387 | 8,463 | 7,924 |

The existing "completed lane" is a physical-data lane. It is separate from the newly varied off-support completion: both lanes can be tested under both extensions.

These prices are counts for the current separate-monomial residual at the initial cut. They are not optimized XAG counts, fully scheduled shared-product costs, BASE tensor ranks, or complete-family prices. The alternative is therefore a verified representation improvement and a new experimental input, not a budget-qualified writer.

An address-only compiler may implement the newly frozen full table with an arbitrary-dirty-output XOR guarantee and still match every required endpoint. It does not need to use current-word controls to become a new scientific experiment. The new table identity must be recorded, full-table verification must refer to that identity, and the physical promise must independently pass. The new result cannot inherit an old full-table receipt whose extension differs.

### Historical result limitations

The current [selection summary](https://github.com/Execotryx/quantum/blob/bfd82080a7404b5183b2a9109f23818353364ce8/docs/angle-research/endpoint-cache-selection-11-12-2026-04-42-42.md) reports an XAG prefix bound of 2,502 and external BASE mixed-product counts of 1,259 and 1,251. [PR6](https://github.com/Execotryx/quantum/pull/6) describes scoped prefix/algebraic rejections before a complete slot-zero tape.

The exact underlying XAG/BASE receipts and implementation modules were not recovered from the inspected published checkout, branch/tag inventory, PR history, or commit searches. We can report what the selection summary says, but cannot newly authenticate each charge component or candidate's coverage. The older independently documented 1,259-term equality-coalesced global completion is a separate result and must not be substituted for those missing external BASE receipts.

Even a fully authenticated failed bounded run would reject its named graph, completion or schedule. Transferring that exclusion to a different extension requires proof that the counted terms or cost bound still apply. The current summaries supply no such proof.

## 5. Astra 6.2 found why a plain A/B could be incomplete

Let h be address bit 10 and let u denote the lower ten bits. Write the low and high cofactors as L(u) and H(u). Two equivalent factorizations of a full table are:

- **Shannon:** select L when h=0 and H when h=1.
- **Positive Davio:** compute L(u) XOR h·D(u), where D(u)=L(u) XOR H(u).

The alternate completion has no nonzero ANF mask above 1227. Every mask involving bit 10 therefore has a lower mask at most 203. Consequently the Davio difference D omits lower bits 8 and 9 exactly. It can depend on only bits 0 through 7, even though L still depends on ten inputs.

That simplification has a countervailing effect: the previously sparse high cofactor becomes dense. Astra independently reconstructed the actual 95-output tables, and the primary reviewer reran the calculation:

| Lane | Extension | Nonzero H rows, out of 1,024 | Distinct H words | Distinct D words | Essential inputs to D |
| --- | --- | ---: | ---: | ---: | --- |
| Original | Zero | 204 | 204 | 1,017 | Bits 0–9 |
| Original | Alternate | 1,024 | 1,020 | 255 | Bits 0–7 |
| Completed | Zero | 204 | 205 | 1,024 | Bits 0–9 |
| Completed | Alternate | 1,024 | 1,024 | 256 | Bits 0–7 |

Distinct-word counts include zero when present. These are structural observations, not gate estimates. They show why one top-level decomposition may favor one extension while another favors the other. A circuit optimizer can also erase the distinction by rewriting both starting representations into the same graph. That outcome must be recorded rather than counted as independent evidence twice.

This is the clearest new improvement supplied by the second Astra reviewer: replace the broad proposal to try several compilers with a controlled test of a concrete completion/factoring interaction inside one known compiler and scheduler.

## 6. Proposed four-cell pilot and reversal conditions

The pilot has not been executed. With a reproducible shared XAG compiler and reversible scheduler, register four original-lane slot-zero cells:

| Cell | Frozen extension | Top-bit decomposition |
| --- | --- | --- |
| A | Current zero extension | Shannon |
| B | Alternate extension | Shannon |
| C | Current zero extension | Positive Davio |
| D | Alternate extension | Positive Davio |

Use the same address order, encoding, compiler version, multi-output sharing/rewrite policy, seed, scheduler, 21-work-wire limit, and equal bounded resources. Record graph identities after rewriting. If the two initial decompositions converge to the same graph, deduplicate the execution and report that fact. Historical counts without replayable source cannot serve as the control: create a new named baseline if the old tool chain cannot be restored.

For each completed cell, retain the actual scheduled body cost, unique AND count, executed AND evaluations including recomputation, preparation and cleanup costs, maximum live work, and correctness coverage. No proxy count substitutes for the full paid event schedule. For each claimed dirty-output XOR implementation, prove its output behavior compositionally or formally against its frozen 2,048-entry table, then independently replay all 4,760 physical endpoint cases and restored scratch. Boolean evidence and native phase/cost qualification remain separate.

Compare alternate-minus-zero cost within each decomposition, then compare those two differences. A crossover is evidence of a completion/factoring interaction. A timeout, unlowered graph or incomplete schedule is a censored cell, not an assigned bad cost. Missing paired cells limit comparative conclusions.

Predeclare the decision rules:

1. **Alternate wins only with Davio:** retain that pairing as the measured mechanism. Do not generalize to all completions or claim native savings without native evidence.
2. **Alternate reduces raw ANF size but not scheduled cost:** the existing literal saving has not translated into an execution benefit for this backend; lower its priority accordingly.
3. **Alternate loses in both complete matched pairs:** deprioritize this particular extension for this compiler/scheduler. This is not a theorem about every shared circuit.
4. **A complete original-lane body costs at most 810:** advance to later members, preserving the same semantic identity and requiring the five-body sum at most 1,170. A body equal to 810 leaves no later cost margin above the four 90 floors.
5. **Every completed body exceeds 810:** retain an informative negative pilot and stop family expansion for those candidates.
6. **No aligned backend/scheduler is available:** state that availability gap. A cheap actual-data relative-selector diagnostic can proceed first rather than inventing a reproduction of historical XAG runs.

For robustness, use the winning compiler/scheduler configuration, seed and resource policy on the completed lane's own frozen table and frame. Emit and verify a separate circuit. Do not reuse an original-lane circuit unchanged or pool winners across physical lanes.

BASE remains a separate future comparison. It needs a frozen tensor/partition and fully priced factor preparation, pure components, mixed couplings, cleanup and workspace. Tensor rank and XAG node counts are different proxies. The actual-data selector equation likewise remains a useful separate diagnostic; a polynomial witness or small fixture is not a complete affordable endpoint encoder. Present evidence does not establish that it is superior to the four-cell experiment.

## 7. What the cognitive methods contributed

Research-investigator used **multiple working hypotheses** to retain four distinct possibilities: the extension removes expensive shared products; the saving is mostly an artifact of literal emission; endpoint-word information is more valuable; or all tested routes remain too expensive. The completed calculations distinguish legal-equivalence and literal-accounting errors, but do not select a winning synthesis method.

**Strong inference** selected a matched compiler/scheduler experiment because its possible outcomes distinguish these rivals. Astra then made that experiment more specific by adding the measured Shannon/Davio interaction.

**Bisociation** connected promised-domain algebra, where off-support choices are free, with circuit accounting, where the lifetime and reuse of products determine cost. The intersection suggests varying the extension under a fixed lowering rather than comparing raw counts from unrelated compilers.

**Trisociation** connected completion freedom, shared Boolean logic, and reversible lifetime scheduling. Removing completion loses the new input freedom; removing sharing retains the current literal-ladder exclusion; removing lifetime accounting leaves an unpriced graph that may exceed 21 work wires or leave garbage. Their combined feasibility test is an emitted complete body with exact endpoint and cleanup replay.

## 8. Revised statements

**Point 1:** The reviewed results do not settle feasibility of every compatible static endpoint circuit. The 1,070 lower bound is valid in its stated model, but its gap below the exact allowance supplies no existence or probability claim. Use the actual complete-body budget and explicit boundary premises to reject or advance concrete candidates.

**Point 2:** The alternate extension is a verified change to a previously frozen experimental input. Its 8,474/8,463 literal prices reject that emitter but do not establish its optimized XAG or BASE cost. Historical scoped failures do not settle the changed input. A matched completion/factoring pilot is warranted as an information-gathering experiment when its backend is reproducible; the relative-selector route remains a separate, unranked hypothesis until actual complete-circuit evidence distinguishes them.

No new under-budget writer or full-family feasibility result was established by this review. Its contribution is a corrected priority argument, sharper scope accounting, and a concrete experiment whose outcomes can change the next decision.

## Evidence package

The archive contains the stage 1 investigator memo and repeated certificate, the two separately authored Astra 6.2 reviews, both new Astra checkers/results, the primary reviewer's rerun validation, historical-provenance notes, source hashes, and bounded reproduction instructions. All new circuit/tensor claims remain project-specific observations or proposed experiments. Existing circuit author attribution remains governed by the repository's [source catalog](https://github.com/Execotryx/quantum/blob/bfd82080a7404b5183b2a9109f23818353364ce8/docs/angle-research/circuit-sources.json); no external author endorsement is implied.
