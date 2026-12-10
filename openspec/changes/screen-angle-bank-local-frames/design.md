# Design: cost coherent local endpoint frames before building a writer

## Baseline and dependencies

Base f44a665641ca8962cac0b7382ee0900d1b82e3ce uses 105 named word bits, a 12-bit physical selection and 1,228 distinct compact rows. Read the shared [evidence contract](../../../docs/angle-research/evidence-contract.md), [source audit](../../../docs/angle-research/source-audit.md), and [execution guide](../../../docs/angle-research/execution-guide.md). Bind the actual folded table, both endpoint families, router and physical mapping. Do not equate 1,228 distinct compact rows with the official domain of 2,380 physical addresses.

This is a lower-priority alternative after the cheap representation and recovery screens. It does not depend on either finding a successful circuit. Native use of a common endpoint-frame API is coordinated with reuse-angle-router-workspace. A changed padding table, bank split or coordinate order is a fresh lane with fresh ranks.

## 1. Derive local word redundancy

Start with contiguous 32-row folded banks. In each complete bank, five low address bits vary. Stack both endpoint tables and form A=[1, low_0,...,low_4] and W containing all 105 word-bit columns. There are at most 64 paired rows and rank(A)=6, hence

\[
r_W=\operatorname{rank}[A,W]-6\le58,\qquad
105-r_W\ge47.
\]

Compute these ranks exactly over GF(2). For an incomplete bank, use its actual paired support and rank(A), rather than inserting nonexistent rows or retaining the number six. Remove address-only relations before counting recoverable word coordinates.

The current compact prefix has 38 complete 32-row banks and a final 12-row bank. Derive this partition from the bound row map; do not hardcode it as a new official domain. Retain the physical-to-compact mapping and check all legal physical copies.

For each bank construct a reversible affine word transformation

\[
E_h(a,w)=(a,M_h w+N_h a+c_h)
\]

with invertible M_h. A nullspace basis alone is insufficient: complete its independent word rows to an invertible matrix. Choose a common k of physically cleared coordinates with k no larger than every bank's verified word-nullity, and align those coordinates across banks. The 47 figure is a dimensional guarantee in the full-bank setting, not a cheap-ancilla certificate.

## 2. Implement one coherent frame

The intended physical operation is

\[
E=\sum_h |h\rangle\langle h|\otimes E_h.
\]

It must clear the same selected physical coordinates for every legal bank before they are treated as globally clean. Preserve the address selector and return all bank flags to the required state. Do not measure a wire merely because it is known zero on the currently described bank; a coherent superposition includes other banks.

Emit the complete multiplexed frame, its inverse and a writer using the shared endpoint-frame API. It must operate correctly on both legal endpoint families under the same complete ANGLE program. Invalid binary addresses follow the pinned official contract, while every physical legal address and partial-header row remains covered.

Begin with phase-free X/CX/CCX-compatible reversible lowering. Any later measurement optimization needs a separate branch proof and must preserve outcome readers and factor restoration. A classical loop unrolling bank controls is allowed at generation time; a classical branch on the simulated input is not the emitted quantum operation.

## 3. Price basis choice and multiplexer overhead

The main risk is charged control cost. An unconditional affine CNOT may be uncharged, but conditioning it on a quantum bank flag can require a charged operation. Include selector construction, controlled CNOTs, controlled permutations, affine address terms, flag erasure, frame restoration and any temporary storage.

Proposed first search families are:

1. Extend common global relations first, then choose local pivots.
2. Greedily choose local nullspace bases minimizing differences from a shared frame.
3. Search a bounded low-rank difference family with explicit reversible lowering.

Do not call a matrix low-rank and assume its controlled circuit is cheap; emit or provide a valid lowering cost. For each family retain a Pareto set under complete encoding/decoding charge, serialized/live-width requirements and common clean-coordinate count.

Proposed initial registration: one control table and at most one admitted padding-completed table; all five slots; the 32-row partition only; three basis strategies; at most 64 deterministic tie-breaking choices per slot; retain two frame plans per slot and emit at most two complete native encoding prototypes. Cap search at 20 minutes per slot with memory/disk limits from the shared guide. Changes require a new bounded continuation. The cap supplies no exhaustive exclusion.

Before writer synthesis, compare routing plus emitted encoding/decoding overhead plus any valid remaining writer lower bound to the exact lane allowance. If no compatible writer bound is available, zero is safe but weak; do not reuse separated-cache bounds after changing the representation. A cost exceeding the complete allowance even with zero writer cost is a decisive rejection of that plan.

## 4. Validate coherence and complete value restoration

Use exact reduced fixtures to prove the multiplexer equals the intended bank-controlled affine permutation, including superpositions across two banks with different E_h. For phase-free reversible gates, a complete permutation identity establishes coherent action; native backend semantics still require verification. Include the partial header and all paired endpoint states for the actual-table algebra checks.

Negative controls include a singular M_h, a basis whose cleared positions differ between banks, an address-only null relation miscounted as a word coordinate, a missing partial bank, treating a quantum-controlled CNOT as free, and measuring a coordinate that is clean on only one branch. Verify every injected defect is detected at the appropriate stage.

Compare E^-1 E to identity on reduced arbitrary word inputs and the actual legal endpoint support. In the complete composition, verify the writer returns each borrowed coordinate to zero before decoding, preserves original selection and produces the correct opposite packet. Read actual native declared width, which must not exceed 128; summing local matrix dimensions does not prove a physical layout.

## 5. Evidence and promotion

Extend the shared receipt with table and router hashes, bank partition, actual support counts, rank(A), rank([A,W]), word-nullities, selected common coordinates, M_h/N_h/c_h and inverses, basis-search scope, selector and frame lowering, wire leases, native member hashes, phase checks and complete cost comparison. Hash both matrix data and emitted circuits.

The proposed tools/chem_angle_bank_frames.py separates analyze, plan and emit stages only after those interfaces exist. Algebraic 47-coordinate results stay separate from physically qualified clean workspace. A cheap encoding pair still needs a complete writer and full family to demonstrate an optimization.

Hand a complete eligible family to qualify-angle-portfolio-frontier. Preserve the original table/control and all rejected plans. A capped search, expensive frame or correct but slower family is an acceptable scoped research outcome. No local frame result closes complete-family, source-rebuild or release gates.
