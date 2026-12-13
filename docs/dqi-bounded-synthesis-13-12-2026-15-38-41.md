# Bounded DQI synthesis results

Created 13-12-2026-15-38-41, Asia/Qyzylorda. The [implementation branch](https://github.com/Execotryx/quantum/tree/codex/dqi-bounded-synthesis) starts at [the registered plan](https://github.com/Execotryx/quantum/commit/55c4a93e84156bc9699e202e933fc7a00ef686e4). See the [contract](../openspec/changes/investigate-bounded-dqi-synthesis/design.md), [prior challenge](score338-challenge-13-12-2026-15-19-09.md) and [complete compact campaign](evidence/score338-20261213/bounded.json).

## Decision

No candidate reached 40 or 41 products. Retain both 42-product controls. The exact inverse test rejected every distinct proposed list per case. The remaining search space is open. No full decoder rewrite, paid verification, submission or new score resulted.

| Selection family | Patch target | Cases | Inverse rejection | Duplicate | No list in sampled dictionary |
|---|---:|---:|---:|---:|---:|
| Smaller | 22 | 18 | 72 | 0 | 0 |
| Smaller | 23 | 18 | 36 | 0 | 0 |
| Larger | 22 | 38 | 0 | 0 | 76 |
| Larger | 23 | 38 | 2 | 2 | 72 |
| Total | | 112 | 110 | 2 | 148 |

The last three columns count attempts. Across 260 integer solver calls, 108 returned optimal proposals and 148 reported infeasible for their restricted dictionaries. Four smaller 23-product attempts reached a solver limit with a usable incumbent. These were mask 13545 in the 1,308-call template and masks 10224, 16162 and 16200 in the 2,187-call template. All four incumbents passed the scalar ranks and failed inverse pairing. Separately, masks 4065 and 6128 in the larger 2,187-call family each produced an optimal list twice. Their repeats earned no credit. No new list survived to endpoint solving. The held-out positive controls exercised that solver and native lowering.

The smaller 22 searches use all 36 admissible labels but sample only four lists per selection. The other searches use up to 80 labels including original directions, combinations and seeded samples. The smaller 23 search also keeps the 36 promising directions and permits additional labels. Two different objectives on the same dictionary are two attempts at one feasibility problem. Neither the sampling nor the solver's infeasibility status proves a global lower bound.

## Controls and implementation

- [Registration and runner](../tools/dqi_bounded_synthesis.py) check the four input hashes, native backend, solver environment, coordinate frames and queue. The runner writes a fresh registration before running controls, retains each case separately and rejects missing cases or changes of identity. Its final JSON contains the ordered cases, controls, code hashes, stop reasons and both companion projections.
- [Label and endpoint solver](../tools/dqi_patch_solver.py) builds the scalar ranks, bounds multiplicities and uses integer proposals. It intersects images of tight symmetric slices, then checks consistency of the required inverse pairings over GF(2). The known rank-feasible list for mask 4066 failed at label 1 with 899 tight selectors and a four-dimensional intersection. For surviving lists, bit-vector equations match the alternating matrices of the selected tensor. Both banks may occur in either input parity. Ordering the three nonzero vectors in each two-dimensional plane removes equivalent choices. The resulting change of diagonal terms is repaid explicitly.
- [Product validation](../tools/dqi_patch_product.py) compares all 276 quadratic coefficients on the original 24 inputs and computes all 24 linear corrections. The gate set fixes zero. Reversible row operations expose two independent controls and the dirty accumulator direction. Each product requires one CCX. Original, recovered and transferred products use the same independent reference evaluator.

| Source | Destination | Original CX | Recovered CX | CCX | Width |
|---:|---:|---:|---:|---:|---:|
| 1,308 | 1,308 | 716 | 736 | 42 | 36 |
| 1,308 | 2,187 | 1,204 | 1,316 | 42 | 36 |
| 2,187 | 1,308 | 1,124 | 1,292 | 42 | 36 |
| 2,187 | 2,187 | 836 | 856 | 42 | 36 |

Each of eight serialized controls passed 144 basis pairs and 112 seeded pairs with nonzero initial accumulator words. Every wire matched after the forward operation and after a second application. Raw phase stayed clear. Both original same-frame KMB hashes matched [the original frame receipts](evidence/dqi-restoration-20261212/product-frames.json). Cross-template transfers and recovered triplets retained their physical product count. These are isolated field products, with no claim about a complete 900-wire substitution.

## Portfolio sensitivity

At Q900 with one error the editable source projects to 33.57981, to 33.70447 for 41 products everywhere, and to 33.83101 for 40. The last case requires at least 3,070 of 3,495 sites at zero overhead. At Q902 its projection falls to 33.78099. With two errors, 40 products at Q900 project to 33.78725. Two or three additional Q36 equivalents would increase that to 33.80074 or 33.80750. All are worse-companion projections. The [prior full archive outcomes](v259-paired-submission-13-12-2026-03-28-30.md) remain unchanged.

## Replay and next decision

Use the frozen Linux environment with Python 3.13.15, NumPy 2.3.5 and SciPy 1.17.0. Put the isolated z3-solver 4.15.4 directory on PYTHONPATH ahead of the project sources. BACKEND points at the pinned Linux backend JSON and WORK names a new directory on the E-backed distribution.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$SOLVER:$PWD:$PWD/src:$PWD/tools"
python tools/dqi_bounded_synthesis.py "$BACKEND" "$WORK"
python -m pytest -q tests/test_dqi_bounded_synthesis.py tests/test_dqi_mixed_patch_bound.py
openspec validate investigate-bounded-dqi-synthesis --strict
```

The first complete run and the repeat after reporting and typing fixes agreed on all controls and 112 case records excluding elapsed times. The final run lasted 48.52 seconds. Its aggregate SHA-256 is `0032b233ab9817626af941b4bfba141a664f587f1fc0d2d3a1e05e998bc79cf8`. The [tests](../tests/test_dqi_bounded_synthesis.py) replay every proposed list without external assets, check negative mutations and gate optional Z3 recovery on its availability. All 50 focused tests, Ruff and Pyright passed. Solver limits may vary across machines.

Next, use each contradiction to constrain the next integer proposal. For a rejected label, retain the exact subset of tight selectors needed for the contradiction. Require either zero multiplicity for that label or at least one additional activation on those selectors. Validate the cut against controls before applying it. For the larger cases, extend the dictionary using violated rank constraints. Any new exact formula still requires both physical layouts, a decoder-level implementation and matched historical, panel and full verification.
