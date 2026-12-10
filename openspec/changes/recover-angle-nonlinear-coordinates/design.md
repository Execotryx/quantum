# Design: lend an ANGLE word coordinate through quadratic recovery

## Baseline and contract

Base f44a665641ca8962cac0b7382ee0900d1b82e3ce contains tools/chem_b126_endpoint_workspace.py, tools/chem_b128_endpoint_controls.py and tools/invsqrt_q36_affine_quadratic_width.py. The affine workspace calculation already includes constants and selection parities. The proposed opportunity concerns nonlinear recovery rather than repeating that affine screen.

Follow the shared [evidence contract](../../../docs/angle-research/evidence-contract.md) and [execution guide](../../../docs/angle-research/execution-guide.md). Bind the exact NPZ, ordered words, folded-address map, retained raw-child/predicate convention, slot index and physical variable order. A padding-completed table is optional and needs its own accepted algebra/decoded receipt. Pure algebra can run after the evidence freeze; native emission depends on a qualified common endpoint-frame interface.

For slot k, build the paired support S from (a, W_(k-1)(a)) and (a, W_k(a)) over all 2,380 physical addresses. W_-1 is zero. Duplicate folded rows may share computation only after the physical mapping is proven; they remain covered by verification. Both directions use the same complete ANGLE program.

## 1. Derive a full-domain relation space

Proposed endpoint_recovery.py APIs accept immutable binary variable labels and bit-packed truth columns. Reuse exact GF(2) elimination. Include the constant, retained coordinates and quadratic products; distinguish relations created by already known affine dependencies from additional recovery opportunities.

A deterministic discovery panel may accelerate the search, but cannot certify a relation. If K is a basis for relations on that panel, evaluate every basis polynomial on all paired legal states. Compute the kernel of this residual matrix and combine K by that kernel. This produces the full-domain relations contained in the original sample relation space; with a complete sampled nullspace, it recovers the full relation space. Do not retain only the individual sample-basis vectors that happen to pass, because valid combinations can be missed.

Record the sample and full-support hashes, monomial ordering, exact dimensions, elimination pivots and full-domain residual-zero witness. For a boundary after measurement-dependent computation, establish outcome independence or include/prove all permitted branch behavior. The first implementation stays at deterministic packet endpoints, avoiding inherited Q36 zero-outcome assumptions.

## 2. Search recoverable directions

For a relation P(x)=0 on S, seek a direction v confined to word coordinates satisfying

\[
P(x\oplus v)\oplus P(x)=1
\]

as a polynomial identity, not merely on sampled states. For quadratic P, use its polar matrix B: Bv=0 and the constant derivative must be one. Keep address coordinates fixed and convert the direction to an invertible word coordinate frame.

A simple admitted relation has

\[
w_j=L(a,w_{\ne j})\oplus p(a,w_{\ne j})q(a,w_{\ne j}),
\]

with all controls excluding w_j. The reversible shear sets w_j to zero on both endpoint families. Because the same frame applies to both, E, writer and E^-1 can preserve the required endpoint swap.

A relation need not help the old delta-span search to help coordinate recovery. Conversely, an identity only at one endpoint is unusable for the shared program.

Start with one reclaimed coordinate. A later two-coordinate candidate must prove simultaneous recovery from the same surviving wires and injectivity of the projected endpoint states, as well as an implementable inverse. Collision checks compare distinct full endpoint states; repeated identical support rows are harmless. Relations that cyclically depend on the omitted values are insufficient. Preserve every live classical reader and phase observer.

## 3. Bound the search before execution

Proposed initial registration: one control table plus at most one admitted padding-completed table; all five slots; one deterministic discovery panel per slot; complete paired-domain validation; at most 4,096 relation combinations per slot when exhaustive enumeration is infeasible; retain at most four cheapest recovery witnesses per slot; at most two native single-coordinate prototypes. Record a 20-minute algebra cap per slot and the shared memory/disk limits. These are engineering defaults, not completeness claims; changing them creates a new registered continuation.

Enumerate a small relation space completely when it fits the cap. If that finite registered search is exhausted without a witness, use outcome=rejected with diagnostic_code=no_candidate_in_exhausted_finite_search and its exact scope. If a cap interrupts the requested search, use outcome=budget_limited. Record the searched basis combinations and count. A missing witness does not imply absence of every nonlinear coordinate encoding.

Synthetic negative controls must include a sample-only identity failing a legal held-out row, a relation valid at only one endpoint, a target-dependent control, a noninvertible frame, and two individually recoverable but jointly ambiguous omissions. Add a planted cheap quadratic recovery to verify positive detection.

## 4. Emit and account for the entire lease

Reuse the proposed endpoint_frames.py API owned by reuse-angle-router-workspace. Proposed recovery records contain the polynomial, word-only direction, affine maps, factor forms, target, lease interval, zero witness and inverse reconstruction.

A one-product reversible shear uses one CCX to enter and one to leave if its affine controls are available through a valid in-place mapping. This is a conservative two-operation example, not a universal quoted price. Count affine-control construction when quantum conditioning makes it charged, extra scratch, nonlinear factors and all restoration. If a measured variant is explored later, prove its outcome-dependent phase correction separately.

Apply E to both paired endpoint supports, keep the borrowed coordinate zero at the writer exit, and apply E^-1. Then regenerate the writer truth functions, coefficient ranks and schedule bounds for the transformed representation. It is invalid to announce a new floor by adding encoding gates to the old 1,180 bound.

The native comparison uses the same table, endpoint contract and router control with and without recovery. Measure declared width, complete forward and reverse charge, phase and clean scratch. A frame saving a wire but increasing complete cost is a negative optimization result. A decrease in a local allocator peak does not automatically reduce the full modeled task width.

## 5. Evidence and handoff

Extend the shared receipt with paired-support hash, coordinate labels, affine rank, full quadratic rank/nullity, searched relation combinations, witness masks, target exclusions, polynomial derivative proof, projected-state collision result, emitted frame and wire-map hashes, declared width and complete charge comparison. Distinguish algebraic recovery, native frame, complete slot and complete family stages.

Proposed tools/chem_angle_quadratic_recovery.py will separate discover/verify/emit operations after its actual CLI is implemented. No command in this plan should be invoked as though it already exists. Missing actual words block actual-table discovery; synthetic demonstrations remain separately labelled.

Complete family candidates enter qualify-angle-portfolio-frontier and the unchanged parent tasks 3.8, 3.9 and 3.12. All 2,380 physical addresses and the official family recovery schedule remain required. Close this lane with a reproducible rejection when recovery, recoded writing or cleanup consumes the benefit. A valid algebraic identity can be retained without claiming a score improvement.
