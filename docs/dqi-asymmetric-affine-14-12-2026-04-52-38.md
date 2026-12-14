# Asymmetric multiplication and affine output corrections

**Update 14-12-2026-05-23-18.** The [five-layer and arbitrary-depth investigation](dqi-five-layer-14-12-2026-05-23-18.md) closes all 71 remaining groups. All 16,245 common-zero fits per layout in the 38+2 family are now excluded. The [next plan](../openspec/changes/screen-dqi-five-to-three/proposal.md) studies a different 37+3 family. The counts below are historical.

**Update 14-12-2026-05-05-20.** The [four-layer follow-up](dqi-four-layer-14-12-2026-05-05-20.md) rules out four layers for all 46 previously eligible groups. All 71 unresolved groups now require at least five nonlinear layers. The arbitrary-depth count remains 426 representatives or 1,917 choices per layout.

Created 14-12-2026-04-52-38, Asia/Qyzylorda, on `codex/dqi-bounded-synthesis` at `18022bac`. [Prior joint search](dqi-joint-four-to-two-14-12-2026-04-33-58.md) · [Evidence and remaining IDs](evidence/score338-20261213/asymmetric-affine.json) · [Suffix replay](evidence/score338-20261213/asymmetric-affine-replay.md) · [Affine replay](evidence/score338-20261213/asymmetric-affine-planes.md)

**426 of 1,938 representatives remain unresolved.** Every one needs at least four nonlinear layers and 150 need at least five. A separate search found 1,368 additional choices requiring a nonzero linear correction on uncovered inputs. All fail at arbitrary acyclic depth. No new multiplier qualified for a native build or a 33.8 attempt.

| Joint family | Choices per layout | Excluded at any depth | Unresolved |
|---|---:|---:|---:|
| Earlier paired products | 972 | 972 | 0 |
| Additional XOR covers | 1,215 | 1,215 | 0 |
| Asymmetric covers | 12,690 | 10,773 | 1,917 |
| New noncovers with a shared affine fit | 1,368 | 1,368 | 0 |
| **Total passing the common-zero test** | **16,245** | **14,328** | **1,917** |

The two layouts are related by the previously checked invertible transformations. The replay verifies the transformations again. Counts are per layout. A representative stands for three or six choices. All six representatives within each remaining group have combined weight 27. The latest screen removes 6,804 of the earlier 8,721 unresolved choices. The [earlier score projection](dqi-93-multilayer-14-12-2026-02-58-14.md) is unchanged. At Q900 and two DQI errors, even the hypothetical 40-product design projects to 33.78725.

## What was challenged

Fix four omissions from the 42-term multiplication template. Retain 38 direct products, add two products of general linear forms on the combined 24 input bits, and permit XORs of earlier gate outputs into either control in any acyclic order. The direct product when earlier signals vanish is the gate's seed. Normalize constants into linear terms. The required multiplication is zero at the origin, so the final constant vanishes. The output is a linear map of input bits plus a 12-bit direction times each gate value. Use both ordered input orientations. A gate with a repeated direct factor has an affine seed, which can be absorbed into the linear part, leaving a zero seed. Such a reduction to one useful covering seed cannot pass the one-factor test below.

Cognitive Research's research-investigator and three Astra 6.3 reviewers examined the possible failure of the previous frontier cap, the special five gates and the affine exception separately. Strong inference tested whether previously capped cases could be exhausted by enforcing one common readout. Model-based reasoning compared the relaxation to explicit shifted gates. Bisociation and trisociation linked the gate order, the linear readout and indistinguishable input pairs. A positive result on a relaxation is never counted as a circuit.

## Which suffixes can exist

All 1,938 records split into 323 groups by omissions and a retained triple. The three masks of this triple are the nonzero elements of a binary plane. Together with the two mixed products they give five special gates. Each orientation has four independent linear control coordinates q on this plane across the two operands. The zeros on the axes span the 20-dimensional kernel of q, so only four input columns remain free in the readout. Whenever all five special seeds vanish, both operands project to zero. Indeed, two nonzero projections each light two of the three original masks and must overlap. With one projection zero the checked mixed-axis zeros force the other to zero as well.

For a proposed suffix, use ordered inputs whose active seeds lie inside it. Earlier gates vanish by induction. When prepending gate k only newly admitted rows need evaluation. Gate k fires there. Enumerate its four possible XOR shifts into each later gate in causal order. Keep a single binary system of equations for all prior rows and all new rows. Its columns are actual gate values, q and the target output. If i gate columns remain to be determined, the residual target rank after eliminating the known input and signal columns cannot exceed i. At zero remaining columns, one shared assignment of all output directions and the affine correction must fit. Cache only failures after dropping all suffix signal columns at the initial rank test. These projections depend on the gate set, independent of its internal shifts.

Choose the lexicographically first topological order of any circuit. A later gate with a smaller index and no predecessor inside the old suffix must receive a nonzero shift from k, or it could have been chosen before k. This removes equivalent orders while retaining a representative of every compatible network. Only original supports of weight at most five are needed for this first test. Dropping larger supports weakens a necessary condition.

| Run | Checked | Newly excluded | Still unresolved |
|---|---:|---:|---:|
| Eight positions, 400,000 partial shifts per representative | 1,938 | 1,434 | 504 |
| Ten selected groups, 1,000,000 per representative | 60 | 60 | 444 |
| Ordinary suffix, nine positions, 2,500,000 per group | 74 groups | 18 representatives | 426 |

The first two passes exhausted 1,494 cases after 105,602,664 partial shift trials across the completed attempts. Independent Python enumeration of whole shifts matched four selected small frontiers. A separate collision test independently rejects 48 of the same representatives. On a singleton class where only k fires, compare inputs agreeing on q and both controls of every possible later gate. Distinct targets are impossible. In eight groups only four gates initially avoid collisions. Even granting all four as later gates, every remaining class still collides. Applying this argument to multi-seed rows with a guessed superset of later gates would be unsafe.

### Independent depth bounds

Let D be the span of the four omitted output labels. On each special gate's singleton class, elimination of q and the constant leaves exactly D. For either mixed gate this remains true even after removing **all** affine input columns. The replay verifies this on all six orientations in every group. D has rank three in 336 representatives and four in 1,602.

On a mixed singleton the first layer is constant, and the second is affine because each direct seed is fixed. Consequently all directions of D must be available from layer three onward. In a three-layer circuit the terminal layer alone must supply them. No special gate can be terminal because its singleton residual is nonzero. For ordinary terminal gates, singleton and pair rows with q zero give linear equations fixing individual directions or their XOR. Missing singletons grant a free direction. If the directions already forced have span V and there are f undetermined directions, fitting D requires rank(V + D) − rank(V) ≤ f. Even granting all remaining singleton directions, 219 groups fail immediately. Searching compatible subsets closes the other 104. The walk visited 15,967 nodes across the 323 groups.

This also means no special gate can belong to the penultimate layer. Its singleton residual D would have to come from terminal gates alone. For depth four, both final layers must therefore be ordinary. For each terminal set T, try compatible penultimate sets P. On P singleton rows, terminal shifts depend on one fixed source, so the output is affine in the controls of T. On rows supported on P and T, penultimate gates equal their seeds. Reduce their output equations modulo the span of T. Charge any new forced terminal directions against its still-free dimensions, and bound the combined span as above. This rejects 210 groups at depth four, overlapping the all-depth results. Among the 71 unresolved groups, 25 fail this test. The other 46 have only a relaxed pair of layer sets, with no known valid shift assignment.

### Grouped all-depth check

Consider the last special gate in a topological order. Its singleton residual requires the ordinary suffix after it to span D. Restrict both operands to the kernel of the retained plane, leaving 1,024 values on each side. This removes the affine term and treats all six orientations identically. On these inputs keep original support weight up to nine and use the shifted-gate equations on the 35 ordinary gates. Stop as inconclusive as soon as the suffix could span D, the length limit is reached or the shift allowance is exhausted. At each cut, r independent signal equations force r combinations of the n suffix labels. Their right-hand sides together with n − r free directions must be able to cover D.

The groups beginning at parent indices **1050, 1470 and 1644** exhausted their frontiers, including when replayed with the opposite topological tie break. Both orders reached identical state counts by size. All other 71 groups hit the shift cap. This necessary condition applies irrespective of total circuit depth.

## Does a nonzero affine correction open another route?

For the shared retained plane the answer follows directly. When all retained seeds vanish, at least one operand has zero projection onto the plane. If neither new seed fires on this input, neither fires on either corresponding axis input. The zero targets on those axes force a zero linear correction on their sum. A nonaxis field product cannot be zero. This proves coverage is necessary within this family, even though the affine map remains free on four coordinates in the suffix test.

For unrestricted 24-bit controls, consider the required set T of nonaxis inputs with no retained seed active. For products ab and cd, simultaneous zeros lie in the union of the four intersections obtained by setting one factor of each product to zero. For one such cross pair h,w, the two-bit projections on x and y agree at each intersection. The zero-axis equations imply that the linear correction on x vanishes on the x-projection kernel, and likewise for y. Consequently the target on this intersection is a linear function of the shared two-bit projection. Its observed labels span at most two dimensions. This is a bound on **one intersection**. We did not impose a rank-two bound on the global readout.

| Required labels missed by a cross plane | Valid planes |
|---|---:|
| None | 80,229 |
| One independent label | 694,671 |
| Two independent labels | 72 |
| **All planes** | **774,972** |

The replay uses the following reductions.

1. A plane avoiding a given set of common zeros has two of its three nonzero forms active on each required row. At least one form covers two thirds of any chosen subset. Enumerate such forms and solve for their partners on **all** mandatory rows where they vanish. Swapping the operands is reversed on output.
2. For a single missed label, first cover the other three classes. If every support realizing that label contains the same omitted index, removing that index leaves a fully covered triple. Extend each such triple to four. Handle the 2,844 exceptional omission/label combinations with empty support intersection separately by requiring coverage everywhere outside the chosen label. The 42 original singleton labels are distinct. A factor shared across both products would itself have to cover every row outside at most one missed label, because its zero hyperplane leaves just one common projected bit. This would give a zero-rank partner system. The positive ranks in both scans rule that out.
3. For four independent omitted labels, the quotient by a two-dimensional missed-label space has two original columns forming a basis. Their two singleton classes and their sum must be covered. Enumerate all such pairs, including the separate case where one form alone covers the pair. Require consistent, injective two-bit signatures for missed labels when extending to the remaining columns. This yields 69 planes. For each of 927 dependent quartets of rank three, try all seven two-dimensional subspaces. When the partner equations leave many choices, condition on the one nonzero label whose first projection bit is zero. All inconsistent signatures must be covered. This produces three more planes.
4. Join cross edges in four-cycles. Opposite vertices are paired into products. For each noncover, solve a single system for a 12-by-24 map across every common zero, including both axes. Of 47,220 cycles, 14,877 cover T. Of the noncovers, **0 of 20,757** with multiple missed labels and **1,368 of 11,586** with one missed label admit a common map. None of the 72 additional rank-two planes generated another cycle. The earlier counterexample with omissions (15,19,23,38) is among the 1,368. Each map is unique because its common-zero rows span all 24 input coordinates.
5. Subtract the unique map. Every gate now has a nonempty singleton class. A possible last gate requires a constant residual on its class. This fails for all gates in 1,350 cases. The other 18 allow just one last gate. Starting from the zero span, admit a gate when every singleton difference is in the span already allowed, then add one residual direction. This grants all potential orders together. The span stalls at rank one in each case. The output needs rank 12 because the bilinear part is unchanged by linear correction and its 12 components are independent. Python reproduced the result from the recorded masks and labels.

## Decision and next experiment

Prioritize the **46 groups** for which four layers remain open. The [run data](evidence/score338-20261213/asymmetric-affine.json) lists them under `remaining` with minimum depth 4. Use the saved layer sets as starting points. Solve a single assignment of both control shifts and output labels over the full relevant rows for each layer pair. If one pair fails, enumerate the other compatible layer sets before excluding its group. Preserve the full four-column affine freedom. For the 25 deeper groups, a reusable search state must include the actual signal equations and internal shifts, since identical sets of gates can compute different functions.

Even a successful suffix requires a complete circuit that agrees on all 16,777,216 inputs, followed by both native layouts, restoration, phase and executed price. The exclusions are scoped to the fixed 38 retained seeds and two replacements. They leave other multiplication templates open.

## Change record

Added a dated investigation, exact run tables and two executable replay documents. Linked this result from the prior report so the original capped counts remain auditable. The Rust checks used temporary builds. No production source, circuit, certification, submission archive or cloud resource changed.
