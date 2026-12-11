# Endpoint family-budget design

## 1. Baseline, evidence and question

The execution baseline is main
`d23a6cbecba7b76e1b0d65c6701b11d91bf9b91f`, merged by PR #6. It
descends from scientific input baseline
`14d65c109018e299742e45580e423c5443888683` and the existing shared
comparison. These are different identities and both remain recorded.

The exact family allowance is the Fraction

`582742458555921292389229649440140519200791684070552548 / 233029415298307618550116011457479067038719762966125`.

Its rounded display is 2,500.725. The rounded display MUST NOT become the
acceptance threshold. Preserve whole-task width 478, fixed non-ANGLE cost
6,924 and all pricing/companion dependencies. Unchanged wrappers cost 16
per visit, 160 across the family. For static equal-cost visits, the sum
of five writer bodies must be at most 1,170. Mean 234 per body is not an
independent per-member cap.

The investigation independently reproduced the following in both lanes:

| Observation or scoped bound | Value |
| --- | ---: |
| Merged slot-zero body | 1,229 |
| Existing cache rule: maximum eligible intervals per writer | 5 |
| Even-free-cache floor, old complete family | 12,420 |
| Old exposed fanout quotient ranks | 1,216; 1,211; 1,211; 1,211; 1,211 |
| Static old-fanout family floor | 12,280 |
| Required endpoint delta ranks modulo incoming wire span | 95; 90; 90; 90; 90 |
| General scoped static scalar family floor | 1,070 |
| Difference ranks modulo the constant | 95; 90; 90; 90; 90 |
| Coincident legal endpoint rows | 0 |

The full physical check covers 4,760 endpoint cases per member, including
raw child q7. Every folded address also has a q7=0 representative. Thus
the reported ranks are not an artifact of discarding a legal child alias.

The task is to discover a different endpoint circuit, not to make a
larger predicate dictionary for the same old unary selection controls.

## 2. Scope of the exclusions

On the joint endpoint support, give the initial wires and constant one
as a free affine function span. X/CX operations add no new scalar truth
function. A static CCX or INIT_AND adds at most one; a valid known-product
DEL_AND clears a wire. The rank of a required collection of wire values
modulo that initial span is therefore a lower bound on paid scalar gates.

The 12,280 floor applies only if the circuit still exposes the old
1,228 fanout-control truth columns, even at different times or under new
names. It does not apply to a new circuit that computes the same output
without materializing those controls. Merely shrinking the output width
while retaining the old table walk does not escape that proof.

The 1,070 floor and necessary slot-zero body ceiling of 810 apply to the
newly checked static scalar model with disjoint fixed wrappers and equal
visit counts. They are separate endpoint proofs, not imported XAG/BASE
claims. Do not apply them automatically to adaptive conditional means,
interference-based circuits, different side information or fused wrappers.

Every screen records the certificate, domain, gate model, counted event
ownership, and whether its premises match the proposed circuit. A failing
bound rejects only that scope. A passing bound does not supply a circuit.

## 3. Verified orientation inputs

For all current legal slot-zero inputs, encoded B is zero and encoded A
has at least one set bit among word coordinates 10–14, physical q22–q26.
Consequently `g(w) = OR(w10,w11,w12,w13,w14)` has g(B)=0 and g(A)=1.
The affine address offsets are zero in these frames; recheck rather than
assume this for a changed frame.

The explicit unitary OR circuit uses seven CCX per computation. The
known-product variant uses three INIT_AND, one root CCX and three DEL_AND:
four charged operations per computation, three clean helpers plus a flag.
Helpers are repaid while their word controls are unchanged. Compute g
on entry; after a valid endpoint exchange, X the flag and compute g on
the final word to clear it. This costs 14 unitary CCX or eight charged
operations with qualified temporary-AND helpers per member visit.

Absolute word-only quadratic classifiers also exist in every slot and
lane. The retained polynomials have polar ranks 26 in slot zero and 60
in slots 1–4, giving 13 and 30 products of linear parities per computation.
Use the cheaper OR in slot zero. The later classifiers satisfy g(B)=0,
g(A)=1 without an address-offset lookup. These are constructive costs of
the chosen polynomials, not minimum costs among all classifiers.

Reuse `BooleanQuadratic` and `compile_correction`; preserve diagonal
corrections x_i²=x_i, restore parity anchors, and exclude the flag from
every control. The supplied gate certificates independently preserve all
nonflag wires on both endpoints and both incoming flag values. The proof
of a classifier is not a proof of a whole adaptive writer.

Flag q127 conflicts with the merged cache-1 allocation. Allocate it
explicitly and drop/reassign that cache with its actual charge counted;
do not retain the old two-gate saving while double-owning its wire.

## 4. Primary track: reversible endpoint coordinates and a new residual

### Contract

Construct a reversible encoded transformation S and a residual R such
that the same member executes `S⁻¹ R S` on both promised endpoints,
preserving selection and returning all work clean. Each retained output
coordinate and nonlinear feature has an explicit physical owner and
truth profile at every relevant cut.

For a complete canonical pair form, require

- S(a,B(a),0) = (a,c(a),b(a)_label,0_other_work);
- S(a,A(a),0) = (a,c(a),(b(a) XOR 1)_label,0_other_work).

The invariant payload c(a) may occupy word wires; it need not be zero.
The relative label b(a) may depend on the address and need not be cleared
or computed separately. Requiring an absolute zero/one label would exclude
valid static normal forms or add unnecessary cost. An absolute orientation
is a stronger optional property needed by the adaptive formula below.
Since no current pairs coincide, R can be a single label X. The physical
label may be an owned interior wire, provided S⁻¹ restores its public
initial value. This is a promise-subspace statement implemented by
reversible gates, not permission for an irreversible lookup replacement.

Partial forms are allowed, but their remaining vector update must be
fully emitted by a new residual compiler. It may not inherit the old
1,228-control lookup inventory and claim the canonical-form economics.

### Search mechanism

Reuse `endpoint_frames`, `endpoint_recovery`, `recovery_quotient`,
`quadratic_compiler` and existing encoding checks. Search an invertible
output basis, then target-free nonlinear shears of the form

`w <- w XOR v*p(a,w)` where `lambda(v)=1` and `p(a,w XOR v)=p(a,w)`.

Equivalently, transform v to a target coordinate and prohibit that target
from p's controls. Solve the complete paired discrepancy equation
`p(A) XOR p(B) = lambda(A XOR B)` on every legal row. Such a shear makes
that coordinate stable. Verify its actual inverse and both endpoint maps.

A stable coordinate is a usable control, not automatically clean work.
Lease it as clean only when its value is identically zero or a fully
emitted correction clears and later restores it. Prepare/read/repay
ownership remains valid after every preceding shear. Do not evaluate a
batch of fitted polynomials on stale initial inputs after overwriting them.

Construct the full quadratic discrepancy space, using all admitted
address/word pairs and explicit target exclusion. The old first-32
lexicographic feature cap is not its substitute. Select low-cost members
of the solution coset by adding nullspace relations, then factor and
verify the exact Boolean polynomial. Polar rank is a cost for a fixed
polynomial under the chosen restored-parity compiler; it is not proof
that the first Gaussian solution is optimal over the completion space.

Use a registered deterministic beam (width at most eight), fixed pivot
orders and at most two rank-neutral enabling steps before measurable
progress. This permits multilevel synthesis instead of forcing every
initial quadratic to reduce the paired rank immediately. Bound candidate
evaluations and kernel moves explicitly; retain the exact search trace.
Use shared nonlinear work only through a schedule that fits the real
21-wire interior allocation. No whole-function unbounded SAT or silent
expansion of the search grammar is part of this change.

### Budget gates

For a literal unitary inverse encoder/decoder with paid decoder costs
D_j, free middle X and unchanged wrappers, total family charge is
`4*sum(D_j)+160`. Thus `sum(D_j) <= 585` is necessary.

At the canonical cut, only the label differs, by constant one, between the two
endpoints. Each scalar nonlinear decoder gate can add at most one new
difference function. The measured difference ranks imply
`D_j >= [95,90,90,90,90]`: sum at least 455, combined floor 1,980.
There are only 130 decoder charges above this floor available across all
five members. Slot zero necessarily needs `D_0 <= 225` even if all later
decoders attain their rank floors. These are discriminating pilot gates.

This equality of encoding and decoding costs is justified only by a
literal reversed unitary tape. A measurement-assisted encoder/decoder
pair needs separate emitted costs and proof; DEL_AND is not inverted by
reversing its event list. A changed residual, nonconstant label toggle or
changed wrapper uses its own exact ledger instead of the 585 formula.

For partial search states, use only a sound residual difference-rank
bound under their actual current coordinates, plus paid costs already
incurred. Prune a candidate when this disjoint lower sum exceeds its
available family share. Do not add a rank floor twice to events that
already realize its functions.

## 5. Conditional track: selective erasure with an owned orientation

This track proceeds only with supported native instructions and an
explicit full resource sketch. Erasing all 95 active words and applying
a generic clean loader is not a presumed solution; its measured word
removes useful endpoint information and its reload must be paid.

Choose a small erased subset E and retained coordinates K. Keep the
coherent old orientation o. For X-basis measurement outcomes m on E,
the phase polynomial is

`m·B_E(a) XOR o*(m·(A_E(a) XOR B_E(a)))`.

Repair every coefficient before discarding a needed address, orientation
or classical bit. Slot zero has B=0; later slots generally do not.
Classically evaluating m does not make address-dependent quantum phase
evaluation free. Correctness requires the same normalized endpoint
exchange for every measurement outcome, with no residual relative phase
on coherent endpoint alternatives or entangled spectators.

An erasure plan names E, retained sufficient data, the orientation wire,
every phase circuit, retained-output update, reload, inverse frame and
classical reader lifetime. Measured words may be used as clean scratch
only after reset and before their checked reconstruction. Preserve the
same serialized member for both visits; a classical direction flag or
measurement of o is not permitted.

With the demonstrated temporary-AND OR and 30-product later classifiers,
orientation preparation/cleanup costs 496 across ten visits. Adding
unchanged wrappers gives 656, leaving 1,844.724888… for all phase repair,
remaining value changes, reload and other work. The all-unitary OR variant
leaves 1,832.724888…. These are construction-specific remaining budgets,
not extra allowances and not proofs that the remainder is achievable.

Start with registered subsets of sizes 1, 2 and 4, chosen by a fixed
phase-support/reload-cost score and canonical tie breaking. Only a
complete favorable resource sketch permits a larger subset in a new
registration. Compare each proposal with a same-frame no-erasure control.
Do not credit freed workspace unless it removes paid work after reload
and phase repair. A failed gate closes this track at its exact scope.

## 6. Native, semantic and economic separation

The previous ABI receipt serialized/reopened HMR, reset, classical XOR,
guarded Z and the counter interface; it did not simulate a candidate.
Its claim about executed conditional counts came from a docstring check.
Before adaptive pricing, execute a tiny pinned-backend calibration with
guards forced false and true, measurement branches, resets, serialization
and reopen. Record expected and observed CCX/INIT_AND counts and the
official mean convention. Unsupported or unpriced operations block that
track; they do not get a zero price.

Retain `cost_within_allowance` separately from `phase_proved` and
`budget_admitted`, following the current comparison owner. Exact numeric
cost can pass before native phase evidence exists; that must not qualify
the circuit. Require new serialized/reopened candidates for native value,
phase, scratch, width and counter checks. No classifier certificate or
old control receipt can be relabeled as full-family native evidence.

Report forward and return vectors separately, the exact combined mean
where adaptive, all 2,380 physical addresses per endpoint, folded support,
aliases, maximum live work, allocated/serialized width, measurements,
classical storage/operations, gate counts and artifact bytes. Preserve
source qualification, independent builds, paired portfolio-v5 and release
as separate downstream gates.

## 7. Bounded execution and staged advancement

Register one worker/thread, 1 GiB memory, 64 MiB retained output including
64 KiB closeout, a 600-second two-lane slot-zero pilot, 600 seconds per
later lane/member and a 5,400-second aggregate campaign. All search,
factorization, scheduling and independent verification share those clocks.
The later all-slot algebraic inventory is intake evidence, not permission
to run expensive later-member synthesis before the slot-zero gate.

Use at most six named recipe configurations and twelve lane/seed-expanded
pilot proposals. Freeze their order and seeds 0/1 if stochastic. Within a
proposal, cap 256 candidate schedules, beam eight, 32 kernel moves per
candidate, 65,536 internal nodes and 250,000 emitted events; the clock and
memory caps may stop earlier. Each failed/duplicate proposal consumes its
attempt and retained-output budget. Kill descendants on timeout.

The new receipt schema records the experiment baseline and source closure,
old scientific input identity, witness/certificate hashes, grammar/model,
exact budget proof applicability, every attempted candidate and terminal
reason. Preserve original and completed lanes separately. Advance only
from an original-lane complete slot-zero candidate with necessary budget
headroom; a completed-only success is reported separately.

Native capability calibration is a separately registered small stage
(one worker, 4 GiB, 120 seconds). Complete native candidate work occurs
only after its portable economic gate, with 4 GiB, 600 seconds per member
covering both directions and 3,600 seconds total. No automatic larger run,
new salt or changed scientific contract follows a limit.

## 8. Proposed owners and delivery

| Surface | Responsibility |
| --- | --- |
| `endpoint_cache.py` | Retain historical emitter/checks unchanged; reuse support and predicate primitives |
| New `endpoint_normal_form.py` | Target-free shear search, care-set maps, inverse and canonical-pair certificates |
| Existing `quadratic_compiler.py` | Exact parity factorization and restored-anchor emission |
| New `endpoint_orientation.py` | Certified OR/quadratic labels, owned flags and composed cleanup |
| New `endpoint_erasure.py` | Selective measurement phase/reader lifetimes and complete lowering, only if gate passes |
| New `tools/chem_angle_endpoint_budget.py` | Separate registration, bounded orchestration, controls and truthful closeout |
| Existing composition/attribution/qualification owners | Full member/family, source sidecars and downstream gates |

Do not route adaptive opcodes through a permissive version of the old
Boolean GateTape or repayment checker. Add a scoped representation and
verifier with explicit measurement outcomes, guards and phase semantics.
Synchronize the operations plugin catalog only if a supported public
command is introduced.

Commit the contract/certificate integration first, then the bounded static
pilot, then any justified selective-erasure/native continuation. Each
checkpoint receives a focused PR and exact validation. Merge only through
the authorized normal workflow; after an accepted merge create a fresh
continuation branch. A correct negative experiment is mergeable research
work, but never a certified submission.

## 9. Circuit and author acknowledgments

Carry the existing source catalog and SHA-bound per-circuit sidecars.
Credit Craig Gidney, *Halving the cost of quantum addition*, for the
temporary-AND construction and retain its Cody Jones lineage, *Novel
constructions for the fault-tolerant Toffoli gate*. Credit Dominic W.
Berry, Craig Gidney, Mario Motta, Jarrod R. McClean and Ryan Babbush for
QROAM/unlookup when adapted; Danial Motlagh and Matthew Pocrnic remain
comparison authors unless SelectCopy is actually implemented.

The new five-bit/word-classifier witnesses and endpoint-coordinate search
are project-specific adaptations and research results. Do not attribute
their ANGLE performance to those authors or imply endorsement. If XAG or
external synthesis is actually reused, include the appropriate Meuli and
collaborators/tool references already cataloged, with exact roles and pins.
Preserve all applicable source notices and the existing vendoring policy.

Every report, README addition, new compiler module and PR includes readable
author/circuit credit. Every retained candidate binds circuit bytes to
source IDs, full catalog, project revision, adaptation and dependency hashes.
Missing credit is an acceptance failure even for a negative closeout.
