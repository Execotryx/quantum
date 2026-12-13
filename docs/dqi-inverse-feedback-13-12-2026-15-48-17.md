# Inverse-pairing constraints in bounded DQI synthesis

Created 13-12-2026-15-48-17 in Asia/Qyzylorda on codex/dqi-bounded-synthesis. This follow-up to [the original study](dqi-bounded-synthesis-13-12-2026-15-38-41.md) tests whether exact failures can guide later proposals while preserving the same inputs and solver limits.

## Result

All 108 distinct lists from the rerun were new in their respective cases. Each had a separate exact inverse contradiction. Neither 40 nor 41 products qualified. Both original field controls, both recovered controls and all cross-template transfers passed as before. No archive, DQI decoder, cloud run or certification changed.

| Observation | [Original](evidence/score338-20261213/bounded.json) | [With inverse constraints](evidence/score338-20261213/inverse-cuts.json) |
|---|---:|---:|
| Cases / integer solver calls | 112 / 260 | 112 / 260 |
| Calls with a usable list, including duplicates | 112 | 108 |
| Distinct lists rejected by exact inverse pairing | 110 | 108 |
| Repeated lists within a case | 2 | 0 |
| Calls reporting infeasibility within the dictionary | 148 | 152 |
| Calls reaching a limit with a usable list | 4 | 25 |
| Calls reaching a limit without a list | 0 | 0 |
| Improved physical products | 0 | 0 |
| Elapsed seconds including controls | 48.52 | 97.92 |

Limit outcomes overlap with usable lists. The same direction dictionary is reused across attempts within a case. Counts of solver calls do not count independent proofs.

| Selection and patch target | Original | Rerun |
|---|---|---|
| Small, 22 products | 72 inverse rejections | 72 new inverse rejections |
| Small, 23 products | 36 inverse rejections | 36 new inverse rejections |
| Large, 22 products | 76 infeasible calls | 76 infeasible calls |
| Large, 23 products | 72 infeasible calls, two inverse rejections and two repeats | 76 infeasible calls |

On the two larger 23-product selections with previous proposals, masks 4065 and 6128 in the 2,187-site template, both attempts now reported infeasibility within their 80-label dictionaries. The smaller cases still produced complete lists under every objective. Their combined elapsed time rose from 10.26 to 58.72 seconds. Twenty-two of the 25 limit outcomes were in the smaller 23-product search. The timings describe these runs on the local machine. The new search used information from the historical campaign and therefore measures incremental coverage.

## What changed

The [solver](../tools/dqi_patch_solver.py) tracks which tight selectors restrict the common image and which inverse rows XOR to an inconsistent right-hand side. It reconstructs that certificate before applying a [conditional inequality](../openspec/changes/investigate-bounded-dqi-synthesis/feedback.md) to every direction active on its entire support. If a direction is used, some selector in the support must exceed its rank. This avoids banning a direction in a new context where the contradiction no longer applies. Repeated directions retain their individual multiplicity caps.

The [runner](../tools/dqi_bounded_synthesis.py) pins the previous aggregate, job identities, directions and native controls. It replayed 110 historical failures and the independent mask 4066 regression. These 111 certificates gave 104 distinct initial supports across 38 jobs. At least one prior constraint was active in 112 solver calls. Of those, 72 also used feedback from a preceding attempt in that same job. The new certificates each used three to seven selectors. All 108 constrained the endpoint halves to a four-dimensional space. Of those, 102 used three inverse rows and six used five. The constant 24-term reference for each selected patch was checked against each learned implication.

No improved list survived to endpoint solving. The held-out controls exercise that stage. The projection for a hypothetical 40-product Q900 circuit with one error remains 33.83101. The previous [paired full results](v259-paired-submission-13-12-2026-03-28-30.md) are unchanged.

## Reproduction and scope

Use the [same Linux setup](dqi-bounded-synthesis-13-12-2026-15-38-41.md#replay-and-next-decision) and a fresh WORK directory. Run `python tools/dqi_bounded_synthesis.py "$BACKEND" "$WORK"`. The historical aggregate must retain SHA-256 `0032b233ab9817626af941b4bfba141a664f587f1fc0d2d3a1e05e998bc79cf8`. The feedback aggregate is `eafe9817503db6aaa02e098d06aba69e3dd46305bb353c85c1906e5c35a00770`. Each case records its historical proofs, installed support counts and the status of each new attempt. Compare results by template, mask, target and seed. Time-limited incumbents may vary.

The [tests](../tests/test_dqi_bounded_synthesis.py) cover the independent three-selector inverse contradiction, altered proofs, integer multiplicities, live feedback into the following solve, refusal of a prohibited incumbent, historical replay and all 112 new cases. All 54 focused tests, Ruff and Pyright passed.

The two campaigns tested 218 distinct case-specific lists in total. These results leave other lists and larger dictionaries open. The repeated four-dimensional obstruction suggests investigating a whole family of incompatible restricted pairings before increasing the number of objectives.
