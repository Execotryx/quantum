# Quantum compilation experiments

A Python toolchain for reproducible quantum-circuit compilation experiments,
independent mathematical checks, and local verification against pinned evaluators.

## Licensing and third-party sources

qcompile is licensed under Apache 2.0. See the [license](LICENSE), the
[attribution notice](NOTICE), and the [third-party source policy](third_party/).

### Open circuit credits

The baseline circuits and verifier come from **Google Quantum AI**. Their
published source identities are recorded separately from project-built
artifacts. [Reference source and hashes](contracts/sources.lock.json)

- **Agniv Banerjee (SomeJoint)** and the credited contributors supplied
  the 897-qubit streamed DQI decoder banked as D4. **mrmeows / team
  selenium** supplied the Q880 DQI candidate built and priced as D5.
  Their notices credit the upstream work of Ahmed Berat Özer, Alex Chilton,
  Dmitrii Gluzdov, ViberTeam, manwithacat, and Phuc Thai.
  [D4 source and credits](third_party/dqi-d4/SOURCE.json) ·
  [D5 source and credits](third_party/dqi-d5/SOURCE.json)
- **Syed Asad Ali** and collaborators supplied the v12 DQI, inverse-square-root,
  and chemistry generators used in the independently rebuilt hybrid. The
  DQI early-tail and padding-exchange work derives from his decoder.
  [DQI notice](third_party/dqi-syed-v12/NOTICE) ·
  [Inverse-square-root notice](third_party/invsqrt-syed-v12/NOTICE) ·
  [Chemistry notice](third_party/dfthcsos-syed-v12/NOTICE)
- **Tony Li and Areeb Ali (Entangled Team)** and **team ThemBones** supplied
  the source-built public portfolio used as an arithmetic and stage control.
  The inverse-square-root build incorporates divider and carry work credited
  to **Geremie Yeo** and **jackvd**. We reproduced all 18 published members
  twice from the v2 source package.
  [Published generators](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2) ·
  [Build hashes](docs/evidence/aggregate34-20261126/tonylica-builds.json)
- **goodpjw2008** assembled the **33.20483975** cloud comparison and supplied
  its chemistry loader work and DQI zero-test changes. The comparison retains
  the Entangled Team DQI lineage and **prvsiyan**'s 37-qubit inverse-square-root
  circuit. [Published comparison and credits](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-25226?scriptVersionId=374137004) ·
  [Inverse-square-root origin](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) ·
  [Archive and member hashes](docs/evidence/aggregate34-20261126/public-cloud-registration.json)
- **Nasir Ali** supplied the rank-42 GF(4096) multiplication tensor used in
  DQI development. [Tensor generator and license](third_party/dqi-scheme42/SOURCE.json)

The source screens credit **manwithacat** for the circuit catalog and its
salt-check records. The shortlist names each candidate's original publisher,
including **Atakan Aldemir**, **Ertuğrul Özer**, **Matt Liston**, and
**Acceleratorer / Accelra** with their upstream generators. Earlier source
reviews retain the full credit chains for output-only inverse-square-root
and chemistry candidates. [Current shortlist](docs/aggregate-above-36-open-circuit-shortlist-26-11-2026-22-34-04.md) ·
[Earlier inverse-square-root credits](docs/evidence/vendored-invsqrt/admission.md) ·
[Earlier chemistry credits](docs/vendored-c40-admission-14-11-2026-22-27-00.md)

## Current state

The independently rebuilt hybrid archive scored **26.78302388** in full cloud
verification and **26.78303192** on a distinct confirmation salt. Its repaired
DQI decoder reduced pooled cost by **9.72%** against banked D4.
[Cloud results and rebuild report](docs/d4-aggregate-independent-rebuild-26-11-2026-02-03-16.md)

The public comparison archive scored **33.20483975** in a full cloud run,
**23.98% above** the certified project's metric score. Its inverse-square-root,
DQI and chemistry costs fell by **24.00%**, **17.80%** and **16.00%**,
respectively. The above-34 release gate still requires a candidate that exceeds
34 on both full verification and independent confirmation.
[Cloud comparison](docs/above-34-cloud-reference-comparison-26-11-2026-06-31-00.md)
[Implementation and development evidence](docs/aggregate-above-34-implementation-26-11-2026-05-40-22.md)

The above-36 work now has a strict two-run certificate gate and measured
component screens. The tested fixed-dictionary and variable-basis chemistry
fits exceeded the accuracy limit. The source inverse-square-root carry rewrite
kept its 39-qubit width and nearly identical charged cost. The exact DQI trace
identified three stages that account for about 87% of executed Toffolis.
[Above-36 implementation and results](docs/aggregate-above-36-implementation-26-11-2026-07-19-40.md)
[Variable-basis chemistry results](docs/aggregate-above-36-chemistry-pilots-26-11-2026-07-29-00.md)

The DQI phase-scan primitive now uses **12 fewer qubits** at the same
charged gate count. A separate supplied-residue scan used **887 qubits**
and **45,045 Toffoli-like gates**. A native stage that prepares, phases,
and uncomputes the residue used **91,569 Toffoli-like gates** across all
4,095 positions. It still needs a compact layout and a coherent source
for the derivative reciprocal before full-decoder pricing.
[Native DQI scan comparison](docs/aggregate-above-36-dqi-residue-scan-26-11-2026-07-46-21.md)
[Native quotient and phase composition](docs/aggregate-above-36-dqi-quotient-26-11-2026-08-00-34.md)

The fixed-chart two-bank degree-35 circuit now prepares, phases, and
uncomputes the residue across all 4,095 positions at **879 qubits** and
**197,937 Toffoli-like gates**. The forward and inverse transform charges
each fell from **153,768** to **76,446**. A complete decoder still needs
locator construction and runtime chart routing.
[Two-bank scan and gate comparison](docs/aggregate-above-36-dqi-series-scan-26-11-2026-08-26-30.md)

The in-place evaluator now takes **12,228 charged gates per direction**,
down from **36,114**. The degree-35 stage from a supplied locator and
syndrome prefix through phase and restoration uses **879 qubits** and
**222,393 charged gates**.
[Evaluator comparison and native restoration](docs/aggregate-above-36-dqi-evaluator-26-11-2026-08-35-31.md)

A regular-chart locator circuit passed reduced native tests from raw
syndrome through phase and restoration. Transposed polynomial products cut
the first degree-35 reciprocal from **83,394** to **36,354 charged gates**
and reduced the supplied-locator syndrome stage to **215,505 gates** at
**879 qubits**. The first three reciprocal steps and their inverses still
exceed the full decoder's allocation when combined with the phase stage.
[Locator baseline](docs/aggregate-above-36-dqi-locator-fraction-26-11-2026-08-46-31.md)
· [Transposed product results](docs/aggregate-above-36-dqi-middle-product-26-11-2026-16-47-11.md)

The version-220 catalog's best existing mix projects **33.22945** using the
48-draw DQI estimate, or **33.25742** under its optimistic zero-failure price.
Tony Li's source-rebuilt DQI is the selected development control. Keeping
the catalog's inverse-square-root and chemistry costs would require a DQI
cost below **240.49B** to exceed 36.
[Open circuit shortlist and source status](docs/aggregate-above-36-open-circuit-shortlist-26-11-2026-22-34-04.md)

On the regular derivative chart, carrying the Euclidean leading
coefficients through the solve reduced the 4,095-position phase stage
from **194,493** to **179,589 gates** at **879 qubits**. The full decoder
still needs locator construction and routing for exceptional charts.
[Projective derivative action](docs/aggregate-above-36-dqi-projective-forney-26-11-2026-17-10-36.md)

Commuting changes to the Givens order preserved the chemistry geometry
and tied the rank estimate. All 64 eligible adjacent swaps increased
the source-priced loader cost. A separate DQI chart screen found that
reversing the syndrome recovered three high-weight cases and left the
lower-weight routing gap open.
[Chemistry order and DQI chart measurements](docs/aggregate-above-36-chem-order-and-dqi-charts-26-11-2026-20-47-09.md)

Controlled DQI padding now accepts compact locator and evaluator banks
at every degree from zero through 35. Software gate replay confirmed
both directions, and the padded derivative chart was regular on **2,043
of 2,048** sampled inputs. A binary padding schedule reduced the
controlled products per direction from **13,464** to **4,584**. The
emitted phase composition still needs native verification, a locator
producer, and an exceptional-chart route.
[Degree padding and resource bounds](docs/aggregate-above-36-dqi-degree-padding-26-11-2026-20-57-28.md)
· [Binary padding comparison](docs/aggregate-above-36-dqi-binary-padding-26-11-2026-21-04-08.md)

The padded phase stage now accepts a live orientation bit and pays
the original mask phase for either order of the syndrome. Reversal
covered all 26 primary derivative-chart failures in a 6,144-input
classical screen. A coherent chart guard now preserves nonregular
inputs and suppresses their phase. Automatic orientation selection,
fallback decoding, and locator construction remain open.
[Orientation and full-position replay](docs/aggregate-above-36-dqi-orientation-26-11-2026-21-14-38.md)
· [Chart guard measurements](docs/aggregate-above-36-dqi-chart-guard-26-11-2026-21-22-13.md)

The standalone locator-only chart test used **30,396 controlled
products** per call in software replay. Setting and clearing an
orientation decision with this test leaves at most **22,261 gates**
for the locator and reversal in the guarded design.
[Chart-selection budget](docs/aggregate-above-36-dqi-chart-probe-26-11-2026-21-28-00.md)

A blocked locator suffix transform matched 17 sequential reciprocal
steps on 12 degree-35 inputs. With its summary supplied, it used
**35,238 controlled products per direction** at **879 qubits** in
software replay. Prefix generation and the final locator fold remain
outside that measurement.
[Blocked locator suffix](docs/aggregate-above-36-dqi-blocked-suffix-26-11-2026-21-36-16.md)

With the linear quotients supplied, a projective degree-35 fold used
**37,596 controlled products per direction** at **885 qubits** in software
replay. The previous monic fold had a **76,440-product** lower bound per
direction. The new fold retains an explicit leading coefficient. Quotient
generation, normalization for the phase stage, and exceptional routing
remain outside the measurement.
[Projective locator fold](docs/aggregate-above-36-dqi-projective-continuant-26-11-2026-21-45-40.md)

The supplied degree-35 quotient tape now composes with the guarded phase
scan and restores the tape at **888 qubits** in software replay. The full
composition uses **269,259 explicit ANDs** before comparison lowering.
That exceeds the strict **256,016.70-gate** DQI ceiling at the public
companion costs. Raw-syndrome extraction and nonregular-chart recovery
still need to fit the complete portfolio.
[Degree-35 phase handoff](docs/aggregate-above-36-dqi-projective-handoff-26-11-2026-21-53-44.md)

Sharing field inverses across the derivative recursion brings the same
degree-35 composition down to **256,203 explicit ANDs** and **202 equality
calls** at **888 qubits** in software replay. This saves **13,056 ANDs** and
**128 equality calls**. The supplied-tape composition still exceeds the
strict public-companion ceiling before quotient generation and recovery.
[Shared reciprocal measurements](docs/aggregate-above-36-dqi-shared-reciprocals-26-11-2026-22-04-38.md)

Borrowing the quotient constant during interpolation brings the same
degree-35 composition to **253,851 explicit ANDs** at **888 software
qubits**, saving another **2,352**. At the measured public companion costs,
this leaves at most **2,165 gates** before comparison lowering, raw
syndrome extraction, and recovery for nonregular charts.
[Borrowed interpolation and root-scan analysis](docs/aggregate-above-36-dqi-borrowed-remainder-26-11-2026-22-13-28.md)

A raw-suffix handoff now takes a supplied 17-step prefix fraction and
the original 36 untouched moments. It preserves the prefix and uses
**28,302 explicit ANDs per direction** at **879 software qubits**. The
measured handoff and blocked suffix transform together exceed the
current gate allowance for locator construction and cleanup.
[Raw syndrome suffix handoff](docs/aggregate-above-36-dqi-raw-suffix-prefold-26-11-2026-22-24-45.md)

The degree-35 development lane uses the selected open controls and an
inclusive **35-point** portfolio gate. The source-backed companion costs
allow about **274,327.64 mean DQI gates** at 888 qubits and zero failures.
Keeping the inner reciprocal factors live reduced the supplied-tape
phase from **256,285** to **248,941 Toffoli-like gates** at 888 qubits
in native replay. That leaves about **25,387 gates** for raw-syndrome
extraction and recovery with the source-built companions at zero
failures. Both full cloud verifier roles must score at least 35 before
the submission archive is ready. The highest complete cloud comparison
is **33.20483975**.
[Degree-35 controls and acceptance](docs/degree35-inclusive-27-11-2026-00-48-55.md)
· [Native inversion and phase comparison](docs/degree35-subtower-27-11-2026-01-03-01.md)

A blocked extractor now emits the initial quotient pairs and exact
residual from the raw syndrome. At degree 35 the nine-pair block used
**109,428 gates per direction** at **891 qubits**. That is 60% below
the sequential estimate for those nine pairs. Even this smaller block
exceeds the budget before the remaining pairs or exceptional routing.
[Native raw-syndrome extraction](docs/degree35-blocked-extraction-27-11-2026-01-15-15.md)

The full chemistry endpoint screen found no affine replacement for
any of the **3,307** charged loader gates in the public comparison.
All 15 loader binaries rebuilt byte-for-byte and the pinned verifier
reproduced **249.170M** over **78,016** trajectories.
[Chemistry replay and 35-point resource limits](docs/degree35-chemistry-affine-27-11-2026-01-27-18.md)

A full-input replay of Tony Li's 39-qubit inverse-square-root control
bounded the possible margin gain from refitting its existing rotations.
Each of the four smallest rotations failed the removal screen even after
refitting the others within the registered bounds.
[Exact phase-margin certificates](docs/evidence/aggregate36-20261126/invsqrt-fixed-predicate-margin.json)

A 192-interval fixed-point quadratic used at most **68.85%** of the
allowed error across all inverse-square-root inputs. Native slices
priced the three coefficient loads and their cleanup. The measured
layouts point to a streamed implementation that avoids keeping all
coefficients live together.
[Inverse-square-root research and lookup measurements](docs/degree35-invsqrt-source-research-27-11-2026-01-39-29.md)

The fused row-add implementation retained one guard bit per product
and passed the full phase model at **81.60%** worst tolerance use.
Borrowing the carry reduced the best arithmetic-only cost product
by **3.0%**, to **103 qubits and 2,660 Toffolis** for computation and
cleanup. The tested schedule still exceeds the 35-point budget before
loading, normalization, or phase.
[Native rounded products](docs/degree35-invsqrt-rounded-products-27-11-2026-01-47-52.md)
· [Borrowed-carry comparison](docs/degree35-invsqrt-borrowed-carry-27-11-2026-01-57-09.md)

Signed add/subtract rows reduced the best arithmetic-only cost product
by **33.8%**, to **107 qubits and 1,696 Toffolis**. Their one-guard phase
model used at most **80.71%** of the allowed error over all **3,133,452**
inputs. The slice exceeds the complete inverse-square-root budget of
**52,119.68** with the current source-built companions.
[Source research and signed-digit comparison](docs/degree35-invsqrt-signed-digits-27-11-2026-02-13-17.md)

In the 39-qubit source control, twelve matched addition rows already use
the signed add/subtract structure. Re-emitting those rows with borrowed
carries passed one trajectory for every legal input. The complete circuit
used 39 qubits and cost **64,504.29** versus **61,696.30** for the control.
[Source carry census and native comparison](docs/degree35-invsqrt-incumbent-rows-27-11-2026-02-25-56.md)

The nonlinear `q19` loan preserved tracked phase in a matched native
comparison. It frees the original rotation target locally for two extra
Toffolis. Both **39-qubit** circuits passed **6,266,904** local verifier
trajectories. The loan cost **61,774.21** versus **61,696.20** for the
matched-layout control.
[Rotation-loan comparison](docs/degree35-invsqrt-rotation-loan-27-11-2026-02-52-43.md)

The circuit-wide idle-wire screen selected 33 recomputation intervals.
The resulting **39-qubit** circuit passed one local verifier trajectory
per legal input and cost **63,490.33** versus **61,696.25** for its control.
[Recomputation coverage and native comparison](docs/degree35-invsqrt-idle-recompute-27-11-2026-03-10-19.md)

The divider checkpoint at line 5,856 has eight clean wires after 320
Toffoli-like gates. Exact witnesses rule out the tested 8-bit and 13-bit
affine phase corrections, even when the 13-bit model includes a joint
term on the next carry cell's four controls.
[Divider checkpoint phase screen](docs/degree35-invsqrt-checkpoint-phase-27-11-2026-03-16-43.md)

The divider prefix and its original return can be joined with `X q28`.
The joined **39-qubit** circuit passed **6,266,904** exact zero-phase
checks at **627.25** mean Toffoli-like gates. It leaves about **467.07**
charged equivalents for new arithmetic at the incumbent's rotation price.
[Measured checkpoint return](docs/degree35-invsqrt-checkpoint-return-27-11-2026-03-24-19.md)

At the divider checkpoint, a fixed-point model with three coefficients
per root and a 10-bit quadratic term passed all **3,133,452** legal
inputs at **85.14%** worst tolerance use. Reversible emission and
the complete gate cost remain open.
[Joint checkpoint phase model](docs/degree35-invsqrt-checkpoint-joint-27-11-2026-03-35-49.md)

The joint phase also passes with a separately rounded 28-bit numerator
and reciprocal at **90.59%** worst tolerance use. This version uses six
parity-dependent constants and 128 reciprocal entries. Two serialized
reciprocal-only schedules exceeded the complete component budget through
rotation count or lookup gates.
[Coefficient precision and native reciprocal lookup](docs/degree35-invsqrt-checkpoint-precision-27-11-2026-03-48-23.md)

Directly dividing the corrected numerator passes all **3,133,452**
legal inputs in the 28-bit numerical model at **90.37%** worst tolerance
use. The native reciprocal-only divider used **49 qubits**, **1,740**
Toffoli-like gates and **29** fine rotations. Its gate cost alone is
**85,260**, beyond the complete inverse-square-root cutoff of **52,119.68**.
The narrowed divider recurrence passes the full numerical domain, and
both available source row layouts exceed the width or gate allowance.
[Reciprocal research and native measurements](docs/degree35-invsqrt-reciprocal-research-27-11-2026-04-04-28.md)

Google Cloud reproduced the native reciprocal and address-only phase-repair
results on **8,192 fresh trajectories each**. Both circuits restored their
inputs and scratch exactly. The reciprocal cost matched the local result.
[Cloud fixture verification](docs/degree35-invsqrt-cloud-reciprocal-27-11-2026-04-32-29.md)

The joint score-35 screen prices inverse square root at **58,000** and
chemistry at **230M**, leaving **297.777B** for DQI. A Google Cloud screen
tested affine replacements for 731 inverse-square-root value gates. All
35 sample matches failed on the full legal input domain.
[Joint targets](docs/degree35-joint-cost-screen-27-11-2026-04-37-37.md) ·
[Cloud routing screen](docs/degree35-invsqrt-affine-routing-27-11-2026-04-45-02.md)

Cloud chemistry screens rejected all three six-bit tables at fixed weights.
The original seven-bit table compiled into eight ten-word loaders, priced
at **342.497M** from static counts versus the verified **249.132M** control.
[Precision, loader width, and score-35 margin](docs/degree35-chemistry-precision-and-joint-margin-27-11-2026-05-00-22.md)

The cloud screen found **2,400** freely assignable seven-bit Givens words.
All three tested assignments preserved decoded accuracy. The best toggle
reduction was **2.64%**, and the same assignment increased the mixed-rank
proxy from **5,805** to **6,741**.
[Zero-angle loader research](docs/degree35-zero-angle-loader-research-27-11-2026-05-12-36.md)

An exact cloud screen of the 206-gate terminal loader found all **124**
independent products necessary with their truth functions and cache frozen.
[Terminal product-deletion screen](docs/degree35-terminal-loader-deletion-27-11-2026-05-21-26.md)

The cloud DQI return screen found zero compatible pair fusions among
**107,045** Toffolis without an inline condition, including Toffolis inside
classical guard blocks. [Affine transport screen](docs/degree35-dqi-return-fusion-screen-27-11-2026-05-32-47.md)
Two follow-up cloud screens found no deletable CCXs in the tested
single-wire and measured-bank models, even with free phase repairs in
the bank model. [Measurement screens and score budget](docs/degree35-dqi-return-measurements-27-11-2026-14-49-29.md)
The published Berlekamp–Massey alternative exceeds the width and gate
budgets at its reported layout. [Decoder research comparison](docs/degree35-dqi-berlekamp-massey-research-27-11-2026-05-37-57.md)

The v222 chemistry assembly credits Дворкин Евгений Владимирович,
goodpjw2008, and maoxin123. Its published component cost projects a full
score of **33.20823** with the prior measured companions. Exact cloud
arithmetic caps the normalization savings from channel rotations at about
**16,794** in chemistry cost at its current layout.
[Chemistry comparison and bound](docs/degree35-chemistry-gram-bound-27-11-2026-15-00-55.md)

The cloud resource screen identifies a 416-gate PREPARE step at 95 basis
rows per chemistry group. The fixed-dictionary pruning trial reached
**0.72864 Ha** there against the **0.020 Ha** two-body limit.
[Shape budgets and decoded results](docs/degree35-chemistry-shape-resource-27-11-2026-15-12-36.md)

The latest public component comparison projects **33.28695**. The best
complete cloud comparison remains **33.20483975**.
[Component costs, attribution, and score-35 limits](docs/degree35-v227-resource-comparison-30-11-2026-03-52-03.md)

The v222 95-row screen found pair-compatible omissions in all nine
groups. Its combined relaxed search reached the accuracy limit after
50 of the required 288 omissions.
[Cloud clique and complete-target checks](docs/degree35-chemistry-clique-screen-30-11-2026-03-52-03.md)

The weighted joint cloud bound rules out deleting rows to reach the
105-row, 10-bit address layout in either frozen dictionary at working
precision. That layout needs changed projectors.
[Weighted residual bounds and loader budget](docs/degree35-chemistry-ten-bit-address-bound-30-11-2026-04-09-04.md)

The score-35 development run reproduced the saved inverse-square-root
checkpoint model on all 3,133,452 legal inputs. Its worst tolerance use
remains **85.14%**. The 126-row chemistry merge raised the two-body
residual from **0.02000 Ha** to **0.05288 Ha**. Even an unrestricted
coefficient fit on that exact table has a **0.02107 Ha** relaxed residual,
so the table did not qualify for loader compilation. The best complete
cloud comparison remains **33.20483975**.
[Cloud results and follow-up research](docs/degree35-plan-foundations-30-11-2026-04-28-50.md)

The follow-up OpenSpec run passed the full-domain numerical checkpoint
screen with a five-bit curvature split. The Q28 version used **86.87%**
of phase tolerance at worst. The fixed fine-rotation lower bound is
**22 sites**. Native cost and paired archive certification remain open.
[OpenSpec implementation and cloud evidence](docs/score35-openspec-implementation-30-11-2026-13-37-46.md)

The in-place checkpoint curvature word passes native forward and inverse
fixtures at **41 qubits** and **319 round-trip Toffoli-like gates**.
Removing intermediate rounding lowered the numerical model's worst
tolerance use from **86.87%** to **83.90%**. Rounding the combined phase
once at bit 28 passes at **94.08%** and leaves **182.35 charged
equivalents** for the remaining phase correction at the 56,000 target.
[Native arithmetic and phase budget](docs/score35-checkpoint-curvature-30-11-2026-15-04-05.md)

The six-bit split reduces the curvature stage from **41 to 39 qubits**
at **324 round-trip Toffoli-like gates**, up from 319. The adjusted
bit-28 phase model passes every legal input at **94.9954%** worst-case
tolerance use. At the 56,000 target the estimated budget for the
remaining phase correction increases to **245.51 charged equivalents**.
[Fourteen-bit curvature evidence](docs/score35-fourteen-bit-curvature-01-12-2026-02-51-00.md)

For the 39-qubit candidate, an ordinary unary coefficient load needs
**254 gates** against **245.51 equivalents** for the complete remaining
correction. Separate exact phasing also exceeds its allowance once
coefficient and product registers are included.
[Checkpoint lookup and phase budget](docs/score35-checkpoint-lookup-budget-01-12-2026-03-03-00.md)

Factoring the checkpoint phase through a common slope reduces the
encoded coefficient table from **61 to 41 bits per row**. A six-bit
curvature correction passes the full legal domain at **94.7815%**
worst-case tolerance use. Native integration remains open.
[Common-slope phase and cloud replay](docs/score35-common-slope-phase-01-12-2026-03-11-45.md)

The fixed-shape chemistry screen reproduced v227 on Google Cloud.
Refitting its unchanged 127-row two-body dictionary passed the decoded
limits and raised effective normalization by **2.05%**. Each of the
three moved dictionaries exceeded both decoded residual limits. The
best complete cloud comparison remains **33.20483975**.
[Fixed-shape optimizer and cloud comparison](docs/degree35-chemistry-fixed-shape-01-12-2026-03-24-12.md)

The follow-up seven-bit lattice search found four exact two-body word
edits that passed the decoded limits. The better cost projection
was **249.069M**, compared with **249.036M** for v227 at the same
width and gate count. The changed table still needs a native loader
saving to improve the complete score.
[Lattice search and cloud receipt](docs/degree35-chemistry-angle-lattice-01-12-2026-03-36-43.md)

For the residual-only coefficient refit, independent identity offsets
leave a working-precision gap floor of **4.04230**, above the **3.916**
target. At the incumbent width and gate charge the refit's projected
chemistry cost is at least **252.38M**, compared with **249.04M** for
v227. The best complete cloud comparison remains **33.20483975**.
[Independent-offset search and cost floor](docs/degree35-chemistry-independent-offsets-07-12-2026-05-39-59.md)

The exact v227 three-anchor DQI member reconciled against unsplit
execution on both 256-shot development panels. At 900 qubits it
executed **316,085.73** and **316,121.19** charged gates per shot,
about **16 fewer** than the earlier Tony Li circuit on matched draws.
Decoder return was the largest measured interval. The current score-35
development budget requires about **12,479 fewer gates per shot** at
that width and the conditional companion targets.
[v227 DQI stage profile and cost budget](docs/degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

The exact v227 decoder return has zero compatible affine fusions
within the screened intervals. Its measured-bank screen found an
optimistic ceiling of **294** removable CCXs when phase and
classical repairs are free. The companion-dependent development
budget needs about **12,479 fewer gates per shot** at Q900.
[Return screen and root-scan research](docs/degree35-dqi-v227-return-screen-07-12-2026-05-59-30.md)

The v227 fixed-outcome wire-state witness reached affine rank **898**
at field 3 on 1,024 validated weight-35 inputs. That rules out a fixed
affine representation at Q882 or Q888 at those cuts. Even a reduction
to Q898 would leave about **11,125 charged gates per shot** to save
under the conditional development budget.
[DQI width witness](docs/degree35-dqi-v227-width-witness-10-12-2026-04-09-15.md)

The runtime-mask analysis bounds even adaptive syndrome-linear
corrections to **153 matched positions** outside a tail of at most
**2⁻⁶⁴**. In the published 23-gate point body this caps gross savings
at **3,519 gates**. All 4,095 nonzero masks retained bilinear rank 12.
The exact v227 root-phase interval had zero adjacent affine fusions
and zero relaxed measured-bank candidates.
[Mask bound and exact cloud replay](docs/degree35-dqi-runtime-mask-bound-10-12-2026-04-27-36.md)

The proposed 45-gate field multiplier would add **15,357** charged
gates per shot to banked D4, which already uses 42 gates per product.
The exact public v227 decoder's direct multiply-accumulate windows
also cap at **42** CCXs, giving a 42-gate transplant zero potential
savings in that scope. Google Cloud reproduced the bound.
[Field multiplication research and credits](docs/degree35-dqi-field-substitution-10-12-2026-05-55-00.md)
· [Native DQI screen](docs/degree35-native-arithmetic-screens-10-12-2026-06-22-00.md#direct-field-products-in-the-public-v227-dqi-decoder)

**Ertuğrul Özer**'s Q36 inverse-square-root circuit and **Márcio Santos**'s
retuned version differ at 29 angles with identical arithmetic. The
eighth-turn phase-band proof requires at least **22** unconditional
fine rotations. **Syed Asad Ali**'s exact guard counter gives an
optimistic cost floor of **56,855.72** for that schedule, above the
**56,000** development allocation. The fixed-outcome width replay
also found affine rank 36 at multiple cuts.
[Phase bound, cloud receipt and credits](docs/degree35-companion-resource-gates-10-12-2026-06-42-00.md#q36-stage-profile-and-phase-band)

The public v245 chemistry family passed all **78,016** cloud verifier
trajectories and lowered cost from **249.04M** to **244.22M** at 405
qubits. Credits go to **Ertuğrul Özer** for the factorization and
**maoxin123** for the 15 ANGLE loaders, with **奶龙 (dennis6886)**,
**goodpjw2008**, and **Ertuğrul Özer** in the loader lineage. The v245
component prices project to **33.59920**. The best complete cloud
comparison remains **33.20483975**.
[v245 cloud replay, credits, and budget](docs/degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

Freezing v245's angle table and compressing its channel count to 35
opens a modeled cost floor of **228.783M**. The registered cloud refit
reached **0.04206568 Ha** two-body residual against the **0.020 Ha**
accuracy limit. The checkpoint remains in development evidence.
[v245 channel-compression screen](docs/degree35-v245-channel-compression-10-12-2026-05-59-00.md)

At 111 rows per group the v245 PREPARE model permits **3,066** ANGLE
gates per pass at the 230M allocation. The cloud-reproduced frozen
dictionary bound is **0.02330 Ha**, above the **0.020 Ha** accuracy
limit. The first movable fit reached **0.06695 Ha** in both environments.
Its seven-bit projector span still has a working-precision floor of
**0.08104 Ha**, so this checkpoint misses the loader build gate.
[Companion budgets and omission evidence](docs/degree35-companion-resource-gates-10-12-2026-06-42-00.md#v245-chemistry-rows-and-resource-steps)

Two seven-bit B111 searches lowered their unrestricted span floors to
**0.04195 Ha** and **0.07106 Ha**. Cloud Shell reproduced both word tables
exactly. With physical group assignments enforced, their working-precision
floors were **0.08279 Ha** and **0.08219 Ha**, above the **0.020 Ha** limit.
The best fixed-word B126 refit reached **0.02976 Ha**. A full local verifier
run of the ThemBones-derived J6 loader family passed all **78,016**
trajectories and priced at **274.54M**, compared with the v245 J5 control
at **244.22M**. Rithvik Redrouthu’s Q37 inverse-square-root source replay
passed **1,048,576** development trajectories and modeled **60,955.33**
against the **56,000** allocation. The separate `alexon` Q51 circuit failed
all **64** phase checks in the local panel. The best complete cloud
comparison remains **33.20483975**.
[Projector screens, source credits, and receipts](docs/degree35-quantized-projectors-10-12-2026-07-06-00.md)

With the current inverse-square-root and chemistry prices, a score of 35
requires DQI at or below **270.514B**. Jack Van Dyke’s reported Q899 two-wave
decoder cost **301.529B** in an external check. The v246 catalog refresh also
found no documented source within the required budget.
[Public source refresh and price calculation](docs/degree35-public-source-refresh-10-12-2026-07-13-00.md)

The Q36 replay excluded deleting any of its **33** existing fine rotations
with the current value schedule. Cloud Shell reproduced the exact witnesses.
For the v245 ANGLE family, the separated four-word lookup requires at least
**3,059** gates per pass against its **2,954** allowance. The tested paired
four-word compiler emitted **4,472** per pass before native phase verification.
[Rotation and ANGLE resource bounds](docs/degree35-phase-and-angle-resource-bounds-10-12-2026-07-33-00.md)

The score-35 v2 registration derives the current limits from hashed receipts.
The **33.59920** public projection needs an **11.53%** lower cost product.
Using Tony Li's twice-rebuilt DQI projects **33.59861** with the measured v245
chemistry and public Q36 price. Its 96-draw expected DQI cost is **305.794B**,
compared with a **270.514B** allowance at those companion prices.
[Reproducible frontier and endpoint screens](docs/degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)

A full-domain Q36 wire-recovery screen found a one-product decoder for
`q22` in the prefix and two-product decoders for `q18` and `q19` individually
at the last rotation. No single wire can be omitted at both cuts using a
quadratic decoder. Cloud Shell reproduced both receipts. A separate v245
chemistry product-sharing strategy has a **3,867** gate floor per pass against
the shipped **3,223**.
[Nonlinear recovery and alternate component screens](docs/degree35-nonlinear-cut-and-folded-dqi-10-12-2026-08-00-30.md)

The Q36 sign-frame audit found **100** matched add/subtract-style windows
covering **747** mean charged gates. Replacing their positive excess over a
plain-adder proxy could account for only **27** mean gates, below the **85.63**
minimum needed at ideal phase margin. The Q36 member published by
**Ertuğrul Özer** carries work from **maoxin123**, **Elias T.-H. Shieh**,
**goodpjw2008**, and **Aaron Flouro**, including Flouro's return-phase fold.
[Research and native Q36 audit](docs/degree35-q36-creative-review-10-12-2026-08-12-00.md)

The v245 packet-order screen retained the same prepared vectors. The two
priced alternatives raised the affected loader count from the published
**485** gates to **535** and **536**, and slot 14 offered zero deletions in
its frozen product dictionary. The independent Q36 alignment matched the
ThemBones correction sign on all **3,133,452** inputs at both measured
cuts. Its adjacent correction bit still disagrees. The full cloud score
comparison remains **33.20483975**.
[v245 loader and Q36 boundary comparisons](docs/degree35-v245-packet-order-and-q36-alignment-10-12-2026-08-25-20.md)

Independent phase-only rewrites in the guarded Q36 return can remove at
most **64.875** mean gates under a free-repair ceiling. A **35-wire**
bridge crosses two native CCXs via a cubic decoder and adds **2.5**
mean gates for guarded phase repayment. It supplies a tested local
interface. The full circuit cost and portfolio score remain unchanged.
[Return, width and cache evidence](docs/degree35-return-guards-and-width-barriers-10-12-2026-08-42-10.md)

The longer **35-wire** bridge now includes the `q30` measurement and
adds **0.75** mean gates for phase repair, down from **2.5** for the
shorter bridge. After the following `q19` measurement, **2,189**
encoded keys have conflicting omitted values. The full circuit needs
a change of encoding before that measurement.
[Encoded measurement and collision proof](docs/degree35-encoded-measurement-10-12-2026-09-02-47.md)

A one-product encoding of the two measured bits keeps the omitted `q35`
recoverable across both resets on all **3,133,452** legal inputs in the
fixed earlier measurement branch. Neither tested encoding allows a
quadratic readout and cleanup. The guarded phase repayment remains open.
[Two-measurement encoding](docs/degree35-q35-measurement-pair-10-12-2026-09-38-52.md)

The B64 chemistry relaxation reached **0.018875 Ha** in WSL and
Cloud Shell, passing its **0.019 Ha** continuous gate. The shared-projector
seeds missed the accuracy target. An exact quantized split at **127**
projectors per child retains both original decoded residuals and gives
the projector-count continuation a physical starting point.
[B64 fit and exact split](docs/degree35-b64-continuation-10-12-2026-09-16-17.md)

After splitting the channel basis, a constrained 126-projector fit passes
both decoded residual limits at **0.019999990** and **0.019903431 Ha**.
It preserves the original one-body contraction and gap. Cloud Shell
reproduced the fit and the normalization update, which lowers effective
normalization to **47.38744** with both residuals within **0.020 Ha**.
At that normalization the 126-projector
layout would need at most **2,365 ANGLE gates per pass** to meet the
held-companion budget. A 64-projector layout would allow **3,287**,
compared with **3,223** in the verified v245 loader. The 64-projector
price is a projection pending a decoded fit and a native loader.
[Constrained pruning and resource comparison](docs/degree35-b64-constrained-pruning-10-12-2026-09-35-48.md)

Both tested 35-wire encodings retain the two measurement phases, but every
tested cubic repayment fails. A separate 35-wire circuit preserves all
three resets at **42 extra gates**, and a native suffix slice adds **one
mean gate** with `q22` omitted. In chemistry, the best new 125-projector
refit reaches **0.02028692 Ha** two-body error against the **0.020 Ha**
limit. Exact affine address folding leaves at least **285** shared B126
row pairs unmatched, and exact six-bit Givens encoding cannot preserve
the measured projectors. These results narrow the return and loader
designs that can reach the combined budget.
[Guard, loader and constrained refit comparisons](docs/degree35-guard-and-angle-layout-10-12-2026-09-53-57.md)

The connected **35-wire** return spans lines **12,093–12,435** and
preserves phase, mapped outputs and the live measurement bits in the
official Kickmix checks. Its mean charge is **66** versus **14** originally.
With the projected B64 chemistry price, the rebuilt Q37 alternative
needs about **4.24** fewer mean gate equivalents or a further chemistry
saving.
[Integrated return and portfolio price comparison](docs/degree35-integrated-return-and-source-budget-10-12-2026-10-15-14.md)

The Q37 source rebuild now matches the published KMX and KMB exactly in
E-backed WSL and Cloud Shell using **31 hash-matched historical inputs**.
The forward router still needs more than **nine** chart-controlled products
in the tested model, even with access to the unchanged live inputs. The
new B64 projector initializer lowers the two-body residual from **1.549**
to **0.469 Ha** and still exceeds the **0.1 Ha** fitting gate. The best
complete cloud comparison remains **33.20483975**.
[Source rebuild, router screen, and chemistry comparison](docs/degree35-q37-routing-and-chemistry-shapes-10-12-2026-10-48-18.md)

One pair of Q37 fine rotations can share an angle within the conditional
budget on the full fixed-outcome input domain, given a free Boolean
control. The native affine and tested single-product controls fail to
realize that phase. A separate chemistry representation models **190.364M**
and **212.058M** at two layouts. Both tested initializers exceed **8.7 Ha**
two-body error. The latest public chemistry comparison improves v245 by
**0.0447%**, with its source regeneration still open.
[Phase merge, chemistry representation, and public comparison](docs/degree35-phase-merge-and-orbital-closure-10-12-2026-11-04-53.md)

Eight chemistry address orders preserved decoded accuracy. The selected
order reduced within-bank Hamming distance and increased the cost of the
five matched loader slots from **1,252 to 1,325** charged gates. Every
within-group reorder that keeps all indexed cheap output forms pointwise
fixed reduces to the original order. A **9,408-input** Q37 witness also
excludes the tested streamed phase merge after allowing six rotations to
be retuned together.
[Address-order and phase-retuning replays](docs/degree35-address-order-and-phase-retuning-10-12-2026-11-19-55.md)

Padding the paired chemistry groups from 126 to 128 projectors preserves
both decoded residuals and the effective normalization. The padded address
fold uses **16** charged gates per round trip, down from **100**. At the
held companion prices and 15 words per loader, it leaves **1,223** gates
per pass for writing the words and cleaning up. The full ANGLE family
still needs a width-valid synthesis. The best complete cloud comparison
remains **33.20483975**.
[Paired chemistry, padding, and loader bounds](docs/degree35-paired-chemistry-routing-10-12-2026-11-59-19.md)

An affine address change makes the padded loader's **1,228** reachable
addresses contiguous and keeps the routing charge at **16** gates. The
five-bit direct compiler needs **3,806** mixed gates even with extra
workspace. The width-limited six-bit probe emits **2,515** gates in its
first slot alone. Both miss the **1,303**-gate budget for a full pass.
[Compact address layout and streamed lookup results](docs/degree35-compact-angle-cache-10-12-2026-12-26-47.md)

The B128 ANGLE reference passed **152,320 address-shots** with five
125-qubit members. Its measured chemistry cost was **722.967M**. Completing
the nine shared zero-weight rows preserved the official decoded metrics and
reduced the scoped six-cache loader bound to **1,300 gates per pass**. The
measured companion costs allow **1,250**, leaving that model 50 gates per
pass above budget. [ANGLE implementation and evidence](docs/angle-research/angle-openspec-implementation-10-12-2026-14-58-30.md)

The post-implementation review has a new [ANGLE implementation plan and Codex
handoff](docs/angle-research/post-review-implementation-plan-10-12-2026.md).
It covers semantic evidence repairs, factor-aware recovery and common wire maps,
the selected 560-charge encoding, explicit eight-cache ownership, and complete
native/portfolio gates. The [OpenSpec change](openspec/changes/implement-angle-post-review-findings/proposal.md)
keeps conditional lower bounds separate from emitted candidates; its tasks are
open. The [final report and audit inputs](docs/evidence/angle-post-review-20261210/README.md)
are retained for implementation.

[Research index and branch audit](docs/research-and-branch-audit-26-11-2026-03-03-28.md)

The v8.0 archive scored **2.6228156034** in both the full metric and fresh
confirmation on Google Cloud. The routed decoder lowered DQI cost by **71.11%**
from v6. [v8.0 verification and release record](docs/v8.0-release-15-11-2026-15-01-00.md)

Agniv Banerjee (SomeJoint) and the credited contributors' Apache-2.0
897-qubit decoder passed the registered pooled pricing screen and was banked as
`dqi-v8`. Its pooled DQI cost was **416,454,072,253.15**.
[Decoder comparison and credits](docs/dqi-public-pricing-15-11-2026-15-01-00.md)
The multiplier audit found that D4 already uses 42 Toffolis per full-field
product. [Multiplier audit](docs/dqi-multiplier-audit-15-11-2026-15-21-00.md)

The public inverse-square-root screen retained the confirmed v6 circuit.
[Source admission findings](docs/invsqrt-public-admission-15-11-2026-15-06-00.md)

The v6 hybrid passed all three benchmarks on a fresh archive extraction
in Google Cloud. Its aggregate score was **1.7339568375**, up **4.70%**
from v5. Inverse-square-root cost fell **12.86%** to **411,586.92**.
The retained DQI and chemistry costs reproduced exactly.
[v6 paired cloud verification](docs/v6-paired-cloud-09-11-2026-01-25-00.md)

The fully verified v5 hybrid scored **1.6561824298**, up **2.55%** from
v4. Trimming known zero bits reduced inverse square root to **150 qubits**
and **2,908 Toffoli-like gates**. Its verified cost was **472,336.92**,
**7.29% below v4**. The full local verifier and fresh confirmation each
passed **200,540,928** trajectories. A third independent archive build
passed the cloud metric on a fresh extraction and reproduced the DQI
and chemistry costs. [v5 paired verification](docs/evidence/invsqrt-trimmed-paired-20261108/comparison.json)
[Submission handoff](docs/v5-submission-handoff-08-11-2026-17-06-56.md)

The v4 hybrid scored **1.6149243284**, up **2.51%** from v3. Its 28/20/14
lattice refinement lowered inverse-square-root cost from 548,860.92
to **509,471.48** and width from 159 to **155 qubits**.
[v4 paired verification](docs/evidence/invsqrt-roadmap-archive-20261108/comparison.json)

### Next-round cloud comparison

| Experiment | Control cost | Candidate cost | Cloud result |
|---|---:|---:|---|
| v6 inverse square root | 472,336.92 | 411,586.92 | **12.86% lower** in the full cloud verifier. Width stayed at 150 qubits and Toffoli-like gates fell from 2,908 to 2,503. |
| Routed DQI, `(63, 4)` | 43.385 billion | 11.807 billion | **72.79% lower** on 2,560 matched trajectories with zero observed errors. |
| Routed DQI, `(127, 12)` | 357.434 billion | 88.971 billion | **75.11% lower** on 2,560 matched trajectories with zero observed errors. |
| Routed DQI, `(4095, 70)` | 101.381 trillion | 29.293 trillion | **71.11% lower** on 2,560 matched trajectories with zero observed errors. |

The v6 screen built each circuit twice, checked all 3,133,452 inputs
against the phase model, and passed 31,232 native trajectories per circuit.
The frozen v6 circuit passed all **200,540,928** trajectories in each of
the full-strength and fresh confirmation runs. Both reproduced the
screened cost and **66.77%** worst-case phase tolerance use. Paired archive
verification reproduced the same component cost and coverage.
[v6 cloud confirmation](docs/v6-confirmation-cloud-09-11-2026-00-37-00.md)

The full-size DQI sampling campaign selected **history depth 2**. Four of
10,000,000 shots needed more than two retained discrepancies, and none
needed more than three. The routed circuit used **1,942 qubits**, up from
1,893 in the control. The table uses development costs at 2,560 shots.

The same routed DQI circuit passed five pricing runs, full verification,
and fresh confirmation with **zero errors in each 102,400-shot run**.
Its full verifier cost was **7.062 trillion**, **71.11% lower** than the
retained DQI cost of 24.439 trillion. Conservative pricing was **7.122
trillion**, below the **12.220-trillion** promotion gate. The routed
decoder has component verification. The v6 archive used the retained
decoder. The later v8.0 archive verified the routed decoder in the complete
three-task metric.
[DQI depth decision](docs/dqi-depth-cloud-08-11-2026-23-50-00.md)
[Full-size DQI comparison](docs/dqi-full-matched-cloud-09-11-2026-01-29-00.md)
[Full-strength DQI verification](docs/dqi-full-strength-cloud-09-11-2026-02-17-00.md)

Chemistry's pinned reference yielded an
initial S2 offset bound of **11.5** and a penalty of **1.0**. Its compressed
fit must pass the residual gates before the loader projection can compare
candidate costs. Lane A completed all 400 sweeps, and its lowest sweep
residual was **41.57 mHa**. The VM cutoff interrupted the subsequent
polish before it wrote a terminal result.

The cloud suite passed **766 tests**, and four additional frozen-round
checks passed. Subsequent native lookup fixtures exercised all 512
addresses, including randomized measurement phase repair and a dropped-CX
mutation. The batched DQI sampler reproduced two complete scalar chunks
before starting its own full-depth registration. Six reduced DQI tests
covered every error weight at both reduced sizes and detected deliberate
branch, tag, history, and mask defects.
[Cloud validation](docs/cloud-review-validation-08-11-2026-21-50-18.md) ·
[Depth sampler comparison](docs/dqi-batched-depth-sampling-08-11-2026-22-36-00.md)

### v3 comparison

The fully verified v3 hybrid scored **1.5753293577**, up **14.32%** from
v2. Two independent builds and the Google Cloud rebuild produced the
same archive. The pinned evaluator passed all three benchmarks on a
fresh extraction.

| Component | v2 cost | v3 cost | Result |
|---|---:|---:|---|
| Inverse square root | 820,078.95 | **548,860.92** | 33.07% lower cost and 159 qubits, down from 175 |
| DQI | 24,439,466,510,149.91 | 24,439,466,510,149.91 | Retained reference decoder |
| Chemistry | 3,247,752,448.67 | 3,247,752,448.67 | Retained nine banked ANGLE circuits and factorization |

The v3 inverse-square-root circuit combines binary normalization,
measurement unlookup with phase repair, and lower coefficient precision.
Full WSL verification, fresh WSL confirmation, and archive verification
each passed **200,540,928** trajectories on identical circuit bytes.
The worst input used **71.96%** of its phase tolerance.

The full-size cloud DQI development test cut cost by **5.09%** with zero
observed errors in 2,560 matched shots, short of the 2× promotion threshold.
The chemistry pilot ranked 384 layouts. All three compressed fits missed
the 19.5 mHa residual gate.
The [v3 validation report](docs/advance-hybrid-validation-08-11-2026-05-33-43.md)
records the development results, full archive comparison and receipts.

### Roadmap measurements

The v4 circuit passed two full verifier runs on identical frozen bytes.
The inverse-square-root component cost fell **7.18%**.

The full-size DQI profile found that the locator and its reversal account
for **73.69%** of counted gates. The standalone phase scan passed native
checks across all 4,095 positions, and the subtower inverse passed all
4,096 inputs at 102 Toffoli-like gates. Those are primitive results.
The native three-word routed round now computes its branch, updates the
signed counter and reverses cleanly at **983 Toffoli-like gates** per
direction. A separate radius-one decoder passed all 2,560 matched
development cases at `(63, 2)`. The full-size decoder remains in
development. [Routed round](docs/dqi-native-arithmetic-round-08-11-2026-15-42-52.md) ·
[Reduced decoder](docs/dqi-radius-one-composition-08-11-2026-15-37-00.md)

The half-degree Bézout construction matches the independent DQI
reciprocal on reduced exhaustive fixtures and sampled cases at all
weights through 35. A reversible monomial update passed native tests.
Fixed-degree native division now generates two or three quotient digits,
with an adjoint that clears the saved history.
[Native quotient division](docs/dqi-half-eea-division-08-11-2026-16-50-16.md)
General reversible quotient generation and full decoder admission remain
open. [Half-degree reciprocal work](docs/dqi-half-degree-bezout-08-11-2026-16-12-49.md)

The registered chemistry loader ranked all seven legal batches on
the pinned reference factors. Its best development estimate was
**3.2504 billion**, 0.081% above the existing verified chemistry cost.
Two builds reproduced the winning family and verified all 4,096
binary addresses, including padding.
[Reference loader ranking](docs/chemistry-loader-reference-ranking-08-11-2026-15-48-27.md)

The local I3 fit reached **81.40 mHa** after 1,500 evaluations. A
separately registered restart reached **41.57 mHa** after 5,000 more
evaluations. The continuous gate is **19.0 mHa**. Four pinned shape
profiles and initializer rankings now bind the **24 fit plans**.
[Continuation result](docs/chemistry-i3-continuation-result-08-11-2026-16-19-24.md) ·
[Grid registration](docs/chemistry-fit-grid-08-11-2026-16-16-34.md)
The fixed-basis relaxation adds a separate projection diagnostic.
[Fixed-basis diagnostic](docs/chemistry-fixed-basis-bound-08-11-2026-16-51-28.md)

The direct inverse-square-root cost model matches width and counted
gates on 27 comparable circuit receipts.
[Resource model calibration](docs/invsqrt-costmodel-08-11-2026-16-08-55.md)
The tested compact phase-accumulation design missed its 20% cost gate.
[Compact phase screen](docs/invsqrt-compact-phase-08-11-2026-16-31-25.md)

### Earlier hybrid results

The reference and independent mathematical checks are complete. The certified
comparison archive combines direct inverse-square-root phasing with nine
banked chemistry circuits and the reference DQI circuit. It scored
**1.2861761126**, up from **1.0286345857** for the previous hybrid.

| Benchmark | Locally measured change | Full trajectories in the hybrid |
|---|---:|---:|
| Inverse square root | 51.44% lower cost | 200,540,928 |
| Chemistry | 3.21% lower cost | 254,464 |
| DQI | Identical reference circuit, zero observed errors | 102,400 |

The [original hybrid validation report](docs/banked-chemistry-07-11-2026-01-52-35.md)
records the parent archive and its component results. The
[independent validation audit](docs/step3-completion-02-11-2026-13-20-23.md)
records the primitive and defect-control evidence.

[Direct polynomial phasing](docs/direct-polynomial-invsqrt-07-11-2026-13-43-15.md)
produced a **199-qubit** circuit costing **1,008,498.12**, a **48.85%** reduction
from the hybrid's inverse-square-root component. Full verification and fresh
confirmation each passed **200,540,928** trajectories on identical circuit
bytes. The worst input used **27.29%** of its allowed phase error.

The successor archive keeps the original chemistry and DQI members by hash.
A paired parent replay with the same archive seed matched both retained
costs and isolated a **25.04%** aggregate gain from inverse square root.
Both archives are locally certified. The
[successor archive evidence](docs/direct-hybrid-paired-verification-07-11-2026-14-59-24.md)
links the exact ZIPs, coverage and confirmation lineage.

### v2 hybrid optimization

The fully verified v2 hybrid scored **1.3779715418**, a **7.14%** gain over
the certified comparison archive. Only the inverse-square-root circuit differs
between the archives. The paired run reproduced the retained DQI and chemistry
costs using the same archive seed.

| Lane | Certified control | New result | Evidence |
|---|---:|---:|---|
| Inverse square root | 199 qubits, 1,008,498.12 cost | 175 qubits, 820,078.95 cost | 18.68% lower cost. Full verification, fresh confirmation, and paired archive verification each passed 200,540,928 trajectories on the same circuit bytes. |
| Chemistry | 3,247,752,448.67 cost | 3,240,974,365.97 cost with refit J9 | 0.21% lower in a 15,904-trajectory native screen. J8 was 3.11% higher than the certified control. Both missed the 10% promotion threshold. |
| DQI | Reference decoder | EEA and BM update slices | The native EEA fixture used 110 qubits and 480 Toffoli-like gates. The BM fixture used 158 and 528. The paired 2,560-shot reference control passed with zero errors. |

The [full verification report](docs/next-hybrid-paired-archive-08-11-2026-01-13-24.md)
links the archive hash, complete coverage and matched costs. The
[development report](docs/next-hybrid-validation-08-11-2026-00-04-43.md)
records the 309-test run, the original screens and their promotion decisions.

## Archive operations

Prepare each locally certified archive after structural preflight and
the published evaluator hash check. Review the external score against
the registered band before preparing another archive. Aim to collect
the receipt within 24 hours of certification.

Reserve two daily slots from the planned architecture freeze through
final selection. Select the highest-scoring certified archive and the
highest-scoring remaining archive with exact DQI. Keep the local
certificate and external score receipt separately.

## Install and check

Run from the repository root in Linux or Ubuntu WSL using
[uv](https://docs.astral.sh/uv/). The native backend requires Linux and Python 3.13.
Independent checks also support Python 3.12 on Linux/macOS.

```bash
export UV_PROJECT_ENVIRONMENT=vendor/linux-env
uv sync --frozen --python 3.13
uv run qcompile test --tier unit
uv run qcompile test --tier extended
uv run ruff check src tests
uv run ruff format --check src tests
uv run qcompile contract validate
```

Contract validation returns exit code **0** when the pinned inputs and required
evidence are available. It returns **2** and identifies missing or changed inputs
when provenance checks fail. The extended tier scans all 3,133,452 valid
inverse-square-root inputs as a numerical harness control.

## Implemented components

| Component | Behavior |
|---|---|
| Contracts and assets | Source hashes, per-field provenance, backend inventories, and validation gates |
| Inverse square root | Integer target brackets, circular phase comparison, high-precision checks, and exhaustive margin scans |
| Fixed-point arithmetic | Explicit widths, signedness, rounding, overflow, Horner models, and Newton steps |
| Resource models | Margin-aware rotation pricing, confidence bounds, repetition penalties, and complete modeled costs |
| DQI | Independent finite-field backends, BM/EEA decoder controls, syndrome recovery, and variable-mask parity |
| Chemistry | NPZ preflight, ordered trees, angle reconstruction, XOR batching, residual calculations, and workspace accounting |
| Verification adapters | Pinned native execution, raw diagnostics, actual coverage counters, environment identity, and timeouts |
| Profiling | Preregistered baseline repetitions, stage timings, process-tree memory, planning budgets, and frozen evidence |
| Experiments | Candidate registration, evidence-bound state transitions, bounded experiments, and fresh confirmation history |
| Artifact builds | Deterministic NPZ/ZIP output, safe extraction, independent recipe builds, and local verification certificates |

Mathematical and native checks retain their input assumptions, coverage, and
provenance. The validation tools under `tools/` compare independent calculations
with the pinned evaluators and exercise known-invalid fixtures.

## Configure local inputs

Install the reviewed evaluator notebook, verifier sources, compatible native
backend, and reference artifacts at local paths. Preserve their original bytes
and match the source identities in `contracts/sources.lock.json`. Input files
are kept in ignored local storage.

```bash
uv run qcompile assets pin-backend \
  --metric /absolute/path/to/metric.ipynb \
  --verifiers /absolute/path/to/verifiers \
  --kickmix /absolute/path/to/kickmix \
  --output vendor/backend.json

uv run qcompile baseline verify \
  --artifact-dir /absolute/path/to/reference-artifacts \
  --backend vendor/backend.json --tier full \
  --seed-policy configs/local-seed.json --output runs/baseline-full
```

Native binary compatibility must be established on the target machine. Keep
actual coverage counters and raw verifier results with each run. Full-strength
verification provides the baseline evidence used by later experiment gates.
See [operator formats](docs/operator-formats.md) for configuration and record schemas.

## Experiments and profiling

Baseline profiling uses `qcompile baseline campaign` from a clean committed Linux
checkout, followed by `qcompile baseline freeze`. The campaign preregisters A,A,B
salts, coverage, and resource limits. It retains stage/process-tree measurements
and verifies deterministic evidence archives. The
[campaign guide](docs/baseline-campaign-02-11-2026-01-19-10.md) explains measurement
scope, sampling limits, and archive contents.

A deliberately inaccurate numerical model provides a diagnostic example.

```bash
uv run qcompile experiment run --config configs/invsqrt-initial.json
```

It evaluates a constant model over inputs 1–1024 and records nonpositive margins.
Registrations, failures, environment details, and reports use content-derived run
identities. The completed
[width screen](docs/invsqrt-opportunity-07-11-2026-00-44-21.md) documents the
current inverse-square-root incumbent and its two full-strength runs.

## Candidate verification and reproducible builds

Candidate commands register artifacts, consume evidence for state changes, run
verification, and record preregistered confirmation. The hybrid workflow tracks
confirmation for each optimized benchmark and includes the exact chemistry
factorization and tree in the chemistry record.

```bash
uv run qcompile candidate register --selection /path/to/candidate-selection.json
uv run qcompile candidate status --id CANDIDATE_ID
uv run qcompile candidate verify --id CANDIDATE_ID --tier full \
  --backend vendor/backend.json --seed-policy configs/local-seed.json --output runs/candidate-full
uv run qcompile candidate confirm --id CANDIDATE_ID --tier full \
  --backend vendor/backend.json --protocol /path/to/confirmation.json \
  --seed-policy /path/to/confirmation-seed.json --output runs/candidate-confirmation
uv run qcompile release build --selection /path/to/release-selection.json --output releases/RELEASE_ID
uv run qcompile release verify --release releases/RELEASE_ID --tier full \
  --backend vendor/backend.json --seed-policy configs/local-seed.json \
  --supporting-evidence /path/to/supporting-evidence.json --output runs/release-full
```

The builder runs each pinned recipe in two fresh directories, compares the
resulting archives, and verifies a fresh extraction. Local certification requires
complete coverage, measured cost improvement, and supporting numerical, primitive,
mutation, stability, confirmation, and opportunity evidence.
