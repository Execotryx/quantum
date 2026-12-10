# Google Verifiable Quantum Circuit Compilation: Technical Research and Implementation Report

## Revision status — 27 October 2026

This corrected edition applies the accompanying technical review and uses **Google companion paper v2 (21 October 2026)** for the updated chemistry verification contract and DQI reference count. This revision also incorporates the reviewed blind-spot findings: stable extreme-tail statistics, independent candidate confirmation, measured optimization priorities, explicit correctness scope, executable rotation pricing, chemistry representation stability, and validator negative controls. The original research structure and useful technical detail are retained; workstream priorities are provisional until measured.

**Evidence boundary:** this is a corrected research and planning document, not an execution certificate. The official Kaggle metric notebook was not obtained or run for this revision. Live-package schemas, reference acceptance, and exact resource accounting must therefore be pinned and tested in G0. No baseline run, circuit optimization, or Kaggle acceptance is claimed here.

The exported report contained unresolved web/file citation tokens and two unavailable image files. This edition replaces the tokens with ordinary Markdown source references, organized by the identifiable source and subject; it does **not** claim to recover the original retrieval IDs or attachment line mappings. The two missing charts are replaced by self-contained numerical tables. Links to moving repository branches and Kaggle pages remain discovery pointers until G0 records exact versions and hashes.

The blind-spot review combined a complete reading of this report, a Consensus literature search supplied with a detailed digest, primary-source checks, and an independent numerical sanity check. Literature suggestions were filtered against the fixed competition contract. Symmetry-shift optimization remains prohibited, parity-only DQI is already in scope, and soft-decoder alternatives require a compatibility demonstration before any implementation commitment. No additional baseline or optimization execution is claimed.

Corrections made throughout:

- Chemistry uses full modeled \(T_{\rm tot}\) and \(Q_{\rm tot}\); 128 is a limit on each angle circuit, not a cap on modeled total qubits.
- Chemistry residuals include the fixed symmetry shift, with \(S=S_0\) and \(\beta_1=\beta_{1,0}\). Gap calculations use the core-inclusive reference energy and all strict feasibility checks.
- The contradictory chemistry-baseline statements are documented rather than resolved by assumption.
- DQI's Google reference count is 5,725,461 Toffolis.
- All full-program effort totals are 79–126 person-days; G1 explicitly includes 0–1 day of contingency.
- Measurement-branch testing is exhaustive only for tractable primitives, with sampled whole-circuit tests and analytical correction checks.
- A first improved submission needs one improved benchmark and accepted references for the others; the full three-workstream program is optional.
- Piecewise-affine inverse square root is a feasibility experiment, not an established high-benefit solution under Kaggle's accuracy contract.
- DQI confidence bounds require stable upper-tail computation, independently checked numerical fixtures, and fresh confirmation of a frozen candidate.
- Optimization priorities require component cost profiles and bounded feasibility experiments; published related-task gains do not establish Kaggle benefit.
- Certificates distinguish sampled acceptance, exact-algorithm intent, and proven circuit properties.
- Inverse-square-root scoring explicitly allocates the remaining phase margin to fine rotations with correct units and wrapping.
- Chemistry adds legal representation canonicalization and degeneracy/rounding stress tests without changing fixed symmetry parameters.
- Positive baseline checks are supplemented by targeted validator mutation tests.

## Executive summary

Google Quantum AI's **Verifiable Quantum Circuit Compilation** competition is not a conventional machine-learning benchmark. The submission itself is a collection of executable **kickmix quantum circuits** plus, for the chemistry benchmark, numerical factorization data and a Givens-rotation tree. The circuits are classically verifiable because kickmix restricts operations to reversible classical logic, diagonal phases, and measurement-based uncomputation, so a computational-basis input remains one computational-basis trajectory up to a tracked phase. The verifier can therefore test very large circuits without storing an exponentially large state vector. Google's companion paper reports roughly \(6\times 10^{10}\) simulated instructions per second on one CPU core and describes deterministic Fiat–Shamir-style test generation based on a circuit hash plus a private competition salt. [Google v2][google-v2]

The competition has three logically independent benchmarks:

| Benchmark | Required object | Documented per-task cost, lower is better | Central optimization problem |
|---|---|---|---|
| **Inverse square root** | `invsqrt.kmb` or `invsqrt.kmx` | \(Q\,C\), \(C=\text{Toffoli}+T/4\) | Approximate \(1/\sqrt{x}\) directly as a phase while minimizing arithmetic, workspace and fine-rotation synthesis |
| **DQI / Reed–Solomon** | `dqi.kmb` or `dqi.kmx` | \(R(\varepsilon^+)Q^2T\) | Reversible syndrome decoding or equivalent parity computation under a probabilistic failure budget |
| **DFTHC chemistry** | Angle-oracle circuits + `submission.npz` | \(\lambda_{\rm eff}T_{\rm tot}Q_{\rm tot}\) | Jointly optimize Hamiltonian factorization, angle representation/QROM, batching and Givens tree |

The leaderboard score is the geometric mean of the three improvements relative to Google's references,

\[
\boxed{
\mathrm{Score}
=
\left(
\prod_{b=1}^{3}
\frac{\mathrm{cost}^{\rm ref}_b}
     {\mathrm{cost}_b}
\right)^{1/3}
}
\]

so the supplied reference submission scores \(1.0\); **higher leaderboard score is better**, even though each internal benchmark cost is minimized. [Kaggle rules][kaggle]

The most important conclusion from this research is that the independently published Gu–Kemeny–Yelin–Lukin circuits are **excellent sources of architecture but not drop-in Kaggle solutions**. Their Reed–Solomon circuit reports about a 12× TQ improvement using Berlekamp–Massey, but its released task uses

\[
x^{12}+x^7+x^6+x^5+x^3+x+1
\]

as the \(GF(2^{12})\) modulus and a **fixed compiled phase mask**, whereas Google's Kaggle benchmark uses

\[
x^{12}+x^6+x^4+x+1
\]

and supplies a fresh random 49,140-bit measurement record \(c\) to each tested instance. The scoring statistics also differ: Gu et al. accept at most 100 failures in 100,000 tests at a 97.5% confidence analysis, while Kaggle runs 102,400 DQI shots and turns a one-sided \(1-2^{-128}\) Clopper–Pearson bound into a score penalty. [Gu RS task][gu-rs] [Google v2][google-v2] [Gu paper][gu-paper]

Likewise, Gu et al.'s **Coulomb** task computes a 25-bit numerical accumulator from two 3D coordinates; Kaggle's inverse-square-root task receives \(x\) directly and must implement a phase. Gu et al.'s **Fe\(_2\)S\(_2\)** chemistry benchmark is an alias-table/Pauli-SELECT problem on a 40-qubit Hamiltonian, whereas Kaggle uses a FeMo-co DFTHC factorization and Boolean angle oracles. The transferable ideas are normalization, piecewise approximation, structured lookup, repeated-subtree compression, conditional routing, direct computation of the quantity actually needed, and measurement-based uncomputation—not the released circuits verbatim. [Gu paper][gu-paper] [Gu chemistry task][gu-chem]

The immediate implementation path is **G0 — freeze and reproduce the official contract → G1 — establish independent references → one selected optimization workstream → G5 — deterministic release and Kaggle acceptance**, keeping accepted reference artifacts for the other tasks. Inverse square root is a practical first workstream because its numerical domain is exhaustively testable, but its optimization success is not guaranteed.

The optional full research program adds all of **G2 — inverse square root, G3 — BM DQI, and G4 — DFTHC chemistry**. Success in all three is not required for the first improved submission.

The original engineering estimate was **79–126 person-days** for all three workstreams; this range remains provisional and must be re-estimated for the added verification requirements, excluding potentially substantial classical compute for chemistry-factorization searches. Team size, CPU/RAM limits and optimization-compute budget are unspecified, so these are engineering-effort estimates rather than elapsed-time estimates.

The [Kaggle competition](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation), [Google companion paper](https://arxiv.org/abs/2610.23832v2), [Qualtran/kickmix repository](https://github.com/quantumlib/Qualtran), [Gu et al. paper](https://arxiv.org/abs/2610.22367), and [Gu et al. released circuits](https://github.com/andigu/uncompute) should be treated as the primary implementation sources. The pinned official metric and package, reconciled with the live Data/Evaluation rules, must determine implementation behavior. Unresolved paper/package discrepancies block affected implementation decisions until G0 resolves them.

## Competition specification, verifier, data, and submission contract

### Objective and verification model

The competition asks participants to lower the logical resources of bottleneck subroutines drawn from first-quantized simulation, DQI optimization, and electronic-structure simulation. The common restriction is that the submitted circuits lie in the kickmix model, making basis-state execution efficiently classically simulable. Google describes kickmix as supporting reversible classical gates, diagonal phase gates and measurement/reset operations; instead of tracking \(2^Q\) complex amplitudes, the simulator tracks classical wire states plus a phase. [Google v2][google-v2]

The verifier's generic correctness test has three components on each sampled trajectory:

1. named input/output registers must have the prescribed final classical bit strings;
2. every workspace qubit must return to \(|0\rangle\);
3. accumulated phase must equal the target phase within that benchmark's tolerance.

A violation of any condition makes the trajectory fail. Measurement-based uncomputation is explicitly allowed. [Google v2][google-v2] [Kaggle rules][kaggle]

The anti-overfitting mechanism matters operationally. The companion paper specifies that the serialized circuit is SHA-256 hashed, the digest is combined with a **private competition salt**, and the result seeds deterministic pseudorandom challenges. A byte-level circuit change therefore changes the challenge stream; after the salt is eventually known, evaluation is reproducible from the same bytes. [Google v2][google-v2]

This has an important CI consequence: **the circuit artifact, rather than merely its source code, is part of the experimental identity.** Hash-based challenges do not replace a local candidate-selection protocol. Use common local input fixtures for development comparisons, then independently confirm a frozen candidate; retain the official hash-seeded run as a distinct acceptance record.

#### Scope of a correctness certificate

Sampled acceptance is not an unrestricted worst-case guarantee for arbitrary quantum inputs. Google's sampled-input argument depends on the input probabilities of the intended quantum state. [Google v2, §II.3][google-v2]

Each circuit contract must state its valid input subspace, scratch initialization, allowed measurement behavior, required register/phase relation, and composition assumptions. Label evidence separately as an exact-algorithm design, an algebraically proved primitive property, or sampled circuit acceptance. In particular, zero observed failures alone does not prove an exact circuit implementation.

Retain the report's phase and cleanup checks. For newly designed measurement-uncompute primitives, add tractable coherent-state/channel tests or algebraic branch proofs; full statevector simulation of the production circuit is not required. Invalid or unused addresses need behavior consistent with the declared contract; do not assume the evaluator constrains them unless it does.

### Public data and reference artifacts

This is an artifact-optimization competition, not a train/test-data prediction task. The live Kaggle Data page provides a **reference submission scoring 1.0** containing `invsqrt.kmb`, `dqi.kmb`, ten chemistry angle circuits `angle_k_0.kmb` through `angle_k_9.kmb`, and `dfthcsos/submission.npz`. Kaggle separately points participants to the **Verifiable Circuit Compilation Starter Kit** for the DFTHCSOS workflow. [Kaggle data][kaggle-data]

The sensible interpretation of these assets is therefore:

**reference artifact → executable specification → optimization target**

rather than the ordinary ML pattern

**training data → fitted model → predictions**.

The companion paper supplies the underlying mathematical instance and verifier derivations, while the live competition package fixes exact serialization, file schema and runtime implementation. [Google v2][google-v2]

### Required ZIP layout

The live Kaggle submission specification accepts `.kmb` **or** `.kmx` circuits and requires this logical archive structure: [Kaggle data][kaggle-data]

```text
submission.zip
├── invsqrt.kmb             # or invsqrt.kmx
├── dqi.kmb                 # or dqi.kmx
└── dfthcsos/
    ├── angle_k_0.kmb       # or .kmx
    ├── angle_k_1.kmb
    ├── ...
    ├── angle_k_<K-1>.kmb   # indices start at 0, no gaps
    └── submission.npz
```

`submission.npz` stores the factorization arrays

```text
U
W
H2_I
H1_I
Hsym_lower
```

and the Givens-tree representation

```text
tree_edges
```

according to the live Kaggle specification. [Kaggle data][kaggle-data]

There must not be a redundant enclosing directory such as `submission/submission.zip contents...`; the named files are expected at the archive root and immediately under `dfthcsos/`. Chemistry angle indices must be contiguous from zero. [Kaggle data][kaggle-data]

The original research recorded a Kaggle estimate of roughly 45 minutes for scoring; treat that as a historical planning estimate and recheck it in G0. Resource limits beyond the explicitly documented chemistry 128-qubit constraint should therefore be regarded as **unspecified**, not inferred from local hardware or community reports. [Kaggle rules][kaggle] [Kaggle data][kaggle-data]

### Kickmix serialization and reproducibility

Qualtran documents two circuit formats. `.kmx` is the more human-readable form; `.kmb` is the binary format designed for performance. The current `.kmb` documentation describes a versioned little-endian packet format containing register targets, operation types, gate targets, condition bits, fixed-precision rotation angles and information tags. Rotation angles are represented with 128-bit fixed precision. [Qualtran source][qualtran]

Qualtran also provides `kmx2kmb` and `kmb2kmx` conversion commands. [Qualtran source][qualtran]

Google's inverse-square-root specification explicitly seeds randomized trajectories from the SHA-256 digest of the **canonical `.kmb` binary serialization** plus competition salt. [Google v2][google-v2]

Accordingly, a release pipeline should normalize every candidate into canonical `.kmb` before recording its identity. A deterministic source generator is insufficient if package/library changes produce different serialized bytes.

### Overall and benchmark metrics

The live competition ranks the geometric mean of relative improvements, so a large improvement on one task cannot completely compensate for making another task invalid. Any rejected or effectively infinite-cost component destroys the aggregate submission. [Kaggle rules][kaggle]

The per-benchmark objectives are:

\[
S_{\rm invsqrt}=Q C,
\qquad
C=N_{\rm Toffoli}+\frac{N_T}{4}
\]

with analytical pricing of fine `Z_POW` rotations; [Google v2][google-v2]

\[
S_{\rm DQI}
=
R(\varepsilon^+)Q^2T,
\qquad
R(\varepsilon)
=
\frac{\ln 2}
{-\ln\left(\frac12+2\sqrt{\varepsilon}\right)};
\]

[Google v2][google-v2]

and chemistry uses

\[
S_{\rm chem}=\lambda_{\rm eff}T_{\rm tot}Q_{\rm tot},
\qquad
\lambda_{\rm eff}=\sqrt{E_{\rm gap}(2\Lambda-E_{\rm gap})}.
\]

Here \(T_{\rm tot}\) includes both angle-oracle traversals plus modeled Outer/Inner state preparation and Givens costs. \(Q_{\rm tot}\) combines persistent state-preparation and angle-word registers (including the J angle words) with the maximum temporary workspace needed by Outer, Inner, or the angle circuits, which execute sequentially and share that workspace. It is **not capped at 128**. Each individual angle circuit must use at most 128 qubits. The old manuscript's capped-qubit expression must not be used as the v2 objective. See v2 §III.3.2 and §III.3.7. [Google v2][google-v2]

Chemistry also requires both residuals at most 0.020 Ha, fixed baseline symmetry parameters, finite metrics, \(\Lambda>49.0\) Ha, \(E_{\rm gap}>3.914898\) Ha, and \(0<E_{\rm gap}<2\Lambda\). The gap uses \(E_{\rm upper}=-22140.27335\) Ha including the core energy. Details are specified in the chemistry section below. These coefficient residual bounds are not a certificate of a 20 mHa many-electron energy error. [Google v2, §III.3.7][google-v2]

### Architecture of a robust implementation

```mermaid
flowchart TD
    SRC["Pinned sources: Kaggle metric + starter kit: Qualtran/kickmix commit: companion paper"]
    CONTRACT["Contract layer: schemas • constants • hashes: metric formulas • register contracts"]
    REF["Independent classical references"]

    INV["Inverse-sqrt compiler: approximation → phase circuit"]
    DQI["DQI compiler: GF arithmetic → BM/EEA → phase"]
    CHEM["Chemistry optimizer: DFTHC → angles/tree → QROM circuits"]

    STATIC["Static validation: registers • widths • gate legality"]
    VERIFY["Official/local verifier: trajectory tests + numerical checks"]
    SCORE["Resource accounting: Q • Toffoli • rotations • λeff • ε+"]
    ART["Canonical .kmb artifacts: submission.npz"]
    ZIP["Deterministic ZIP + SHA-256 manifest"]
    KAGGLE["Kaggle acceptance"]

    SRC --> CONTRACT
    CONTRACT --> REF
    REF --> INV
    REF --> DQI
    REF --> CHEM

    INV --> STATIC
    DQI --> STATIC
    CHEM --> STATIC

    STATIC --> VERIFY
    VERIFY --> SCORE
    SCORE --> ART
    ART --> ZIP
    ZIP --> KAGGLE

    KAGGLE -. regression evidence .-> CONTRACT
```

The central design principle is that **optimization candidates flow through the same verifier and artifact machinery from the beginning**. Verification should not be added after an optimizer has already made representation assumptions.

## Benchmark-by-benchmark technical analysis

### Inverse square root

#### Exact transformation and domain

For the competition default \(n_p=10\), the input register is 22 qubits wide and

\[
1\leq x\leq3(2^{10}-2)^2
=3,133,452.
\]

The required transformation is

\[
|x\rangle|0\rangle
\longmapsto
e^{2\pi i/\sqrt{x}}
|x\rangle|0\rangle.
\]

The paper specifies exactly one named 22-qubit quantum register `"x"`; all other qubits are scratch and must finish at zero, while `"x"` itself must be restored exactly. [Google v2][google-v2]

The output is therefore **phase-only**. There is no requirement to retain an explicit numerical representation of \(1/\sqrt{x}\).

That observation is strategically important: any intermediate numerical register is implementation machinery, not part of the contract, and can potentially be removed by a direct phase-oriented construction.

#### Verification

Every one of the 3,133,452 allowed \(x\) values is tested **64 times**, giving

\[
3,133,452\times64=200,540,928
\]

kickmix trajectories. The repeated shots exercise randomized HMR/R measurement outcomes during uncomputation. [Google v2][google-v2]

The verifier represents phase in turns modulo one using 64-bit fixed point and constructs the ideal answer using integer square-root arithmetic. Every trajectory must pass:

\[
|\Delta\theta(x)|
\leq
2^{-24}\frac{1}{\sqrt{x}}
\quad\text{turns}.
\]

There is **no statistical failure budget**: \(k=0\) is required. [Google v2][google-v2]

That means the correct development strategy is to perform an independent exhaustive numerical error scan over all \(3.13\) million \(x\)'s **before** running hundreds of millions of kickmix trajectories.

#### Reference implementation

Google's reference follows:

\[
x
\rightarrow
x_{\rm norm}
\rightarrow
\text{QROM+cubic initial approximation}
\rightarrow
\text{one Newton step}
\rightarrow
\text{scale restoration}
\rightarrow
Z_{\rm POW}\text{ phase}
\rightarrow
\text{uncomputation}.
\]

[Google v2][google-v2]

For the competition instance, Google reports:

- \(Q=260\);
- 7,735 Toffolis;
- one \(T\) gate;
- 37 non-Clifford `Z_POW` rotations;
- \(C=7,988\);
- \(QC\approx2.08\times10^6\);
- worst reported relative approximation error \(2.84\times10^{-8}\).

[Google v2][google-v2]

Fine rotations are not free simply because they appear as `Z_POW`. Clifford angles are free, \(T\)-angles count as \(T\)'s, while finer rotations receive an analytical synthesis charge depending logarithmically on the available phase-error margin. [Google v2][google-v2]

This creates an unusual optimization landscape: reducing arithmetic gates by producing many high-precision rotations can lose on the metric.

#### Executable phase-margin and rotation-cost contract

Define the phase error as the shortest wrapped distance in turns, using the evaluator's fixed-point comparison semantics. For $n_{\rm rot}>0$, v2 prices each fine rotation using

\[
m_{\min}=\min_x\left(2^{-24}/\sqrt{x}-|\operatorname{wrap}_{[-1/2,1/2)}(\theta(x)-1/\sqrt{x})|\right),
\qquad \epsilon_{\rm rot}=\frac{\pi m_{\min}}{n_{\rm rot}},
\]

\[
t_{\rm fine}=0.56\log_2(1/\epsilon_{\rm rot})+5.3
\quad\text{T-gates per fine rotation}.
\]

Reproduce the official gate classification, precision and cost aggregation; do not count fine-rotation charges twice. Test turns versus radians, phase wrap at $x=1$, normalization boundaries, near-zero margins, and the $n_{\rm rot}=0$ case according to the pinned implementation. Reject invalid margins rather than clipping them into a finite score. [Google v2, §III.1.3][google-v2]

Report margin both in turns and verifier fixed-point units. The smallest stated tolerance is approximately $3.37\times10^{-11}$ turns at the largest input; this alone does not demonstrate that binary64 is insufficient. Compare the actual fixed-point pipeline with a higher-precision reference where cancellation or rounding matters.

Optimize approximation, arithmetic widths and rotation count through this full cost equation. A smaller arithmetic error can make rotations cheaper, while an arithmetic gate saving that consumes almost all margin can lose overall. Nonuniform physical synthesis budgets are a separate optional research question; they must not replace the official equal-allocation pricing rule.

#### Gu et al. incompatibility

Gu et al.'s related Coulomb benchmark instead computes

\[
F(n_2)=\operatorname{round}\left(\frac{2^{24}}{\sqrt{n_2}}\right)
\]

from **six 8-bit coordinate registers** and adds it into a 25-bit accumulator, with an absolute numerical-error allowance. Their discovered design uses normalization and a 128-line piecewise-linear table and reports 1,140 Toffolis and 142 qubits versus a 6,355-Toffoli/252-qubit baseline. [Gu paper][gu-paper] [Gu Coulomb task][gu-coulomb]

The reported 9.9× TQ gain therefore does **not** mean Kaggle's inverse-square-root score can be reduced 9.9× by copying that circuit.

What transfers is:

- binary normalization;
- line rather than general-polynomial evaluation;
- coefficient fitting against exact integer semantics;
- table-index pruning;
- cheap lookup uncomputation.

What does **not** transfer is:

- coordinate differencing/squaring;
- the accumulator interface;
- its absolute-error metric;
- its TQ objective.

#### Recommended adaptation

A useful early experiment is a **normalized piecewise-affine phase generator**, subject to an explicit accuracy feasibility gate. Its Kaggle resource benefit is presently unproven.

For example, let \(f(x)=x^{-1/2}\), \(a=1\), \(b=1+1/128\), and \(m=(a+b)/2\). For any affine \(l\), if the absolute error at all three points is at most \(E\), then

\[
E\geq\frac{|f(a)-2f(m)+f(b)|}{4}\approx2.83\times10^{-6}.
\]

This is about 47.5 times \(2^{-24}\), even before using the tighter pointwise tolerance \(2^{-24}/\sqrt{x}\). Thus a purely affine approximation on that interval cannot meet the corresponding continuous-domain bound. This is a diagnostic for the proposed 128-equal-interval design, not a proof against every finite-input implementation. Adaptive intervals, larger tables, higher-degree approximations, and correction steps remain candidates. Check the actual normalized integer inputs and all arithmetic/phase errors exhaustively before assigning a benefit estimate or committing to circuit synthesis.

For each normalized interval, fit coefficients not merely to \(1/\sqrt{x}\) as a real function, but to the **actual finite-precision phase computation performed by the candidate circuit**. Then jointly search:

\[
(\text{number of intervals},
\text{index bits},
\text{local-coordinate bits},
\text{coefficient precision},
Q,
N_{\rm Toffoli},
n_{\rm rot})
\]

against the official \(QC\) metric.

Newton–Raphson should be treated as one algorithmic candidate rather than a sacred part of the reference. The companion paper itself explicitly identifies alternative approximation structures as promising optimization directions. [Google v2][google-v2]

### DQI / Reed–Solomon syndrome decoder

#### Exact coding problem

Google fixes

\[
(m,n,b,r)=(4095,70,12,2016),
\]

giving a dual Reed–Solomon code

\[
[4095,4025,71]_{2^{12}}
\]

and unique decoding radius

\[
\ell=35.
\]

The quantum syndrome occupies

\[
70\times12=840
\]

qubits. The classical measurement record \(c\) contains

\[
4095\times12=49,140
\]

bits. [Google v2][google-v2]

The field is exactly

\[
\boxed{
GF(2^{12})
=
GF(2)[\alpha]/
(\alpha^{12}+\alpha^6+\alpha^4+\alpha+1)
}
\]

using the little-endian polynomial basis

\[
(1,\alpha,\ldots,\alpha^{11}).
\]

Evaluation position \(j\) is \(\alpha^j\), and

\[
s_i=
\sum_{j=0}^{4094}
e_j\alpha^{(i+1)j},
\qquad i=0,\ldots,69.
\]

[Google v2][google-v2]

The circuit is not asked to output \(e\). It must realize the phase operation

\[
|s\rangle
\longmapsto
(-1)^{c\cdot\operatorname{bin}(e(s))}
|s\rangle,
\]

while restoring the syndrome and all work qubits. The verifier gives the candidate \(s\) and \(c\), while withholding the generating error vector \(e\). [Google v2][google-v2]

This is the key optimization opportunity: **decode only enough information to determine one parity bit**.

#### Reference decoder

Google's baseline is a synchronized reversible Extended Euclidean Algorithm. It solves

\[
\sigma(z)S(z)
\equiv
\Omega(z)\pmod{z^{70}},
\]

then performs a Chien search over all 4,095 positions. At a locator root, Forney's formula recovers the error symbol, after which selected bits contribute to the phase according to \(c\). Finally the arithmetic is uncomputed. [Google v2][google-v2]

The companion implementation uses 63-Toffoli quantum field multiplication and Itoh–Tsujii inversion. Google reports a reference total of 1,893 qubits and 5,725,461 Toffolis. [Google v2][google-v2]

Field inversion and synchronized EEA are plausible optimization targets, but the total does not identify the dominant removable cost. Before committing to BM, profile locator generation, Chien search, symbol recovery, random-mask phase extraction, cleanup, and peak live workspace under the Kaggle contract. The bottleneck can move when the locator architecture changes. Retain a baseline-relative complete-cost estimate rather than extrapolating a locator-only gain.

#### Exact sampling distribution and failure metric

DQI deliberately permits approximation.

The verifier samples error weight from the principal eigenvector distribution associated with DQI's optimal polynomial. At the competition parameters, Google reports

\[
E[\mathrm{wt}(e)]\approx31.05,
\qquad
P(\mathrm{wt}(e)=35)\approx2.8\%.
\]

Given \(w\), it samples \(w\) distinct positions uniformly and independent uniformly nonzero \(GF(2^{12})\) symbols. It then computes the syndrome and samples \(c\) uniformly. [Google v2][google-v2]

There are

\[
N=102,400
\]

shots. If \(k\) fail, the verifier computes a one-sided Clopper–Pearson upper bound \(\varepsilon^+\) at confidence

\[
1-2^{-128}.
\]

[Google v2][google-v2]

The score is

\[
\boxed{
S_{\rm DQI}
=
R(\varepsilon^+)Q^2T
}
\]

with

\[
R(\varepsilon)
=
\frac{\ln 2}
{-\ln(\tfrac12+2\sqrt{\varepsilon})}.
\]

A submission with

\[
\varepsilon^+\geq\frac1{16}
\]

receives no finite score. [Google v2][google-v2]

Even a circuit with **zero observed failures** does not obtain \(R=1\). Since

\[
(1-\varepsilon^+)^{102400}=2^{-128},
\]

Google obtains approximately

\[
\varepsilon^+\approx8.7\times10^{-4},
\qquad
R\approx1.19.
\]

[Google v2][google-v2]

**DQI repetition factor (replacement for the unavailable figure).** Values below are calculated from the stated formula, not measured circuit outcomes.

| Case | Certified error bound \(\varepsilon^+\) | \(R(\varepsilon^+)\) |
|---|---:|---:|
| Zero-failure upper bound | 0.0008660587 | 1.191260 |
| Illustrative bound | 0.0010000000 | 1.207490 |
| Illustrative bound | 0.0050000000 | 1.560901 |
| Illustrative bound | 0.0100000000 | 1.943358 |
| Illustrative bound | 0.0400000000 | 6.578813 |
| Near cutoff | 0.0600000000 | 68.267337 |
| Cutoff | 0.0625 | No finite score |

For zero failures in 102,400 shots, \(\varepsilon^+=0.0008660587302\) and \(R=1.191260465\).

This makes an important optimization rule mathematically explicit:

> approximate DQI is worthwhile only when the reduction in \(Q^2T\) exceeds the increase in \(R(\varepsilon^+)\).

Because \(Q\) is squared, a one-percent reduction in qubit count is worth approximately a two-percent reduction in Toffoli count before the error penalty is considered. Google makes the same observation in the companion metric discussion. [Google v2][google-v2]

#### Gu et al. Berlekamp–Massey result

Gu et al. replaced synchronized EEA with a carefully reversible Berlekamp–Massey recurrence. Their paper reports approximately

\[
5.1\times10^6\ T,\ 1938Q
\rightarrow
4.4\times10^5\ T,\ 1837Q,
\]

or roughly a 12× improvement in their \(TQ\) objective. [Gu paper][gu-paper]

Their released implementation reports 442,397 Toffolis and 1,837 peak qubits. It avoids materializing the 49,140-bit decoded error, instead computes the needed phase directly, and uses a reciprocal-polynomial trick to avoid repeated field division during its scan. [Gu RS task][gu-rs] [Gu paper][gu-paper]

This is the most promising published architecture for Kaggle—but several incompatibilities are decisive.

#### Finite-field incompatibility

Gu's released task uses

\[
GF(2)[x]/
(x^{12}+x^7+x^6+x^5+x^3+x+1),
\]

with \(x\) as its primitive element. [Gu RS task][gu-rs]

Kaggle uses

\[
GF(2)[\alpha]/
(\alpha^{12}+\alpha^6+\alpha^4+\alpha+1).
\]

[Google v2][google-v2]

Both fields are abstractly isomorphic, but their **bit-level representations and constant linear maps are not interchangeable**. Fixed multipliers, squaring networks, Chien-step constants, evaluation tables, syndrome fixtures and Forney constants have to be regenerated.

This is not merely a change to one polynomial literal.

#### Phase-mask incompatibility

Gu's released `dqi-reed-solomon` benchmark fixes a single 49,140-bit mask \(c\) generated by SHA-256 and compiles that instance into the task. [Gu RS task][gu-rs]

Kaggle instead samples a fresh random record \(c\) for each verifier shot. [Google v2][google-v2]

Therefore, optimizations that precompute parity structure specifically for the Gu mask cannot be transplanted unchanged.

The BM **locator engine** remains transferable. The final phase extraction must be generalized to variable \(c\).

#### Confidence-model incompatibility

Gu's paper tests 100,000 instances and accepts up to 100 detected failures; it derives a 97.5%-confidence bound and reports seven wrong signs for its Reed–Solomon solution. [Gu paper][gu-paper]

Kaggle's \(102,400\)-shot, \(1-2^{-128}\) confidence procedure is materially stricter and directly affects the score. [Google v2][google-v2]

Thus Gu's degree truncations and rare-input approximations must be **re-optimized under Kaggle's distribution and metric** instead of copied.

#### Recommended adaptation sequence

The safest DQI implementation path is:

**First**, reproduce Google's exact field encoding and write a purely classical encoder/decoder pair.

**Second**, port a **full, exact BM locator** to that field, with no Gu-specific truncations.

**Third**, reproduce the required phase for random \(c\) and prove/test that the syndrome and ancillas round-trip.

**Fourth**, introduce the reciprocal-derivative/direct-phase architecture.

**Only fifth**, experiment with coefficient cutoffs, truncated histories or rare-case omissions, because then any nonzero failure rate is intentional and measurable rather than an unknown bug.

This sequencing separates three possible sources of an error: field basis, decoder algorithm and approximation. Precede the full reversible implementation with a bounded cost/compatibility prototype; if random-mask phase extraction and cleanup erase the projected gain, stop or redirect the branch. Parity-only computation is already part of this plan. Soft-decoder literature is an optional lead only after demonstrating the same fixed syndrome input, required phase and verifier distribution; changing the task is not an optimization.

### DFTHC chemistry factorization and angle oracles

#### Nature of the benchmark

The chemistry benchmark is qualitatively different because the submission chooses part of the **classical mathematical representation** of the Hamiltonian in addition to its quantum lookup circuits.

The companion paper uses a FeMo-co electronic-structure instance with \(N=76\) orbitals and \(\eta=113\) electrons. The user supplies a DFTHC factorization characterized by dimensions \(R,B,C\), coefficients and rank-one vectors, plus a Givens tree and Boolean angle-oracle circuits. [Google v2][google-v2]

For each \((\rho,c)\),

\[
X_{pq}^{(\rho c)}
=
\sum_{b=1}^{B}
w_b^{(\rho c)}
u^{(\rho)}_{b,p}
u^{(\rho)}_{b,q},
\]

and the approximate two-body tensor is

\[
\widetilde h^{(2)}_{pqrs}
=
\sum_{\rho,c}
X_{pq}^{(\rho c)}
X_{rs}^{(\rho c)}.
\]

[Google v2][google-v2]

**Baseline ambiguity:** v2 retains an earlier warning that the reference factorization may not satisfy the accuracy requirements, but §III.3.7 says the original baseline passes with unchanged score. These statements are not silently reconciled here. Reproduce the supplied baseline under the pinned official evaluator before treating it as valid or allocating a new factorization search to repair it. [Google v2][google-v2]

#### Numerical acceptance

Keep the supplied symmetry parameters fixed:

\[
S=S_0,\qquad\beta_1=\beta_{1,0}.
\]

They are not optimization variables. Decode vectors from actual emitted angle words before evaluating either residual. Using the reconstructed \(X^{(\rho c)}\), the v2 two-electron check is

\[
\epsilon_2=
\left\|\widetilde h^{(2)}-h^{(2)}-
\frac{S_0\otimes I+I\otimes S_0}{2}\right\|_F
\leq0.020\ \mathrm{Ha}.
\]

The one-electron check compares the reconstructed transformed one-electron tensor with its target:

\[
\epsilon_1=\left\|\widetilde h^{(1)\prime}-h^{(1)\prime}\right\|_F
\leq0.020\ \mathrm{Ha}.
\]

The transformed target uses the fixed symmetry parameters and the candidate factors; match decoded one-body vectors and eigenvalues as prescribed by the official verifier. These are coefficient-space residuals, not many-electron energy-error guarantees. Use §III.3.7, equations (74)–(75), rather than copying the later unshifted diagnostic expression without reconciling its convention. [Google v2][google-v2]

The gap is

\[
E_{\rm gap}=E_{\rm upper}-E_{\rm SOS},\qquad
E_{\rm upper}=-22140.27335\ \mathrm{Ha}
\]

with the reference energy **including the core energy**. Acceptance requires finite metrics and all of

\[
\Lambda>49.0\ \mathrm{Ha},\qquad
E_{\rm gap}>3.914898\ \mathrm{Ha},\qquad
0<E_{\rm gap}<2\Lambda.
\]

Apply strict inequalities as written; do not clamp invalid values to a floor. Every angle circuit must have at most 128 qubits. Then evaluate

\[
\lambda_{\rm eff}=\sqrt{E_{\rm gap}(2\Lambda-E_{\rm gap})},\qquad
S_{\rm chem}=\lambda_{\rm eff}T_{\rm tot}Q_{\rm tot}.
\]

The full modeled cost includes simulated angle loading and unloading, state preparation, Givens rotations, persistent registers, and shared temporary workspace. A low-rank factorization can still have a poor total score. [Google v2, equations (44), (74)–(78)][google-v2]

This is a constrained **co-design problem**, not simply a search for the smallest approximation rank.

#### Givens-tree contract

The submission supplies a rooted, child-ordered tree over the \(N\) orbitals. Edges must be enumerated in parent-before-child order; sibling order matters because incident rotations need not commute. [Google v2][google-v2]

Starting with

\[
u=(1,0,\ldots,0),
\]

an edge \((p\rightarrow q)\) with angle \(\theta\) updates

\[
(u_p,u_q)
\leftarrow
(\cos\theta\,u_p-\sin\theta\,u_q,
 \sin\theta\,u_p+\cos\theta\,u_q).
\]

Google's `TreeMajoranaCoefficients` mapping therefore reconstructs the vector represented by the quantized angle sequence in \(O(N)\) classical work per vector. [Google v2][google-v2]

That means **the verifier judges the vectors represented by the emitted angle words**, not the ideal floating-point vectors from which those words were originally derived.

#### Representation stability before quantization

Quantization-aware optimization must also control equivalent representations. For a real vector, $u$ and $-u$ have the same outer product, but can yield different angle words. Consistently permuting factor rows and their associated coefficients can preserve a tensor while changing address order and table structure. These mathematical observations do not establish that every such transformation preserves the submitted format, all cost terms, or the evaluator's matching conventions.

Define deterministic sign and ordering policies, explicit zero-component angle conventions, and rounding/wrap rules before tree extraction. Test near-zero tree components and nearly degenerate one-electron eigenspaces with small perturbations. Compare reconstructed matrices or invariant subspaces where mathematically appropriate, while still satisfying the official eigenvector matching procedure. Record numerical-library and LAPACK/backend identity as part of reproducibility. [NumPy eigenvalue documentation][numpy-eigh]

Separate canonicalization for deterministic rebuilding from an optional search over legal equivalent representations. Recompute the entire reconstructed Hamiltonian, feasibility checks and cost after every transformation. Freeze $S_0$ and $\beta_{1,0}$ throughout; representation changes do not authorize symmetry-shift optimization.

#### Angle-oracle contract and quantization

The companion specification describes each `Angle_k` as a kickmix Boolean oracle with named selection and target data. The selection width is

\[
\left\lceil\log_2(N+RB)\right\rceil,
\]

where the first \(N\) addresses represent one-body vectors and the remaining \(RB\) represent two-body vectors. Angle words use \(\beta\)-bit fixed-point encoding for values in \([0,2)\), i.e. one integer bit and \(\beta-1\) fractional bits. [Google v2][google-v2]

For batch size \(J\),

\[
K=
\left\lceil\frac{N-1}{J}\right\rceil.
\]

`Angle_0` loads the first batch; subsequent oracles update the same storage with the XOR difference to the next batch. Reverse traversal returns the angle storage to zero. \(J=1\) corresponds to streaming a single angle and \(J=N-1\) to loading all angles simultaneously. [Google v2][google-v2]

This makes \((\beta,J,\mathcal T)\) a real resource tradeoff:

- larger \(\beta\) improves factorization fidelity but widens QROM words;
- larger \(J\) can lower repeated lookup/control overhead but increases qubits;
- tree topology changes the angle data, its compressibility and Givens cost.

The documented 128-qubit ceiling applies to each angle circuit, not to the full modeled block encoding. Release verification uses **64 measurement samples per valid vector address**, with forward/reverse checks of output words, preserved addresses, clean workspace, and corrected phases. [Google v2, §III.3.7][google-v2]

#### Gu et al. chemistry incompatibility

Gu et al.'s chemistry circuit is for **Fe\(_2\)S\(_2\)**, 40 system qubits and a 41,052-row alias table. Its operation is an alias-selection followed by Pauli SELECT and cleanup. The discovered design exploits symmetry frames, repeated lookup subtrees, a structured alias schedule and measurement-based uncomputation to improve the benchmark's TQ cost by about 4.1×. [Gu chemistry task][gu-chem] [Gu paper][gu-paper]

It is therefore not the Kaggle chemistry problem.

Still, its **lookup-compression mechanisms** are highly relevant. The right adaptation is:

\[
\text{Kaggle angle table}
\rightarrow
\text{analyze repeated prefixes/subtrees/deltas}
\rightarrow
\text{compile compressed decision structure}
\]

rather than attempting to port its Hamiltonian table.

**Related-task results (replacement for the unavailable figure).** These are Gu et al.'s reported \(TQ\) improvements, not Kaggle score improvements. [Gu paper][gu-paper] [Released tasks][gu-repo]

| Related task | Reported \(TQ\) gain | Main Kaggle mismatch |
|---|---:|---|
| Reed–Solomon | Approximately 12× | Field polynomial, fixed phase mask, statistics, and objective |
| Coulomb potential | Approximately 9.9× | Coordinate-to-accumulator interface and error contract |
| Fe₂S₂ chemistry | Approximately 4.1× | Hamiltonian, alias selection, and Pauli-SELECT interface |

## Candidate algorithms and compatibility analysis

The following table separates **known resource evidence** from **expected Kaggle benefit**. "Expected benefit" is an engineering assessment; it is not a claimed leaderboard improvement.

| Algorithm / optimization | Primary source | Kaggle compatibility issue | Expected benefit | Implementation complexity | Verification difficulty |
|---|---|---|---|---|---|
| Google cubic initial approximation + one Newton step | [Companion paper](https://arxiv.org/abs/2610.23832v2) [Google v2][google-v2] | Native reference; rotation cost still important | Baseline / regression oracle | Medium | Low–medium; exhaustive domain |
| Normalized piecewise-linear inverse square root | [Gu et al.](https://arxiv.org/abs/2610.22367) [Gu paper][gu-paper] | Gu writes a numerical accumulator, not Kaggle phase; different error metric | **Unproven**; numerical feasibility must precede resource forecasting | Medium–high | Medium; exhaustive \(3.13\)M-point error analysis |
| Piecewise polynomial without Newton refinement | Google explicitly suggests alternative approximation structures [Google v2][google-v2] | Must jointly optimize coefficient precision and fine rotations | Medium–high | Medium | Medium |
| Exact/SelectSwap table for inverse-square-root phase data | QROM family; Google/Gu lookup architectures [Google v2][google-v2] [Gu paper][gu-paper] | Large domain; table storage/routing may dominate | Medium as a boundary/benchmark, possibly useful after normalization | Medium | Low mathematically, medium circuit-wise |
| Synchronized EEA DQI | [Google companion](https://arxiv.org/abs/2610.23832v2) [Google v2][google-v2] | Native but expensive | Baseline only | High | Medium |
| Reversible Berlekamp–Massey | [Gu et al.](https://arxiv.org/abs/2610.22367) [Gu paper][gu-paper] | Must rebase GF polynomial; released version also assumes different phase setup | Promising; Kaggle benefit unmeasured pending complete-cost prototype | High | High |
| BM + direct parity + reciprocal-derivative polynomial | [Gu implementation](https://github.com/andigu/uncompute/tree/main/tasks/dqi-reed-solomon) [Gu RS task][gu-rs] | Fixed-mask portions must become compatible with random \(c\) | Promising only if measured random-mask and cleanup costs preserve the gain | Very high | Very high |
| Truncated/approximate BM | Gu's bounded-error design [Gu paper][gu-paper] | Kaggle uses different sampling/confidence/score | Potentially high, but only after exact implementation | High | **Very high** because error directly enters \(R\) |
| Straight QROM angle oracle | Google reference [Google v2][google-v2] | Native; probably not optimal | Baseline | Medium | Medium |
| Repeated-subtree / trie-like QROM | Gu Fe\(_2\)S\(_2\) lookup ideas [Gu chemistry task][gu-chem] | Need discover repetition in Kaggle angle/delta tables | **High** where tables compress well | High | Medium |
| Measurement-based QROM uncomputation | Both Google and Gu kickmix designs [Google v2][google-v2] [Gu paper][gu-paper] | Must preserve exact correction phases | Medium–high | Medium | High; analytical correction checks plus exhaustive small-primitive and sampled full-circuit tests |
| Joint \(R,B,C,\beta,J,\mathcal T\) optimization | Google DFTHC formulation [Google v2][google-v2] | Large mixed discrete/continuous search | **Very high** potential; attacks \(\lambda_{\rm eff}\), \(T_{\rm tot}\), and \(Q_{\rm tot}\) together | Very high | Very high |
| Quantization-aware factorization refinement | Derived directly from Google's reconstruction verifier [Google v2][google-v2] | Objective is nonsmooth after rounding angles | **High** because naïve quantization can destroy a good continuous factorization | Very high | High |

Three priorities emerge.

**First:** BM adaptation is a promising related-task architecture. Its Kaggle benefit remains unmeasured until the complete random-mask circuit, cleanup and peak workspace are costed.

**Second:** inverse square root is the best place to establish a fast end-to-end optimization loop because its mathematical oracle can be evaluated exhaustively.

**Third:** chemistry offers a large design space, with substantial risk of spending effort around an invalid or poorly normalized factorization. Measure the split among normalization, angle lookup, modeled state preparation and Givens costs before deciding whether factorization or circuit engineering deserves priority. Explicit lookup space/gate tradeoffs are established in the literature, but their benefit depends on the actual table and constraints. [Lookup tradeoffs][lookup-tradeoffs]

## Prioritized implementation roadmap

### Gate philosophy

A gate is not "finished" when a candidate algorithm appears to work. It is finished only when the downstream acceptance property has been demonstrated.

The first-release dependencies are:

```mermaid
flowchart TD
    G0["G0: Freeze contract and validate reference"]
    G1["G1: Independent references"]
    OPT["Improve one selected benchmark"]
    BASE["Retain accepted references for other tasks"]
    G5["G5: Verify complete archive and release"]
    G0 --> G1
    G1 --> OPT
    G0 --> BASE
    OPT --> G5
    BASE --> G5
```

G2, G3, and G4 are optional optimization workstreams after G1. Their acceptance criteria below define success for each workstream; they are not three simultaneous prerequisites for G5. All three submitted components must nevertheless be valid. If one benchmark's cost halves while the others retain accepted reference costs, the aggregate improvement is \(2^{1/3}\approx1.260\).

The full program's 79–126 person-day budget covers all three workstreams. A first-release path through G0, the conservatively budgeted full G1, G2, and G5 totals **27–41 person-days** by addition. This is a planning range, not a guarantee of an improvement or a newly estimated minimum; a narrower G1 scope may reduce it, while evaluator problems may increase it.

The numbers are **person-day estimates**, not source-derived facts. They assume an engineer/researcher already competent in Python, reversible circuits and numerical testing. Chemistry optimization-compute time is excluded because compute resources were left unspecified.

### Bounded opportunity screen before a workstream commitment

After baseline acceptance and the relevant independent reference checks, run a small complete-cost prototype for each seriously considered workstream. Record component gate counts, peak live workspace, build time, evaluation time, numerical margins and the full official objective. For chemistry, include modeled components rather than inventing standalone submitted circuits for them.

Before starting each prototype, record a maximum engineer-time/compute budget, experiment count, minimum worthwhile gain, and stop criteria. Stop or redirect when compatibility fails, feasibility is absent, or complete cost shows no credible improvement. Budget values depend on G0 measurements and available hardware; none are fabricated here. Retain unsuccessful evidence and the accepted baseline.

The existing person-day ranges remain provisional planning estimates. The checks below become required work, but no claim is made that their effort has been measured or fits unchanged within those ranges. Re-estimate the selected path after G0 and the opportunity screen; scope out optional experiments or revise the schedule rather than silently dropping verification.

### G0 — freeze the live contract

**Effort: 3–5 person-days, shared infrastructure.**

Pin:

- current Kaggle Data/Evaluation text and full metric notebook;
- starter-kit files and checksums;
- a specific Qualtran/kickmix commit;
- Python, NumPy and compiler/toolchain versions;
- the reference submission.

Generate a machine-readable `contract.json` containing every benchmark constant, register width, threshold and formula, including phase units/wrapping, scoring edge cases and valid input/initialization assumptions. Produce baseline component-cost and runtime/memory profiles.

The unchanged baseline is a positive control. Also establish targeted negative controls: known-invalid artifacts must fail for the expected reason. A baseline score alone cannot show that every validation check is active; see the mutation-test matrix below.

The decisive G0 acceptance test is:

> the unmodified reference ZIP is accepted by the pinned local scoring stack and reproduces the documented baseline score of 1.0 to the expected precision.

Kaggle explicitly identifies the supplied artifact as the reference scoring 1.0. [Kaggle data][kaggle-data]

The full metric implementation is linked from the competition page, but its notebook body was not exposed by the public crawler used for this report. For implementation purposes that notebook should therefore be downloaded and pinned during G0 rather than reconstructed from prose. [Kaggle rules][kaggle]

### G1 — independent mathematical reference layer

**Effort: 8–12 person-days.**

Estimated split:

| Work | Person-days |
|---|---:|
| Inverse-square-root exact phase/error oracle | 2 |
| GF\((2^{12})\), syndrome encoder and classical RS decoder | 3–4 |
| Chemistry tensor/tree/quantization reconstruction | 3–5 |
| Explicit integration/reconciliation contingency | 0–1 |
| **G1 total** | **8–12** |

Do not make these references use the same helper functions as the circuit generators. Independence is what makes them useful. Include independently checked extreme-tail probability fixtures, wrapped-phase and rotation-cost fixtures, chemistry representation/rounding cases, and validator negative controls. Document any shared dependency that can create a common-mode failure.

**Exit conditions:**

Inverse-square-root oracle agrees with Google's exact fixed-point ideal-phase computation on boundary and randomized cases.

DQI reference encodes randomly generated weight-\(\le35\) errors to syndromes and recovers them; field multiplication/inversion agrees with a separately implemented polynomial model. Extreme-tail confidence fixtures pass independent high-precision checks and reconcile with the official scorer.

Chemistry reference reconstructs vectors from **quantized angle words**, freezes the supplied symmetry parameters, includes the two-electron symmetry shift, and reproduces reference-verifier residuals, energy gap, and full modeled costs.

### G2 — inverse-square-root optimization

**Effort: 10–16 person-days.**

Suggested sub-budget:

| Activity | Effort |
|---|---:|
| Reproduce reference resource numbers | 2–3 pd |
| Exhaustive numerical harness | 1–2 pd |
| Piecewise-linear/table search | 3–5 pd |
| Direct-phase / rotation optimization | 2–3 pd |
| kickmix implementation and full verification | 2–3 pd |

Evaluate at least four families:

1. current cubic + NR reference;
2. fewer-coefficient polynomial;
3. normalized piecewise-affine;
4. table/affine hybrid.

Before circuit synthesis, reject approximation families that fail the exhaustive numerical accuracy gate. The candidate-selection objective should be **official \(QC\)**, including the executable remaining-margin rotation price, not Toffolis alone. Require the complete-cost opportunity screen before the broad sweep.

**G2 acceptance:** all \(3,133,452\) inputs have positive numerical phase margin; all official 64-shot trajectories pass; resource score improves over the reference.

### G3 — Kaggle-compatible BM DQI

**Effort: 22–35 person-days.**

Suggested sequence:

| Activity | Effort |
|---|---:|
| Kaggle-field arithmetic library | 3–5 pd |
| Exact classical BM differential tests | 2–3 pd |
| Reversible locator circuit | 6–9 pd |
| Random-\(c\) phase recovery | 4–7 pd |
| Cleanup/workspace reduction | 3–5 pd |
| Approximation/truncation experiments | 2–4 pd |
| Official 102,400-shot score runs | 2 pd |

The first milestone is **not** Gu's 442k Toffolis. It is a correct BM circuit under the Kaggle polynomial and random phase record.

Before the full circuit build, pass the bounded random-mask/cleanup cost prototype. After correctness, optimize against measured component costs.

Because the metric contains \(Q^2\), retain several Pareto candidates rather than selecting the lowest-Toffoli one prematurely.

**G3 acceptance:** the exact-algorithm BM branch runs with zero observed failures under the official verifier; this is recorded as sampled circuit acceptance, not a proof of implementation exactness. Any approximate branch has an explicit failure taxonomy, stable and independently checked confidence calculation, and improvement in the complete \(R(\varepsilon^+)Q^2T\) metric. Freeze the selected artifact before independent confirmation, retain separate development/confirmation/official results, and investigate a failed confirmation before any release.

### G4 — DFTHC factorization and angle-QROM co-design

**Effort: 30–50 person-days**, excluding potentially large optimizer CPU/GPU time.

Suggested split:

| Activity | Effort |
|---|---:|
| Reproduce numerical verifier and reference quantities | 4–6 pd |
| Refine/search valid factorizations after baseline acceptance is measured | 7–12 pd |
| Quantization-aware angle generation | 4–6 pd |
| Tree-topology search | 3–5 pd |
| Batch-size \(J\) and precision \(\beta\) search | 3–5 pd |
| Structured/compressed QROM compiler | 6–10 pd |
| Integrated scoring and regression | 3–6 pd |

First pass a bounded component-cost and representation-stability experiment. Measure angle-table/delta repetition and compare small compiled lookup variants before investing in a compression compiler. The gate may favor lookup-only improvement on accepted baseline factors, or justify factorization work; it does not assume either bottleneck.

The objective should be evaluated **after quantization**:

\[
(R,B,C,\Theta)
\rightarrow
(\mathcal T,\theta)
\rightarrow
\mathrm{quantize}_{\beta}
\rightarrow
\mathrm{Angle}_k
\rightarrow
\widetilde H
\rightarrow
(\epsilon_1,\epsilon_2,\Lambda,E_{\rm gap},\lambda_{\rm eff})
\rightarrow
T_{\rm tot}Q_{\rm tot}\lambda_{\rm eff}.
\]

Here \(\Theta\) contains only permitted factorization parameters; \(S_0\) and \(\beta_{1,0}\) remain fixed. Optimizing continuous \(\Theta\) and checking quantization afterward is likely to waste search effort near the 20 mHa boundary.

I recommend targeting internal numerical margins such as

\[
\epsilon_1,\epsilon_2\lesssim 15\text{–}17\ {\rm mHa}
\]

rather than deliberately sitting at 19.99 mHa; that margin is an engineering recommendation, not an official threshold.

**G4 acceptance:** all live chemistry validity checks pass on values reconstructed from the actual emitted oracle outputs, every angle circuit is at most 128 qubits, and the complete official chemistry cost is lower than reference.

### G5 — deterministic release

**Effort: 6–8 person-days.**

G5 may begin after any one selected workstream yields an improvement; use the validated, pinned reference artifacts for other benchmarks. Rebuild generated artifacts and reproduce retained reference bytes from their pinned distribution. G5 is complete only when a clean machine can:

1. rebuild every artifact;
2. reproduce its canonical `.kmb` SHA-256;
3. reproduce all `submission.npz` arrays bit-for-bit;
4. build the ZIP deterministically;
5. extract that ZIP into a clean directory;
6. rerun every validator against the extracted files;
7. obtain an accepted Kaggle score;
8. retain the frozen-candidate confirmation record, mutation-test results and explicit scope of each correctness claim.

The official release run is not replaced by local confirmation. A rejected confirmation reopens development; a new candidate requires a new frozen confirmation record.

### Illustrative full-program sequence (optional)

```mermaid
timeline
    title Verification-driven development sequence
    G0 : Freeze competition, metric, starter-kit and kickmix versions
       : Reproduce reference ZIP
    G1 : Independent inverse-sqrt oracle
       : Independent GF / RS implementation
       : Independent chemistry reconstruction
    G2 : Inverse-sqrt approximation search
       : Full exhaustive verification
    G3 : Rebased exact BM decoder
       : Random-c phase extraction
       : Approximate-decoder experiments
    G4 : Valid DFTHC factorization
       : Quantization/tree/batch search
       : Compressed angle QROM
    G5 : Clean rebuild
       : Hash manifest
       : ZIP extraction regression
       : Kaggle acceptance
```

The timeline describes the optional full program, not a mandatory pre-release sequence. Multiple contributors can pursue G2, G3, and G4 independently after G1. For one person, begin with one measured opportunity; inverse square root is convenient for establishing the numerical testing loop. Release an accepted improvement before committing to every remaining workstream.

## Risk register

| Rank | Risk | Why it matters | Mitigation | Required acceptance test |
|---:|---|---|---|---|
| **1** | **Live contract/version drift** | Qualtran/kickmix and Kaggle metric are active software; the original report mixed paper versions, and v2 clarifies chemistry accounting while retaining conflicting baseline statements. [Google v2][google-v2] [Kaggle data][kaggle-data] | Pin metric notebook, starter kit, Qualtran commit and hashes; store live rules snapshot. | Unmodified reference reproduces score 1.0 under pinned environment. |
| **2** | **Wrong DQI field representation** | Gu and Kaggle use different irreducible polynomials, so bit-level arithmetic constants differ. [Gu RS task][gu-rs] [Google v2][google-v2] | Generate all constants from the Kaggle modulus; no copied Gu constant tables. | Exhaustively validate multiplication by each fixed power used by the circuit; randomized multiplication/inversion and syndrome tests. |
| **3** | **Fixed-mask logic accidentally retained in DQI port** | Gu's released task bakes a fixed \(c\) into the circuit; Kaggle samples \(c\). [Gu RS task][gu-rs] [Google v2][google-v2] | Treat \(c\) as an independent test dimension from day one. | For each syndrome, test multiple independent masks; parity must match classical \(c\cdot e\). |
| **4** | **Approximate BM looks cheap but loses through \(R(\varepsilon^+)\)** | Kaggle statistically penalizes decoding failures and gives no finite score beyond \(\varepsilon^+\ge1/16\). [Google v2][google-v2] | Maintain exact control candidate; calculate official CP bound for every approximate variant. | Candidate only merges if complete \(R Q^2T\) improves with official \(N=102400\). |
| **5** | **Chemistry factorization passes continuously but fails after angle quantization** | The verifier reconstructs vectors from finite-precision angle words before evaluating Hamiltonian quality. [Google v2][google-v2] | Put quantization inside optimizer; maintain numerical margin from 20 mHa threshold. | Reconstruct solely from emitted oracle words and recompute both Frobenius checks. |
| **6** | **Angle-QROM or MBU has hidden dirty ancillas/phase errors** | Verifier checks clean scratch and phase trajectory-by-trajectory. [Google v2][google-v2] [Kaggle rules][kaggle] | Exhaust all measurement branches only for tractable small primitives; sample full-circuit trajectories, analytically verify correction logic, and check static liveness. Exhausting m independent binary measurements can require 2^m branches. | Official forward/reverse tests at 64 measurement samples per valid address show correct words/phases, preserved addresses, and zero scratch. |
| **7** | **Artifact/hash nondeterminism** | Challenge seeds depend on circuit bytes; a byte change generates a different test stream. [Google v2][google-v2] | Canonical `.kmb` as artifact of record; pin serializer; SHA-256 manifest; deterministic numeric generation. | Two clean rebuilds on isolated environments produce identical per-file hashes. |
| **8** | **Runtime/RAM or ZIP/schema failure despite mathematical correctness** | Scoring is computationally substantial and live chemistry rejects >128-qubit circuits; other practical resource ceilings are not fully specified publicly. [Kaggle rules][kaggle] [Kaggle data][kaggle-data] | Profile peak memory/runtime, validate schemas before simulation, keep safety margin, test extracted final archive. | ZIP passes local preflight, full verifier within acceptable resources, then an actual Kaggle submission is accepted. |
| **9** | **Extreme-tail scoring instability** | Forming $1-2^{-128}$ in binary64 yields exactly 1 and can break inverse-CDF calculations. | Use checked upper-tail/log-domain methods and explicit edge cases. | High-precision fixtures, monotonicity and official-scorer agreement. |
| **10** | **Noisy/adaptive candidate selection** | Reused development samples or different hash streams can obscure real DQI improvements. | Common development fixtures; frozen-candidate independent confirmation; record all experiments. | Separate development, confirmation and official results with failure categories. |
| **11** | **Wrong optimization priority** | Related-task counts or locator-only savings omit random-mask, cleanup and modeled costs. | Component profiles and bounded complete-cost prototypes. | Measured feasible gain before major workstream investment. |
| **12** | **Overstated correctness or ineffective validator** | A passing reference or zero observed failures is not proof of all intended properties. | Explicit contract/proof scope and targeted mutation tests. | Each known defect is rejected for the intended reason; claim labels match evidence. |
| **13** | **Unstable chemistry representation** | Signs, ordering, degeneracies and angle rounding can change bytes, compression and feasibility. | Legal deterministic conventions and perturbation/boundary tests. | Same pinned rebuild; full reconstructed checks after every transformation. |
| **14** | **Incomplete rotation pricing** | Arithmetic savings can consume margin and increase fine-rotation cost. | Implement the official allocation with correct phase units and edge cases. | Score/margin fixtures and complete $QC$ comparison. |

For the full program, DQI adaptation and chemistry co-design carry substantial technical risk. For a first release, measure baseline acceptance and optimize one task; retained accepted references reduce exposure to the other workstreams. Reproducibility remains a shared requirement.

## Verification experiments, statistical procedures, and CI

### Inverse-square-root experiments

The core experimental database should contain one row per candidate with:

\[
(Q,\ N_{\rm Toffoli},\ N_T,\ n_{\rm rot},
\min_x m(x),
\max_x |\Delta\theta(x)|,
C,\ QC,\ \text{artifact hash})
\]

where

\[
m(x)
=
2^{-24}/\sqrt{x}
-
|\Delta\theta(x)|
\]

is the remaining phase margin.

Recommended approximation sweep:

| Variable | Candidate values / strategy |
|---|---|
| Approximation family | cubic+NR; quadratic; affine; affine+small correction |
| Normalization | leading-bit / paired-bit normalization |
| Mantissa index bits | search rather than hard-code |
| Local-coordinate bits | search |
| Coefficient width | search per interval/family |
| Newton steps | 0 or 1 initially |
| Lookup uncompute | reverse lookup vs MBU |
| Phase construction | accumulator-based vs direct bitwise phase |

The **exact verification procedure** should be:

**Numerical unit layer:** for every \(x=1,\ldots,3,133,452\), reproduce the candidate's integer/fixed-point arithmetic without kickmix, compute exact verifier target phase and assert strict positive margin.

**Boundary layer:** separately retain worst cases, interval boundaries, powers of two and neighbors, \(x=1\), and \(x=3,133,452\) as regression fixtures.

**Circuit layer:** test named-register preservation and every scratch wire.

**Release layer:** run the official 64 shots per \(x\), all \(200,540,928\) trajectories; any failure blocks release. Google's verifier requires zero failures. [Google v2][google-v2]

A particularly useful experiment is to plot resource cost against **minimum error margin**. A candidate that saves 3% in \(QC\) while leaving only a one-unit fixed-point margin is less robust to implementation changes than one with similar cost and a comfortable margin.

### DQI experiments

#### Finite-field tests

Create three independent implementations:

1. direct polynomial reduction modulo
   \[
   \alpha^{12}+\alpha^6+\alpha^4+\alpha+1;
   \]
2. optimized classical field operations;
3. kickmix circuit operations.

Then test identities

\[
a(b+c)=ab+ac,
\]

\[
a^{4096}=a,
\]

and for \(a\ne0\),

\[
aa^{-1}=1.
\]

Use all 4096 values for unary maps such as squaring/inversion when computationally convenient, and randomized pairs for multiplication.

#### Encoder/decoder differential tests

Generate errors for every weight \(w=0,\ldots,35\), not just the dominant DQI distribution.

For each error:

1. compute syndrome by Google's exact convention;
2. decode with baseline classical EEA;
3. decode with classical BM;
4. compare locator roots and recovered \(e\);
5. choose multiple random \(c\)'s;
6. assert
   \[
   p_{\rm circuit}=c\cdot\operatorname{bin}(e)\pmod2.
   \]

The explicit weight-35 tests are essential because Kaggle draws them about 2.8% of the time—far too frequently to ignore. [Google v2][google-v2]

#### Exact versus approximate BM

Maintain two binaries/circuit generators:

```text
dqi_exact
dqi_approx
```

The exact implementation is the regression oracle.

Every proposed pruning operation should log the condition under which the approximate path diverges from exact BM. This allows error probability to be studied as a property of a **specific approximation**, rather than merely observing a final wrong phase.

#### Candidate selection, confirmation and failure taxonomy

Use common local syndrome/mask fixtures for paired development comparisons, with explicitly recorded measurement seeds and sampling distribution. Stratified stress tests across weights are valuable diagnostics, but their unweighted failure count is not an official-distribution failure estimate.

After selecting a candidate, freeze its bytes and run an independent, previously unused confirmation sample drawn from the prescribed distribution. Record sample size and confidence procedure separately from the official $N=102400$ run. Confirmation used to tune a candidate becomes development evidence; freeze and confirm the revised candidate again. Keep the official hash-seeded acceptance test distinct.

Do not claim that a modest sweep automatically invalidates the stated $1-2^{-128}$ confidence. For $M$ fixed valid tests a union bound uses $M\alpha$; adaptive data reuse needs separate treatment. The practical goals are stable candidate ranking, auditable experiments and detecting development overfitting. This protocol is an engineering recommendation, not a change to Kaggle's scorer.

Log decoder disagreement, wrong phase, named-register corruption and dirty-workspace failures separately. If a mask-independent decoder returns a wrong vector with nonzero difference $d$, uniform $c$ gives

\[
\Pr_c[c\cdot d=1]=1/2.
\]

Consequently, decoder disagreement is not the same as the scored trajectory-failure rate. This identity does not transfer unchanged to mask-dependent logic or other failure categories. Apply the official confidence calculation to the official trajectory-failure event.

#### Exact Clopper–Pearson procedure

For observed \(k\) failures out of

\[
N=102400,
\]

compute \(\varepsilon^+\) as the solution of

\[
\sum_{j=0}^{k}
{N\choose j}
(\varepsilon^+)^j
(1-\varepsilon^+)^{N-j}
=
2^{-128}.
\]

Then evaluate

\[
R(\varepsilon^+)
=
\frac{\ln2}
{-\ln(\frac12+2\sqrt{\varepsilon^+})}.
\]

[Google v2][google-v2]

For \(k=0\), use the exact closed form

\[
\varepsilon^+
=
1-2^{-128/N}.
\]

Never substitute the empirical rate \(k/N\) into \(R\). In particular, \(k=0\) does **not** imply \(\varepsilon^+=0\). [Google v2][google-v2]

#### Numerically stable confidence-bound implementation

Keep $\alpha=2^{-128}$ directly. In ordinary binary64, `1.0 - 2.0**-128 == 1.0`; do not feed that rounded value to an inverse CDF. For $0\le k<N$, a candidate implementation is an independently checked upper-tail inversion such as `beta.isf(alpha, k + 1, N - k)`, or a log-domain solution of the binomial equation. For $k=N$, the upper bound is 1 and no finite score is possible. SciPy exposes inverse-survival functions, but its presence alone does not certify every extreme-tail result. [SciPy beta documentation][scipy-beta]

For $k=0$, use the stable special case:

```python
from math import expm1, log

N = 102400
alpha = 2.0 ** -128
p_upper = -expm1(log(alpha) / N)
```

This independently reproduces $p_{\rm upper}=0.0008660587301657926$ and $R=1.1912604648115832$ at $N=102400$. Test zero failures, small positive counts, counts around the $1/16$ cutoff, and all failures; require monotonicity, high-precision agreement and reconciliation with the pinned evaluator. Reject non-finite/invalid inputs. Near the cutoff, use a numerically stable logarithm for $R$ and check its sensitivity. Never silently substitute a locally corrected formula for an official implementation discrepancy; record and resolve it in G0.

A useful DQI optimization report should present Pareto points in the coordinate system

\[
(Q,\ T,\ k,\ \varepsilon^+,\ R,\ RQ^2T).
\]

This immediately exposes false savings from aggressive approximation.

### Chemistry experiments

The chemistry search must have two nested loops.

#### Outer factorization loop

Search over

\[
(R,B,C,\Theta)
\]

with \(S=S_0\) and \(\beta_1=\beta_{1,0}\) frozen, using a loss with hard penalties for infeasibility and an implementation-aware term approximating

\[
\lambda_{\rm eff}T_{\rm tot}Q_{\rm tot}.
\]

Google's paper explicitly frames DFTHC as a constrained factorization whose outer objective should include block-encoding implementation cost, not merely tensor approximation. [Google v2][google-v2]

For every promising continuous solution, apply the declared legal sign/order conventions, immediately perform angle extraction and finite-\(\beta\) reconstruction, and retain representation/perturbation diagnostics. Freeze the accepted factorization as a control when testing lookup-only improvements.

#### Discrete circuit loop

For each viable factorization, search:

\[
(\mathcal T,\beta,J,\text{QROM architecture}).
\]

At minimum compare:

- line/tree Givens orderings;
- balanced or application-derived trees;
- several \(\beta\)'s near the fidelity transition;
- \(J=1\), moderate streaming batches, and largest feasible \(J\);
- unary QROM;
- repeated-word/subtree compression;
- SelectSwap/banked lookup where appropriate;
- measurement-based versus reversed uncomputation.

The best \(\beta\) is likely to be **the smallest value leaving sufficient 20-mHa margin**, not the smallest value that barely passes one floating-point run.

#### Exact chemistry acceptance procedure

For each candidate:

1. Check that \(S=S_0\) and \(\beta_1=\beta_{1,0}\) match the supplied baseline and that every angle circuit uses at most 128 qubits.
2. Run the actual angle circuits for every valid vector address with **64 measurement samples per address**, checking forward/reverse word consistency, unchanged addresses, corrected phases, and zero workspace.
3. Decode each \(\beta\)-bit word and reconstruct its vector using the submitted `tree_edges`.
4. Rebuild every \(X^{(\rho c)}\) from those decoded vectors.
5. Compute \(\epsilon_2=\|\widetilde h^{(2)}-h^{(2)}-(S_0\otimes I+I\otimes S_0)/2\|_F\).
6. Reconstruct the transformed one-electron term using the official eigenvector matching convention and calculate \(\epsilon_1=\|\widetilde h^{(1)\prime}-h^{(1)\prime}\|_F\).
7. Require both residuals to be at most 0.020 Ha; recompute \(\Lambda\) and \(E_{\rm SOS}\).
8. Calculate \(E_{\rm gap}=-22140.27335\ \mathrm{Ha}-E_{\rm SOS}\), using consistent core-inclusive energies. Require finite metrics, \(\Lambda>49.0\) Ha, \(E_{\rm gap}>3.914898\) Ha, and \(0<E_{\rm gap}<2\Lambda\); reject violations without clamping.
9. Compute \(\lambda_{\rm eff}\) and full modeled \(T_{\rm tot},Q_{\rm tot}\), including state preparation, Givens rotations, persistent registers, and shared workspace. Do not cap \(Q_{\rm tot}\) at 128.
10. Record the complete \(\lambda_{\rm eff}T_{\rm tot}Q_{\rm tot}\) score and compare with the baseline evaluated under the same pinned implementation.

The need to reconstruct vectors from oracle words follows directly from Google's verification specification. [Google v2][google-v2]

### Validator mutation tests and negative controls

Use small controlled fixtures to demonstrate that each intended check can fail. Distinguish malformed-input rejection from numerical or circuit invalidity; record the diagnostic, not just an exit code.

| Mutation | Expected rejection or diagnostic |
|---|---|
| Inject a nontrivial wrong phase on a known tested input | Phase mismatch beyond the allowed tolerance |
| Leave a scratch bit dirty or alter a preserved input bit | Cleanup or named-register invariant failure |
| Corrupt a DQI syndrome/mask mapping in a controlled fixture | Known parity or preserved-register mismatch |
| Alter an angle word or mismatch its associated factor array enough to violate a bound | Word consistency or reconstructed numerical failure |
| Change a fixed symmetry parameter | Fixed-parameter identity failure |
| Use an illegal tree ordering or malformed dimensions | Structural/schema rejection |
| Introduce NaN/Inf or cross a strict feasibility threshold | Finite-value or threshold failure without clamping |
| Break required archive paths or contiguous angle indices | ZIP/layout rejection |

Not every single angle-bit change necessarily makes a valid factorization invalid. Choose mutations whose expected failing property is established independently. Do not demand rejection of legal approximations or unspecified input behavior. Run lightweight negative controls in CI and retain a representative release record.

### CI and reproducibility checklist

The release repository should have one command such as

```text
make release
```

or an equivalent hermetic pipeline that performs the following.

**Environment identity**

- Pin exact Qualtran/kickmix commit, not merely a package version range.
- Pin Python and core numerical-library versions.
- Store compiler/C++ version if kickmix is compiled locally.
- Record OS/container image digest.
- Disable accidental nondeterministic parallel numerical reductions where they could change rounded factorization outputs.

The Qualtran repository is actively developed and contains explicit format-conversion tooling, so exact version pinning is important. [Qualtran source][qualtran]

**Artifact generation**

- Generate `.kmx` source if useful for review.
- Convert/serialize to canonical `.kmb`.
- Load the resulting `.kmb` back into kickmix.
- Reject malformed operations or distinct-target violations before expensive verification.
- Save per-circuit gate/resource statistics.

The `.kmb` format itself contains explicit version and circuit-size information, register definitions and gate packets. [Qualtran source][qualtran]

**Hash manifest**

Produce something equivalent to:

```text
SHA256SUMS
build_metadata.json
score_report.json
```

where each record includes:

```json
{
  "source_commit": "...",
  "qualtran_commit": "...",
  "metric_version": "...",
  "artifact": "dqi.kmb",
  "sha256": "...",
  "qubits": 0,
  "toffolis": 0,
  "verification_failures": 0
}
```

For DQI, include \(N,k,\varepsilon^+,R\). For chemistry, include \(\epsilon_1,\epsilon_2,\Lambda,E_{\rm SOS},E_{\rm upper},E_{\rm gap},\lambda_{\rm eff},T_{\rm tot},Q_{\rm tot}\), fixed-symmetry hashes, and maximum individual angle-circuit width.

**Deterministic rebuild test**

CI should build in two fresh working directories and assert:

```text
sha256(build_A/invsqrt.kmb) == sha256(build_B/invsqrt.kmb)
sha256(build_A/dqi.kmb)     == sha256(build_B/dqi.kmb)
sha256(each angle circuit)   == ...
byte_equal(submission.npz)
```

This matters because Google's challenge generation changes when serialized circuit bytes change. [Google v2][google-v2]

Note the distinction:

**Artifact hash reproducibility is locally achievable. Challenge-seed reproducibility using Kaggle's hidden salt is not.**

The private salt exists specifically to prevent participants from grinding circuit encodings for favorable tests. [Google v2][google-v2]

**Fast PR checks**

Do not run the complete 200-million-shot inverse-square-root verification on every source edit.

Instead, PR CI should run:

- static circuit validation;
- all deterministic mathematical unit tests;
- worst-case inverse-square-root points plus stratified sample;
- several thousand DQI differential cases including fixed weight-35 cases;
- chemistry numerical reconstruction;
- representative MBU measurement branches and small coherent/algebraic primitive checks;
- stable statistical-scoring and rotation-cost fixtures;
- chemistry representation/rounding cases and targeted validator negative controls.

**Release checks**

Release CI must run the actual full-strength tests:

- exhaustive inverse-square-root mathematical domain and official 64 trajectories/input;
- 102,400-shot official DQI verifier;
- complete chemistry validation with 64 measurement samples per valid address, forward/reverse phases and cleanup, shifted residuals, fixed symmetry parameters, finite metrics and strict gap/normalization checks;
- official resource scorer.

**ZIP preflight**

Construct exactly:

```text
invsqrt.kmb|kmx
dqi.kmb|kmx
dfthcsos/
    angle_k_0.kmb|kmx
    ...
    angle_k_<K-1>.kmb|kmx
    submission.npz
```

with angle indices beginning at zero and no gaps, as required by Kaggle. [Kaggle data][kaggle-data]

Then:

1. list ZIP paths programmatically;
2. reject unexpected enclosing directories;
3. extract to an empty directory;
4. run the **same evaluator on the extracted copy**, not on the pre-ZIP source files;
5. compare extracted file hashes with the manifest.

For reproducibility of the ZIP's **own** SHA-256, normalize archive timestamps, ordering and permissions as well. That is separate from the circuit hashes used for verifier seeding.

### Minimum release certificate

I recommend that every leaderboard submission be accompanied internally by a frozen certificate of the form:

```text
Competition snapshot:
Metric snapshot:
Contract input/initialization/composition assumptions:
Correctness claim scope (proved primitives / sampled acceptance):
Validator mutation-test record:
Component-cost profile and opportunity-screen decision:
Candidate-selection and frozen-confirmation record:
Qualtran/kickmix commit:
Generator commit:
Build/container digest:

invsqrt:
  artifact SHA256:
  Q:
  C:
  QC:
  min phase margin (turns and fixed-point units):
  fine_rotation_count_and_allocated_error:
  rotation_cost_fixture_record:
  full verifier: PASS

dqi:
  artifact SHA256:
  Q:
  T:
  N:
  k:
  epsilon_plus:
  R:
  R*Q^2*T:
  numerical_solver_and_high_precision_fixture_record:
  failure_taxonomy:
  independent_confirmation_N_k_and_sampling_record:
  full verifier: PASS

chemistry:
  angle artifact hashes:
  submission.npz SHA256:
  epsilon_1:
  epsilon_2:
  S0_and_beta1_0_identity:
  Lambda:
  E_SOS:
  E_upper_core_inclusive: -22140.27335 Ha
  E_gap:
  finite_metrics_and_strict_floors: PASS
  measurement_samples_per_valid_address: 64
  max_angle_circuit_qubits:
  representation_conventions_and_stability_test_record:
  lambda_eff:
  Q_tot:
  T_tot:
  lambda_eff*T_tot*Q_tot:
  full verifier: PASS

zip SHA256:
Kaggle accepted:
Kaggle score:
```

This turns every leaderboard observation into a reproducible experiment instead of an unlabeled artifact.

## Conclusions and recommended research strategy

The competition's core scientific idea is compelling: a large class of costly fault-tolerant quantum subroutines has enough classical structure that an optimizer can make **architectural** changes while a fast external verifier supplies objective feedback. Google's kickmix construction makes this possible at circuit sizes for which generic quantum simulation would be hopeless; the companion paper explicitly argues that this can support fuzz-tested approximate synthesis and reports internally discovered improvements beyond its published references. [Google v2][google-v2]

The research points to three qualitatively different opportunities.

For **inverse square root**, the key question is not “how can the reference Newton circuit be micro-optimized?” but “what is the cheapest way to produce only the required phase over a finite known integer domain?” Gu et al.'s normalized line-table construction is evidence that conventional polynomial/Newton arithmetic can sometimes be replaced by highly specialized lookup-plus-linear arithmetic, although their interface differs from Kaggle's. [Gu paper][gu-paper] [Google v2][google-v2]

For **DQI**, Berlekamp–Massey is a promising concrete published lead, subject to complete-cost profiling under the Kaggle contract. Gu et al. have already demonstrated that changing the decoding architecture can cut the related Reed–Solomon task from roughly 5.1 million to 0.44 million Toffolis while slightly reducing qubits. But the **correct implementation project is a re-derivation**, not a port: regenerate the arithmetic for Google's polynomial basis, support per-shot random \(c\), and reassess every approximation under Kaggle's \(1-2^{-128}\) confidence penalty and \(Q^2T\) resource objective. [Gu paper][gu-paper] [Google v2][google-v2]

For **chemistry**, the decisive principle is to optimize the **representation and its circuit together**. The factorization controls \(\lambda_{\rm eff}\), the Givens tree controls the angle representation, finite \(\beta\) modifies the actual represented Hamiltonian, batching changes workspace and lookup patterns, and QROM architecture controls the final circuit cost. V2 contains conflicting baseline statements, including an explicit statement that the original baseline passes unchanged. Establish its actual acceptance under the pinned evaluator before deciding that a replacement factorization is necessary; keep the symmetry parameters fixed and optimize full modeled costs. [Google v2][google-v2]

The proposed total effort for the **optional full three-workstream program** is:

| Stage | Original provisional effort |
|---|---:|
| G0 — contract/toolchain freeze | **3–5 pd** |
| G1 — independent mathematical references | **8–12 pd** |
| G2 — inverse square root | **10–16 pd** |
| G3 — DQI/BM | **22–35 pd** |
| G4 — chemistry | **30–50 pd** |
| G5 — deterministic release | **6–8 pd** |
| **Original total; re-estimate after G0** | **79–126 pd** |

These original ranges include verification and regression work but have not been re-estimated for all blind-spot additions. Rebaseline the selected scope after G0 and the bounded opportunity screen; do not present the unchanged ranges as measured estimates for the expanded requirements. They exclude potentially large classical optimization compute for DFTHC because hardware/resource limits and team size are unspecified.

The full research expansion, after an initial accepted improvement when available, can follow:

\[
\boxed{
\text{reference reproducibility}
\rightarrow
\text{independent oracles}
\rightarrow
\text{inverse-sqrt fast loop}
\rightarrow
\text{exact BM rebase}
\rightarrow
\text{random-}c\text{ phase}
\rightarrow
\text{DFTHC quantization-aware search}
\rightarrow
\text{structured QROM}
}
\]

For the first improved release, stop this expansion after one accepted improvement and enter G5 with accepted references for the remaining tasks. Return to the other workstreams only if their expected value justifies the effort.

The reason is methodological: once G0 and G1 exist, every subsequent idea becomes falsifiable by exactly the property Kaggle ultimately cares about. That is particularly important here because the most attractive published numbers arise from benchmarks whose field representation, phase-mask semantics, statistical acceptance rule, numerical output contract or Hamiltonian differ from the live competition. [Google v2][google-v2] [Gu paper][gu-paper]

**Primary implementation sources:** [Kaggle competition overview](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview), [Kaggle competition data](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data), [Google companion paper, arXiv:2610.23832](https://arxiv.org/abs/2610.23832v2), [Qualtran/kickmix](https://github.com/quantumlib/Qualtran), [Gu et al. paper, arXiv:2610.22367](https://arxiv.org/abs/2610.22367), and [Gu et al. released circuit repository](https://github.com/andigu/uncompute). [Kaggle rules][kaggle]

## Durable source index and unresolved execution checks

| Reference | Intended use | Remaining limitation |
|---|---|---|
| [Google companion paper v2][google-v2] | Kickmix; inverse-sqrt §III.1; DQI §III.2; chemistry §§III.3.2 and III.3.7 | Paper statements do not replace a run of the pinned metric; chemistry baseline statements remain internally inconsistent |
| [Kaggle overview/evaluation][kaggle] and [data][kaggle-data] | Submission layout, current competition rules, reference artifacts, metric and starter-kit discovery | Exact notebook and package must be downloaded, versioned, and executed in G0 |
| [Qualtran repository][qualtran] | Kickmix serialization, conversion tools, builder and simulator | Original file-citation paths/line mappings were absent; pin and inspect the actual source before implementation |
| [Gu et al. paper][gu-paper] | Related-task architectures and reported resource gains | Different interfaces and statistical/resource objectives |
| [Gu released circuits][gu-repo] and task definitions below | Concrete reference implementations and task contracts | Moving `main` links require commit pinning; no Kaggle compatibility is implied |

No figure files are required by this edition. The two replacement tables preserve the relevant comparison and penalty information within the Markdown itself.

Before describing any implementation as ready, G0 must establish the official metric version, exact schemas and array conventions, supplied symmetry values, baseline acceptance and diagnostics, total chemistry accounting, runtime/memory limits, and reference score normalization. Record observed values and artifact hashes; this report supplies no substitute execution evidence. G0/G1 must additionally establish scoring edge cases, negative controls, correctness-claim scope and stable numerical primitives. Before substantial optimization, measure component costs and register a bounded decision protocol; before release, retain independent frozen-candidate confirmation and representation-stability evidence.

[google-v2]: https://arxiv.org/html/2610.23832v2 "Google companion paper, version 2"
[kaggle]: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview
[kaggle-data]: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data
[qualtran]: https://github.com/quantumlib/Qualtran
[gu-paper]: https://arxiv.org/abs/2610.22367
[gu-repo]: https://github.com/andigu/uncompute
[gu-rs]: https://github.com/andigu/uncompute/tree/main/tasks/dqi-reed-solomon
[gu-coulomb]: https://github.com/andigu/uncompute/tree/main/tasks/coulomb-potential
[gu-chem]: https://github.com/andigu/uncompute/tree/main/tasks/chemistry-fe2s2

[scipy-beta]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.beta.html "Inverse survival and distribution functions; pin implementation version"
[numpy-eigh]: https://numpy.org/doc/stable/reference/generated/numpy.linalg.eigh.html "Eigenvalue/eigenvector conventions and numerical backend"
[lookup-tradeoffs]: https://arxiv.org/abs/1812.00954 "Low, Kliuchnikov and Schaeffer: Trading T gates for dirty qubits in state preparation and unitary synthesis"
