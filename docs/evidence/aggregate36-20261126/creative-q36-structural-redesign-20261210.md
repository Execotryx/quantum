# Inverse-sqrt phase oracle: a structural redesign that could reach <=56,479

## Answer

**The recommended change is to the multiplication rows, not the rotations.** Rewrite each Horner multiply as signed-digit (+/-1) rows.

1. Rewrite the polynomial in the segment-centred variable u = 2d - (2^k - 1). This is the offset-binary reading of the same offset bits d.
2. Implement each row of `acc * u` as a controlled add-subtract (Litinski). A multi-target CNOT, which is Clifford, complements the `acc` slice under bit d_j. An uncontrolled adder then adds it into the target.
3. Fold the constant two's-complement and offset terms into the next coefficient that the QROM loads.

This removes the separate AND-into-scratch partial-product slice in each row. In Litinski's accounting it cuts a row from controlled-adder cost (about 2n) to plain-adder cost (about n). The forward pass and the mirrored return pass both get cheaper.

**Width can be cut too.** Wherever a 1-ancilla ripple adder (CDKPM) sits at the qubit peak, replace it with the Takahashi–Tani–Kunihiro 0-ancilla adder, which has the same 2n-1 Toffolis.

**Both levers are sourced primitives, but the payoff is not.** Whether this reaches the target depends on one fact I could not see: what your frozen Q36 rows cost today. If a row already costs about one adder, the lead is dead. The experiment below checks that first, using a gate count only.

The other routes I examined cannot meet the target even at their optimistic price, or cannot be expressed in kickmix. They are listed in the "Leads that failed" section.

**Budget I used** (my arithmetic, from your numbers and S = Q x C in https://arxiv.org/html/2610.23832):

| Width | Cost cap C | Change needed from today |
|---|---|---|
| Q=36 | <=1568.9 | -101 |
| Q=35 | <=1613.7 | -57, plus one fewer qubit |
| Q=34 | <=1661.1 | -9, plus two fewer qubits |

Your 33 rotations currently cost about 235.8 Toffoli-equivalents, about 7.15 each.

## Conventional answer (what this departs from)

The reference circuit in the benchmark paper works as follows (https://arxiv.org/html/2610.23832, fetched passage):
- Normalize by pairs of leading zeros.
- Compute a QROM plus cubic Horner seed.
- Take one Newton step.
- Apply one Z_POW per bit of the result.
- Reverse every stage.

That gives Q=260, 7,735 Toffolis, 37 rotations and C=7,988. Its multiply rows "AND the live multiplicand slice into the shared scratch register, subtract it in place, and immediately uncompute the row ANDs by measurement."

Häner–Roetteler–Svore price fixed-point multiplication as a chain of controlled additions at 3n+3 Toffolis each (https://ar5iv.labs.arxiv.org/html/1805.12445).

The authors' hints are cheaper QROM coefficients, shifting after multiplication, and a simpler polynomial over a larger range. Your screening already covers these.

## Unexpected findings, strongest first

### 1. Signed-digit (+/-1) add-subtract rows for Horner multiplies

**What the source says.** Litinski, https://arxiv.org/abs/2410.00899 and https://arxiv.org/html/2410.00899 (fetched passages):
- "Controlled n-qubit add-subtract circuits ... require only n-1 Toffoli gates, instead of the 2n-1 needed for controlled adders."
- Schoolbook multiplication falls from 2n^2+n to n^2+4n+3.
- Multiplication mod 2^n falls from n^2 to 0.5n^2+1.5n.
- Step k adds (1-x_k)2^{n+k} + (2x_k-1)2^k*y. The add/subtract choice is made by Clifford bit flips around an uncontrolled adder.

**Prior uses.** Sanders et al. switch between add and subtract "by applying not gates to the target register in two's complement", with Toffolis "only through the adder" (https://ar5iv.labs.arxiv.org/html/2007.07391). Muñoz-Coreas and Thapliyal use add/sub inside a square root (https://ar5iv.labs.arxiv.org/html/1712.08254).

**Mechanism that carries over.** A digit set of {-1,+1} turns "maybe add" into "add or subtract". The control moves into Clifford complementation, so the row needs no controlled partial-product slice.

**My inference: the centred variable needs no correction term.** Summing Litinski's rows gives (2x - (2^n - 1))*y plus a constant. That is exactly u*y with u = 2d - (2^k - 1). Litinski's correction adders exist only to turn this back into x*y. So if the polynomial is fitted in u, the input-dependent corrections disappear.
- The remaining constants (two's-complement +1 terms and powers of two) are fixed per segment. They can be absorbed into the next QROM-loaded coefficient.
- Centring on the segment midpoint is also the natural minimax expansion point. I have no source for a coefficient-width benefit from this.

**Feasibility and limits.**
- The source counts are for integer and modular products. Litinski does not cover fixed-point truncation, multiply-accumulate, squaring or in-place use.
- In the baseline, each row costs an AND slice (about w Toffolis) plus a subtract. Your frozen arithmetic may already be closer to about w per row. If so, the saving is much smaller than "halving".
- I found no quantum paper or public Kaggle repo that applies +/-1 add-subtract rows to Horner or function evaluation. I checked the papers above, plus https://github.com/AndyBooey/Google_Quantum_AI_Kaggle and https://github.com/sandeshghanta/kaggle-quantum-challenge. The novelty claim rests only on that empty search.
- **Optimistic price (my inference).** Suppose a row now costs an AND slice plus an adder. Then each row of width w saves about w forward and w on the return. One 10–12-row multiply at w≈18–22 would save about 180–260 Toffolis over the full oracle, which clears 101. If rows already cost one adder, the saving is about 0 and the lead is dead.

### 2. Zero-ancilla ripple adders as a width lever (Q36 to Q35)

**What the sources say.**
- CDKPM: 2n-1 Toffolis with 1 ancilla (https://ar5iv.labs.arxiv.org/html/quant-ph/0410184).
- Takahashi–Tani–Kunihiro: "The numbers of CNOT and Toffoli gates are 5n-5 and 2n-1", with no ancilla (https://ar5iv.labs.arxiv.org/html/0910.2530).
- Gidney's adder: n-1 Toffolis but n ancillas (https://ar5iv.arxiv.org/html/1709.06648).

**My inference.** If the peak-width moment of your circuit holds a CDKPM-style carry ancilla, a Takahashi swap frees one qubit at zero Toffoli cost. That moves the cap to C<=1613.7, so finding 1 would then need to save only about 57.

**Caveats.**
- The paper says Q is the "total qubit count". Whether that means distinct indices or peak live qubits is unverified (https://arxiv.org/html/2610.23832).
- Kickmix testdata uses undeclared qubits as borrowed dirty qubits (https://raw.githubusercontent.com/quantumlib/Qualtran/main/kickmix/testdata/iadd8_qc_2clean_6dirty.kmx). That makes dirty borrowing of idle x bits plausible, but the dirty-ancilla constructions cost about 2x Toffolis (https://arxiv.org/html/2407.17966).

### 3. Measurement-based uncompute of single-qubit predicates (expected-cost halving)

**What the sources say.**
- Luongo et al.: uncomputing a single comparator-qubit garbage by X-measurement plus a correction "needed only half the time" halves that uncompute in expectation. The Gidney modular adder falls from 4n to 3.5n (https://arxiv.org/html/2407.20167, fetched summary).
- Kickmix supports HMR plus `_IF` diagonal fixups (https://raw.githubusercontent.com/quantumlib/Qualtran/main/kickmix/src/kickmix/circuit/op_type.cc).
- Cost is the mean per shot (https://arxiv.org/html/2610.23832).

**My inference.** Any normalization or segment flag that is now uncomputed coherently by a comparator saves about half that comparator on the return pass. This is a complement to finding 1 of tens of gates, not a standalone answer.

**Limit.** For multi-bit garbage, the fix-up is as expensive as the function itself. One source states "Monolithic MBU never decreases the TT cost of phase correction" (https://arxiv.org/html/2611.02345). Another bounds the expected correction by (1-2^-r)C_U, where r is the affine rank of the garbage (https://arxiv.org/html/2609.31605).

## Leads that failed, and what killed them

| Lead | What killed it |
|---|---|
| **Phase-gradient phasing**, or fusing the last multiply into phase | Kickmix has no H gate. Its op table is NEG, BIT_*, X, Z, R, HMR, CX, CZ, SWAP, CSWAP, CCX, CCZ, Z_POW (https://raw.githubusercontent.com/quantumlib/Qualtran/main/kickmix/src/kickmix/circuit/op_type.cc), so no persistent superposition ancilla can exist. It would also add about b_grad qubits (https://ar5iv.labs.arxiv.org/html/2007.07391). |
| **Digit-recurrence square root / reciprocal square root** | The quantum non-restoring square root costs (7/2)n^2+21n-28 T and keeps a full n-qubit remainder (https://ar5iv.labs.arxiv.org/html/1712.08254). At the root widths needed this is about 2,000 Toffolis forward (my arithmetic), already above 1433. |
| **Redundant (carry-save or signed-digit) residuals or registers** | They are non-injective, so unfit for reversible use. The working encoded adder needs 20n–40n workspace (https://arxiv.org/html/2610.41142). |
| **Phasing a redundant (A+B) result** | No source found. My inference: it roughly doubles the phased bits, about +15 rotations x 7.15 ≈ +107, which exceeds the carry-add it saves. |
| **Multipartite / additive phase tables** | They are faithful only with indices of 10 bits or more for this accuracy (https://www.ens-lyon.fr/LIP/Arenaire/Ware/Multipartite). Each table costs about 2^k Toffolis through unary iteration (https://ar5iv.arxiv.org/html/1805.03662), so the price is above 1000 per table. |
| **Operand-modification seeds (Takagi / Ito–Takagi–Yajima)** | One lookup plus one multiply gives about 14 bits from 64 words and about 15 bits from 128 words (https://patents.google.com/patent/US6714197B1/en). Not enough for 24 bits. |
| **Goldschmidt** | 3–4 multiplies per iteration (https://fpgarelated.com/showarticle/1347.php, with the count derived from the listed recurrences). |
| **Erasing y by measurement or a relation check** (x*y^2≈1) | The fix-up is the function itself (https://arxiv.org/html/2611.02345). |
| **Poirier constant-multiply tricks** | They need classical-constant operands (https://ar5iv.labs.arxiv.org/html/2110.05653). Your Horner operands are quantum. |

## Experiment: one Horner step, checked by gate count before the full verifier

**Bottleneck.** The largest Horner multiply (acc x segment offset) in the frozen Q36 arithmetic.

**Step 0 (static kill test, no simulation).**
1. From the existing .kmx, count Toffolis per multiply row: forward, return, and the AND slice if present.
2. Compute P = sum over rows of (current row cost minus plain-adder cost of the same width), times 2 for the return.
3. **Kill** if P < 101.35, or if P < 57 and no Takahashi-swappable 1-ancilla adder sits at peak width.

**Step 1 (build).**
1. Refit that step's coefficients in u = 2d-(2^k-1).
2. Replace the rows with CNOT-complement plus uncontrolled-adder rows.
3. Fold the constant correction into the next QROM coefficient.
4. Keep the 33 rotation predicates unchanged.

**Admission criterion.** The rewrite is admitted only if all of these hold:
- The official verifier passes all 3,133,452 inputs x 64 shots with zero failures, x restored and scratch cleared.
- The rotation count stays at 33, at an epsilon no tighter than today's.
- The measured complete cost is <=56,479 at Q=36, or <=56,479 at Q=35 after the adder swap.

**Intermediate milestone.** A forward-plus-return saving of at least 101.35 Toffoli-equivalents on that one step, at unchanged width.

## Where source evidence ends and design estimates begin

**Sourced:**
- Add-subtract versus controlled-adder costs.
- Adder ancilla and Toffoli counts.
- The kickmix gate set and testdata.
- The MBU expected-halving results and their limits.
- The baseline's row structure.
- All the killing numbers.

**Transferred estimates (mine):**
- The centred-variable identity removing the corrections. It is algebra on Litinski's formula and has not been checked in fixed point.
- Constant folding into QROM.
- The 180–260 optimistic saving.
- The value of the Takahashi swap at the peak.
- The rotation price of redundant phasing.

## Not found or unchecked

- Your Q36 per-row costs, which decide finding 1.
- Whether Q counts peak or distinct qubits.
- The exact meaning of the per-rotation epsilon margin and of beta.
- Primary text of the classical reciprocal-square-root digit recurrence (Antelo et al.; only a snippet at https://orbit.dtu.dk/en/publications/low-latency-digit-recurrence-reciprocal-and-square-root-reciproca/).
- Truncation error of add-subtract rows in fixed point.
- The official portfolio formula. Third-party repos say it is a geometric mean of ratios (https://github.com/any-context/kaggle-google-quantum-ai). On that reading, 2.08e6/56,479 ≈ 36.8 for this benchmark.
- No public solution near 36 qubits was found (https://github.com/MaricelPS/verifiable-quantum-compilation).
