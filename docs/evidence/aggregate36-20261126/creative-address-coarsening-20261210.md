# A different path to a complete score of at least 35 in Google's Verifiable Quantum Circuit Compilation benchmark

## Answer

**The suggested path.** Stop treating every `Angle_k` as a lookup over all 2^7 addresses. Instead, co-design the factorization and the Givens tree so that each batch's XOR-delta is constant on aligned address blocks, meaning it ignores one or more address bits.

**The published basis.** One published cost rule makes this pay. In a unary-iteration lookup, "the total number of Toffoli gates is still g−2 for g distinct regions, provided these regions correspond to ignoring bits of the input" ([Campbell et al., arXiv 2007.07391](https://arxiv.org/html/2007.07391), fetched, tool-rendered quote). A batch whose delta ignores d address bits therefore costs about 2^(7−d)−2 Toffolis for its iteration, instead of about 126. A batch whose delta is the same for every address costs nothing beyond X gates.

**Prior work.** I found no paper on DF or THC chemistry that exploits zero, shared or address-invariant Givens angles to cut angle-QROM cost (round-3 probe, limited search). Treat this as a candidate, not a proven novelty.

**The concrete assumption to change.** At present, paired leaves share almost all decoded projectors, but every batch still pays for a full 7-bit address decode. The change is to require paired addresses (a, a⊕e_i) to have *identical Givens angles* on whole batches, not just nearly equal projectors. The B126 observation (125 of 126 projectors shared) suggests the accuracy room may exist. Whether angle equality survives the 0.020 Ha residual check is the open question.

**Second, independent lever.** Lower `b_rot` and repack more words into each 128-qubit `Angle` circuit, so that K = ⌈75/J⌉ drops from 15 to 11. The interface lists angle precision and J as free choices. Unary-iteration cost does not depend on word width, so a smaller K cuts the angle cost almost in proportion.

**Is the score reachable this way?** I can't confirm from public sources that either lever closes the gap. The experiments below are designed to settle that cheaply.

**Score arithmetic (inference).** If the overall score is the geometric mean of the three baseline-to-cost ratios (as two entrant READMEs say, not an official page), then going from 244.221M to 216.044M raises the overall score by a factor of (244.221/216.044)^(1/3) ≈ 1.042. Two other moves give the same overall gain:
- an 11.5% cut in the inverse-square-root task cost (60,955 → about 53,900);
- an 11.5% cut in the DQI score (305.79B → about 270.5B).

Because the DQI score grows with the square of the qubit count, a qubit cut of about 6% would do it there. That makes the DQI qubit count a cheaper target than it looks.

---

## 1. The conventional answer and the interface

- **Published state of the art for FeMoCo-76.**
  - Low et al.'s DFTHC with BLISS and spectrum amplification uses (N, R, B, C) = (76, 15, 57, 19), 9.99×10^8 Toffolis and 1,459 qubits ([arXiv 2502.15882](https://arxiv.org/html/2502.15882)).
  - The rotation oracle outputs (N−1)·b_rot angle bits per (r, b) index, with one b_rot shared by all angles (b_rot is 11 to 18 for chemical precision).
  - SCDF, BLISS-DF and RC-DF all lower λ or the leaf count, but each leaf keeps its own rotation ([2403.03502](https://arxiv.org/html/2403.03502v1), [2412.01338](https://arxiv.org/html/2412.01338), [2212.07957](https://arxiv.org/html/2212.07957v3)).
- **The benchmark interface** ([arXiv 2610.23832](https://arxiv.org/html/2610.23832), fetched summary):
  - The score is S = λ_eff·T_tot·Q_tot, with floors Λ > 49.0 Ha and E_gap > 3.914898 Ha.
  - `Angles_k` maps |a⟩|z⟩ → |a⟩|z ⊕ Δϑ_a^[k]⟩. It applies the XOR difference from the previous batch and must be self-inverse.
  - K = ⌈(N−1)/J⌉. Each `Angle` circuit may use at most 128 qubits, and T_tot counts the angle circuits over a forward and a reverse pass.
  - The paper says: "Participants may optimize the factorization ranks and factors, angle precision, and angle-loading circuits." Participants also supply the Givens tree.
  - The verifier simulates every valid address with 64 measurement samples, and it checks coefficient errors, not energy.
  - The kickmix gate set has no Hadamard, but it does have HMR (X-basis measure and reset), so measurement-based uncomputation is native.
- **Lookup cost facts.**
  - A unary-iteration lookup over L addresses costs L−1 Toffolis, independent of output width.
  - A measurement-based unlookup costs about 2√L ([Gidney, 1905.07682](https://ar5iv.labs.arxiv.org/html/1905.07682)).
  - Merging back-to-back loads and unloads is already published ([2605.20334](https://arxiv.org/html/2605.20334)). It is what the XOR-delta interface already does.

---

## 2. Unexpected findings, strongest first

### F1. Address-coarsened angle batches (main recommendation)

**What was found.**
- The cost rule quoted in the Answer: g aligned regions cost g−2 Toffolis ([2007.07391](https://arxiv.org/html/2007.07391)). Its example notes that the region {4,5} is allowed but {3,4} is not.
- Sparse-QROM theory bounds T-count by the number of nonzero entries, not by table length ([2607.28260](https://arxiv.org/abs/2607.28260), abstract).
- Merging equal neighbouring angles in multiplexors cuts CNOTs by about 20 to 30% ([2604.24973](https://arxiv.org/pdf/2604.24973), snippet).
- One entrant reports "deduplicates identical output bit-columns, prunes empty addresses", but only on a synthetic FeMoCo demo ([brandosabatini/vqcc-phase-trigger](https://github.com/brandosabatini/vqcc-phase-trigger)).
- Searches for sparse, localized or zero-angle THC/DF angle savings came back empty.

**Mechanism.** The cost of a lookup is set by how many distinct aligned subtables it has, not by how many addresses it has.

The idea transfers to `Angle_k` because each oracle is a fixed classical table with no coherent k. Its delta Δ^[k] = ϑ^[k] ⊕ ϑ^[k−1] depends on an address bit only if one of the two adjacent batches does. (This is my inference from the interface definition.)

**Inference: how to get address-invariant angles.**
- In a rooted Givens tree, the angle on edge (v, w) depends on how the vector's weight is split between the subtree under w and the rest.
- So two paired vectors that agree outside a subtree S, and have equal norm inside S, share every angle outside S.
- Choosing the tree's sibling order so the "differing" orbitals of paired leaves sit in one subtree, and then batching those rotations together, makes whole batches invariant under a→a⊕e_i.
- This is my derivation from the tree definition, not a sourced result. Check it numerically.

**Price (inference).** The model is: the current 3,223 gates per pass over K = 15 batches averages about 215 per batch, of which about 126 is the 7-bit unary iteration. I could not source how the rest is split, so these are break-even counts, not forecasts. To save 743 gates per pass you would need roughly:
- about 4 batches made fully constant (each saves the whole batch, about 186 to 215);
- **or** about 8 batches that ignore 2 address bits (each saves about 96);
- **or** about 12 batches that ignore 1 address bit (each saves about 64);
- **or** a mix of these.

Width and Q_tot are unchanged, because the word registers are the same. λ_eff changes only if the constrained refit moves Λ or E_gap.

**Feasibility.**
- The cost rule is published.
- Whether the chemistry tolerates angle equality within 0.020 Ha is unknown. It is the same question as the B64 "common-projector realization", but with a weaker and more concrete target: *equal angles per batch* rather than a physically shared projector.

### F2. Repacking J under the 128-qubit cap by lowering b_rot

**What was found.**
- The interface lists J and angle precision as optimizable. "The choice of J changes ancillas, latency, and cost, but not the represented Hamiltonian," and each `Angle` circuit is capped at 128 qubits ([2610.23832](https://arxiv.org/html/2610.23832)).
- Unary-iteration cost does not depend on output width ([1905.07682](https://ar5iv.labs.arxiv.org/html/1905.07682)).
- Published precision analyses use one uniform b; I found none that allocate precision per rotation ([2110.13439](https://ar5iv.labs.arxiv.org/html/2110.13439)).
- The classical analogue (HAWQ mixed precision) gains about 10 to 25% ([2011.10680](https://arxiv.org/abs/2011.10680), snippet).

**Mechanism (inference).** With a 7-bit address and some workspace, J·β is what is squeezed under 128. Five words is the ceiling at β = 20; seven words fit at β ≤ 16.

**Price (inference).** If per-batch cost stays about 215, going from K = 15 to K = 11 (J = 7) gives about 2,364 per pass, which is below the 2,480 target. Side effects:
- The persistent J·b_rot registers grow by roughly 12 qubits, for example from 100 to 112. That is about 2 to 3% of a Q_tot in the 400 to 730 range reported by entrants.
- The fixed Givens adder cost (2b_t−1 each) falls as b_rot drops.

**Feasibility.** I don't know your current b_rot, or whether the residual check is computed on quantized angles. If you are already at b_rot ≈ 15 or below with J = 5 hitting the cap, this lever is spent. Per-rotation precision would only help if the verifier accepts word registers narrower than b_rot. The paper uses one b_rot input and I found no rule either way, so that is unverified.

### F3. Moving the same overall gain to DQI or inverse square root (score-level reframe)

**DQI.**
- The score is R(ε)·Q²·T. The baseline multiplier is a 63-Toffoli Karatsuba circuit, while an earlier estimate used a "hand-tuned 51-Toffoli" multiplier. Inversion is Itoh–Tsujii at 315 Toffolis, and multiplications dominate (3n² of them in the explicit EEA) ([2610.23832](https://arxiv.org/html/2610.23832), [2510.10967](https://arxiv.org/html/2510.10967v1)).
- Montgomery's 6-term formula uses 17 multiplications ([Montgomery 2005](https://ece.uwaterloo.ca/~ahasan/web_papers/journal_articles/web_Montgom_567.pdf), snippet). That 51 = 3×17 is my inference.
- I found no published GF(2^12) multiplier below 51. Ancilla-free multipliers cost 3^k Toffolis at m = 2^k ([2511.20618](https://arxiv.org/html/2511.20618)).
- At 305.79B you are already far below the baseline, so any remaining gain probably lies in qubits, which count squared.

**Inverse square root.**
- Published circuits: Berry et al. at 2,395 Toffolis for n = 6 ([2308.12352](https://arxiv.org/html/2308.12352)); the baseline Q×C of 2.08×10^6.
- Entrants self-report Q×C of 683,291 ([blucca](https://github.com/blucca/quantum-circuit-research)) and a ×4.81 improvement ([MaricelPS](https://github.com/MaricelPS/verifiable-quantum-compilation)). Your ~60,955 is far ahead of both.
- I found no source-backed redesign that would plausibly take another 11.5% off yours.

---

## 3. Leads that failed

- **Dense-encoding QROM (N/λ).**
  - [2610.02321](https://arxiv.org/html/2610.02321) needs Hadamard conjugation of the outputs ("Without this conjugation, the reads would only produce phases").
  - kickmix has no Hadamard. Killed.
- **Multiplicative-complexity (XAG/ESOP) synthesis of the 7-bit multi-output table.**
  - A generic 7-variable function needs at least 7 ANDs ([Codish et al.](https://arxiv.org/pdf/1508.05737), snippet).
  - T-count is at most 4·MC ([Meuli et al.](https://arxiv.org/abs/1908.01609v1)).
  - For about 75 output bits the AND count is expected to be on the order of √(w·2^n) ≈ 100, which is not clearly below 127. That is an inference; no multi-output bound was sourced.
  - Gains would need table structure, which is F1. Deprioritized.
- **Measurement-based unlookup (2√128 ≈ 23) on the reverse clearing pass.**
  - It is cheap and native (HMR) ([Berry et al. 2019](https://ar5iv.labs.arxiv.org/html/1902.02134)).
  - But `Angle_k` must be a single self-inverse oracle used in both directions. A measurement unlookup is not a valid forward load, so this is inferred incompatible with the interface. It would only matter if the verifier accepted distinct forward and reverse circuits, which I did not find.
- **Multipartite and bipartite table methods.**
  - Their classical saving comes from narrower words ([ENS Lyon](https://www.ens-lyon.fr/LIP/Arenaire/Ware/Multipartite)), but QROM cost does not depend on word width.
  - No quantum use was found. Killed for the loader.
- **Shared-basis or joint-diagonalization factorizations.**
  - No published DF/THC loads a common projector set once. Every leaf has its own rotation.
  - This is a gap, not a route. F1 is the weaker, buildable version of it.

---

## 4. Smallest falsifiable experiments

1. **Cost-model check, a single circuit with no refit.**
   - Take one v245 `Angle_k` and artificially force Δ^[k] to be invariant under a→a⊕e_0.
   - Compile it with aligned-region unary iteration and count Toffolis in kickmix.
   - **Prediction:** the iteration part drops from about 126 to about 62 (g−2 with g = 64), with the rest of the batch overhead unchanged.
   - **If it does not drop, F1 is dead** for this gate set.
2. **Free diagnostic on the existing factorization.**
   - For each k and each address bit i, compute the column multiplicity of Δ^[k] under a→a⊕e_i (the Ashenhurst–Curtis criterion, ⌈log2 μ⌉ ≤ k ([2406.06241](https://arxiv.org/abs/2406.06241), snippet)).
   - Also count the batches that are already invariant or constant. Any you find are savings you have today.
3. **Constrained refit.**
   - Add the penalty Σ_t∈batches ‖ϑ_{a,t} − ϑ_{a⊕e_i,t}‖², or hard equality, for a chosen set of batches, and choose the tree sibling order so the differing orbitals of paired leaves share one subtree.
   - **Accept** if residuals stay at or below 0.020 Ha, λ_eff does not rise by more than the saving, and at least about 8 batches ignore 2 bits (or at least about 4 are constant).
   - **Reject** otherwise.
4. **J/b_rot sweep.**
   - For b_rot from the current value downward, set J to the largest value that fits under 128 and re-run the residual check.
   - **Accept** if the first passing point reaches K ≤ 11 without raising the total score through Q_tot.

## 5. Not found or unchecked

- **The verifier.** The FeMoCo `Angles` verifier source: whether it feeds arbitrary z values, whether untouched qubits count toward the 128 cap, whether per-rotation precision is allowed. Only a generic kickmix simulator is public in Qualtran.
- **Missing cost details:** the explicit C_fixed and Outer/Inner cost formulas, and the official baseline R, B, C, J, b_rot. Baseline λ_eff 49.30, T 93,237 and Q 730 come only from an entrant repo ([allu0786ansari](https://github.com/allu0786ansari/Google-Quantum-AI---Verifiable-Quantum-Circuit-Compilation)).
- **The official leaderboard formula.** The geometric-mean scoring is from entrant READMEs only. Your score target cannot be reproduced from public baselines without the DQI baseline R(ε).
- **Givens-angle invariance (F1).** The claim that angles are invariant under subtree-confined, norm-preserving differences is my own derivation and needs numerical confirmation.
- **Best GF(2^12) bilinear rank.** The Fan–Hasan and Cenk–Özbudak tables could not be read.
- **Kaggle pages.** Discussion posts and notebook contents were unreadable to the tools.


## Unverified citations

No search subagent returned these URLs with traceable web evidence during the run:

- https://arxiv.org/abs/2406.06241
- https://arxiv.org/html/2308.12352
- https://github.com/blucca/quantum-circuit-research
