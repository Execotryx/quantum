# Challenging the ANGLE findings through bisociation and trisociation

**Date:** 10 December 2026  
**Project:** Google Quantum AI / Execotryx/quantum  
**Reviewed branch:** codex/invsqrt-chemistry  
**Reviewed commit:** f44a665641ca8962cac0b7382ee0900d1b82e3ce  
**Scope:** The December ANGLE-loader investigation and current repository evidence, with the October research report as background.

## Assessment

The central diagnosis survives: no complete B128 ANGLE family has been demonstrated that satisfies the current 128-qubit cap, chemistry checks and held-companion score-35 budget. The most useful challenge concerns the chosen representation and allocation of effort.

The strongest new result is a **deterministic completion of nine zero-weight padding rows**. It preserves the exact Hamiltonian contribution and the existing affine endpoint relations, while changing one costly Boolean coefficient matrix in every packet. Conditional on the recorded original rank evidence, its rank falls from 18 to 9, and a recomputed six-cache rank/lifetime relaxation gives a family floor of **1,300**, compared with **1,315** for the frozen table.

This is a candidate representation and a conditional mathematical derivation. It is not a 1,300-gate circuit. The actual padded NPZ and pinned native backend are absent from this checkout, so no new native chemistry or leaderboard result is claimed.

Here, **bisociation** means joining two otherwise separate ways of modeling the problem. **Trisociation** adds a third model that supplies a constraint, implementation mechanism or test. These are working methods for generating hypotheses, not proofs that the hypotheses will improve a circuit.

## 1. What the current evidence establishes

| Finding | Assessment |
|---|---|
| The B128 family must fit 128 declared wires per ANGLE member | Retained |
| The current six-bit source probe has 2,515 charged gates in its first slot, before routing | Retained; this is a construction result, not a universal lower bound |
| The held companion prices allow at most 1,303 integer gates per family pass in the recorded B128 layout | Retained, conditional on those prices, normalization and full modeled width |
| The frozen six-cache models have lower bounds of 1,315 and 1,305 | Retained within their stated table, basis and scheduling assumptions |
| The seven-cache relaxation has a floor of 1,180 | Retained as a necessary bound; no circuit attaining it is known |
| A Boolean router replay proves the proposed phase behavior | Rejected as an inference; the report itself does not make this claim |
| All inexpensive endpoint-aware representations have been excluded | Unsupported; the searches cover specified affine/product families |
| The duplicated padding words must remain fixed to preserve the chemistry | Challenged by the source-level zero-weight construction below |

The current source report already discusses endpoint semantics, nonlinear intermediate networks, reversible pebbling and SAT synthesis. Merely recommending those topics again would add little. The proposals below identify narrower tests and, where possible, new algebraic constructions. [R1, R2]

## 2. Strongest trisociation: zero-weight projectors × Boolean table completion × cache bounds

### 2.1 The representation contains exact freedom

The padding code creates 128 rows from a union of 127 projector rows. For each of nine sibling pairs, the final row is filled by duplicating an existing vector and its angle words. Its entire channel-weight row remains zero in both siblings.

This follows from two source operations: the union routine requires exactly 127 distinct rows, and the padding routine allocates a zero-filled 128-row weight bank before assigning only those original indices. Thus row 127 before the address shift is free in both siblings. The rows exclusive to one sibling are not similarly free, because the other sibling can carry a nonzero contribution. [R3, R4]

For a channel,

\[
X_{rc}=\sum_b W_{rbc}u_{rb}u_{rb}^{\mathsf T}.
\]

If every \(W_{rbc}\) at one row is zero, replacing that row's normalized vector leaves the channel unchanged. Keeping the weights, identity offsets, tree and physical shape fixed preserves the corresponding exact chemistry expressions and shape-based accounting. The official evaluator must still check the new declaration and decoded vectors.

There are **nine free folded rows**, represented by **18 physical copies**. They are legal addresses. Their declared angle words must still be produced correctly on every required visit. Their freedom comes from the zero coefficients in the mathematical representation.

### 2.2 A deterministic fill

Let \(F(h,\ell)\) be the compact table, split into a high-bank index \(h\) and a six-bit low address \(\ell\). Each entry contains all 75 seven-bit angle words.

The free rows occur at

\[
(h,\ell)=(1,63),(3,63),\ldots,(17,63).
\]

Define the bitwise XOR vector

\[
c_0=\bigoplus_{\ell=0}^{63}F(0,\ell).
\]

For each free row, choose

\[
\boxed{
F'(h,63)=c_0\oplus\bigoplus_{\ell=0}^{62}F(h,\ell),
\quad h\in\{1,3,\ldots,17\}.
}
\]

All other rows remain unchanged. This is equivalent to the following conceptual procedure:

~~~python
reference = xor_reduce(F[0:64], axis=0)

for high_bank in range(1, 18, 2):
    start = 64 * high_bank
    F[start + 63] = reference ^ xor_reduce(F[start:start + 63], axis=0)
~~~

This pseudocode operates on the compact table. A real candidate must also reconstruct the corresponding normalized vectors, mirror the change into both physical siblings, and regenerate the declared NPZ and loader family.

### 2.3 Why the fill targets a relevant coefficient

In an algebraic normal form over six Boolean low-address bits, the coefficient of

\[
\ell_0\ell_1\ell_2\ell_3\ell_4\ell_5
\]

is the XOR of all 64 entries in the bank. Editing only address 63 changes only this coefficient, because the indicator of the all-ones input is exactly that six-bit product.

The proposed fill therefore makes this coefficient equal to \(c_0\) in each of the nine mutable banks. Their rows disappear from its high-bank-difference matrix. Every other nonlinear low coefficient is unchanged.

The recorded original matrix has 18 independent rows, so the nine unchanged rows remain independent. Its rank becomes exactly **9**, conditional on the original rank certificate describing the actual padded table. Because the operation is performed on all 75 columns and XOR is linear, it has the same effect on each of the five successive packet differences, including the first packet relative to zero. [R5]

The fill also preserves the existing affine endpoint relations. Suppose a relation is

\[
L_W(W(a))=L_A(a)+c.
\]

The XOR of its address-side expression over a complete 64-address bank is zero. Consequently, the change to the free word lies in the homogeneous kernel of the word-side relation. This argument applies to both endpoint packets of each slot. It does not assert preservation of arbitrary nonlinear relations or all existing coding certificates.

Every new word remains seven-bit because the operation uses XOR. Normalized vectors must be reconstructed using the same ordered Givens tree and official angle conventions.

### 2.4 Recomputed six-cache relaxation

The stored per-slot legal-prefix ranks are seven coefficients of rank 19 and 50 of rank 18:

\[
\sum_j r_j=1033.
\]

The changed coefficient is one of the rank-18 coefficients. The new sum is therefore

\[
1033-18+9=1024.
\]

For six low-cache positions, the rank-incidence bound becomes

\[
\left\lceil\frac{1024}{6}\right\rceil=171.
\]

There are still 56 unchanged coefficients of rank at least 18. If \(r\) counts repeated preparations, a valid lifetime relaxation gives

\[
r+\max\left(
171,\,
18\left\lceil\frac{\max(0,56-r)}6\right\rceil
\right).
\]

Its minimum is 173, reached at \(r=2\). Adding the same 57 first low preparations, 14 first high preparations and 16 router gates yields

\[
\boxed{
5(57+14+16+173)=1300.
}
\]

This calculation retains the separated-cache model and its optimistic assumptions. It is a recomputed lower bound, not a constructive schedule or proof that no stronger lower bound exists.

**Consequence:** the frozen-table 1,315 exclusion cannot simply be carried onto this completed table. The new relaxation leaves only three integer gates below the 1,303 allowance. The width-feasible source emission remains far more expensive, and other certificates must be regenerated for the changed table.

### 2.5 First experiment and stopping rule

1. Recover the exact padded NPZ identified by the original receipt.
2. Check all channel coefficients of the nine selected rows are exactly zero in both siblings.
3. Apply the deterministic completion and reconstruct the associated vectors.
4. Verify decoded chemistry, affine endpoint identities, unchanged router mapping and the predicted coefficient ranks.
5. Regenerate the relevant lower bounds and coding certificates.
6. Only then synthesize a complete family and price it.

Reject this candidate if any zero-row or decoded-equivalence premise fails. If the algebraic checks pass but the emitted writer remains expensive, report a successful representation transformation with no demonstrated circuit benefit.

This is the most concrete new experiment from the review because it changes the synthesis problem without intentionally spending the already tiny chemistry error margins.

## 3. Bisociation: the inverse-square-root width method × ANGLE endpoint structure

### 3.1 Affine independence does not rule out cheap nonlinear recovery

The common affine encoding exposes ten clean word coordinates. The existing tool already includes constants and selection parities and stacks both endpoint families. Adding address parities is therefore not a new suggestion. [R6]

However, a stored bit can be recoverable nonlinearly. Suppose a relation valid at both endpoints is

\[
w_j=L(a,w_{\ne j})
\oplus p(a,w_{\ne j})q(a,w_{\ne j}),
\]

where \(L,p,q\) are affine and do not depend on the target \(w_j\). Then

\[
E:\quad
w_j\leftarrow
w_j\oplus L\oplus pq
\]

clears the coordinate. The same reversible shear restores it. A writer can borrow that physical wire provided it restores zero before leaving the encoded frame.

The project already contains a related inverse-square-root diagnostic: it searches for an affine coordinate recoverable through a quadratic relation. Applying that method to the full paired ANGLE endpoints is a concrete internal transfer. [R7]

The existing endpoint-product search asks whether products supply directions in the required output-difference span. Recovering a coordinate is a different objective. A negative result for the former does not automatically settle the latter. [R8]

### 3.2 Smallest useful test

For each slot, construct the support

\[
\{(a,W_{k-1}(a))\}\cup\{(a,W_k(a))\}
\]

over all 2,380 physical addresses, with the exact routed-wire conventions. Remove the already known affine redundancy, then search for cheap quadratic recovery formulas.

For a general quadratic relation \(P(x)=0\), a useful direction \(v\), confined to word coordinates, satisfies

\[
P(x\oplus v)\oplus P(x)=1
\]

as a polynomial identity. The existing inverse-square-root implementation tests a version of this condition using the quadratic polar matrix.

Any proposed recovery must be verified over the whole legal endpoint support. A sampled relation is only a discovery aid. Reclaiming two coordinates also requires simultaneous recoverability from the remaining live wires; two individually plausible identities can depend on one another.

### 3.3 Cost discipline

For a simple one-product shear with in-place affine control preparation, a conservative implementation uses one CCX to enter the frame and another to leave it: two charged operations per slot application. More complicated quadratic forms cost more, and measurement-based alternatives need their own phase proof.

A recovered bit is valuable only if the resulting writer saves more than encoding, restoration and any recomputation cost. The nonlinear recoding also changes the coefficient functions. The old 1,180 floor cannot be copied into a new cost estimate and merely supplemented with ten gates.

**Useful result:** one full-domain recovery identity with a complete physical mapping and measured net benefit.

**Stopping rule:** abandon a recovery whose encoding or changed writer functions consume the potential saving.

## 4. Trisociation: local affine coordinates × coherent bank selection × charged gates

### 4.1 A surprisingly large local redundancy

The global common encoding exposes ten clean coordinates. Restrict instead to one complete bank of 32 folded addresses, with five low address bits free.

Stack the two endpoint tables. There are at most 64 rows. Let

\[
A=[1,\ell_0,\ldots,\ell_4],\qquad \operatorname{rank}A=6,
\]

and let \(W\) contain the 105 word-bit columns. The incremental word rank is

\[
r_W=\operatorname{rank}[A,W]-6\le58.
\]

Thus at least

\[
\boxed{105-r_W\ge47}
\]

word coordinates can be cleared by a suitable affine transform within that bank, common to both endpoints.

This is a dimensional existence statement. It is not a discovery of 47 inexpensive globally available qubits.

### 4.2 Coherent selection makes the implementation hard

A bank is a quantum address branch. A wire that is clean only on one branch cannot simply be measured as though it were clean everywhere.

A suitable construction would implement a single multiplexed reversible encoding,

\[
E=\sum_h |h\rangle\langle h|\otimes E_h,
\]

that clears the same chosen physical coordinates in every legal bank, including the partial header. The complete writer can then use those globally clean coordinates, followed by \(E^{-1}\).

Conditionally clean ancilla constructions establish that such state-dependent reuse is a meaningful resource category. They do not establish that these particular bank encodings are cheap. [P1]

The likely failure is price. An unconditional CNOT is uncharged by this objective, but conditioning it on a quantum bank flag can turn it into a charged Toffoli-like operation. Dense unrelated local encodings may cost more than the entire family budget.

### 4.3 The discriminating experiment

Compute the local nullspaces, then select their bases jointly to favor a common sparse transform and cheap differences among banks. Price bank selection, controlled affine operations, restoration and live width before building a new writer.

The inspected stripe and conjugation exclusions cover specified shared-affine and shallow-product constructions. They do not establish a lower bound against all multiplexed local frames. [R1, R9]

**Useful result:** an emitted encoding/decoding pair whose extra workspace produces a net whole-slot saving.

**Stopping rule:** reject a frame when its complete encoding overhead leaves no credible writer budget. The local rank count alone cannot justify the route.

## 5. Bisociation: resource bounds × portfolio economics

### 5.1 The 1,303 limit is conditional

For held companion costs, the recorded B128 chemistry model is

\[
C_C(A)=47.42216863569229\cdot478\cdot(6924+2A),
\]

with ceiling

\[
C_{\max}=216044156.4627255.
\]

Here \(A\) is the family charge in one pass under equal deterministic forward and reverse charges. The inclusive continuous limit is approximately 1,303.442363; an integer family charge must be at most 1,303. Measurement-dependent means require the actual total forward-plus-reverse price instead. [R2, R10]

Let \(P=C_I C_D\) be the product of inverse-square-root and DQI prices. If \(P\) changes to \(qP\), chemistry's ceiling changes to \(C_{\max}/q\).

| Hypothetical complete family charge | Modeled chemistry cost | Companion-product reduction needed for the score-35 threshold |
|---:|---:|---:|
| 1,303 | 216,024,101.6729 | None; chemistry margin is only 0.0092827% |
| 1,305 | 216,114,772.8593 | 0.0326754% |
| 1,315 | 216,568,128.7915 | 0.2419434% |

A 0.25% reduction in the qualified companion-cost product raises the continuous allowance to approximately 1,315.386.

These figures reopen arithmetic thresholds; they do not produce a circuit at a lower-bound value. Still, they change the engineering question: compare the work required to remove a few loader gates with the work required to qualify a small companion improvement.

An apparent DQI improvement from a favorable sample must not be substituted for a qualified price. The frontier must use compatible, frozen, independently checked component evidence.

### 5.2 The five-percent reserve is a separate constraint

At the existing seven-cache floor of 1,180, the held chemistry model costs

\[
210447823.7074,
\]

only 2.590365% below the ceiling. Even attaining that floor would not supply a five-percent cost-product reserve with the companions held fixed.

For this layout and normalization, a five-percent reserve requires

\[
A\le1065.170245,
\]

or at most 1,065 integer gates. At \(A=1180\), meeting that reserve would require an additional 2.473713% reduction in the companion-cost product.

The seven-cache investigation can be a threshold experiment. A reserve-backed route needs additional savings. The chosen development registration must retain that distinction explicitly.

### 5.3 Numerical slack belongs on the same frontier

The recorded decoded values leave approximately:

| Chemistry constraint | Remaining slack |
|---|---:|
| One-body residual below 0.020 Ha | \(1.0\times10^{-8}\) Ha |
| Two-body residual below 0.020 Ha | \(9.6569\times10^{-5}\) Ha |
| Gap above 3.914898 Ha | \(5.0013\times10^{-9}\) Ha |

These are arithmetic margins, not measured probabilities of failure. They matter when comparing candidate transformations. The zero-weight-row completion is attractive because its exact mathematics preserves the physical contributions. A general factorization perturbation must establish new numerical acceptance.

## 6. Trisociation: multiplicative complexity × reversible scheduling × bounded synthesis

### 6.1 A seventh cache does not supply the missing decomposition

The current first-slot source core contains 2,421 mixed products and 94 side-preparation/recreation gates. Removing every one of those 94 gates would still leave that slot above the whole-family allowance. The new router can remove a storage obstruction while leaving the dominant decomposition problem unresolved. [R1]

The report already recognizes multilevel XOR–AND networks and reversible pebbling. Published work connects these representations to quantum oracle compilation and space/T tradeoffs; exact SAT methods have demonstrated small-function synthesis. Those results support a method, not scalability or a B128 gate count. [P2, P3]

The useful refinement is to optimize the nonlinear network and its physical schedule together. A graph with fewer AND nodes can be more expensive at fixed width if it requires extensive recomputation. A slightly larger graph can have cheaper live intervals and phase repayment.

### 6.2 Paired endpoints require the same circuit program

The repository's forward/reverse fixture applies the same circuit again when revisiting a slot. The endpoint tools also impose both endpoint transformations. A valid candidate must therefore satisfy

\[
C_k(a,W_{k-1}(a),0)=(a,W_k(a),0)
\]

and

\[
C_k(a,W_k(a),0)=(a,W_{k-1}(a),0),
\]

with the required phase behavior. [R8, R11]

A cheap forward map whose separately generated adjoint reverses it is insufficient for this convention. This rejects the naïve proposal of independently choosing unrelated input and output encodings and assuming the return traversal invokes the inverse program. Any alternative convention must be justified from the pinned official verifier.

### 6.3 A practical synthesis target

Start with a small real window containing roughly five or six independent live functions. Preserve all live outputs, avoid crossing measurement boundaries initially, and permit later nonlinear gates to use earlier synthesized nonlinear values.

Use counterexample-guided synthesis:

1. Fit a bounded candidate to a subset of paired reachable cut states.
2. Verify it against the complete reachable cut support.
3. Feed a failing state back into the synthesis problem.
4. Emit and compose a successful replacement.
5. Measure the complete change in charge and width.

This follows a specification-and-counterexample approach to finite program synthesis. [P4]

A timeout means no result was found. An UNSAT certificate excludes only the specified window, grammar and gate budget. Neither supports a universal impossibility claim.

### 6.4 Charge phase cleanup as part of the window

For a product ancilla \(c=ab\), an X-basis measurement with outcome \(m\) introduces the phase \((-1)^{mab}\). The matching conditional phase correction can erase that effect if its live operands still represent the original factors. Temporary logical-AND constructions provide the relevant local mechanism. [P5]

A Boolean replay cannot certify that the native measurement guard, factor mapping and correction were implemented correctly. A small branch proof and native tests answer complementary questions.

Keep the following inside the candidate account: factor preparation, intermediate creation, recomputation, guard handling, measured-product repayment, encoding and decoding, and final clean scratch.

### 6.5 Use attainable witnesses to control the search

For the original frozen seven-cache model, the per-slot lower bound is 236 including routing. A first complete slot must therefore satisfy

\[
U_0+4(236)\le1303,
\]

or

\[
U_0\le359.
\]

With a 16-gate route, the corresponding core budget is 343. This screen is valid only when the four unfinished slots still belong to the stated lower-bound model. A changed table or architecture requires new bounds.

The general rule is

\[
U_{\rm completed}+\sum_i L_i\le A_{\max},
\]

where \(U\) is emitted cost and every \(L_i\) is valid for that unfinished slot. The next persuasive result is an attainable circuit witness, rather than another low relaxation.

## 7. Recommended sequence

| Priority | Experiment | Required useful result | Stop or redirect when |
|---|---|---|---|
| 1 | Deterministic completion of zero-weight padding rows | Exact zero-row checks, decoded equivalence, preserved endpoint relations, and predicted rank change | Any semantic premise fails, or the new table gives no useful emitted saving |
| 2 | Native retained-factor router | Clean writer boundary, correct phase, retained charge and width | Native behavior contradicts the Boolean accounting |
| 3 | Common quadratic coordinate recovery | A cheap full-domain recovery and complete physical reuse | Recovery or the recoded writer costs more than it saves |
| 4 | Small paired-endpoint nonlinear synthesis | A composed native window with lower charge at admissible width | The bounded window search is exhausted or fails to improve |
| 5 | Multiplexed local affine frames | A cheap common implementation of bank-dependent encodings | Encoding/restoration consumes the potential benefit |
| Throughout | Qualified portfolio frontier | Compare complete family prices with compatible companion evidence and reserve goals | A gain exists only under incompatible or unqualified component prices |

These lanes should retain separate source/table identities and receipts. Bounds for one table or construction cannot be borrowed by another without proving that their assumptions remain true.

The resulting research question is broader and more useful:

> Which equivalent representation of the legal endpoint transformation admits a complete, phase-correct circuit at the required width and portfolio price?

The retained-factor router is one justified component experiment. The deterministic padding completion supplies a new table to test, nonlinear recovery supplies a way to expose additional workspace, and small paired-endpoint synthesis supplies a disciplined way to seek a real cost reduction.

## 8. Work performed and limitations

- Read the current saved ANGLE investigation and the project research context.
- Confirmed that the reviewed branch still resolves to f44a665641ca8962cac0b7382ee0900d1b82e3ce.
- Read the relevant source, branch instructions, contracts and stored evidence.
- Independently recomputed the budget, companion thresholds and reserve arithmetic using high-precision decimal arithmetic.
- Derived the deterministic padding completion and independently checked its algebra on synthetic 19-bank, 525-bit row tables. The check confirmed that all lower coefficient masks remained unchanged, the nine selected highest-degree rows vanished, and each synthetic packet-difference rank changed from 18 to 9.
- Recomputed the modified six-cache lifetime relaxation using the recorded rank vectors.
- Checked primary literature for conditional workspace, XOR–AND compilation, exact synthesis and measured cleanup.
- Made no repository changes.

The synthetic check confirms the proposed algebraic construction. It does not replace applying it to the pinned B128 NPZ. The native backend, actual padded candidate and full official verifier were not run in this review. No new circuit, accepted archive or leaderboard score is claimed.

## Sources

All repository references are pinned to the reviewed commit.

### Current project evidence

- **R1 — Compact ANGLE findings:** [Degree-35 compact ANGLE selection and cache limits](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/degree35-compact-angle-cache-10-12-2026-12-26-47.md).
- **R2 — Investigation reviewed:** [ANGLE loader blocker investigation](https://chatgpt.com/library?file_id=libfile_6a85415239448191833284c6bbf87bff&account_id=personal).
- **R3 — Padding and router source:** [chem_b128_pad_address.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b128_pad_address.py).
- **R4 — Sibling union and weights:** [chem_b126_paired_channels.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b126_paired_channels.py).
- **R5 — Stored ranks and lifetime scope:** [chem-b128-six-cache-lifetimes-wsl.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-six-cache-lifetimes-wsl.json).
- **R6 — Common affine endpoint workspace:** [chem_b126_endpoint_workspace.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b126_endpoint_workspace.py).
- **R7 — Existing quadratic recovery method:** [invsqrt_q36_affine_quadratic_width.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/invsqrt_q36_affine_quadratic_width.py).
- **R8 — Endpoint controls and paired transformations:** [chem_b128_endpoint_controls.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b128_endpoint_controls.py) and [chem_endpoint_products.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_endpoint_products.py).
- **R9 — Prior conjugation screen scope:** [Degree-35 evidence frontier](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/degree35-evidence-frontier-v2-10-12-2026-07-44-00.md).
- **R10 — Budget and evidence registration:** [degree35_budget.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/degree35_budget.py) and [degree35-optimization-freeze-v2.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/degree35-optimization-freeze-v2.json).
- **R11 — Loader traversal and contract:** [loaders.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/src/qcompile/chemistry/loaders.py) and [contract.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/contracts/contract.json).

### Primary methodological sources

- **P1:** Tanuj Khattar and Craig Gidney, [Rise of conditionally clean ancillae for efficient quantum circuit constructions](https://arxiv.org/html/2407.17966v2), Quantum 9, 1752 (2025).
- **P2:** Giulia Meuli et al., [The Role of Multiplicative Complexity in Compiling Low T-count Oracle Circuits](https://arxiv.org/abs/1908.01609), 2019.
- **P3:** Mathias Soeken, [Determining the Multiplicative Complexity of Boolean Functions using SAT](https://arxiv.org/abs/2005.01778), 2020.
- **P4:** Armando Solar-Lezama et al., [Combinatorial Sketching for Finite Programs](https://people.csail.mit.edu/asolar/papers/Solar-LezamaTBSS06.pdf), ASPLOS 2006.
- **P5:** Craig Gidney, [Halving the cost of quantum addition](https://quantum-journal.org/papers/q-2018-06-18-74/), Quantum 2, 74 (2018).

