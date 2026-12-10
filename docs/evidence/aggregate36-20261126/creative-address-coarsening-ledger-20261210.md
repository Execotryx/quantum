# Ledger (final after round 3)

## Frame
Question: materially different, source-backed path to complete score >=35 in Google Verifiable Quantum Circuit Compilation (Kaggle). FeMoCo DFTHC ANGLE/XOR-loader dominant (v245: 3,223 charged gates/pass, 244.221M; target 216.044M or 2,480 ANGLE gates/pass). Q37 invsqrt ~60,955; DQI ~305.79B.
Assumptions: (1) every Angle_k is a full lookup over all addresses; (2) no cross-leaf sharing beyond reordering; (3) B64+ rank needed; (4) uniform b_rot and J fixed at 5; (5) lambda fixed by factorization.
Mechanism: apply a large table of classical numbers using only permutations, diagonal phases, measurement, with fewest charged lookups.
Random concepts drawn R1: bathhouse, symbiosis, playing cards, fuse, treasure hunt, horoscope, bone remodelling, kite (not used; cross-domain candidates came from search agents instead).

## Competition rules
- S = lambda_eff*T_tot*Q_tot; lambda_eff=sqrt(E_gap(2Lambda-E_gap)); Lambda>49.0, E_gap>3.914898; N=76, eta=113 | https://arxiv.org/html/2610.23832 | fetched (tool summary) | confirmed
- Angles_k: |a>|z> -> |a>|z XOR dTheta_a^[k]>, XOR difference from previous batch; self-inverse; no coherent k; K=ceil((N-1)/J); single b_rot input; each Angles circuit <=128 qubits; T_tot counts Angles forward+reverse (2*C_ang^pass(J)); Q_tot persistent (incl J*b_rot words) + max shared temp workspace | same | fetched | confirmed
- "Participants may optimize the factorization ranks and factors, angle precision, and angle-loading circuits"; "choice of J changes ancillas, latency, and cost, but not the represented Hamiltonian"; participant supplies the Givens tree (child-ordered); symmetry shift fixed | same | fetched | confirmed
- Verifier simulates every valid vector address, 64 measurement samples/address; checks coefficient errors, not energy; sweep starts z=0, Angle_0 clears z in reverse | same | fetched | confirmed
- Kickmix gates: X, CX, CCX, SWAP, Z, CZ, CCZ, Z_POW, NEG, HMR (X-basis meas+reset), R, classical bits; no Hadamard; chemistry Angles disallow Z_POW | same + Google blog | fetched | confirmed
- Givens adder 2b_t-1 Toffolis; C_fixed formula not retrieved | same | fetched | partial
- Baseline chemistry lambda_eff 49.30, T 93,237, Q 730, S 3.356e9 | https://github.com/allu0786ansari/Google-Quantum-AI---Verifiable-Quantum-Circuit-Compilation | entrant repo | unofficial
- Overall score = geometric mean of baseline/cost ratios | zjukop3 + MaricelPS repos | entrant | unofficial
- invsqrt baseline Q 260, C 7,988, QxC 2.08e6; DQI S=R(eps)*Q^2*T, baseline 1,893 q, 5,725,461 Toffoli; baseline multiplier 63-Toffoli Karatsuba vs earlier hand-tuned 51; inversion Itoh-Tsujii 315 Toffoli | 2610.23832 | fetched | confirmed
- Entrant self-reports: chemistry 8 ranks x 143 bases (-59% Toffoli, x1.719); invsqrt x4.81; DQI tower field x5.55 (MaricelPS); invsqrt QxC 683,291 (blucca); chemistry x11.23 with "GF(2) angle loaders" (Agnuxo1, snippet); x10.70, 428 qubits (allu) ; deduplicated output bit-columns, prune empty addresses (brandosabatini, synthetic) | repos | self-reported | unverified

## FeMoCo SOTA
- Low et al DFTHC FeMoCo-76 (76,15,57,19), 9.99e8 Toffoli, 1,459 q; Rot outputs (N-1)b_rot per (r,b) index; uniform b_rot; b_rot 11-18 | https://arxiv.org/html/2502.15882 | fetched | confirmed
- SCDF, BLISS, RC-DF: reduce lambda/leaf count, each leaf own rotation; no shared-projector realization published | 2403.03502, 2412.01338, 2212.07957 | fetched | gap confirmed
- No paper exploits zero/shared Givens angles or sparse factor support to cut angle QROM | R3 sparse probe | absence | NOVELTY candidate (limited search)
- Uniform precision everywhere (2110.13439 Thm 3) | https://ar5iv.labs.arxiv.org/html/2110.13439 | fetched | confirmed

## Lookup cost tools
- Unary iteration L-1 Toffolis independent of width; MBU unlookup 2sqrt(L) | https://ar5iv.labs.arxiv.org/html/1905.07682 | fetched | confirmed
- **g distinct regions cost g-2 Toffolis "provided these regions correspond to ignoring bits of the input"** | https://arxiv.org/html/2007.07391 | fetched (tool-rendered quote) | KEY lead
- Sparse QROM T-count Theta(n+min{s, sqrt(s(m+log(2^{n+1}/s)))}) | https://arxiv.org/abs/2607.28260 | fetched abstract | supporting
- Sequential QROM merge (m+1)(N/lambda+b(lambda-1)+lambda-3) | https://arxiv.org/html/2605.20334 | fetched | = XOR-delta interface already
- Dense encoding needs Hadamard conjugation | https://arxiv.org/html/2610.02321 | fetched | KILLED (no Hadamard)
- Multiplicative complexity: generic 7-var MC>=7, 6-var <=6; T<=4*MC | eprint 2018/002, 1908.01609 | snippet | weak for ~75-bit multi-output (inference) | deprioritized
- Equal-angle neighbouring merge in multiplexors, 20-30% CNOT | https://arxiv.org/pdf/2604.24973 | snippet | analogy for aligned-region merge
- Ashenhurst-Curtis: decomposition exists iff ceil(log2 mu)<=k (column multiplicity) | https://arxiv.org/abs/2406.06241 | snippet | classical tool for finding address-bit structure
- MBU on reverse-only Angle_0: not compatible with self-inverse single-circuit interface (inference) | 2610.23832 | gap

## Distant domain analogies
- Base+delta, reference-genome, polyphase filter banks: shared base once + residual | R1 | mechanism already embodied by XOR-delta interface | used as framing only
- HAWQ mixed precision 10-25% | https://arxiv.org/abs/2011.10680 | snippet | analogy for b_rot/J repacking

## invsqrt
- Berry stopping power 2,395 Toffoli n=6 | https://arxiv.org/html/2308.12352 | fetched
- Haner Quake-like guess 3n^2+5n | https://ar5iv.labs.arxiv.org/html/1805.12445 | fetched
- Direct piecewise phase oracles (no 1/sqrt cost) | https://arxiv.org/abs/2409.04587 | abstract

## DQI
- 5.72e6 Toffoli, 1,885 q, EEA, MBU, 3n^2 mults explicit | https://arxiv.org/html/2510.10967v1 | fetched
- Montgomery 6-term 17 mults (51=3x17 inference) | https://ece.uwaterloo.ca/~ahasan/web_papers/journal_articles/web_Montgom_567.pdf | snippet
- Yosri-Maslov Toffoli 3^k for m=2^k | https://arxiv.org/html/2511.20618 | fetched
- No GF(2^12) multiplier <51 found | gap

## Transfer inferences (final)
- T1 (main): Address-coarsened batches. Make dTheta^[k] independent of some address bits (aligned regions) -> unary cost ~2^(7-d)-2 per batch instead of ~126. Rests on 2007.07391 + Gidney L-1 + interface XOR-delta. Untested in chemistry: no prior work found.
- T2: Repack J under 128 cap by lowering b_rot (allowed parameter); K 15->11 at same per-batch cost gives ~2,364/pass. Rests on 2610.23832 (J free, cap 128, angle precision optimizable) + width-independent unary iteration. Accuracy effect unknown.
- T3: DQI multiplier 63->51 (published hand-tuned) ~ -19% of multiplication Toffolis. Rests on 2610.23832 + 2510.10967.
