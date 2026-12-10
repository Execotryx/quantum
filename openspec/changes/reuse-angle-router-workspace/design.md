# Design: qualify and reuse the B128 router predicate

## Baseline and dependencies

Research base: f44a665641ca8962cac0b7382ee0900d1b82e3ce. Read the shared [evidence contract](../../../docs/angle-research/evidence-contract.md), [source audit](../../../docs/angle-research/source-audit.md), and [integration instructions](../../../docs/angle-research/integration.md). Existing source is tools/chem_b128_pad_address.py; the full investigation supplies a Boolean-only proposed schedule. The recorded native original router costs 16 charged operations per round trip. The proposed schedule has the same abstract count, which is a hypothesis to measure.

The original table lane uses its exact frozen NPZ and words. A second lane may use a candidate admitted by complete-b128-zero-weight-rows; it receives separate hashes, ranks and budget evidence. Neither lane inherits an old-table exclusion or lower bound without checking its assumptions. Missing scientific assets block the affected native or actual-table stage; portable gadget tests may continue.

## 1. Retain the factors until the predicate is erased

The borrow predicate depends on the local selection bits and raw-child parity. The parent update changes other address bits. Refactor the comparator into begin/finish operations so its factors stay live through the parent update. Erase borrow from those exact unchanged factors before cleaning the comparator.

    begin_comparator_and_borrow()
    apply_forward_or_inverse_parent_update()
    erase_borrow_from_original_live_factors()
    finish_comparator_cleanup()

At erasure, high[0] and outside remain in the complemented frame in which borrow was created; local bits 4 and 5 also retain their required complements. Do not restore them early. The reverse route computes its own predicate from unchanged controls and leaves it clean. Separate internal forward and inverse routers are compatible with one complete ANGLE program that swaps both legal endpoint families.

Keep the old build behavior as the default. Add an explicit optional mode after inspecting the current API; proposed naming is clean_boundary=True. Do not silently change old receipts or midpoint expectations. The simpler double-comparator alternative is historical, not the primary candidate.

## 2. Establish phase correctness and native behavior

A classical product equality is necessary but does not prove a measured erasure. Record each erased target's creation, factor functions, complement frame, intervening readers, measurement result and phase repayment.

For a phase-free stored product c=ab, X-basis measurement outcome m contributes (-1)^(mab). A matching conditional correction cancels it when a and b still represent their original values, including when the controlled target is entangled. Prove the local branch operation or an equivalent algebraic identity for the actual native lowering. Preserve every later classical outcome reader.

Run the original control first. Exhaust the 4,096 twelve-bit inputs for portable routing in compact and noncompact modes; report the 2,380 legal inputs separately. Native development checks cover selection, zero writer-boundary predicate, other scratch, phase and actual charge with the pinned backend. Exhaust measurement branches for tractable gadgets and use the registered native trajectory schedule for the composed circuit; do not describe sampled whole-circuit checks as exhaustive branch proofs.

Negative controls include restoring complemented factors too early, changing a factor before erasure, omitting the phase repayment, expecting the original nonzero midpoint predicate, and leaving a later outcome reader stale.

## 3. Emit the endpoint frame physically

Introduce the proposed src/qcompile/chemistry/endpoint_frames.py as the shared physical frame emitter. It accepts a frozen variable order, invertible binary word transform, affine address/constant terms, and a physical wire map. It emits E and E^-1 into one builder; a table transform alone is insufficient. Other changes may extend this API after its contract is qualified.

Derive the frame from both complete endpoint families at fixed selection. Validate the ten common affine-zero coordinates for the exact table. The word frame may borrow address values as controls but restores the named selection. Record input/output maps and every lease start, zero witness, use interval, restoration and release.

The anticipated writer layout is 95 encoded word wires + 11 folded address wires + one retained raw-child wire + 14 high features + seven low positions = 128. This is a target layout, not a certificate. Do not append independently allocated circuits or increase the virtual cap from 126 to 127 without actually mapping the clean predicate. Do not release raw-child parity.

The complete program is forward clean routing, E, writer, E^-1 and inverse clean routing. It is the same serialized ANGLE program on both outward and return visits. Every borrowed coordinate must be zero before E^-1; final words must match the corresponding endpoint.

## 4. Search the writer under complete cost accounting

Use the pinned compiler source and respect its licence/provenance record. The original source probe uses 2,421 mixed products and 94 side preparations in its first slot; the seventh wire does not by itself solve that decomposition.

Proposed initial bounds, to register before execution: one original router control, one retained-factor candidate in each header mode, all five affine frame checks, at most four source schedules per admitted table and two complete native family emissions. Record wall time, process memory and temporary storage caps from the shared execution guide; a cap is an inconclusive bounded result, not a universal exclusion.

Charge every feature creation/recreation, guard, routing operation and measured-product repayment. Apply each pure-low correction once per invocation; repay every product instance separately. Keep high/low eviction costs explicit. Read serialized declared width and complete forward and reverse charge rather than adding unrelated allocator peaks.

For the original frozen seven-cache model only, the unfinished-slot bound is 236 including a 16-gate route. A completed first slot over 359, or core over 343 before that route, cannot fit 1,303 with four remaining slots at that bound. Use the general completed-cost plus compatible remaining-bounds rule. Recompute it for a changed table, cost, router or architecture. Do not require a fictitious uniform 260-gate allocation. Fractional or asymmetric charges use the actual forward-plus-reverse model.

## 5. Evidence, handoff and completion

Proposed output records extend the shared receipt schema with router mode, control and candidate source hashes, table/NPZ hash, complement-frame proof, zero-at-boundary witnesses, frame matrix and wire-map hashes, branch/trajectory scope, native member hashes, serialized width and complete charge breakdown. Separate router, frame, slot and family evidence.

A native router pass can complete its implementation milestone but cannot close parent tasks 3.9 or 3.12. A full family must recover all 75 word columns across all 2,380 physical addresses, satisfy the pinned 64-shot schedule and decoded chemistry contract, and then enter qualify-angle-portfolio-frontier. Two rebuilds and paired release verification remain later requirements.

Use the proposed orchestration tool only after its CLI exists and help has been checked. Run meaningful changed-module tests, Ruff, Pyright and strict validation of this change. Preserve failed receipts. If no complete candidate fits, retain the original control and record the precise resource or semantic rejection.
