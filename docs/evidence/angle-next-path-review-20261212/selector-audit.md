# Selector successor audit: why the pilot stopped and what to change

**2026-12-12, Asia/Qyzylorda. Reviewed main: `d49b08eded5525617a9c60f618658c23468110a2`.**

## Conclusion

The saved selector result is internally reproducible. It stopped because each physical-coordinate payload elimination bought one rank drop for 13–14 CCX, exhausting the exact canonical surplus. It did not stop on wall time, matrix inconsistency, event capacity or workspace. Its tiny quadratic solution-coset exploration was especially narrow: the two nonzero quadratic kernel directions were always the address-only monomials q0·q1 and q0·q2. Within each of the 152 payload systems, all three tested polynomials had exactly the same CCX cost.

The strongest follow-up supported by this evidence is a **rank-efficient low-cost nonlinear elimination screen**, allowing useful affine payload-coordinate choices and directly searching low-polar-rank solutions, before any full continuation. A larger beam or target window can be a controlled ablation, but the present receipts do not show a mechanism by which those changes alone bridge the observed cost gap. This recommendation identifies a discriminating experiment, not a demonstrated affordable writer.

## Scope and reproducibility

The audit only replayed saved artifacts and analyzed their matrices and costs. It did not generate new optimized candidates, rerun the registered scientific search, run native compilation, or modify the repository. The replay script and machine-readable checks are `audit_selector.py` and `selector-checks.json` in this directory.

The replay reconstructed the original physical support from the three hash-bound packed fixtures, checked all original archive manifest entries, and verified that eight relevant implementation dependencies on merged main match their archived execution hashes. It then independently recomputed:

- All **19 accepted beam states**, including their saved component tapes, forward/inverse endpoint action, restored controls, physical support hashes and discrepancy ranks.
- All **153 complete differential matrices**, each of rank **1,228** over **5,566** features, with exact particular-solution substitution.
- All **457 saved polynomial candidates**, re-emitting their circuits and reproducing every recorded CCX/CX count, output support and budget-pruning decision on all **4,760 endpoint states**.
- The quadratic polar rank using a separate packed GF(2) elimination. Every saved candidate's CCX charge equals half that independently recomputed rank.
- All selected kernel-vector identities and their complete differential substitution.

The replay took 59.33 seconds in the available Python 3.13 environment. It is an independent replay at the tested software scope, not a new native qualification.

Primary artifacts:

| Artifact | Identity |
| --- | --- |
| Selector execution source | `90ee7c5a44de78efec553679c57f08fd83fa2768` |
| `selector-original.zip` SHA-256 | `50ad219767c19bf0c52597bef3d42121295896e84cce99b6d9f4b915810f61b0` |
| Original compressed attempt stream SHA-256 | `8d9543d85396699bbe49a6538308b6e05f3e9354e4b58bc3ddca7d28bc4ba87d` |
| `selector-capability.zip` SHA-256 | `1eac4851f4259eed42d575729a6317931b565d77f2262699aa73b6e6ecaede3d` |

The full source hashes are in `selector-checks.json`. Repository sources are [selector implementation](https://github.com/Execotryx/quantum/blob/d49b08eded5525617a9c60f618658c23468110a2/tools/chem_angle_selector_successor.py), [selector runner](https://github.com/Execotryx/quantum/blob/d49b08eded5525617a9c60f618658c23468110a2/tools/chem_angle_selector_run.py), [quadratic compiler](https://github.com/Execotryx/quantum/blob/d49b08eded5525617a9c60f618658c23468110a2/src/qcompile/chemistry/quadratic_compiler.py), and the [saved selector archives](https://github.com/Execotryx/quantum/tree/d49b08eded5525617a9c60f618658c23468110a2/docs/evidence/angle-selector-successor-20261212).

## What the actual attempt history shows

The following table gives the best retained state at each depth. Different depths can have different beam ancestors; this table is not a claim that every displayed state is the parent of the next. The final best target sequence was `[22, 28, 30, 31, 27, 33, 35, 24, 26, 34]`, including selector initialization.

| Payload depth | Paid prefix CCX | Remaining quotient rank | Necessary final encoder floor | Surplus below 225 |
| --- | ---: | ---: | ---: | ---: |
| 0, after selector | 13 | 94 | 107 | 118 |
| 1 | 26 | 93 | 119 | 106 |
| 2 | 39 | 92 | 131 | 94 |
| 3 | 52 | 91 | 143 | 82 |
| 4 | 65 | 90 | 155 | 70 |
| 5 | 78 | 89 | 167 | 58 |
| 6 | 91 | 88 | 179 | 46 |
| 7 | 104 | 87 | 191 | 34 |
| 8 | 118 | 86 | 204 | 21 |
| 9 | 132 | 85 | 217 | 8 |
| 10, all rejected | 146 | 84 | 230 | −5 |

The first payload window produced 24 candidates, and each later attempted window produced 48. All 48 depth-ten candidates failed the prefix-plus-rank test. All systems were consistent. The event-cap rejection count was zero. The actual original campaign took 177.59 seconds through supervised verification, far below its 3,600-second total reservation; extra wall time alone would not have changed this deterministic terminal state.

After the 13-CCX label, the pilot can spend at most 212 more CCX to remove 94 remaining rank dimensions: an average of at most **2.255 CCX per rank drop**. The first nine accepted payload eliminations instead spent 119 CCX, or **13.222 per rank drop**. At the final retained prefix, only 93 paid gates remain for 85 dimensions, leaving just eight charges above the rank floor. A next step dropping one rank could cost at most nine CCX; every tested next component costs 14.

These are necessary-cost diagnostics under the restored append-only canonical architecture and literal inverse. They do not prove that the unvisited targets, other polynomial representatives, affine output frames, shared blocks or other architectures cannot work.

## Why the kernel variants did not provide meaningful cost diversity

Feature order starts with the constant, 105 linear controls, then lexicographic control pairs. The first 11 controls are the address wires q0, q1, q2, q3, q4, q5, q6, q8, q9, q10 and q11. Both endpoints in every pair have the same address.

For every payload system, the chosen kernel masks were exactly `1 << 106` and `1 << 107`, representing q0·q1 and q0·q2. Each has a nonzero quadratic projection and they are independent, so they satisfy the registered rule. Nevertheless, their paired differential is identically zero because both factors are address wires. The three variants changed CX counts and could change later support, but produced no CCX difference in any of the saved 152 systems.

This is a weakness in the registered candidate-selection rule, not evidence that the implementation violated it. The complete system has nullity **4,338**, while this rule samples only the particular solution and two simple directions. It does not search for a low-rank representative of that affine solution space.

Do **not** infer that every address-only or individually invariant quadratic addition is useless. Such additions can change polar rank by matrix completion and can change the support seen by subsequent operations. A new search may prioritize richer variations or directly optimize the polynomial rank, but globally quotienting these directions out of the admissible solution space would require its own proof.

## What compiler tuning can and cannot change

The restored-polar-pivots compiler emits one CCX for each rank-two alternating block. Its charge is exactly half the quadratic polar rank. For the fixed quadratic polynomial, a sum of k products of linear forms has polar rank at most 2k; the existing compiler attains that lower bound in its model. Merely choosing different parity pivots, shortening CX chains or changing the invertible control basis cannot reduce the required CCX count of that same polynomial.

Useful changes must therefore affect the polynomial representative, the output coordinate being eliminated, cross-component sharing/cancellation, or the admitted computational model. CX simplification can still reduce event size and practical replay time, but it does not directly move the charged family budget in this static price model.

The current state ranking is paid prefix CCX, zero work, CX count and deterministic trajectory identity. Since all saved candidates at a given depth have the same remaining rank, changing that ranking to paid-plus-rank alone would make no difference on these receipts. An objective should still report paid cost per achieved rank drop and remaining surplus; a wider representation may produce states for which those quantities distinguish candidates.

## Recommended first discriminating check

Freeze the exact saved post-selector support and look for one- or few-CCX nonlinear updates that reduce its rank, with full physical proof. Run a small prospective comparison between the historical target-specific interpolator and an affine-basis-aware low-cost product screen. The question is whether the 13–14 charge comes from the chosen polynomial representative/output coordinate or reflects the wider low-cost grammar.

A concrete restricted test avoids an unconstrained nonlinear solver: choose a registered target-free linear factor u and solve

`Delta(u*v) XOR Delta(affine correction) = Delta(target)`

jointly for the target-free linear coefficients of v and the affine correction. Once u is fixed this is an exact GF(2) linear system. A valid solution has a quadratic part of polar rank at most two and can be priced through the existing emitter at at most one CCX. Two prospectively chosen u factors give an analogous linear system for two v factors and an affine correction, with at most two CCX. The factor library, target order, candidate count and termination must be frozen before examining new outcomes. Negative results exclude only that library and grammar.

A broader affine-output screen can seek a product whose paired difference lies in the span of remaining discrepancy columns modulo the constant. However, span membership alone is insufficient. A legal update direction d must preserve the selector and prior invariant coordinates, and both factor linear forms must satisfy u(d)=v(d)=0 so they survive the update. The chosen output functional must pair nontrivially with d. Independently replay the actual net map and check that rank decreases. Squares and degenerate products can satisfy a membership relation while failing those reversible-direction conditions.

This approach exploits the fact that CX basis changes are uncharged in the current budget and that the desired endpoint invariant is a subspace condition. It preserves the canonical budget proof when each accepted block restores its operands, the encoder stays append-only and the decoder remains its literal inverse. It should begin from the saved 13-CCX prefix, whose necessary floor is 107, rather than from the nearly exhausted depth-nine prefix.

## Decision criteria and caveats for the plan author

- A verified one- or two-CCX rank-reducing block is a promising component result. It does not establish a complete payload or family; current support must be refitted and all 94 rank dimensions must ultimately be removed.
- Any sequential continuation should track `paid + current_rank <= 225`, achieved depth, cost per rank drop and the complete 450-body gate. Family entry still requires the actual complete pilot, and all five encoders must sum to at most 585.
- A wider beam or full target census is useful as a bounded ablation if its purpose is stated. Do not frame extra compute as the identified solution to the factor-of-six observed charge gap.
- A negative low-cost library screen does not prove a global quadratic lower bound. Full coset low-rank search, other output bases and shared reversible computations remain distinct possibilities.
- The synthetic 94-layer capability proves traversal, emission and replay machinery on a planted case. Its one-CCX encoder does not predict actual-data affordability.
- The frozen append-only prefix bound must be reconsidered if a new optimizer permits deleting/recompiling earlier CCX. It cannot be carried across that architecture change without a new argument.
- Preserve raw q7, current-support identities, full aliases, width/work ownership, restored parity controls, all-attempt resource receipts and method/circuit/software attribution. Native and full-family qualification remain separate.
