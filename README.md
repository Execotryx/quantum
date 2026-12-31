# Quantum compilation experiments

> **Timestamp guide — 2026-12-10.** Linked dates are Git commit times in
> Asia/Almaty (UTC+05:00). Each paragraph starts with its introduction date;
> “updated” marks its latest revision. Moves and paragraph splits retain
> the original date. Entries describe the project state at those commits.

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)**
A Python toolchain for reproducible quantum-circuit compilation experiments,
independent mathematical checks, and local verification against pinned evaluators.

## DQI99 refit release

**Submitted 2026-12-31 14:28:45 +05:00** · [Kaggle submission 60764034](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/submissions) · [Verified receipt](docs/evidence/dqi99-20261231/kaggle-refit.json)

**Public score 33.93633** · Verified 2026-12-31 15:02:00 +05:00

The score clears 33.7 by **0.23633** and improves on the previous upload
by **0.35139**. All 18 members of the Kaggle download match the tested archive.

The release keeps the 900-qubit DQI decoder from submission 60761443, including
both guard repairs and all 428 blocks of 99 products. It replaces the inverse
square root and 15 angle circuits with the [J5 v44 components](https://www.kaggle.com/code/ozertuu/qcc-j5-portfolio-gm-33-824940/output)
and refits the chemistry weights `W` and `H2_I`. The inverse accounts for most
of the measured improvement.

The [paired verification](docs/dqi99-portfolio-31-12-2026-14-04-00.md) estimated
**33.93646** on development and **33.98832** on confirmation, both above 33.7.
The two runs recorded one and zero DQI value errors respectively.
The [release notes](docs/dqi99-refit-submission-31-12-2026-14-32-24.md) cover assembly and attribution.
The [cross-platform test](docs/dqi99-portable-projections-31-12-2026-14-38-18.md) allows rounding differences only in the
hypothetical three-error projections. The threshold comparisons remain exact.

## Five-to-three DQI results at 33.7

**14 December 2026.** Both native 42-product controls passed. Across
29,376 representatives, the new tests exclude every three-layer network.
The [reversible circuit check](docs/dqi-337-14-12-2026-06-12-17.md) also
excludes the prescribed normalized seeds in the clean affine and CCX
model at any depth, including one extra CCX. Other models remain open.

| Verified archive | Development | Confirmation | Both ≥ 33.7 |
|---|---:|---:|---|
| Public Q900 and v259, unchanged | 33.58101574 | 33.63235573 | No |

The [comparison](docs/evidence/dqi-337-20261214/comparison.json) reuses the
original full receipts. No new decoder qualified for paired verification.
The [implementation plan](openspec/changes/qualify-dqi-337/tasks.md) and
[per-case results](docs/dqi-depth3-14-12-2026-06-08-21.md) document the tests.

## Bounded DQI synthesis for 33.8

**13 December 2026.** Both 42-product control formulas passed in both
native layouts. The [bounded study](docs/dqi-bounded-synthesis-13-12-2026-15-38-41.md)
found no 40- or 41-product replacement across 112 cases.
The [case records](docs/evidence/score338-20261213/bounded.json) separate
the mathematical rejections from the restricted searches. The decoder
and archive are unchanged.

The [inverse-pairing rerun](docs/dqi-inverse-feedback-13-12-2026-15-48-17.md)
used the prior contradictions as solver constraints. The same 112 cases
produced 108 new lists and no repeats. All 108 failed exact inverse
pairing. Runtime increased from 48.52 to 97.92 seconds.

The [four-dimensional audit](docs/dqi-four-dimensional-obstruction-13-12-2026-18-03-46.md)
led to two full-field 41-product candidates. The [endpoint study](docs/dqi-orbit41-endpoints-13-12-2026-18-24-31.md)
rules out the first by a determinant identity. The second timed out
after five minutes. The original and seven-point controls passed both
native layouts at 42 CCXs and 36 qubits. Neither search produced a
41-product circuit. The projected one-error score for such a circuit
at full coverage is 33.70447, below 33.8.

The [normalized searches](docs/dqi-normalized41-13-12-2026-18-47-41.md)
excluded all three rank-466 lists in 20.60–22.15 seconds of solver
time each. All 36 allowed cross-bracket matrices give the same
conflict at product 1. The recovered 42-product control reproduced both
native hashes. No 41-product circuit advanced to native testing.
Of the 51 classes from the previous screen, 48 remain unresolved.

The [three-product screen](docs/dqi-triples41-13-12-2026-19-04-17.md)
excluded 26 of those 48 classes, including the earlier five-minute
timeout. Joint synthesis excluded all five highest-ranked survivors
when a fourth product was required. That leaves 17 classes open.
Only the 42-product control reached both native layouts. The archive
and measured scores are unchanged.

The [final 17 searches](docs/dqi-joint17-13-12-2026-19-20-41.md)
excluded 16 classes directly. An independent enumeration excluded all
17, including the one that timed out. That closes the 39-member orbit
with two extra directions for a single layer of mixed binary products.
Other output families and deeper circuits remain open. No 41-product
formula reached native testing.

## v259 portfolio screen for 33.6

**13 December 2026.** Neither combination cleared the required one-error
screen. The [selection record](docs/evidence/v259-336-20261213/selection.json)
stopped the original run before archive freeze or cloud verification.
A [separate follow-up](docs/v259-paired-submission-13-12-2026-03-28-30.md)
verified the fallback archive at 33.58101574 and 33.63235573.

| Components with the original Q36 | Development | Confirmation | Evidence |
|---|---:|---:|---|
| Triple-fusion Q900 and v245 | 33.57490173 | 33.57497245 | [Full metric](docs/evidence/dqi-triple-fusion-20261212/registration.json) |
| Triple-fusion Q900 and v259 | 33.57994040 | 33.58001114 | Prior DQI prices and measured chemistry |
| Public Q900 and v259 | **33.58128238** | **33.58128199** | Larger of two matched DQI means and one modeled error |

The best projection falls 0.01872 points short. [Chemistry](docs/evidence/v259-336-20261213/control.json)
passed all 78,016 trajectories and reduced cost from 244,220,532.92 to
244,110,613.38. [The public decoder](docs/evidence/v259-336-20261213/public.json)
saved 29.86 and 28.49 mean gates per shot against the
[retained decoder](docs/evidence/v259-336-20261213/retained.json). Both reproduced
all four historical failures. The two bounded sign searches timed out and
none of the 640 ANGLE proposals qualified. See the
[implementation, measurements and limitations](docs/v259-screen-13-12-2026-01-29-23.md)
and [OpenSpec checklist](openspec/changes/qualify-v259-portfolio-336/tasks.md).

The [public catalog v259](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/259)
is maintained by James Barlow. This comparison uses
[Márcio Santos's Q36](https://www.kaggle.com/code/mos3santos/quantum-ai-vqcc-33-62344),
[Sargis Khachatryan's refit](https://www.kaggle.com/code/avazaku/gauge-prox-sign-copy-qrom),
[maoxin123's ANGLE loaders](https://www.kaggle.com/code/maoxin123/qcc-33-632-3-220-ccx-chemistry-loader)
and [Vladislav Lavrentev's decoder](https://www.kaggle.com/code/lightningv08/bezout-schur-5-word-qrom).
The retained decoder derives from [Tony Li and Areeb Ali's v2 generator](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2).

## DQI restoration comparison

**[2026-12-12 22:12:57 +05:00](https://github.com/Execotryx/quantum/commit/9e24591daa9e64414c43d096ac50911e641f21a9)**
The [fixed-history decoder](docs/dqi-restoration-12-12-2026-22-10-42.md)
restored values and raw phase on all four archived failures. Measuring
the reciprocal during cleanup saved 307,125 charged gates per shot.
Both versions passed 19,200 local checks each. The [cloud cost screen](docs/dqi-arithmetic-12-12-2026-22-27-38.md)
confirmed 956,846 mandatory gates at 2,721 qubits for the cheaper version,
above the 34,667-gate boundary. The earlier Q900 decoder still has the
best paired comparison here at 33.57490 and 33.57497. Neither arithmetic
search qualified a Q900 replacement. The 33.6 target remains open.

## Q36 carry comparison

**2026-12-12 23:37:34 +05:00** The [four-wire carry experiment](docs/q36-carry-12-12-2026-23-37-34.md)
on Márcio Santos’s retuning of Ertuğrul Özer’s circuit passed both native
panels and the full fixed-outcome replay. Reconstructing the borrowed sign
cost 67 gates against 9.75 saved. The projected scores fell to 33.19982 and
33.19989. The retained portfolio and certification status are unchanged.

## Licensing and third-party sources

**[2026-11-26 02:55:28 +05:00](https://github.com/Execotryx/quantum/commit/b2b4cffdffc460e6e4b4b4aa1b6bc4441b799056)**
qcompile is licensed under Apache 2.0. See the [license](LICENSE), the
[attribution notice](NOTICE), and the [third-party source policy](third_party/).

### Open circuit credits

**[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)**
The baseline circuits and verifier come from **Google Quantum AI**. Their
published source identities are recorded separately from project-built
artifacts. [Reference source and hashes](contracts/sources.lock.json)

- **[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)** **Agniv Banerjee (SomeJoint)** and the credited contributors supplied
  the 897-qubit streamed DQI decoder banked as D4. **mrmeows / team
  selenium** supplied the Q880 DQI candidate built and priced as D5.
  Their notices credit the upstream work of Ahmed Berat Özer, Alex Chilton,
  Dmitrii Gluzdov, ViberTeam, manwithacat, and Phuc Thai.
  [D4 source and credits](third_party/dqi-d4/SOURCE.json) ·
  [D5 source and credits](third_party/dqi-d5/SOURCE.json)
- **[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)** **Syed Asad Ali** and collaborators supplied the v12 DQI, inverse-square-root,
  and chemistry generators used in the independently rebuilt hybrid. The
  DQI early-tail and padding-exchange work derives from his decoder.
  [DQI notice](third_party/dqi-syed-v12/NOTICE) ·
  [Inverse-square-root notice](third_party/invsqrt-syed-v12/NOTICE) ·
  [Chemistry notice](third_party/dfthcsos-syed-v12/NOTICE)
- **[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)** **Tony Li and Areeb Ali (Entangled Team)** and **team ThemBones** supplied
  the source-built public portfolio used as an arithmetic and stage control.
  The inverse-square-root build incorporates divider and carry work credited
  to **Geremie Yeo** and **jackvd**. We reproduced all 18 published members
  twice from the v2 source package.
  [Published generators](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2) ·
  [Build hashes](docs/evidence/aggregate34-20261126/tonylica-builds.json)
- **[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)** **goodpjw2008** assembled the **33.20483975** cloud comparison and supplied
  its chemistry loader work and DQI zero-test changes. The comparison retains
  the Entangled Team DQI lineage and **prvsiyan**'s 37-qubit inverse-square-root
  circuit. [Published comparison and credits](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-25226?scriptVersionId=374137004) ·
  [Inverse-square-root origin](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) ·
  [Archive and member hashes](docs/evidence/aggregate34-20261126/public-cloud-registration.json)
- **[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)** **Nasir Ali** supplied the rank-42 GF(4096) multiplication tensor used in
  DQI development. [Tensor generator and license](third_party/dqi-scheme42/SOURCE.json)

**[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)**
The source screens credit **manwithacat** for the circuit catalog and its
salt-check records. The shortlist names each candidate's original publisher,
including **Atakan Aldemir**, **Ertuğrul Özer**, **Matt Liston**, and
**Acceleratorer / Accelra** with their upstream generators. Earlier source
reviews retain the full credit chains for output-only inverse-square-root
and chemistry candidates. [Current shortlist](docs/aggregate-above-36-open-circuit-shortlist-26-11-2026-22-34-04.md) ·
[Earlier inverse-square-root credits](docs/evidence/vendored-invsqrt/admission.md) ·
[Earlier chemistry credits](docs/vendored-c40-admission-14-11-2026-22-27-00.md)

## Current state

**[2026-11-26 02:55:28 +05:00](https://github.com/Execotryx/quantum/commit/b2b4cffdffc460e6e4b4b4aa1b6bc4441b799056)**
The independently rebuilt hybrid archive scored **26.78302388** in full cloud
verification and **26.78303192** on a distinct confirmation salt. Its repaired
DQI decoder reduced pooled cost by **9.72%** against banked D4.
[Cloud results and rebuild report](docs/d4-aggregate-independent-rebuild-26-11-2026-02-03-16.md)

**[2026-11-26 06:32:58 +05:00](https://github.com/Execotryx/quantum/commit/980b2ce57dd53be5dd159e0c6103bd17f4b8376d)**
The public comparison archive scored **33.20483975** in a full cloud run,
**23.98% above** the certified project's metric score. Its inverse-square-root,
DQI and chemistry costs fell by **24.00%**, **17.80%** and **16.00%**,
respectively. The above-34 release gate still requires a candidate that exceeds
34 on both full verification and independent confirmation.
[Cloud comparison](docs/above-34-cloud-reference-comparison-26-11-2026-06-31-00.md)
[Implementation and development evidence](docs/aggregate-above-34-implementation-26-11-2026-05-40-22.md)

**[2026-11-26 07:23:29 +05:00](https://github.com/Execotryx/quantum/commit/a7fb022fee65384dc19e8c7ccda632f151b69774)** *(updated [2026-11-26 07:29:48 +05:00](https://github.com/Execotryx/quantum/commit/bb4449287cd27d926f874c17d59456bdca388dbe))*
The above-36 work now has a strict two-run certificate gate and measured
component screens. The tested fixed-dictionary and variable-basis chemistry
fits exceeded the accuracy limit. The source inverse-square-root carry rewrite
kept its 39-qubit width and nearly identical charged cost. The exact DQI trace
identified three stages that account for about 87% of executed Toffolis.
[Above-36 implementation and results](docs/aggregate-above-36-implementation-26-11-2026-07-19-40.md)
[Variable-basis chemistry results](docs/aggregate-above-36-chemistry-pilots-26-11-2026-07-29-00.md)

**[2026-11-26 07:47:48 +05:00](https://github.com/Execotryx/quantum/commit/093cb3f9cf7555e82ce489a5d67bb240399346f7)** *(updated [2026-11-26 08:02:44 +05:00](https://github.com/Execotryx/quantum/commit/63afb675442f77e1558c18740d8a5f7388ba1109))*
The DQI phase-scan primitive now uses **12 fewer qubits** at the same
charged gate count. A separate supplied-residue scan used **887 qubits**
and **45,045 Toffoli-like gates**. A native stage that prepares, phases,
and uncomputes the residue used **91,569 Toffoli-like gates** across all
4,095 positions. It still needs a compact layout and a coherent source
for the derivative reciprocal before full-decoder pricing.
[Native DQI scan comparison](docs/aggregate-above-36-dqi-residue-scan-26-11-2026-07-46-21.md)
[Native quotient and phase composition](docs/aggregate-above-36-dqi-quotient-26-11-2026-08-00-34.md)

**[2026-11-26 08:20:37 +05:00](https://github.com/Execotryx/quantum/commit/24fc031f2321b713ee72cfb4aa7d90f1edbf081a)** *(updated [2026-11-26 08:37:59 +05:00](https://github.com/Execotryx/quantum/commit/bb68a3ac058ed38e45b225bfd79bf9e9322fb849))*
The fixed-chart two-bank degree-35 circuit now prepares, phases, and
uncomputes the residue across all 4,095 positions at **879 qubits** and
**197,937 Toffoli-like gates**. The forward and inverse transform charges
each fell from **153,768** to **76,446**. A complete decoder still needs
locator construction and runtime chart routing.
[Two-bank scan and gate comparison](docs/aggregate-above-36-dqi-series-scan-26-11-2026-08-26-30.md)

**[2026-11-26 08:37:59 +05:00](https://github.com/Execotryx/quantum/commit/bb68a3ac058ed38e45b225bfd79bf9e9322fb849)**
The in-place evaluator now takes **12,228 charged gates per direction**,
down from **36,114**. The degree-35 stage from a supplied locator and
syndrome prefix through phase and restoration uses **879 qubits** and
**222,393 charged gates**.
[Evaluator comparison and native restoration](docs/aggregate-above-36-dqi-evaluator-26-11-2026-08-35-31.md)

**[2026-11-26 08:48:48 +05:00](https://github.com/Execotryx/quantum/commit/d5a8431237ae864e7a80ca1c728e8d552008128e)** *(updated [2026-11-26 16:49:12 +05:00](https://github.com/Execotryx/quantum/commit/5d4635be4cf262b1186283dd9e7904e44d377812))*
A regular-chart locator circuit passed reduced native tests from raw
syndrome through phase and restoration. Transposed polynomial products cut
the first degree-35 reciprocal from **83,394** to **36,354 charged gates**
and reduced the supplied-locator syndrome stage to **215,505 gates** at
**879 qubits**. The first three reciprocal steps and their inverses still
exceed the full decoder's allocation when combined with the phase stage.
[Locator baseline](docs/aggregate-above-36-dqi-locator-fraction-26-11-2026-08-46-31.md)
· [Transposed product results](docs/aggregate-above-36-dqi-middle-product-26-11-2026-16-47-11.md)

**[2026-11-26 22:37:34 +05:00](https://github.com/Execotryx/quantum/commit/292bec0a91ed5aaea4aceccf0cf53332e7a05c3c)**
The version-220 catalog's best existing mix projects **33.22945** using the
48-draw DQI estimate, or **33.25742** under its optimistic zero-failure price.
Tony Li's source-rebuilt DQI is the selected development control. Keeping
the catalog's inverse-square-root and chemistry costs would require a DQI
cost below **240.49B** to exceed 36.
[Open circuit shortlist and source status](docs/aggregate-above-36-open-circuit-shortlist-26-11-2026-22-34-04.md)

**[2026-11-26 17:12:29 +05:00](https://github.com/Execotryx/quantum/commit/a884441e2e5c7c4dd8ee84c26f8265de9d39c4a5)**
On the regular derivative chart, carrying the Euclidean leading
coefficients through the solve reduced the 4,095-position phase stage
from **194,493** to **179,589 gates** at **879 qubits**. The full decoder
still needs locator construction and routing for exceptional charts.
[Projective derivative action](docs/aggregate-above-36-dqi-projective-forney-26-11-2026-17-10-36.md)

**[2026-11-26 20:48:51 +05:00](https://github.com/Execotryx/quantum/commit/eba580e09b3e159d70494066c37d0c173e025c51)**
Commuting changes to the Givens order preserved the chemistry geometry
and tied the rank estimate. All 64 eligible adjacent swaps increased
the source-priced loader cost. A separate DQI chart screen found that
reversing the syndrome recovered three high-weight cases and left the
lower-weight routing gap open.
[Chemistry order and DQI chart measurements](docs/aggregate-above-36-chem-order-and-dqi-charts-26-11-2026-20-47-09.md)

**[2026-11-26 20:58:42 +05:00](https://github.com/Execotryx/quantum/commit/c13f969fabf8038c4b8b6751a9b2a33c1bfc684a)** *(updated [2026-11-26 21:06:18 +05:00](https://github.com/Execotryx/quantum/commit/3f6737e1d7a9658b3862439850ea73d6dc482197))*
Controlled DQI padding now accepts compact locator and evaluator banks
at every degree from zero through 35. Software gate replay confirmed
both directions, and the padded derivative chart was regular on **2,043
of 2,048** sampled inputs. A binary padding schedule reduced the
controlled products per direction from **13,464** to **4,584**. The
emitted phase composition still needs native verification, a locator
producer, and an exceptional-chart route.
[Degree padding and resource bounds](docs/aggregate-above-36-dqi-degree-padding-26-11-2026-20-57-28.md)
· [Binary padding comparison](docs/aggregate-above-36-dqi-binary-padding-26-11-2026-21-04-08.md)

**[2026-11-26 21:15:54 +05:00](https://github.com/Execotryx/quantum/commit/bd77ff6ff4ee7e388b169fec7322c6469a9d55fd)** *(updated [2026-11-26 21:23:27 +05:00](https://github.com/Execotryx/quantum/commit/1b05eeadec81abee491047cfef83c08a543491dd))*
The padded phase stage now accepts a live orientation bit and pays
the original mask phase for either order of the syndrome. Reversal
covered all 26 primary derivative-chart failures in a 6,144-input
classical screen. A coherent chart guard now preserves nonregular
inputs and suppresses their phase. Automatic orientation selection,
fallback decoding, and locator construction remain open.
[Orientation and full-position replay](docs/aggregate-above-36-dqi-orientation-26-11-2026-21-14-38.md)
· [Chart guard measurements](docs/aggregate-above-36-dqi-chart-guard-26-11-2026-21-22-13.md)

**[2026-11-26 21:28:55 +05:00](https://github.com/Execotryx/quantum/commit/a8ea65bcde1d9f673a59f5a323f008e94433ebfe)**
The standalone locator-only chart test used **30,396 controlled
products** per call in software replay. Setting and clearing an
orientation decision with this test leaves at most **22,261 gates**
for the locator and reversal in the guarded design.
[Chart-selection budget](docs/aggregate-above-36-dqi-chart-probe-26-11-2026-21-28-00.md)

**[2026-11-26 21:38:28 +05:00](https://github.com/Execotryx/quantum/commit/23241d48f479048fed852789fe2c9d2719f5b00c)**
A blocked locator suffix transform matched 17 sequential reciprocal
steps on 12 degree-35 inputs. With its summary supplied, it used
**35,238 controlled products per direction** at **879 qubits** in
software replay. Prefix generation and the final locator fold remain
outside that measurement.
[Blocked locator suffix](docs/aggregate-above-36-dqi-blocked-suffix-26-11-2026-21-36-16.md)

**[2026-11-26 21:47:37 +05:00](https://github.com/Execotryx/quantum/commit/d5c964dadc68b61861b93637e044ea9ab1c6d2d2)**
With the linear quotients supplied, a projective degree-35 fold used
**37,596 controlled products per direction** at **885 qubits** in software
replay. The previous monic fold had a **76,440-product** lower bound per
direction. The new fold retains an explicit leading coefficient. Quotient
generation, normalization for the phase stage, and exceptional routing
remain outside the measurement.
[Projective locator fold](docs/aggregate-above-36-dqi-projective-continuant-26-11-2026-21-45-40.md)

**[2026-11-26 21:55:52 +05:00](https://github.com/Execotryx/quantum/commit/e8a14ce2e6b0794bc913e4a60880a5512deb8bee)**
The supplied degree-35 quotient tape now composes with the guarded phase
scan and restores the tape at **888 qubits** in software replay. The full
composition uses **269,259 explicit ANDs** before comparison lowering.
That exceeds the strict **256,016.70-gate** DQI ceiling at the public
companion costs. Raw-syndrome extraction and nonregular-chart recovery
still need to fit the complete portfolio.
[Degree-35 phase handoff](docs/aggregate-above-36-dqi-projective-handoff-26-11-2026-21-53-44.md)

**[2026-11-26 22:06:38 +05:00](https://github.com/Execotryx/quantum/commit/806bc6176bca41337dcc1715eeb2925c85a9d9b3)**
Sharing field inverses across the derivative recursion brings the same
degree-35 composition down to **256,203 explicit ANDs** and **202 equality
calls** at **888 qubits** in software replay. This saves **13,056 ANDs** and
**128 equality calls**. The supplied-tape composition still exceeds the
strict public-companion ceiling before quotient generation and recovery.
[Shared reciprocal measurements](docs/aggregate-above-36-dqi-shared-reciprocals-26-11-2026-22-04-38.md)

**[2026-11-26 22:14:49 +05:00](https://github.com/Execotryx/quantum/commit/2d9cb6a0727d51be471325301ca2bda44c0b913d)**
Borrowing the quotient constant during interpolation brings the same
degree-35 composition to **253,851 explicit ANDs** at **888 software
qubits**, saving another **2,352**. At the measured public companion costs,
this leaves at most **2,165 gates** before comparison lowering, raw
syndrome extraction, and recovery for nonregular charts.
[Borrowed interpolation and root-scan analysis](docs/aggregate-above-36-dqi-borrowed-remainder-26-11-2026-22-13-28.md)

**[2026-11-26 22:26:11 +05:00](https://github.com/Execotryx/quantum/commit/6e2f2fb07246f315cf8816c96d46086dee7c5c60)**
A raw-suffix handoff now takes a supplied 17-step prefix fraction and
the original 36 untouched moments. It preserves the prefix and uses
**28,302 explicit ANDs per direction** at **879 software qubits**. The
measured handoff and blocked suffix transform together exceed the
current gate allowance for locator construction and cleanup.
[Raw syndrome suffix handoff](docs/aggregate-above-36-dqi-raw-suffix-prefold-26-11-2026-22-24-45.md)

**[2026-11-26 22:43:17 +05:00](https://github.com/Execotryx/quantum/commit/61f018358345137e276e9f9c73320efcf3cfe2ee)** *(updated [2026-11-27 01:05:32 +05:00](https://github.com/Execotryx/quantum/commit/9ee3b1b655dc2ad9ff9d02e851f23e9f8e595201))*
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

**[2026-11-27 01:16:19 +05:00](https://github.com/Execotryx/quantum/commit/8ba024bed2c953ab1425f755f201ef26bf059dbf)**
A blocked extractor now emits the initial quotient pairs and exact
residual from the raw syndrome. At degree 35 the nine-pair block used
**109,428 gates per direction** at **891 qubits**. That is 60% below
the sequential estimate for those nine pairs. Even this smaller block
exceeds the budget before the remaining pairs or exceptional routing.
[Native raw-syndrome extraction](docs/degree35-blocked-extraction-27-11-2026-01-15-15.md)

**[2026-11-27 01:28:14 +05:00](https://github.com/Execotryx/quantum/commit/9a33a4b4df15f1ae43292b0e780b1043fc9f3a6d)**
The full chemistry endpoint screen found no affine replacement for
any of the **3,307** charged loader gates in the public comparison.
All 15 loader binaries rebuilt byte-for-byte and the pinned verifier
reproduced **249.170M** over **78,016** trajectories.
[Chemistry replay and 35-point resource limits](docs/degree35-chemistry-affine-27-11-2026-01-27-18.md)

**[2026-11-27 00:51:26 +05:00](https://github.com/Execotryx/quantum/commit/ce02112ea6187243571cdf9f31b010629038b558)**
A full-input replay of Tony Li's 39-qubit inverse-square-root control
bounded the possible margin gain from refitting its existing rotations.
Each of the four smallest rotations failed the removal screen even after
refitting the others within the registered bounds.
[Exact phase-margin certificates](docs/evidence/aggregate36-20261126/invsqrt-fixed-predicate-margin.json)

**[2026-11-27 01:41:08 +05:00](https://github.com/Execotryx/quantum/commit/465cacbc641fbf4e8556717e82eb1beb72c7f5eb)**
A 192-interval fixed-point quadratic used at most **68.85%** of the
allowed error across all inverse-square-root inputs. Native slices
priced the three coefficient loads and their cleanup. The measured
layouts point to a streamed implementation that avoids keeping all
coefficients live together.
[Inverse-square-root research and lookup measurements](docs/degree35-invsqrt-source-research-27-11-2026-01-39-29.md)

**[2026-11-27 01:49:16 +05:00](https://github.com/Execotryx/quantum/commit/e0800f6e2f1a3eb83fa075c16aebec76789843d0)** *(updated [2026-11-27 01:58:08 +05:00](https://github.com/Execotryx/quantum/commit/8fdf38b973df07b4aeae4dc4de6b5f56b5ec7aed))*
The fused row-add implementation retained one guard bit per product
and passed the full phase model at **81.60%** worst tolerance use.
Borrowing the carry reduced the best arithmetic-only cost product
by **3.0%**, to **103 qubits and 2,660 Toffolis** for computation and
cleanup. The tested schedule still exceeds the 35-point budget before
loading, normalization, or phase.
[Native rounded products](docs/degree35-invsqrt-rounded-products-27-11-2026-01-47-52.md)
· [Borrowed-carry comparison](docs/degree35-invsqrt-borrowed-carry-27-11-2026-01-57-09.md)

**[2026-11-27 02:18:54 +05:00](https://github.com/Execotryx/quantum/commit/5203ea7fb1bc313daa3e963aacfca093b26b12f8)**
Signed add/subtract rows reduced the best arithmetic-only cost product
by **33.8%**, to **107 qubits and 1,696 Toffolis**. Their one-guard phase
model used at most **80.71%** of the allowed error over all **3,133,452**
inputs. The slice exceeds the complete inverse-square-root budget of
**52,119.68** with the current source-built companions.
[Source research and signed-digit comparison](docs/degree35-invsqrt-signed-digits-27-11-2026-02-13-17.md)

**[2026-11-27 02:29:35 +05:00](https://github.com/Execotryx/quantum/commit/d301cf5f869d811b58592dd53049127dcfc7aca5)**
In the 39-qubit source control, twelve matched addition rows already use
the signed add/subtract structure. Re-emitting those rows with borrowed
carries passed one trajectory for every legal input. The complete circuit
used 39 qubits and cost **64,504.29** versus **61,696.30** for the control.
[Source carry census and native comparison](docs/degree35-invsqrt-incumbent-rows-27-11-2026-02-25-56.md)

**[2026-11-27 02:53:58 +05:00](https://github.com/Execotryx/quantum/commit/463246878babca13cb572bbb06f072d39261da5d)**
The nonlinear `q19` loan preserved tracked phase in a matched native
comparison. It frees the original rotation target locally for two extra
Toffolis. Both **39-qubit** circuits passed **6,266,904** local verifier
trajectories. The loan cost **61,774.21** versus **61,696.20** for the
matched-layout control.
[Rotation-loan comparison](docs/degree35-invsqrt-rotation-loan-27-11-2026-02-52-43.md)

**[2026-11-27 03:12:32 +05:00](https://github.com/Execotryx/quantum/commit/0871b682509e376fad3e0fd5f90253f3b7a43300)**
The circuit-wide idle-wire screen selected 33 recomputation intervals.
The resulting **39-qubit** circuit passed one local verifier trajectory
per legal input and cost **63,490.33** versus **61,696.25** for its control.
[Recomputation coverage and native comparison](docs/degree35-invsqrt-idle-recompute-27-11-2026-03-10-19.md)

**[2026-11-27 03:19:36 +05:00](https://github.com/Execotryx/quantum/commit/5fa0177e1d33d23c8fd44844c218289c1503e0c9)**
The divider checkpoint at line 5,856 has eight clean wires after 320
Toffoli-like gates. Exact witnesses rule out the tested 8-bit and 13-bit
affine phase corrections, even when the 13-bit model includes a joint
term on the next carry cell's four controls.
[Divider checkpoint phase screen](docs/degree35-invsqrt-checkpoint-phase-27-11-2026-03-16-43.md)

**[2026-11-27 03:25:43 +05:00](https://github.com/Execotryx/quantum/commit/defb61067fbbafa03c24913b945e3c0b3e426c8a)**
The divider prefix and its original return can be joined with `X q28`.
The joined **39-qubit** circuit passed **6,266,904** exact zero-phase
checks at **627.25** mean Toffoli-like gates. It leaves about **467.07**
charged equivalents for new arithmetic at the incumbent's rotation price.
[Measured checkpoint return](docs/degree35-invsqrt-checkpoint-return-27-11-2026-03-24-19.md)

**[2026-11-27 03:43:06 +05:00](https://github.com/Execotryx/quantum/commit/c0e30fe6309250821defc70a7d460aad6a1267ef)**
At the divider checkpoint, a fixed-point model with three coefficients
per root and a 10-bit quadratic term passed all **3,133,452** legal
inputs at **85.14%** worst tolerance use. Reversible emission and
the complete gate cost remain open.
[Joint checkpoint phase model](docs/degree35-invsqrt-checkpoint-joint-27-11-2026-03-35-49.md)

**[2026-11-27 03:51:41 +05:00](https://github.com/Execotryx/quantum/commit/9a0bb968f2ae67e95bee749a0ed6e66607edcddb)**
The joint phase also passes with a separately rounded 28-bit numerator
and reciprocal at **90.59%** worst tolerance use. This version uses six
parity-dependent constants and 128 reciprocal entries. Two serialized
reciprocal-only schedules exceeded the complete component budget through
rotation count or lookup gates.
[Coefficient precision and native reciprocal lookup](docs/degree35-invsqrt-checkpoint-precision-27-11-2026-03-48-23.md)

**[2026-11-27 04:22:43 +05:00](https://github.com/Execotryx/quantum/commit/a5e0636ce1141a86568cd786b169aeb11cfeb0c6)**
Directly dividing the corrected numerator passes all **3,133,452**
legal inputs in the 28-bit numerical model at **90.37%** worst tolerance
use. The native reciprocal-only divider used **49 qubits**, **1,740**
Toffoli-like gates and **29** fine rotations. Its gate cost alone is
**85,260**, beyond the complete inverse-square-root cutoff of **52,119.68**.
The narrowed divider recurrence passes the full numerical domain, and
both available source row layouts exceed the width or gate allowance.
[Reciprocal research and native measurements](docs/degree35-invsqrt-reciprocal-research-27-11-2026-04-04-28.md)

**[2026-11-27 04:33:21 +05:00](https://github.com/Execotryx/quantum/commit/c239c923e66287bbeb7441dab3ae70c82a7331fd)**
Google Cloud reproduced the native reciprocal and address-only phase-repair
results on **8,192 fresh trajectories each**. Both circuits restored their
inputs and scratch exactly. The reciprocal cost matched the local result.
[Cloud fixture verification](docs/degree35-invsqrt-cloud-reciprocal-27-11-2026-04-32-29.md)

**[2026-11-27 04:47:19 +05:00](https://github.com/Execotryx/quantum/commit/fec0fbf26d84e01f9d290e078757cd0e0cb51d97)**
The joint score-35 screen prices inverse square root at **58,000** and
chemistry at **230M**, leaving **297.777B** for DQI. A Google Cloud screen
tested affine replacements for 731 inverse-square-root value gates. All
35 sample matches failed on the full legal input domain.
[Joint targets](docs/degree35-joint-cost-screen-27-11-2026-04-37-37.md) ·
[Cloud routing screen](docs/degree35-invsqrt-affine-routing-27-11-2026-04-45-02.md)

**[2026-11-27 05:06:37 +05:00](https://github.com/Execotryx/quantum/commit/f3832669a81d209bd37419046b1450c997552106)**
Cloud chemistry screens rejected all three six-bit tables at fixed weights.
The original seven-bit table compiled into eight ten-word loaders, priced
at **342.497M** from static counts versus the verified **249.132M** control.
[Precision, loader width, and score-35 margin](docs/degree35-chemistry-precision-and-joint-margin-27-11-2026-05-00-22.md)

**[2026-11-27 05:14:40 +05:00](https://github.com/Execotryx/quantum/commit/05cbb93465a56accb425ec74c70d311d24464847)**
The cloud screen found **2,400** freely assignable seven-bit Givens words.
All three tested assignments preserved decoded accuracy. The best toggle
reduction was **2.64%**, and the same assignment increased the mixed-rank
proxy from **5,805** to **6,741**.
[Zero-angle loader research](docs/degree35-zero-angle-loader-research-27-11-2026-05-12-36.md)

**[2026-11-27 05:22:29 +05:00](https://github.com/Execotryx/quantum/commit/3dbb8ca3561b740379de7893f258d5cbf16c7680)**
An exact cloud screen of the 206-gate terminal loader found all **124**
independent products necessary with their truth functions and cache frozen.
[Terminal product-deletion screen](docs/degree35-terminal-loader-deletion-27-11-2026-05-21-26.md)

**[2026-11-27 14:52:29 +05:00](https://github.com/Execotryx/quantum/commit/2017438f53331dc0305c835d180aa2f3e5ece092)**
The cloud DQI return screen found zero compatible pair fusions among
**107,045** Toffolis without an inline condition, including Toffolis inside
classical guard blocks. [Affine transport screen](docs/degree35-dqi-return-fusion-screen-27-11-2026-05-32-47.md)
Two follow-up cloud screens found no deletable CCXs in the tested
single-wire and measured-bank models, even with free phase repairs in
the bank model. [Measurement screens and score budget](docs/degree35-dqi-return-measurements-27-11-2026-14-49-29.md)
The published Berlekamp–Massey alternative exceeds the width and gate
budgets at its reported layout. [Decoder research comparison](docs/degree35-dqi-berlekamp-massey-research-27-11-2026-05-37-57.md)

**[2026-11-27 15:06:56 +05:00](https://github.com/Execotryx/quantum/commit/0f811438cbd2cf4b258cae535a23c56044f7165a)**
The v222 chemistry assembly credits Дворкин Евгений Владимирович,
goodpjw2008, and maoxin123. Its published component cost projects a full
score of **33.20823** with the prior measured companions. Exact cloud
arithmetic caps the normalization savings from channel rotations at about
**16,794** in chemistry cost at its current layout.
[Chemistry comparison and bound](docs/degree35-chemistry-gram-bound-27-11-2026-15-00-55.md)

**[2026-11-27 15:22:55 +05:00](https://github.com/Execotryx/quantum/commit/ec1e8b52007a5c69220a4a7763efc4f5c1c6dd69)**
The cloud resource screen identifies a 416-gate PREPARE step at 95 basis
rows per chemistry group. The fixed-dictionary pruning trial reached
**0.72864 Ha** there against the **0.020 Ha** two-body limit.
[Shape budgets and decoded results](docs/degree35-chemistry-shape-resource-27-11-2026-15-12-36.md)

**[2026-11-30 03:58:12 +05:00](https://github.com/Execotryx/quantum/commit/28055bf7210c22236e5fa48f943e32bfec53cd4f)**
The latest public component comparison projects **33.28695**. The best
complete cloud comparison remains **33.20483975**.
[Component costs, attribution, and score-35 limits](docs/degree35-v227-resource-comparison-30-11-2026-03-52-03.md)

**[2026-11-30 03:58:12 +05:00](https://github.com/Execotryx/quantum/commit/28055bf7210c22236e5fa48f943e32bfec53cd4f)**
The v222 95-row screen found pair-compatible omissions in all nine
groups. Its combined relaxed search reached the accuracy limit after
50 of the required 288 omissions.
[Cloud clique and complete-target checks](docs/degree35-chemistry-clique-screen-30-11-2026-03-52-03.md)

**[2026-11-30 04:15:24 +05:00](https://github.com/Execotryx/quantum/commit/d90ca4038482137926dd3906de879a2bef0e4bc5)**
The weighted joint cloud bound rules out deleting rows to reach the
105-row, 10-bit address layout in either frozen dictionary at working
precision. That layout needs changed projectors.
[Weighted residual bounds and loader budget](docs/degree35-chemistry-ten-bit-address-bound-30-11-2026-04-09-04.md)

**[2026-11-30 04:40:35 +05:00](https://github.com/Execotryx/quantum/commit/c48fd66f0cd2edb3032be7f39d357c49bb5009bc)**
The score-35 development run reproduced the saved inverse-square-root
checkpoint model on all 3,133,452 legal inputs. Its worst tolerance use
remains **85.14%**. The 126-row chemistry merge raised the two-body
residual from **0.02000 Ha** to **0.05288 Ha**. Even an unrestricted
coefficient fit on that exact table has a **0.02107 Ha** relaxed residual,
so the table did not qualify for loader compilation. The best complete
cloud comparison remains **33.20483975**.
[Cloud results and follow-up research](docs/degree35-plan-foundations-30-11-2026-04-28-50.md)

**[2026-11-30 13:41:10 +05:00](https://github.com/Execotryx/quantum/commit/1fdf9585671892f70d5be26c4992f5099379d1de)**
The follow-up OpenSpec run passed the full-domain numerical checkpoint
screen with a five-bit curvature split. The Q28 version used **86.87%**
of phase tolerance at worst. The fixed fine-rotation lower bound is
**22 sites**. Native cost and paired archive certification remain open.
[OpenSpec implementation and cloud evidence](docs/score35-openspec-implementation-30-11-2026-13-37-46.md)

**[2026-11-30 15:10:55 +05:00](https://github.com/Execotryx/quantum/commit/bffccdfbfcddb5a64bdcc8bbe6fae7ac1fd02267)**
The in-place checkpoint curvature word passes native forward and inverse
fixtures at **41 qubits** and **319 round-trip Toffoli-like gates**.
Removing intermediate rounding lowered the numerical model's worst
tolerance use from **86.87%** to **83.90%**. Rounding the combined phase
once at bit 28 passes at **94.08%** and leaves **182.35 charged
equivalents** for the remaining phase correction at the 56,000 target.
[Native arithmetic and phase budget](docs/score35-checkpoint-curvature-30-11-2026-15-04-05.md)

**[2026-12-01 02:57:01 +05:00](https://github.com/Execotryx/quantum/commit/e9da810be0d264daebcd8dfa7b9f6f4a4318330e)**
The six-bit split reduces the curvature stage from **41 to 39 qubits**
at **324 round-trip Toffoli-like gates**, up from 319. The adjusted
bit-28 phase model passes every legal input at **94.9954%** worst-case
tolerance use. At the 56,000 target the estimated budget for the
remaining phase correction increases to **245.51 charged equivalents**.
[Fourteen-bit curvature evidence](docs/score35-fourteen-bit-curvature-01-12-2026-02-51-00.md)

**[2026-12-01 03:05:19 +05:00](https://github.com/Execotryx/quantum/commit/f0412caa6370500c7999ef09099f45b7763fda4d)**
For the 39-qubit candidate, an ordinary unary coefficient load needs
**254 gates** against **245.51 equivalents** for the complete remaining
correction. Separate exact phasing also exceeds its allowance once
coefficient and product registers are included.
[Checkpoint lookup and phase budget](docs/score35-checkpoint-lookup-budget-01-12-2026-03-03-00.md)

**[2026-12-01 03:16:40 +05:00](https://github.com/Execotryx/quantum/commit/5d7b495f78dbe888c61257e56da26eb979d9653a)**
Factoring the checkpoint phase through a common slope reduces the
encoded coefficient table from **61 to 41 bits per row**. A six-bit
curvature correction passes the full legal domain at **94.7815%**
worst-case tolerance use. Native integration remains open.
[Common-slope phase and cloud replay](docs/score35-common-slope-phase-01-12-2026-03-11-45.md)

**[2026-12-01 03:33:41 +05:00](https://github.com/Execotryx/quantum/commit/7cbc27316b554e12e9d08eab6dd655843dfc0957)**
The fixed-shape chemistry screen reproduced v227 on Google Cloud.
Refitting its unchanged 127-row two-body dictionary passed the decoded
limits and raised effective normalization by **2.05%**. Each of the
three moved dictionaries exceeded both decoded residual limits. The
best complete cloud comparison remains **33.20483975**.
[Fixed-shape optimizer and cloud comparison](docs/degree35-chemistry-fixed-shape-01-12-2026-03-24-12.md)

**[2026-12-01 03:40:42 +05:00](https://github.com/Execotryx/quantum/commit/4cdb4619158320bf89f2c06a00818ecbec0ca6b0)**
The follow-up seven-bit lattice search found four exact two-body word
edits that passed the decoded limits. The better cost projection
was **249.069M**, compared with **249.036M** for v227 at the same
width and gate count. The changed table still needs a native loader
saving to improve the complete score.
[Lattice search and cloud receipt](docs/degree35-chemistry-angle-lattice-01-12-2026-03-36-43.md)

**[2026-12-07 05:46:33 +05:00](https://github.com/Execotryx/quantum/commit/3df844c912f21b7b6f8ab6f5a251650e127e4ec5)**
For the residual-only coefficient refit, independent identity offsets
leave a working-precision gap floor of **4.04230**, above the **3.916**
target. At the incumbent width and gate charge the refit's projected
chemistry cost is at least **252.38M**, compared with **249.04M** for
v227. The best complete cloud comparison remains **33.20483975**.
[Independent-offset search and cost floor](docs/degree35-chemistry-independent-offsets-07-12-2026-05-39-59.md)

**[2026-12-07 05:58:34 +05:00](https://github.com/Execotryx/quantum/commit/1b0fbe8f7f62100a941cce2e9644dd5708d16eb1)**
The exact v227 three-anchor DQI member reconciled against unsplit
execution on both 256-shot development panels. At 900 qubits it
executed **316,085.73** and **316,121.19** charged gates per shot,
about **16 fewer** than the earlier Tony Li circuit on matched draws.
Decoder return was the largest measured interval. The current score-35
development budget requires about **12,479 fewer gates per shot** at
that width and the conditional companion targets.
[v227 DQI stage profile and cost budget](docs/degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

**[2026-12-10 04:19:14 +05:00](https://github.com/Execotryx/quantum/commit/e3e861a8e8d06ec7de02e1472386c1886bf98304)**
The exact v227 decoder return has zero compatible affine fusions
within the screened intervals. Its measured-bank screen found an
optimistic ceiling of **294** removable CCXs when phase and
classical repairs are free. The companion-dependent development
budget needs about **12,479 fewer gates per shot** at Q900.
[Return screen and root-scan research](docs/degree35-dqi-v227-return-screen-07-12-2026-05-59-30.md)

**[2026-12-10 04:23:33 +05:00](https://github.com/Execotryx/quantum/commit/1c2d162791e8643637a0bda8750dd4141c0d6523)**
The v227 fixed-outcome wire-state witness reached affine rank **898**
at field 3 on 1,024 validated weight-35 inputs. That rules out a fixed
affine representation at Q882 or Q888 at those cuts. Even a reduction
to Q898 would leave about **11,125 charged gates per shot** to save
under the conditional development budget.
[DQI width witness](docs/degree35-dqi-v227-width-witness-10-12-2026-04-09-15.md)

**[2026-12-10 04:35:28 +05:00](https://github.com/Execotryx/quantum/commit/bc8c7799da5cb062327fa4803db5c80cbe2c25b2)**
The runtime-mask analysis bounds even adaptive syndrome-linear
corrections to **153 matched positions** outside a tail of at most
**2⁻⁶⁴**. In the published 23-gate point body this caps gross savings
at **3,519 gates**. All 4,095 nonzero masks retained bilinear rank 12.
The exact v227 root-phase interval had zero adjacent affine fusions
and zero relaxed measured-bank candidates.
[Mask bound and exact cloud replay](docs/degree35-dqi-runtime-mask-bound-10-12-2026-04-27-36.md)

**[2026-12-10 06:00:23 +05:00](https://github.com/Execotryx/quantum/commit/96852eb5d7eac8e1f4d6938de07ba969539f46d4)** *(updated [2026-12-10 06:27:33 +05:00](https://github.com/Execotryx/quantum/commit/528d87a9bf431e4d5e8d6dfcf21bd61754fca15b))*
The proposed 45-gate field multiplier would add **15,357** charged
gates per shot to banked D4, which already uses 42 gates per product.
The exact public v227 decoder's direct multiply-accumulate windows
also cap at **42** CCXs, giving a 42-gate transplant zero potential
savings in that scope. Google Cloud reproduced the bound.
[Field multiplication research and credits](docs/degree35-dqi-field-substitution-10-12-2026-05-55-00.md)
· [Native DQI screen](docs/degree35-native-arithmetic-screens-10-12-2026-06-22-00.md#direct-field-products-in-the-public-v227-dqi-decoder)

**[2026-12-10 06:27:33 +05:00](https://github.com/Execotryx/quantum/commit/528d87a9bf431e4d5e8d6dfcf21bd61754fca15b)** *(updated [2026-12-10 06:50:57 +05:00](https://github.com/Execotryx/quantum/commit/1657cba9da4ab6fcd51909dd543b91540ecc9c6b))*
**Ertuğrul Özer**'s Q36 inverse-square-root circuit and **Márcio Santos**'s
retuned version differ at 29 angles with identical arithmetic. The
eighth-turn phase-band proof requires at least **22** unconditional
fine rotations. **Syed Asad Ali**'s exact guard counter gives an
optimistic cost floor of **56,855.72** for that schedule, above the
**56,000** development allocation. The fixed-outcome width replay
also found affine rank 36 at multiple cuts.
[Phase bound, cloud receipt and credits](docs/degree35-companion-resource-gates-10-12-2026-06-42-00.md#q36-stage-profile-and-phase-band)

**[2026-12-10 04:37:23 +05:00](https://github.com/Execotryx/quantum/commit/d519807ad80b90ac5abd71bbe2d980a55954a7c5)**
The public v245 chemistry family passed all **78,016** cloud verifier
trajectories and lowered cost from **249.04M** to **244.22M** at 405
qubits. Credits go to **Ertuğrul Özer** for the factorization and
**maoxin123** for the 15 ANGLE loaders, with **奶龙 (dennis6886)**,
**goodpjw2008**, and **Ertuğrul Özer** in the loader lineage. The v245
component prices project to **33.59920**. The best complete cloud
comparison remains **33.20483975**.
[v245 cloud replay, credits, and budget](docs/degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

**[2026-12-10 06:00:23 +05:00](https://github.com/Execotryx/quantum/commit/96852eb5d7eac8e1f4d6938de07ba969539f46d4)**
Freezing v245's angle table and compressing its channel count to 35
opens a modeled cost floor of **228.783M**. The registered cloud refit
reached **0.04206568 Ha** two-body residual against the **0.020 Ha**
accuracy limit. The checkpoint remains in development evidence.
[v245 channel-compression screen](docs/degree35-v245-channel-compression-10-12-2026-05-59-00.md)

**[2026-12-10 06:50:57 +05:00](https://github.com/Execotryx/quantum/commit/1657cba9da4ab6fcd51909dd543b91540ecc9c6b)**
At 111 rows per group the v245 PREPARE model permits **3,066** ANGLE
gates per pass at the 230M allocation. The cloud-reproduced frozen
dictionary bound is **0.02330 Ha**, above the **0.020 Ha** accuracy
limit. The first movable fit reached **0.06695 Ha** in both environments.
Its seven-bit projector span still has a working-precision floor of
**0.08104 Ha**, so this checkpoint misses the loader build gate.
[Companion budgets and omission evidence](docs/degree35-companion-resource-gates-10-12-2026-06-42-00.md#v245-chemistry-rows-and-resource-steps)

**[2026-12-10 07:11:40 +05:00](https://github.com/Execotryx/quantum/commit/808e3ee079b1ac81107005207ab47b2878d930e1)**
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

**[2026-12-10 07:13:44 +05:00](https://github.com/Execotryx/quantum/commit/1d17141ca16de586778b127d5f855409ecf3f640)**
With the current inverse-square-root and chemistry prices, a score of 35
requires DQI at or below **270.514B**. Jack Van Dyke’s reported Q899 two-wave
decoder cost **301.529B** in an external check. The v246 catalog refresh also
found no documented source within the required budget.
[Public source refresh and price calculation](docs/degree35-public-source-refresh-10-12-2026-07-13-00.md)

**[2026-12-10 07:34:08 +05:00](https://github.com/Execotryx/quantum/commit/7d60603426691a846b7e7f8e4cf47750390e614e)**
The Q36 replay excluded deleting any of its **33** existing fine rotations
with the current value schedule. Cloud Shell reproduced the exact witnesses.
For the v245 ANGLE family, the separated four-word lookup requires at least
**3,059** gates per pass against its **2,954** allowance. The tested paired
four-word compiler emitted **4,472** per pass before native phase verification.
[Rotation and ANGLE resource bounds](docs/degree35-phase-and-angle-resource-bounds-10-12-2026-07-33-00.md)

**[2026-12-10 07:46:27 +05:00](https://github.com/Execotryx/quantum/commit/6ea26b3111357dc0fde3a74ce08f109fdcbd9dd6)**
The score-35 v2 registration derives the current limits from hashed receipts.
The **33.59920** public projection needs an **11.53%** lower cost product.
Using Tony Li's twice-rebuilt DQI projects **33.59861** with the measured v245
chemistry and public Q36 price. Its 96-draw expected DQI cost is **305.794B**,
compared with a **270.514B** allowance at those companion prices.
[Reproducible frontier and endpoint screens](docs/degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)

**[2026-12-10 08:02:09 +05:00](https://github.com/Execotryx/quantum/commit/cb3d9d182a3045526f99c0c0dd0b81ac0d6d88a2)**
A full-domain Q36 wire-recovery screen found a one-product decoder for
`q22` in the prefix and two-product decoders for `q18` and `q19` individually
at the last rotation. No single wire can be omitted at both cuts using a
quadratic decoder. Cloud Shell reproduced both receipts. A separate v245
chemistry product-sharing strategy has a **3,867** gate floor per pass against
the shipped **3,223**.
[Nonlinear recovery and alternate component screens](docs/degree35-nonlinear-cut-and-folded-dqi-10-12-2026-08-00-30.md)

**[2026-12-10 08:20:04 +05:00](https://github.com/Execotryx/quantum/commit/e0dc14c166c7d18c130df021edc5ff1f2c405a8d)**
The Q36 sign-frame audit found **100** matched add/subtract-style windows
covering **747** mean charged gates. Replacing their positive excess over a
plain-adder proxy could account for only **27** mean gates, below the **85.63**
minimum needed at ideal phase margin. The Q36 member published by
**Ertuğrul Özer** carries work from **maoxin123**, **Elias T.-H. Shieh**,
**goodpjw2008**, and **Aaron Flouro**, including Flouro's return-phase fold.
[Research and native Q36 audit](docs/degree35-q36-creative-review-10-12-2026-08-12-00.md)

**[2026-12-10 08:31:46 +05:00](https://github.com/Execotryx/quantum/commit/7f1a10a52b157e0c13678ba47b8419c10b065951)**
The v245 packet-order screen retained the same prepared vectors. The two
priced alternatives raised the affected loader count from the published
**485** gates to **535** and **536**, and slot 14 offered zero deletions in
its frozen product dictionary. The independent Q36 alignment matched the
ThemBones correction sign on all **3,133,452** inputs at both measured
cuts. Its adjacent correction bit still disagrees. The full cloud score
comparison remains **33.20483975**.
[v245 loader and Q36 boundary comparisons](docs/degree35-v245-packet-order-and-q36-alignment-10-12-2026-08-25-20.md)

**[2026-12-10 08:51:57 +05:00](https://github.com/Execotryx/quantum/commit/53f84e0cff92eaa80ce4183b08b7e50a328b0011)**
Independent phase-only rewrites in the guarded Q36 return can remove at
most **64.875** mean gates under a free-repair ceiling. A **35-wire**
bridge crosses two native CCXs via a cubic decoder and adds **2.5**
mean gates for guarded phase repayment. It supplies a tested local
interface. The full circuit cost and portfolio score remain unchanged.
[Return, width and cache evidence](docs/degree35-return-guards-and-width-barriers-10-12-2026-08-42-10.md)

**[2026-12-10 09:06:49 +05:00](https://github.com/Execotryx/quantum/commit/a93e8b935f2660f5775f7b4786368ed6fdf32bbd)**
The longer **35-wire** bridge now includes the `q30` measurement and
adds **0.75** mean gates for phase repair, down from **2.5** for the
shorter bridge. After the following `q19` measurement, **2,189**
encoded keys have conflicting omitted values. The full circuit needs
a change of encoding before that measurement.
[Encoded measurement and collision proof](docs/degree35-encoded-measurement-10-12-2026-09-02-47.md)

**[2026-12-10 09:46:51 +05:00](https://github.com/Execotryx/quantum/commit/24c08e58b7c7510dadef9a92ca55de4bf9a387ee)**
A one-product encoding of the two measured bits keeps the omitted `q35`
recoverable across both resets on all **3,133,452** legal inputs in the
fixed earlier measurement branch. Neither tested encoding allows a
quadratic readout and cleanup. The guarded phase repayment remains open.
[Two-measurement encoding](docs/degree35-q35-measurement-pair-10-12-2026-09-38-52.md)

**[2026-12-10 09:20:56 +05:00](https://github.com/Execotryx/quantum/commit/68110ac63e229bf17ec00c104dccd5d572372440)**
The B64 chemistry relaxation reached **0.018875 Ha** in WSL and
Cloud Shell, passing its **0.019 Ha** continuous gate. The shared-projector
seeds missed the accuracy target. An exact quantized split at **127**
projectors per child retains both original decoded residuals and gives
the projector-count continuation a physical starting point.
[B64 fit and exact split](docs/degree35-b64-continuation-10-12-2026-09-16-17.md)

**[2026-12-10 09:46:51 +05:00](https://github.com/Execotryx/quantum/commit/24c08e58b7c7510dadef9a92ca55de4bf9a387ee)**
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

**[2026-12-10 10:09:47 +05:00](https://github.com/Execotryx/quantum/commit/9e9a9571d3e3884f5db75367eb17cb7dc87856a0)**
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

**[2026-12-10 10:19:38 +05:00](https://github.com/Execotryx/quantum/commit/04866f301ffa179bfaa9f4d941f33cbecc699746)**
The connected **35-wire** return spans lines **12,093–12,435** and
preserves phase, mapped outputs and the live measurement bits in the
official Kickmix checks. Its mean charge is **66** versus **14** originally.
With the projected B64 chemistry price, the rebuilt Q37 alternative
needs about **4.24** fewer mean gate equivalents or a further chemistry
saving.
[Integrated return and portfolio price comparison](docs/degree35-integrated-return-and-source-budget-10-12-2026-10-15-14.md)

**[2026-12-10 10:51:46 +05:00](https://github.com/Execotryx/quantum/commit/0b2362d6186976dc754bb995fd07230f2af598aa)**
The Q37 source rebuild now matches the published KMX and KMB exactly in
E-backed WSL and Cloud Shell using **31 hash-matched historical inputs**.
The forward router still needs more than **nine** chart-controlled products
in the tested model, even with access to the unchanged live inputs. The
new B64 projector initializer lowers the two-body residual from **1.549**
to **0.469 Ha** and still exceeds the **0.1 Ha** fitting gate. The best
complete cloud comparison remains **33.20483975**.
[Source rebuild, router screen, and chemistry comparison](docs/degree35-q37-routing-and-chemistry-shapes-10-12-2026-10-48-18.md)

**[2026-12-10 11:07:40 +05:00](https://github.com/Execotryx/quantum/commit/207487ccb2caefba0f17502e350970101377689c)**
One pair of Q37 fine rotations can share an angle within the conditional
budget on the full fixed-outcome input domain, given a free Boolean
control. The native affine and tested single-product controls fail to
realize that phase. A separate chemistry representation models **190.364M**
and **212.058M** at two layouts. Both tested initializers exceed **8.7 Ha**
two-body error. The latest public chemistry comparison improves v245 by
**0.0447%**, with its source regeneration still open.
[Phase merge, chemistry representation, and public comparison](docs/degree35-phase-merge-and-orbital-closure-10-12-2026-11-04-53.md)

**[2026-12-10 11:22:03 +05:00](https://github.com/Execotryx/quantum/commit/4fa0ad5d349c352175d8cc614b188ff97d6e7329)**
Eight chemistry address orders preserved decoded accuracy. The selected
order reduced within-bank Hamming distance and increased the cost of the
five matched loader slots from **1,252 to 1,325** charged gates. Every
within-group reorder that keeps all indexed cheap output forms pointwise
fixed reduces to the original order. A **9,408-input** Q37 witness also
excludes the tested streamed phase merge after allowing six rotations to
be retuned together.
[Address-order and phase-retuning replays](docs/degree35-address-order-and-phase-retuning-10-12-2026-11-19-55.md)

**[2026-12-10 12:08:24 +05:00](https://github.com/Execotryx/quantum/commit/a12552dd88c3b4f577ded1effe93f84f2f891f13)**
Padding the paired chemistry groups from 126 to 128 projectors preserves
both decoded residuals and the effective normalization. The padded address
fold uses **16** charged gates per round trip, down from **100**. At the
held companion prices and 15 words per loader, it leaves **1,223** gates
per pass for writing the words and cleaning up. The full ANGLE family
still needs a width-valid synthesis. The best complete cloud comparison
remains **33.20483975**.
[Paired chemistry, padding, and loader bounds](docs/degree35-paired-chemistry-routing-10-12-2026-11-59-19.md)

**[2026-12-10 12:35:44 +05:00](https://github.com/Execotryx/quantum/commit/f44a665641ca8962cac0b7382ee0900d1b82e3ce)**
An affine address change makes the padded loader's **1,228** reachable
addresses contiguous and keeps the routing charge at **16** gates. The
five-bit direct compiler needs **3,806** mixed gates even with extra
workspace. The width-limited six-bit probe emits **2,515** gates in its
first slot alone. Both miss the **1,303**-gate budget for a full pass.
[Compact address layout and streamed lookup results](docs/degree35-compact-angle-cache-10-12-2026-12-26-47.md)

**[2026-12-10 15:09:41 +05:00](https://github.com/Execotryx/quantum/commit/352ff10f1b94e53e19619c793728998b95ff71a6)**
The B128 ANGLE reference passed **152,320 address-shots** with five
125-qubit members. Its measured chemistry cost was **722.967M**. Completing
the nine shared zero-weight rows preserved the official decoded metrics and
reduced the scoped six-cache loader bound to **1,300 gates per pass**. The
measured companion costs allow **1,250**, leaving that model 50 gates per
pass above budget. [ANGLE implementation and evidence](docs/angle-research/angle-openspec-implementation-10-12-2026-14-58-30.md)

**[2026-12-10 19:44:53 +05:00](https://github.com/Execotryx/quantum/commit/ddac86856c92cf0560e6c03219800a93636920be)**
The ANGLE post-review implementation now validates evidence against its
prerequisites, prices emitted quadratic recovery, and checks common wire
ownership. Both B128 tables passed **152,320 native address-shots** at the
same **722.967M** chemistry cost. The 128-wire portable writer added
**560 charged gates per traversal** to the 124-wire control. Its emitted
cost exceeded the measured tuple's gate budget.
[Implementation and matched results](docs/angle-research/post-review-implementation-10-12-2026-19-31-00.md) ·
[OpenSpec tasks and remaining gates](openspec/changes/implement-angle-post-review-findings/tasks.md)

**2026-12-10 21:17:51 +05:00 — writer review and implementation plan.**
The focused review verified a **232-gate encode/decode subtotal** in complete
portable compositions, but both tested writers still leave the recovered
workspace unused. The new plan integrates those maps and a cheaper lookup
control, then tests a coefficient-sharing writer with fair workspace
allocations and complete cost accounting. Native and portfolio gates remain
separate.
[Codex implementation plan](docs/angle-research/writer-implementation-plan-10-12-2026.md) ·
[New OpenSpec tasks](openspec/changes/implement-angle-writer-consumption/tasks.md) ·
[Final review and reproducible inputs](docs/evidence/angle-writer-review-20261210/README.md)

**2026-12-10 22:58:04 +05:00 — certified submission workflow.**
The ANGLE submission workflow publishes the frozen ZIP after the full metric
and independent confirmation pass the portfolio audit.
[Certification handoff and artifact download](docs/angle-research/certified-submission-action-10-12-2026-22-58-04.md)

**2026-12-11 00:04:25 +05:00 — ANGLE writer foundation controls.**
The paired-child affine control costs **6,235 charged gates per traversal**
on both exact B128 tables. Retained232 passes full portable replay and adds
232 gates to the matched writer. The current bounds and the separate native
control are recorded in the [writer foundation checkpoint](docs/angle-research/writer-foundation-11-12-2026-00-04-25.md).

**2026-12-11 00:23:10 +05:00 — block-bilinear writer comparison.**
Both tables passed portable replay after 708 registered proposals.
The cheapest block family cost **929,330** charged gates across both
directions. The paired-child control costs **12,470**. The measured
recovery benefit gate remains open.
[Block-bilinear comparison and evidence](docs/angle-research/block-bilinear-writer-11-12-2026-00-23-10.md)

**2026-12-11 02:01:31 +05:00 — follow-up and independent Astra plan review.**
The portable dictionary control lowers the frozen families to **25,084 / 24,780**
combined charged gates. Astra's stronger legal block-local argument still gives
an affine floor of **7,438** against the held **2,500.725** allowance. A verified
cross-block witness exists, but its specified residual completion already costs
at least **2,550** for slot zero's two visits before preparation. The new plan
corrects response attribution, ports the control and scoped certificates, then
preserves the witness with an early rejection gate and isolated primitive tests.
Implementation and native qualification remain separate future work.
[Codex follow-up plan](docs/angle-research/writer-followup-implementation-plan-11-12-2026.md) ·
[OpenSpec tasks](openspec/changes/implement-angle-writer-followup/tasks.md) ·
[Review and Astra evidence](docs/evidence/angle-writer-followup-review-20261211/README.md)

**2026-12-11 02:22:25 +05:00 — ANGLE follow-up engineering comparison.**

| Complete portable family | Original table | Completed table |
| --- | ---: | ---: |
| Best previous block writer | 932,292 | 929,330 |
| Shared high-row dictionary | 25,084 | 24,780 |
| Paired-child affine control | 12,470 | 12,470 |

Costs are charged gates across both visits. The dictionary reproduced all
ten frozen tapes and passed both ordered portable families at all 2,380
addresses. The completed-table dictionary is 97.33% cheaper than the
previous block writer and costs 1.99× the paired-child control. Its
held-companion aggregate projects to 23.36. The held certification
allowance is 2,500.725 gates for a score of 35.

The replay found 170 original and 146 completed basis-cost improvements
within the old campaign. It found 12 original capacity improvements.
The best complete control remains paired-child affine. Under the checked
legal-bank block-local model, the affine family has a 7,438-gate floor
in both lanes. The global 1,070 relaxation leaves that wider model
inconclusive. Full certification stopped at the exact cost screen.
[Follow-up checkpoint](docs/angle-research/writer-followup-checkpoint-11-12-2026-02-22-25.md)

**2026-12-11 02:43:18 +05:00 — global ANGLE witness.**
The bounded probe reproduced the cross-block witness and all 2,048
words. The equality-coalesced completion dropped from **1,260 to 1,259**
mixed products. Slot 0's two visits still require at least **2,550**
charged gates against the entire **2,500.725** family allowance, before
factor preparation. The isolated **8-gate** primitive passed portable
replay. The exact count rejected the reviewed completion before full
native and portfolio verification.
[Global witness and certification screen](docs/angle-research/writer-global-feasibility-11-12-2026-02-43-18.md)

**2026-12-11 03:40:38 +05:00 — ANGLE endpoint-cache pilot.**
The best slot-0 recipe saved **2 charged gates per visit** in each lane
and verified both legal visits at all 2,380 physical addresses. Its two
writer bodies plus all ten fixed wrappers cost **2,618** before later
bodies, above the **2,500.725** family allowance. The measurement branch
passed the native ABI round-trip check and its bounded orientation
grammar found no witness in either lane.
[Endpoint-cache comparison and evidence](docs/angle-research/endpoint-cache-checkpoint-11-12-2026-03-40-38.md)
[Selection for main](docs/angle-research/endpoint-cache-selection-11-12-2026-04-42-42.md)

**Circuit and author acknowledgments.** The static cache relies on the
temporary logical AND of Craig Gidney and its lineage in Cody Jones's
Toffoli work. The measurement comparison uses the unlookup of Dominic W.
Berry, Craig Gidney, Mario Motta, Jarrod R. McClean and Ryan Babbush, and
the QROM lifetime analysis of Danial Motlagh and Matthew Pocrnic.
[Circuit-source catalog](docs/angle-research/circuit-sources.json)

**2026-12-11 05:20:08 +05:00 — endpoint family-budget successor plan.**
The merged cache emitter can replace at most five matching intervals per
writer, so even free predicates leave a **12,420** family floor. A static
rewrite retaining all old unary fanout controls has a separate **12,280**
floor. The new investigation found exact endpoint labels: a five-bit OR
for slot zero and factored absolute quadratic classifiers for later slots.
Independent full-physical replay passed; these are primitives, not an
admitted family. The OpenSpec tests reversible endpoint coordinates with
a new residual and a separately costed selective-erasure path. The exact
family allowance remains approximately **2,500.725**.
[Investigation and evidence](docs/angle-research/endpoint-family-budget-investigation-11-12-2026.md) ·
[OpenSpec proposal](openspec/changes/synthesize-angle-endpoint-budget/proposal.md) ·
[Implementation tasks](openspec/changes/synthesize-angle-endpoint-budget/tasks.md)

**2026-12-11 05:20:08 +05:00 — circuit and author acknowledgments.**
The successor retains Craig Gidney's temporary-AND credit and Cody Jones's
Toffoli lineage; the unlookup comparison credits Dominic W. Berry, Craig
Gidney, Mario Motta, Jarrod R. McClean and Ryan Babbush, and the SelectCopy
comparison credits Danial Motlagh and Matthew Pocrnic. The new ANGLE
classifier witnesses are project-specific work. Every implemented
candidate must carry its own source roles and circuit-hash attribution.

**2026-12-11 06:36:13 +05:00 — endpoint-aware ANGLE synthesis.**
The merged cache uses **1,229 charged gates** for the slot-zero body per
visit. The successor needed **810 or fewer** to extend within the
**2,500.725** ten-visit allowance. The bounded searches priced their
lowest observed body plans at **16,398** in the original lane and
**16,387** in the completed lane. All four recipes reached their
proposal clock before finding a passing writer. The pinned native
calibration passed for guarded CCX, temporary AND, measurement phase
repayment and reset. All six selective-erasure sketches still needed
nonlinear phase repair or reload. Certification stopped at slot zero.
The temporary AND uses Craig Gidney's construction and Cody Jones's
Toffoli lineage.
[Endpoint-budget comparison and verification](docs/angle-research/endpoint-family-budget-results-11-12-2026-06-27-18.md)

**2026-12-11 21:58:39 +05:00 — ANGLE completion/factoring implementation plans.**
Eight new OpenSpec changes prepare a shared compiler/scheduler, run the four
zero/alternate-completion by Shannon/positive-Davio cells, compare complete
scheduled costs, and define conditional relative-selector and BASE follow-ups.
Every experiment must use a separate new clean branch and worktree from a frozen
common source revision; the plans are on main, and experimental execution is
kept on those branches. Completed-lane robustness and five-member expansion have
separate branch and evidence gates. These are unimplemented plans, with the
reviewed 810 slot-zero and 1,170 body-sum conditions kept distinct from native
and complete-family qualification.
[Codex entry point and branch map](docs/angle-research/completion-factorial-implementation-plan-11-12-2026.md) ·
[Comparison contract](docs/angle-research/completion-factorial-contract.md) ·
[Investigator and Astra review](docs/evidence/angle-completion-factorial-review-20261211/review.md)

**2026-12-11 22:32:34 +05:00 — ANGLE completion scaffold.**
The common compiler verified a 2,048-address synthetic control in
both root decompositions. The archived table diagnostics reproduced
in both lanes. The scaffold now supports independently registered
cells, exact static compute and cleanup accounting, and full-table
and physical endpoint proofs. The real A–D comparison follows on
isolated branches. The XAG comparison credits Giulia Meuli, Mathias
Soeken, Earl Campbell, Martin Roetteler and Giovanni De Micheli.
[Scaffold and execution guide](docs/angle-research/completion-scaffold-11-12-2026-22-32-34.md)

**2026-12-11 23:01:56 +05:00 — ANGLE completion factorial results.**
Alternate completion tied at **6,118** charged gates in Shannon and
reduced positive Davio from **4,072 to 2,432**. All four original-lane
tapes passed the full-table and physical endpoint checks. The best
body exceeded the **810** family-expansion gate. The XAG comparison
credits Giulia Meuli, Mathias Soeken, Earl Campbell, Martin Roetteler
and Giovanni De Micheli. Independently compiling the selected
alternate/Davio recipe on the completed lane reproduced **2,432** gates.
The separate relative-selector probe verified four alternative components,
each costing **13 charged CCX plus 1,972–2,269 CX**; they are endpoint labels,
not complete writers. *(Clarified 2026-12-12 00:56:00 +05:00.)*
[Matched results and evidence](docs/angle-research/completion-factorial-results-11-12-2026-23-01-56.md)

**2026-12-12 00:56:00 +05:00 — merged results and reviewed successor plans.**
PRs #9–15 are merged, retaining the four matched pilot bodies, comparison,
completed-lane robustness and relative-selector probe with their original
evidence identities. The merged tree passed 40 focused integration tests.
Two new OpenSpec plans cover selector-driven payload and canonical-family
synthesis, and reproducible BASE admission with a matched completion study.
Research-investigator and Astra 6.2 reviews tightened the canonical pilot gate
to **225 encoder CCX / 450 body CCX**; the general BASE body gate remains **810**.
The canonical **585** allowance is the sum of all five encoders. Both plans
require new clean experiment branches, complete physical pricing and replay,
finite resources, and circuit/software author and license attribution.
The successor experiments are not yet executed.
[Codex entry point and branch protocol](docs/angle-research/endpoint-successor-experiments-12-12-2026.md) ·
[Numeric policy](docs/angle-research/endpoint-successor-policy.json) ·
[Review reconciliation and merge evidence](docs/evidence/angle-successor-plan-review-20261212/reconciliation.md)

**2026-12-12 01:19:34 +05:00 — shared ANGLE successor scaffold.**
The common intake verifies the exact policy, both physical lanes and
the fixed wrapper tapes. The two experiment drivers share the same
process tree and artifact supervision rules, with separate canonical
encoder and BASE body gates.
[Scaffold and verification notes](docs/angle-research/endpoint-successor-scaffold-12-12-2026-01-19-34.md)

**2026-12-12 01:35:48 +05:00 — ANGLE endpoint selector implementation.**

The selector runner ties the original pilot to its 94-layer capability
and retains the exact emitted tape and verification scope.
[Implementation and proof contract](docs/angle-research/endpoint-selector-implementation-12-12-2026-01-35-48.md)

**2026-12-12 01:54:57 +05:00 — ANGLE selector pilot.**

The planted 94-layer case passed all 4,760 endpoint checks. The original
q22 selector reproduced at 13 CCX. The best accepted payload prefix
reached depth 9, then all 48 candidates in the next window exceeded the
225 encoder CCX bound. The complete original body cost is unavailable
and family entry is closed.
[Selector results and complete receipts](docs/angle-research/endpoint-selector-results-12-12-2026-01-54-57.md)

**2026-12-12 01:35:48 +05:00 — ANGLE BASE completion implementation.**

The BASE runner checks two clean builds, the combined synthetic proof,
and full zero and alternate snapshot coverage before reporting a paired cost.
[Implementation and proof contract](docs/angle-research/endpoint-base-implementation-12-12-2026-01-35-48.md)

The two independent BASE binaries matched byte-for-byte, and both
synthetic completions covered all 64 scheduled snapshots.
[BASE admission and exact receipts](docs/angle-research/endpoint-base-admission-12-12-2026-01-54-57.md)

**2026-12-12 02:04:31 +05:00 — ANGLE BASE original pilot.**

The zero completion verified 64 of 64 snapshots and its lowest complete
body used **5,578 CCX**. The alternate completion verified 1 of 64 at
**7,335 CCX**. Nine distinct alternate schedules exceeded the 250,000-event
cap. Both observed body costs exceed the 810-CCX ceiling. The incomplete
alternate coverage leaves the matched comparison and family gate closed.
[BASE comparison, proof and attribution](docs/angle-research/endpoint-base-comparison-12-12-2026-02-04-31.md)

**2026-12-12 03:06:06 +05:00 — next ANGLE optimization path.**
Cognitive Research and independent circuit replays prioritize a bounded
low-cost quadratic payload screen. Every retained BASE decomposition already
exceeds the 810-body ceiling through mixed coupling alone. The selector's
tested payload representatives cost 13–14 CCX per rank reduction, and the two
sampled kernel gauges gave no CCX diversity. A new exact diagnostic excluded
literal-left one-CCX reducers at two saved cuts. The next OpenSpec therefore
tests nonliteral one-product directions and jointly solved two-product
corrections, requiring all five fixed-prefix proofs and a budget-eligible
verified cheap witness before continuation. The measured prefix floors can
tighten the canonical 225/450 pilot upper bounds; the actual family encoder
sum must still be at most 585.
[Decision, evidence and Codex entry point](docs/angle-research/angle-next-optimization-path-12-12-2026.md) ·
[OpenSpec](openspec/changes/probe-angle-low-cost-payload-v3/proposal.md) ·
[Algebra and physical proof](docs/angle-research/low-cost-payload-algebra-12-12-2026.md)

**2026-12-12 04:24:39 +05:00 — ANGLE v3 low-cost payload implementation.**

V3 tests one-product directional updates and jointly fitted two-product
corrections on the current physical support. Its original pilot uses the
ceiling derived from five independently verified fixed prefixes.
[Implementation and proof scopes](docs/angle-research/angle-low-cost-v3-implementation-12-12-2026-04-24-39.md)

The registered synthetic capability passed all 94 rank reductions and
4,760 endpoint checks. Both actual oracles recovered planted witnesses.
[Capability and independent replay](docs/angle-research/angle-low-cost-v3-capability-12-12-2026-04-36-55.md)

**2026-12-11 21:58:39 +05:00 — planned circuit and author attribution.**
The XAG references credit Giulia Meuli, Mathias Soeken, Earl Campbell, Martin
Roetteler and Giovanni De Micheli; the BASE references credit Kirill Khoruzhii,
Patrick Gelß and Sebastian Pokutta. Each actual implementation must identify its
adopted methods and software, full author/source roles, exact versions and
circuit hashes, and preserve applicable licenses and notices. These references
are not claims that a new writer has been implemented or qualified.
[Circuit-source catalog](docs/angle-research/circuit-sources.json)

**2026-12-12 04:57:16 +05:00 — ANGLE v3 original witness screen.**

The five independently verified q22 prefixes set the pilot ceiling at
**177 encoder CCX**. G1 exhausted 5,565 weight-two left anchors and G2
exhausted 43,680 fixed-target systems. Neither produced a witness on the
registered original slot-zero cut. The pilot and family gates stayed closed.
[Original witness results and exact receipts](docs/angle-research/angle-low-cost-v3-original-witness-12-12-2026-04-57-16.md)

**2026-12-12 05:55:10 +05:00 — ANGLE v4 matched screen.**

The late-selector and fixed-q22 frames both exhausted their registered
dictionaries on slots zero and one. Across **12,638 queries**, neither
frame found a rank-reducing witness. The pilot gate stayed closed.
[Matched results and receipts](docs/angle-research/angle-selector-late-v4-matched-12-12-2026-05-55-10.md)

**[2026-11-26 03:08:26 +05:00](https://github.com/Execotryx/quantum/commit/5d3053f525404f6dfcc4203a1fb9564f93a7ca98)**
[Research index and branch audit](docs/research-and-branch-audit-26-11-2026-03-03-28.md)

**[2026-11-26 02:55:28 +05:00](https://github.com/Execotryx/quantum/commit/b2b4cffdffc460e6e4b4b4aa1b6bc4441b799056)**
The v8.0 archive scored **2.6228156034** in both the full metric and fresh
confirmation on Google Cloud. The routed decoder lowered DQI cost by **71.11%**
from v6. [v8.0 verification and release record](docs/v8.0-release-15-11-2026-15-01-00.md)

**[2026-11-26 02:55:28 +05:00](https://github.com/Execotryx/quantum/commit/b2b4cffdffc460e6e4b4b4aa1b6bc4441b799056)**
Agniv Banerjee (SomeJoint) and the credited contributors' Apache-2.0
897-qubit decoder passed the registered pooled pricing screen and was banked as
`dqi-v8`. Its pooled DQI cost was **416,454,072,253.15**.
[Decoder comparison and credits](docs/dqi-public-pricing-15-11-2026-15-01-00.md)
The multiplier audit found that D4 already uses 42 Toffolis per full-field
product. [Multiplier audit](docs/dqi-multiplier-audit-15-11-2026-15-21-00.md)

**[2026-11-26 02:55:28 +05:00](https://github.com/Execotryx/quantum/commit/b2b4cffdffc460e6e4b4b4aa1b6bc4441b799056)**
The public inverse-square-root screen retained the confirmed v6 circuit.
[Source admission findings](docs/invsqrt-public-admission-15-11-2026-15-06-00.md)

**[2026-11-09 01:26:46 +05:00](https://github.com/Execotryx/quantum/commit/93999e71e3b8ec373dfe5a34d0a186d8d0c59529)**
The v6 hybrid passed all three benchmarks on a fresh archive extraction
in Google Cloud. Its aggregate score was **1.7339568375**, up **4.70%**
from v5. Inverse-square-root cost fell **12.86%** to **411,586.92**.
The retained DQI and chemistry costs reproduced exactly.
[v6 paired cloud verification](docs/v6-paired-cloud-09-11-2026-01-25-00.md)

**[2026-11-08 16:46:07 +05:00](https://github.com/Execotryx/quantum/commit/3c811b1147b278a7b269f057a35b3fbbb6f87544)** *(updated [2026-11-08 17:08:38 +05:00](https://github.com/Execotryx/quantum/commit/d41ba592eb9f58def72105147adef89ba984ae1a))*
The fully verified v5 hybrid scored **1.6561824298**, up **2.55%** from
v4. Trimming known zero bits reduced inverse square root to **150 qubits**
and **2,908 Toffoli-like gates**. Its verified cost was **472,336.92**,
**7.29% below v4**. The full local verifier and fresh confirmation each
passed **200,540,928** trajectories. A third independent archive build
passed the cloud metric on a fresh extraction and reproduced the DQI
and chemistry costs. [v5 paired verification](docs/evidence/invsqrt-trimmed-paired-20261108/comparison.json)
[Submission handoff](docs/v5-submission-handoff-08-11-2026-17-06-56.md)

**[2026-11-08 15:29:49 +05:00](https://github.com/Execotryx/quantum/commit/fb44f44c4912f31cae484b2c2bd8c7d024a3c38c)** *(updated [2026-11-08 16:46:07 +05:00](https://github.com/Execotryx/quantum/commit/3c811b1147b278a7b269f057a35b3fbbb6f87544))*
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

**[2026-11-08 22:21:01 +05:00](https://github.com/Execotryx/quantum/commit/b7e312a02b65f1b98f656c51e2a18d378d6dc0a2)** *(updated [2026-11-09 01:26:46 +05:00](https://github.com/Execotryx/quantum/commit/93999e71e3b8ec373dfe5a34d0a186d8d0c59529))*
The v6 screen built each circuit twice, checked all 3,133,452 inputs
against the phase model, and passed 31,232 native trajectories per circuit.
The frozen v6 circuit passed all **200,540,928** trajectories in each of
the full-strength and fresh confirmation runs. Both reproduced the
screened cost and **66.77%** worst-case phase tolerance use. Paired archive
verification reproduced the same component cost and coverage.
[v6 cloud confirmation](docs/v6-confirmation-cloud-09-11-2026-00-37-00.md)

**[2026-11-08 23:51:30 +05:00](https://github.com/Execotryx/quantum/commit/0d0ad8576c67193ca808cf7ad295fcb2ef61ffa7)** *(updated [2026-11-09 02:20:21 +05:00](https://github.com/Execotryx/quantum/commit/ce8dded9f28101fae502787e2540d5bb1abf1979))*
The full-size DQI sampling campaign selected **history depth 2**. Four of
10,000,000 shots needed more than two retained discrepancies, and none
needed more than three. The routed circuit used **1,942 qubits**, up from
1,893 in the control. The table uses development costs at 2,560 shots.

**[2026-11-09 02:20:21 +05:00](https://github.com/Execotryx/quantum/commit/ce8dded9f28101fae502787e2540d5bb1abf1979)** *(updated [2026-11-26 03:08:26 +05:00](https://github.com/Execotryx/quantum/commit/5d3053f525404f6dfcc4203a1fb9564f93a7ca98))*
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

**[2026-11-08 22:21:01 +05:00](https://github.com/Execotryx/quantum/commit/b7e312a02b65f1b98f656c51e2a18d378d6dc0a2)** *(updated [2026-11-09 00:45:38 +05:00](https://github.com/Execotryx/quantum/commit/f1458d607b90bdfc6dbfaa9e939364b6e7a33ea0))*
Chemistry's pinned reference yielded an
initial S2 offset bound of **11.5** and a penalty of **1.0**. Its compressed
fit must pass the residual gates before the loader projection can compare
candidate costs. Lane A completed all 400 sweeps, and its lowest sweep
residual was **41.57 mHa**. The VM cutoff interrupted the subsequent
polish before it wrote a terminal result.

**[2026-11-08 22:21:01 +05:00](https://github.com/Execotryx/quantum/commit/b7e312a02b65f1b98f656c51e2a18d378d6dc0a2)** *(updated [2026-11-08 22:50:58 +05:00](https://github.com/Execotryx/quantum/commit/dc8981c585f01d223eec3790ae53080c21460f2d))*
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

**[2026-11-08 06:06:51 +05:00](https://github.com/Execotryx/quantum/commit/796df8f4de7fa4ad8744527bbbab83732e91ba9a)**
The fully verified v3 hybrid scored **1.5753293577**, up **14.32%** from
v2. Two independent builds and the Google Cloud rebuild produced the
same archive. The pinned evaluator passed all three benchmarks on a
fresh extraction.

| Component | v2 cost | v3 cost | Result |
|---|---:|---:|---|
| Inverse square root | 820,078.95 | **548,860.92** | 33.07% lower cost and 159 qubits, down from 175 |
| DQI | 24,439,466,510,149.91 | 24,439,466,510,149.91 | Retained reference decoder |
| Chemistry | 3,247,752,448.67 | 3,247,752,448.67 | Retained nine banked ANGLE circuits and factorization |

**[2026-11-08 06:06:51 +05:00](https://github.com/Execotryx/quantum/commit/796df8f4de7fa4ad8744527bbbab83732e91ba9a)**
The v3 inverse-square-root circuit combines binary normalization,
measurement unlookup with phase repair, and lower coefficient precision.
Full WSL verification, fresh WSL confirmation, and archive verification
each passed **200,540,928** trajectories on identical circuit bytes.
The worst input used **71.96%** of its phase tolerance.

**[2026-11-08 06:06:51 +05:00](https://github.com/Execotryx/quantum/commit/796df8f4de7fa4ad8744527bbbab83732e91ba9a)**
The full-size cloud DQI development test cut cost by **5.09%** with zero
observed errors in 2,560 matched shots, short of the 2× promotion threshold.
The chemistry pilot ranked 384 layouts. All three compressed fits missed
the 19.5 mHa residual gate.
The [v3 validation report](docs/advance-hybrid-validation-08-11-2026-05-33-43.md)
records the development results, full archive comparison and receipts.

### Roadmap measurements

**[2026-11-08 15:29:49 +05:00](https://github.com/Execotryx/quantum/commit/fb44f44c4912f31cae484b2c2bd8c7d024a3c38c)**
The v4 circuit passed two full verifier runs on identical frozen bytes.
The inverse-square-root component cost fell **7.18%**.

**[2026-11-08 15:22:39 +05:00](https://github.com/Execotryx/quantum/commit/568436fae4cb70c4a97e03eb4c26854bd93dc41e)** *(updated [2026-11-08 15:56:18 +05:00](https://github.com/Execotryx/quantum/commit/388675f29aad5fbf9d5e7cdcdf59cea528fdf6c1))*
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

**[2026-11-08 16:28:07 +05:00](https://github.com/Execotryx/quantum/commit/57e543a45d1b2f8284d4238134938d2580f4ff7e)** *(updated [2026-11-08 22:21:01 +05:00](https://github.com/Execotryx/quantum/commit/b7e312a02b65f1b98f656c51e2a18d378d6dc0a2))*
The half-degree Bézout construction matches the independent DQI
reciprocal on reduced exhaustive fixtures and sampled cases at all
weights through 35. A reversible monomial update passed native tests.
Fixed-degree native division now generates two or three quotient digits,
with an adjoint that clears the saved history.
[Native quotient division](docs/dqi-half-eea-division-08-11-2026-16-50-16.md)
General reversible quotient generation and full decoder admission remain
open. [Half-degree reciprocal work](docs/dqi-half-degree-bezout-08-11-2026-16-12-49.md)

**[2026-11-08 15:56:18 +05:00](https://github.com/Execotryx/quantum/commit/388675f29aad5fbf9d5e7cdcdf59cea528fdf6c1)**
The registered chemistry loader ranked all seven legal batches on
the pinned reference factors. Its best development estimate was
**3.2504 billion**, 0.081% above the existing verified chemistry cost.
Two builds reproduced the winning family and verified all 4,096
binary addresses, including padding.
[Reference loader ranking](docs/chemistry-loader-reference-ranking-08-11-2026-15-48-27.md)

**[2026-11-08 16:28:07 +05:00](https://github.com/Execotryx/quantum/commit/57e543a45d1b2f8284d4238134938d2580f4ff7e)** *(updated [2026-11-08 22:21:01 +05:00](https://github.com/Execotryx/quantum/commit/b7e312a02b65f1b98f656c51e2a18d378d6dc0a2))*
The local I3 fit reached **81.40 mHa** after 1,500 evaluations. A
separately registered restart reached **41.57 mHa** after 5,000 more
evaluations. The continuous gate is **19.0 mHa**. Four pinned shape
profiles and initializer rankings now bind the **24 fit plans**.
[Continuation result](docs/chemistry-i3-continuation-result-08-11-2026-16-19-24.md) ·
[Grid registration](docs/chemistry-fit-grid-08-11-2026-16-16-34.md)
The fixed-basis relaxation adds a separate projection diagnostic.
[Fixed-basis diagnostic](docs/chemistry-fixed-basis-bound-08-11-2026-16-51-28.md)

**[2026-11-08 16:28:07 +05:00](https://github.com/Execotryx/quantum/commit/57e543a45d1b2f8284d4238134938d2580f4ff7e)** *(updated [2026-11-08 16:46:07 +05:00](https://github.com/Execotryx/quantum/commit/3c811b1147b278a7b269f057a35b3fbbb6f87544))*
The direct inverse-square-root cost model matches width and counted
gates on 27 comparable circuit receipts.
[Resource model calibration](docs/invsqrt-costmodel-08-11-2026-16-08-55.md)
The tested compact phase-accumulation design missed its 20% cost gate.
[Compact phase screen](docs/invsqrt-compact-phase-08-11-2026-16-31-25.md)

### Earlier hybrid results

**[2026-11-07 16:45:56 +05:00](https://github.com/Execotryx/quantum/commit/3a9367f91faa9bad9105133299387ef42b8dea66)** *(updated [2026-11-08 01:17:28 +05:00](https://github.com/Execotryx/quantum/commit/44fa28c39ea757b85085e06da837041688d39426))*
The reference and independent mathematical checks are complete. The certified
comparison archive combines direct inverse-square-root phasing with nine
banked chemistry circuits and the reference DQI circuit. It scored
**1.2861761126**, up from **1.0286345857** for the previous hybrid.

| Benchmark | Locally measured change | Full trajectories in the hybrid |
|---|---:|---:|
| Inverse square root | 51.44% lower cost | 200,540,928 |
| Chemistry | 3.21% lower cost | 254,464 |
| DQI | Identical reference circuit, zero observed errors | 102,400 |

**[2026-11-07 16:45:56 +05:00](https://github.com/Execotryx/quantum/commit/3a9367f91faa9bad9105133299387ef42b8dea66)** *(updated [2026-11-07 16:47:32 +05:00](https://github.com/Execotryx/quantum/commit/fafae3e11be66b45ddb33d2547b1e7a7cbbdfcb0))*
The [original hybrid validation report](docs/banked-chemistry-07-11-2026-01-52-35.md)
records the parent archive and its component results. The
[independent validation audit](docs/step3-completion-02-11-2026-13-20-23.md)
records the primitive and defect-control evidence.

**[2026-11-07 16:46:35 +05:00](https://github.com/Execotryx/quantum/commit/ad20d278445bfb15ff6c7d8121c8fbe482b94435)**
[Direct polynomial phasing](docs/direct-polynomial-invsqrt-07-11-2026-13-43-15.md)
produced a **199-qubit** circuit costing **1,008,498.12**, a **48.85%** reduction
from the hybrid's inverse-square-root component. Full verification and fresh
confirmation each passed **200,540,928** trajectories on identical circuit
bytes. The worst input used **27.29%** of its allowed phase error.

**[2026-11-07 16:46:35 +05:00](https://github.com/Execotryx/quantum/commit/ad20d278445bfb15ff6c7d8121c8fbe482b94435)** *(updated [2026-11-07 16:47:32 +05:00](https://github.com/Execotryx/quantum/commit/fafae3e11be66b45ddb33d2547b1e7a7cbbdfcb0))*
The successor archive keeps the original chemistry and DQI members by hash.
A paired parent replay with the same archive seed matched both retained
costs and isolated a **25.04%** aggregate gain from inverse square root.
Both archives are locally certified. The
[successor archive evidence](docs/direct-hybrid-paired-verification-07-11-2026-14-59-24.md)
links the exact ZIPs, coverage and confirmation lineage.

### v2 hybrid optimization

**[2026-11-08 01:17:28 +05:00](https://github.com/Execotryx/quantum/commit/44fa28c39ea757b85085e06da837041688d39426)**
The fully verified v2 hybrid scored **1.3779715418**, a **7.14%** gain over
the certified comparison archive. Only the inverse-square-root circuit differs
between the archives. The paired run reproduced the retained DQI and chemistry
costs using the same archive seed.

| Lane | Certified control | New result | Evidence |
|---|---:|---:|---|
| Inverse square root | 199 qubits, 1,008,498.12 cost | 175 qubits, 820,078.95 cost | 18.68% lower cost. Full verification, fresh confirmation, and paired archive verification each passed 200,540,928 trajectories on the same circuit bytes. |
| Chemistry | 3,247,752,448.67 cost | 3,240,974,365.97 cost with refit J9 | 0.21% lower in a 15,904-trajectory native screen. J8 was 3.11% higher than the certified control. Both missed the 10% promotion threshold. |
| DQI | Reference decoder | EEA and BM update slices | The native EEA fixture used 110 qubits and 480 Toffoli-like gates. The BM fixture used 158 and 528. The paired 2,560-shot reference control passed with zero errors. |

**[2026-11-08 01:17:28 +05:00](https://github.com/Execotryx/quantum/commit/44fa28c39ea757b85085e06da837041688d39426)**
The [full verification report](docs/next-hybrid-paired-archive-08-11-2026-01-13-24.md)
links the archive hash, complete coverage and matched costs. The
[development report](docs/next-hybrid-validation-08-11-2026-00-04-43.md)
records the 309-test run, the original screens and their promotion decisions.

## Archive operations

**[2026-11-08 15:22:39 +05:00](https://github.com/Execotryx/quantum/commit/568436fae4cb70c4a97e03eb4c26854bd93dc41e)**
Prepare each locally certified archive after structural preflight and
the published evaluator hash check. Review the external score against
the registered band before preparing another archive. Aim to collect
the receipt within 24 hours of certification.

**[2026-11-08 15:22:39 +05:00](https://github.com/Execotryx/quantum/commit/568436fae4cb70c4a97e03eb4c26854bd93dc41e)**
Reserve two daily slots from the planned architecture freeze through
final selection. Select the highest-scoring certified archive and the
highest-scoring remaining archive with exact DQI. Keep the local
certificate and external score receipt separately.

## Install and check

**[2026-11-02 00:31:07 +05:00](https://github.com/Execotryx/quantum/commit/f29be64091ad9f8a6a07d834df8bc2fb021b26cc)** *(updated [2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93))*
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

**[2026-10-30 20:43:18 +05:00](https://github.com/Execotryx/quantum/commit/5b4efa88796889623434b9120eac39b72ebc8bf3)** *(updated [2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93))*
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

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)**
Mathematical and native checks retain their input assumptions, coverage, and
provenance. The validation tools under `tools/` compare independent calculations
with the pinned evaluators and exercise known-invalid fixtures.

## Configure local inputs

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)**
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

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)**
Native binary compatibility must be established on the target machine. Keep
actual coverage counters and raw verifier results with each run. Full-strength
verification provides the baseline evidence used by later experiment gates.
See [operator formats](docs/operator-formats.md) for configuration and record schemas.

## Experiments and profiling

**[2026-11-02 01:28:15 +05:00](https://github.com/Execotryx/quantum/commit/41895955ef1deb2ef3c6081631fb0df4eafbfc89)** *(updated [2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93))*
Baseline profiling uses `qcompile baseline campaign` from a clean committed Linux
checkout, followed by `qcompile baseline freeze`. The campaign preregisters A,A,B
salts, coverage, and resource limits. It retains stage/process-tree measurements
and verifies deterministic evidence archives. The
[campaign guide](docs/baseline-campaign-02-11-2026-01-19-10.md) explains measurement
scope, sampling limits, and archive contents.

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)**
A deliberately inaccurate numerical model provides a diagnostic example.

```bash
uv run qcompile experiment run --config configs/invsqrt-initial.json
```

**[2026-10-30 20:43:18 +05:00](https://github.com/Execotryx/quantum/commit/5b4efa88796889623434b9120eac39b72ebc8bf3)** *(updated [2026-11-07 16:45:56 +05:00](https://github.com/Execotryx/quantum/commit/3a9367f91faa9bad9105133299387ef42b8dea66))*
It evaluates a constant model over inputs 1–1024 and records nonpositive margins.
Registrations, failures, environment details, and reports use content-derived run
identities. The completed
[width screen](docs/invsqrt-opportunity-07-11-2026-00-44-21.md) documents the
current inverse-square-root incumbent and its two full-strength runs.

## Candidate verification and reproducible builds

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)** *(updated [2026-11-07 16:46:35 +05:00](https://github.com/Execotryx/quantum/commit/ad20d278445bfb15ff6c7d8121c8fbe482b94435))*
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

**[2026-11-02 15:21:57 +05:00](https://github.com/Execotryx/quantum/commit/a3497f1bc009c4bada2035bf525d5c0ef43e3b93)**
The builder runs each pinned recipe in two fresh directories, compares the
resulting archives, and verifies a fresh extraction. Local certification requires
complete coverage, measured cost improvement, and supporting numerical, primitive,
mutation, stability, confirmation, and opportunity evidence.
