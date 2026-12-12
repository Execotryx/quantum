# Where a DQI improvement can affect the complete price

12 December 2026, Asia/Qyzylorda. Reviewed the original Q900 control after [PR #25](https://github.com/Execotryx/quantum/pull/25) merged into main at `87dfe1999f5436c8be6a012e47edc8980274828b`. This research adds a local source inventory, algebraic exclusion tests and cost comparison. The decoder and certification records are unchanged.

## Decision

Keep the original decoder for pricing. The [field-3 experiment](dqi-field3-bridge-12-12-2026-17-01-13.md) attained Q894 inside one interval and Q900 overall, with about 56.51 extra gates on the aligned panels. A source-wide improvement has to affect the declared width or the charged gate count. The best **bounded arithmetic experiment** is a search for a substantially different 41-term GF(4096) product. The existing formulas resist small edits. This is a research target with no known witness in this investigation.

For a larger gain, investigate replacing the representation shared by a forward computation and its return. Look for a product or quotient held only for later reversal. Recover its value from the surviving operands, and repay its measurement phase while the original factors remain available. Start with the forward and return ranges in the group inventory, establish the correspondence from the actual source, and prove phase and classical outcomes for every guard before crediting savings. Equal dimensions alone do not establish that two groups are inverses. The [earlier measured-bank screen](degree35-dqi-return-measurements-27-11-2026-14-49-29.md) excluded a simpler return-only deletion. The [external two-wave audit](https://github.com/Acceleratorer/quantum-circuit-compilation-clean/blob/main/experiments/exp-140/README.md) reports a separate Q899 solution near 301.53B. The original dataset again denied access, so its result is an external comparison only.

## Gate and score comparison

The pinned [control](evidence/dqi-field3-bridge-20261212/control-full.json) measured 316,135.149951 gates, Q900 and zero errors in 102,400 shots. Holding its repetition factor and the [companion prices](evidence/dqi-field3-bridge-20261212/qualification.json) fixed, the relative DQI cost is (Q/900)² times the ratio of gate counts. A 1% cut at Q900 needs 3,162 whole gates. Score 35 needs a DQI cost at most 266.841B, or 39,594 whole gates saved at Q900.

| Scenario | Net gates saved | DQI cost | Projected portfolio |
|---|---:|---:|---:|
| Original measured DQI | 0 | 305.045B | 33.4732 |
| Optimistic whole-product regrouping ceiling in the 222 groups | 504 | 304.559B | 33.4910 |
| 41 terms at all 3,495 12-bit field sites | 3,495 | 301.673B | 33.5975 |
| 91 terms at all 428 24-bit field sites | 3,424 | 301.742B | 33.5949 |
| Hypothetical complete Q895 with just the recorded bridge overhead | −56.51 | 301.719B | 33.5958 |

These projections are alternatives. The regrouped and 41-term products overlap. One saved gate per 12-bit site would allow only 333 extra whole gates before missing 1%. The [published bilinear bounds, Table 1](https://lemmata.iol.berlin/gf128-rank/) give 34 through 42 for degree 12. Even attaining 34 at every identified site leaves 11,634 whole gates to save elsewhere at Q900 and projects to 34.5226. The bound applies to separated bilinear multiplication. A different nonlinear representation requires its own analysis. [Tensor synthesis background](https://arxiv.org/abs/2602.15285)

## Source inventory

The [v2 decoder by Tony Li and Areeb Ali](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2) is the source for the [control receipt](evidence/dqi-field3-bridge-20261212/control-full.json). Six decompressed fragments contain 266,405 unconditional CCX operations in 8,212 layers under the cut rule below. [Site inventory](evidence/dqi-product-audit-20261212/sites.json) records fragment index, first and last charged line (one-based, inclusive), number of CCXs, and polynomial factors as binary coefficient masks.

| Index | Fragment under decoder/ | 42-term field | 99-term field | 99-term repeated factor |
|---|---|---:|---:|---:|
| 0 | quantum_decoder_to_field_1 | 1,275 | 163 | 0 |
| 1 | field_1_to_field_2 | 16 | 4 | 0 |
| 2 | field_2_to_root_1330_phase | 435 | 48 | 0 |
| 3 | root_1330_phase_to_field_3 | 275 | 62 | 1 |
| 4 | field_3_to_field_4 | 101 | 0 | 0 |
| 5 | decoder_return | 1,393 | 151 | 3 |
| Total | | 3,495 | 428 | 4 |

The two field families cover 189,162 unconditional CCXs, about 59.84% of the measured mean. The four repeated-factor cases have modulus (0x1e8f)². A nonzero element squares to zero in that algebra, which rules out the ordinary Chinese remainder split into two fields. The 99-term construction in [Syed Asad Ali’s generator](../third_party/dqi-syed-v12/src/src/controller_work/night_root/extension24_tensor.py) is a useful independent comparator.

### Identification procedure

1. Read each fragment in source order. End a run at nested or inline guards and at every operation outside X, CX, SWAP and CCX. Carry the CX and SWAP frame forward on control rows and its inverse on target columns. Ignore X offsets for the homogeneous tensor only. Attach a distinct formal tag to each CCX output, XOR and swap the tags with the wires, and begin a new layer before a tagged control is used.
2. Greedily scan each layer for 99 then 42 consecutive products. Require the first two left forms in each triple to XOR to the third. Require left and right ranks n, joint rank 2n and direction rank n, with n equal to 24 or 12. Every output direction must annihilate both control spaces. If a test fails, try the shorter size or advance one position. These sufficient filters can miss other encodings.
3. Number independent rows in their order of first appearance, for each mode separately. Form the binary tensor as a sum of outer products. Normalize the slices on the first left and right basis vectors by multiplying each input by its corresponding inverse map. This makes their product the unit. Find a coordinate whose first n powers starting with the unit form a basis. Check every basis pair against the power table, express power n in that basis and factor the resulting monic polynomial by binary trial division through degree n/2.
4. The normalized 12-bit formulas yield 0x13f3 at 2,187 sites and 0x1897 at 1,308. The 24-bit field gives 0x194461d. Constants and linear terms, preserved values, measurements and endpoint layouts remain obligations for any emitted replacement.

### Why small edits fail

[Normalized formulas and two-for-one tests](evidence/dqi-product-audit-20261212/constraints.json) contain the three ordered 42-term factor lists for each template. Mode 0 is left, 1 right and 2 output. Each term is a binary mask in the local 12-coordinate basis. The [three-for-two test](evidence/dqi-product-audit-20261212/triples.json) extends the same search.

For each nonzero 12-bit vector x, contracting any one mode gives an invertible 12 by 12 matrix M(x). Hence at least twelve forms must fire. In each of the six original lists, 57 of 4,095 vectors activate exactly twelve terms and cover every term. A single deletion fails immediately. When exactly twelve terms fire, the other two lists restricted to those terms form invertible matrices U and V with M(x) = U Vᵀ. For every active j, vⱼᵀ M(x)⁻¹ uⱼ = 1. Thus a linear functional on the inverse matrices must return one for every minimum-weight x containing j. An inconsistent binary linear system rules out that list even with both other lists free. The unedited controls pass this check.

For all two-term drops, enumerate nonzero replacement forms hitting every contraction left with eleven active terms, rejecting any lower count. The 72 surviving cases across modes and templates all failed the inverse test. For each three-term drop, require both new forms on rows remaining at ten, and at least one on rows at eleven. Discard inconsistent forced rows, then enumerate unordered pairs with repetition by intersecting bitsets of eligible forms. All 415,224 cases reaching the final check failed, including 54,294 per input mode and 99,024 per output mode for each template. Counts include equivalent descriptions. A 41-term separated bilinear formula must therefore replace at least four old forms in **each** mode relative to these fixed lists. This excludes a local neighborhood, with no general impossibility claim.

### Why regrouping has a low ceiling

The [group evidence](evidence/dqi-product-audit-20261212/group-test.json) records fragment, first and last CCX lines, dimensions in words (calls, left, right, output), sorted binary flattening ranks, disposition and optional witness (two slice vectors and first differing zero-based column). Use only whole layers composed of at least two identified 42-term calls with disjoint input spaces, dimensions divisible by twelve and every output direction annihilating all inputs. This gives 222 groups with 2,851 calls. The replacement model permits independent binary linear maps around whole GF(4096) products, keeping left and right separate in each group. No sharing across groups or extra nonlinear primitives is assumed.

A field product contributes at most twelve to each flattening rank. The largest rank divided by twelve and rounded up leaves at most 59 removable products, with 174 groups already tight. In the square cases attaining that bound would make both wide maps invertible. For an invertible slice A and another slice B along the short mode, BA⁻¹ would then be similar to a block diagonal matrix of field multipliers. It must satisfy (BA⁻¹)⁴⁰⁹⁶ = BA⁻¹. Permuting the tensor modes is valid here by the nondegenerate field trace pairing. The witnesses fail this equality in 47 groups, requiring at least one extra call apiece. One rectangular case remains at its flattening bound. At most 12 whole calls could be saved, even granting free linear maps. No such saving has been demonstrated.

## Independent catalog check

The [public circuit catalog v255](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/255) has 926 records. The downloaded manifest SHA-256 was `4ad0068b7be431abf102f8f3ba87f21da523f4eef32d87884739bcd70cc7e580`. The lowest positive local component prices were 305.022B for [DQI](https://www.kaggle.com/code/jazivxt/quantum-ready-payments), 60,127.73 for [inverse square root](https://www.kaggle.com/code/mos3santos/quantum-ai-vqcc-33-62344) and 244.111M for [chemistry](https://www.kaggle.com/code/dennis6886/qcc-verified-circuit-refit-lab). Combining these separate observations projects to 33.6320. Only the manifest was evaluated. No external member was admitted or certified.
