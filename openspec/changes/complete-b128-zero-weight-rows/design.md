# Design: complete zero-weight rows in the B128 table

## 1. Scope, evidence and dependencies

Base: f44a665641ca8962cac0b7382ee0900d1b82e3ce on codex/invsqrt-chemistry. Reconcile later source changes before execution. Apply the shared evidence contract, execution guide, source audit and integration guidance under docs/angle-research/.

The reviewed padded NPZ digest is c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca. Its recorded layout is (R,B,C)=(18,128,23), N=76, 75 Givens columns, brot=7 and J=15: five loaders, 105 named word wires, 12 physical selection bits, 2,380 legal physical addresses and 1,228 distinct folded rows.

The repository lacks the required padded asset and native inventory in the review environment. The digest is an expected identity, not proof of current availability. A missing asset blocks actual-candidate conclusions while allowing pure algebra and synthetic-fixture development.

This change performs one representation transformation. It does not refit weights, alter symmetry shifts, change the Givens order, prune physical addresses or optimize the compiler. Existing receipts and assets remain immutable.

## 2. Establish the editable support

Inspect pad() in tools/chem_b128_pad_address.py and union() in tools/chem_b126_paired_channels.py. The union contains exactly 127 original rows. The new weight bank has 128 zero-initialized rows and only original indices receive weights. The appended vector/word duplicate has zero coefficients in every channel of both siblings.

Derive support from the actual arrays and address maps, then compare with the expected nine paired rows. Record the full channel vectors proving zero support; accept exact zero, not a configurable near-zero threshold. Reject NaN, infinity, inconsistent shape, unequal sibling declarations or a nonzero coefficient. An exclusive projector belonging to one sibling is not free.

The expected pre-shift local index is 127; the physical group-local index is 51 after shifted=(i+76)%128. Derive and verify these rather than use an unverified hardcoded mapping. In the compact natural low-six split, the editable rows are (h,ell)=(1,63),(3,63),...,(17,63). Confirm the compact parent permutation, raw-child bookkeeping, all physical aliases and the 76-row one-body header.

For each physical channel,
X_rc = sum_b W_rbc * u_rb * u_rb^T.
An edit at an all-zero coefficient row preserves X_rc. Keep W and all native identity-offset inputs unchanged. This source-level argument must be paired with actual decoded evaluation.

## 3. Deterministic completion

Let F(h,ell) contain all 75 seven-bit words of the compact table. Preserve an immutable input copy and calculate:

~~~text
c0 = XOR over ell=0..63 of F(0,ell)
for h in {1,3,5,7,9,11,13,15,17}:
    F_new(h,63) = c0 XOR (XOR over ell=0..62 of F(h,ell))
~~~

Every right-hand side uses the original table. Bank zero is unchanged. The function returns a new table and a change ledger; it never edits the input array in place. Validate integer dtype, little-endian word interpretation, all values in 0..127, full column count and table/address ordering.

Map each changed folded row to both physical sibling rows. Reconstruct the changed U rows from the new words through the pinned ordered-tree decoder. Keep all other U rows and all first-76 one-body word rows unchanged. Preserve W, H2_I, H1_I, Hsym_lower, tree_edges, shape and fixed verifier symmetry parameters exactly. Retain all other input keys unless the pinned schema explicitly requires their regeneration; list every changed field and reject an undeclared change. A research checkpoint can retain angle_words, but final export must follow the actual official schema rather than invent new submission fields.

Re-decoding the entire table for an audit must not rewrite unmodified vector rows incidentally. Compare new and old decoded weighted channels and native offsets. Use the existing deterministic serializer and new paths; the candidate NPZ must have its own digest.

## 4. Algebraic audit and limits of its conclusion

Editing only low input 63 changes only the coefficient of ell0*ell1*ell2*ell3*ell4*ell5 in the low-six algebraic normal form. The completion makes that coefficient equal to bank zero in the nine mutable banks. Verify this by an exact Boolean Möbius transform, not floating-point rank.

For each of the five packet deltas, with P_minus_1=0 and D_k=P_k XOR P_(k-1):

- Recompute the original complete-bank and legal-prefix coefficient matrices from the actual control table.
- Reproduce the archived mask order, rank vectors and original rank-18 full-degree matrix.
- Verify that all coefficient masks other than 63 are unchanged.
- Verify that the nine designated difference rows vanish and the remaining nine are independent.
- Record original and candidate ranks, matrix hashes and row-space witnesses.

Applying the fill to all 75 columns makes the packet statement follow by XOR linearity. A mismatch is retained as a falsifying counterexample; never replace the measured result with the expected value.

Recheck every original common affine endpoint relation on both complete legal physical endpoint families in the actual routed frame. The analytic preservation argument uses the fact that an affine address expression XORs to zero over a full 64-address bank. It does not preserve arbitrary nonlinear identities, coding distances, or certificates for a different frame.

The reviewed original legal-prefix vector has seven ranks of 19 and 50 ranks of 18. If reproduced, the changed sum is 1,024. For capacity six, the incidence floor is ceil(1024/6)=171. Retaining the 56 unchanged coefficients of rank at least 18 gives:

~~~text
min over r>=0 of:
    r + max(171, 18*ceil(max(0,56-r)/6)) = 173
family relaxation = 5*(57 + 14 + 16 + 173) = 1300
~~~

Label this as a lower bound for the stated separated-cache model with its listed free-cleanup and scheduling assumptions. It is not an achievable schedule or a universal optimum. The prior 1,315 and 1,305 certificates remain valid historical statements about their original table; they cannot be promoted as exclusions of this new table without a new proof.

Recompute affected coding/distance, basis and lifetime screens using the candidate hash, or mark them not evaluated. Record any stronger bound found. Do not copy the original seven-cache floor or the 359-gate first-slot screen onto the new table.

## 5. Physical and endpoint acceptance

Run the unchanged decoded control first with the pinned evaluator, then the candidate. Both must satisfy every official residual, normalization, gap, finite-value and strict-threshold check. Record raw metric values, differences and remaining slack. Use the established paired-control equality tolerance only after binding it in the protocol; the existing padding driver uses 1e-10 for its comparison. That comparison never substitutes for the independent official acceptance checks.

Require the expected unchanged numerical contribution and shape accounting. A tolerance failure is a recorded rejection or investigation result, not permission to move W, alter offsets, tighten a gap target or relax the evaluator.

A later loader must implement the same-program paired transitions:
C_k(a,P_(k-1)(a),0)=(a,P_k(a),0) and
C_k(a,P_k(a),0)=(a,P_(k-1)(a),0).
Correct value, restored selection, clean scratch and correct phase are required at every boundary. The 1,228 folded rows do not replace the 2,380 physical input domain. Full family verification uses the shape-derived official schedule, recorded here as 2,380*64=152,320 address-shots through the whole outward/return family.

This change hands off words, declarations, proofs and hashes. Loader emission, complete forward-plus-reverse price, 128-wire serialized cap, two independent builds and portfolio confirmation remain downstream gates.

## 6. Proposed implementation and bounded protocol

Suggested new module: src/qcompile/chemistry/padding_completion.py. Suggested command: tools/chem_b128_complete_padding.py. These are implementation targets, not existing commands.

Keep pure functions for support derivation, immutable XOR completion, exact ANF/rank audit and endpoint-relation checking separate from official decoding and serialization. Expose inspect, complete and audit stages with explicit registration/input/output arguments; inspect must not mutate inputs. The command must report missing assets before producing a real-candidate success.

Initial proposed campaign: one unchanged control and one deterministic completion, no randomized candidate search, no coefficient refits and no native compiler sweep in this change. Register actual resource caps before running; bounded pure tests can run without official assets. A future alternative fill is a separate lane.

Use the shared outcome, evidence_level, implementation_status and stable exit-code contract. Record support, algebraic prediction and accuracy failures as explicit reason codes; portable_algebra and decoded_pass identify achieved evidence rather than inventing additional outcome values. A successful process or a completed negative experiment must not satisfy a promotion predicate; promotion checks the outcome, evidence level and all required receipts. Interrupted output is non-promotable. Receipt writing is atomic and refuses an existing output identity. Existing command exit conventions remain unchanged behind normalized adapters.

## 7. Receipts, tests and handoff

The receipt binds registration/base/execution/source digests; control and candidate NPZ/table hashes; dependency inventory; array names, shapes, dtypes and hashes; row mappings and exact zero witnesses; changed-cell ledger; vector reconstruction parameters; unchanged-field checks; original/candidate decoded metrics and slack; coefficient matrices/ranks; affine relation witnesses; bound assumptions and exact arithmetic; disposition, counterexamples and missing inputs.

Meaningful tests include a planted zero-row fixture, scalar versus vectorized XOR/Möbius agreement, header/alias preservation, repeated deterministic output, word-range validation, preservation of affine relations with address terms, and paired packet deltas. Negative controls include a single nonzero sibling/channel coefficient, wrong physical shift, an edited header row, one-sided sibling update, incorrect endianness or packet order, stale table hash, wrong tree, rank substitution and a deliberate non-preserving fill. Synthetic evidence is labeled synthetic.

Handoff requires algebraic and decoded passes on the same real candidate, exact source/table identities and explicit downstream open gates. A rejected or blocked lane still delivers a reproducible receipt and keeps qualification tasks unchecked.

## Sources

Pinned source: [padding/router](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b128_pad_address.py), [sibling union](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b126_paired_channels.py), [rank/lifetime receipt](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-six-cache-lifetimes-wsl.json), and [official-source contract](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/contracts/contract.json). Derivation: the 10 December bisociation/trisociation review supplied with this bundle.
