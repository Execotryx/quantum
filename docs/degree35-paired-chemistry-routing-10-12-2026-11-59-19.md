# Degree-35 paired chemistry routing and channel compression

## Decoded chemistry

The paired B126 fit has 18 child groups. Each sibling pair shares 125
projector rows and has one exclusive row per child. Reducing the channel
count from 23 to 22 while preserving the offset contraction and exclusive
directions raises the decoded two-body error from **0.0199034309** to
**0.0214296403 Ha**. The allowed error is **0.020 Ha**. Aligning the
reduced basis to the original channels holds the effective normalization
to 48.50852. At that normalization, the J5 layout allows 2,315 ANGLE gates
per pass against the 3,223-gate reference charge. WSL and Cloud Shell
reproduced the comparison. [Channel registration](evidence/aggregate36-20261126/chem-b126-paired-channels-registration-cloud.json) ·
[Cloud results](evidence/aggregate36-20261126/chem-b126-paired-channels-cloud.json) ·
[Shape and normalization frontier](evidence/aggregate36-20261126/chem-b126-paired-channel-frontier-cloud.json.gz)

Astra's independent fit varies all 43 non-offset modes while preserving
the exclusive rows' 2×2 Gram. It lowers the error to **0.0208910527 Ha**
at effective normalization **48.364658**, with the original gap and
one-body residual retained. The protected single-discard class has a
working-precision lower bound of 0.0214196513 Ha. The broader fixed
projector dictionary has a weaker 0.0141635828 Ha lower bound, which
leaves C22 feasibility open if the exclusive norms can vary. [Protected-discard receipt](evidence/aggregate36-20261126/chem-b126-c22-target-wsl.json) ·
[Relaxed fit](evidence/aggregate36-20261126/chem-b126-c22-corner-wsl.json) ·
[Orthogonal rank bound](evidence/aggregate36-20261126/chem-b126-c22-tilebound-wsl.json)

## Native address routing

The B126 fold reconstructs the quotient and remainder for each 126-row
child and maps exact duplicate projectors to a common address. It joins
all **1,125** duplicate pairs. The round trip uses 28 qubits and **100**
charged gates and passes **9,376** native trajectories. [Cloud address replay](evidence/aggregate36-20261126/chem-b126-fold-final-cloud.json)

The `(18,128,23)` trial pads each child with its sibling's exclusive
projector and one shared projector, each with zero new weight. Both
children then use the same projector table in the same logical order.
The low seven raw selection bits become the lookup row directly. Only
the upper parent index changes when the low address is below 76 and the
raw child block is even. The same mapping assigns the one-body header
to its own parent address. The original selection and all scratch are
restored after the lookup boundary. [Padding and routing source](../tools/chem_b128_pad_address.py)

The initial padded implementation uses **22** charged gates per round
trip at **17** qubits. Its **9,520** native trajectories cover four
measurement samples for each of the 2,380 legal addresses. The pinned
decoded evaluator preserves errors **0.019999990** and **0.019903431 Ha**,
gap **3.914898005 Ha**, and effective normalization **47.42217**.
Cloud Shell and E-backed WSL produced identical screen, registration,
and padded NPZ hashes. The NPZ SHA-256 is
`c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca`.
[First padded replay](evidence/aggregate36-20261126/chem-b128-pad-screen-cloud.json) ·
[Registration](evidence/aggregate36-20261126/chem-b128-pad-registration-cloud.json)

A factored borrow comparator and a three-product four-bit decrement
lower the round trip from 22 to **16** charged gates at **19** qubits.
Each measured carry is cleared before changing the controls that
created it. The inverse increments by conjugating the decrement with
bit complements. All 9,520 trajectories again pass address, phase and
scratch checks. Both environments reproduce the padded NPZ identity.
[Optimized replay](evidence/aggregate36-20261126/chem-b128-v2-pad-screen-cloud.json) ·
[Optimized registration](evidence/aggregate36-20261126/chem-b128-v2-pad-registration-cloud.json)

## ANGLE resource gate

With the held Q36 and Tony Li DQI prices, chemistry can spend
**216.044M** at the inclusive score floor. The 15-word padded layout
models whole-task Q478 and 6,924 fixed PREPARE and Givens gates,
giving **1,303** ANGLE gates per pass. Five optimized address round trips
take **80**, leaving **1,223** for word writing and cleanup. The separate per-ANGLE width
limit is 128. For either B126 or B128, 15 words leave 11 unallocated
wires. Ten additional word coordinates can be cleared by a common
affine change of basis at both complete endpoints. An actual schedule
must account for the address flags and stored products still live at
each use. [Exact endpoint workspace](evidence/aggregate36-20261126/chem-b126-endpoint-workspace-cloud.json) ·
[Portfolio budget](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)

The separated synthesis screen builds the mixed tensor on exact legal
rectangles over GF(2). Any nonzero low-address contraction gives a rank
lower bound on the number of active high/output products. In the
one-product schedule, the activation vectors form a linear code. The
Griesmer bound and the sum of all contraction ranks constrain its
length. The two-product model allows two low/high terms with a shared
output direction and counts at most three quarters of the full dual
space as active for each gate.

For B126, the best tested combination of four-low-bit one-product
choices still needs **1,580** gates per pass including routing. For
padded B128, all 32,767 nonzero contractions have rank 75 in each
natural four-low-bit slot. Including the first padded router gives a
**1,305** one-product floor and a **1,005** two-product floor. An exact
rational Delsarte certificate excludes a length-164 binary code at
distance 75 with 32,768 words. Each slot therefore needs at least
165 mixed gates plus 79 separately prepared side features in the
natural one-product class. With the optimized router, this raises
the one-product floor to **1,300** and leaves three gates below the
cap. The two-product floor with the optimized router is **975**.
An alternate local five-bit split also remains open under its smaller
exact dual subspace. Complete synthesis still needs a width-valid word
writer with both XOR endpoints and exact phase repayment.
[B126 bound](evidence/aggregate36-20261126/chem-b126-separated-contractions-wsl.json.gz) ·
[B128 bound](evidence/aggregate36-20261126/chem-b128-separated-contractions-wsl.json.gz) ·
[Optimized B128 cloud replay](evidence/aggregate36-20261126/chem-b128-v2-separated-contractions-cloud.json.gz) ·
[Exact coding certificate](evidence/aggregate36-20261126/chem-b128-loader-coding-certificate-cloud.json)

## Research and provenance

The Creative Investigator run cost **$5.46** within its $10 cap. Its
most concrete proposal was variable-spacing unary lookup. Sanders et al.
apply that construction when equal output values occur in aligned
address regions. The actual folded B126 15-word batches have **6,090**
productive binary splits in both tested orders, exactly one fewer
split than reachable rows in each slot. None of the tested address
bits can be dropped on the basis of equality of reachable neighbours.
The seven-bit quantity in the archived report is word precision. The
v245 selection uses 11 bits, the B126 selection uses 12, and the folded
lookup uses 11. The source report's other leads remain hypotheses.
[Variable-spacing construction](https://arxiv.org/html/2007.07391) ·
[Cloud subtree screen](evidence/aggregate36-20261126/chem-angle-subtrees-cloud.json.gz) ·
[Investigator report](evidence/aggregate36-20261126/creative-address-coarsening-20261210.md) ·
[Investigator ledger](evidence/aggregate36-20261126/creative-address-coarsening-ledger-20261210.md)

The decoded and charge controls use Google Quantum AI's pinned verifier,
Ertuğrul Özer's v245 factorization and maoxin123's published loader
family. The catalog credits 奶龙 (dennis6886), goodpjw2008, and Ertuğrul
Özer in the loader lineage. The held inverse-square-root catalog price
is from Márcio Santos and the DQI control is Tony Li's twice-rebuilt
decoder. The new address sequence is generated by this repository.
[v245 sources and credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md) ·
[Replay source bundle](evidence/aggregate36-20261126/degree35-b126-replay-sources.tgz)

The full cloud comparison remains **33.20483975**. No chemistry family
with the padded layout has qualified, and the two complete archive
roles still require an eligible portfolio.
[Complete comparison](evidence/aggregate34-20261126/public-cloud/comparison.json)

Eleven focused tests passed in E-backed WSL. Pyright and Ruff passed
on the changed Python files. Both active score-35 OpenSpecs passed strict
validation. The cloud replay preserved the rank histograms and exact
rational certificate from WSL.
