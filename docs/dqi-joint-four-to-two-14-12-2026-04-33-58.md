# Joint four-to-two multiplication search

**Update 14-12-2026-05-23-18.** The [five-layer and arbitrary-depth investigation](dqi-five-layer-14-12-2026-05-23-18.md) closes all 71 remaining groups. All 16,245 common-zero fits per layout in the 38+2 family are now excluded. The [next plan](../openspec/changes/screen-dqi-five-to-three/proposal.md) studies a different 37+3 family. The counts below are historical.

**Update 14-12-2026-05-05-20.** The [four-layer follow-up](dqi-four-layer-14-12-2026-05-05-20.md) rules out four layers for all 46 previously eligible groups. All 71 unresolved groups now require at least five nonlinear layers. The arbitrary-depth count remains 426 representatives or 1,917 choices per layout.

**Follow-up 14-12-2026-04-52-38.** The [asymmetric and affine investigation](dqi-asymmetric-affine-14-12-2026-04-52-38.md) reduces the 1,938 unresolved representatives below to **426** (1,917 choices per layout). All require at least four nonlinear layers. All 1,368 additional noncovers with an affine fit are excluded. The original counts below describe the earlier screen.

**Joint selection does recover candidates the old pairing rule missed. No 40-gate multiplier has yet qualified.** Of 13,905 additional choices per layout passing the initial coverage test, 5,184 are now excluded and 8,721 remain unresolved. The unresolved choices are all asymmetric. They need at least three nonlinear layers. No gate order, complete circuit or score improvement has been established for any of them.

| Candidate family per layout | Initial covers | Ruled out | Unresolved |
|---|---:|---:|---:|
| Prior paired replacements | 972 | 972 | 0 |
| New controls on x XOR y | 1,215 | 1,215 | 0 |
| New asymmetric controls | 12,690 | 3,969 | 8,721 |
| **Total** | **14,877** | **6,156** | **8,721** |

The table covers all four-term deletion choices and independent linear factors whose products cover every required nonaxis input. It does **not** count the full family allowing a nonzero affine output on uncovered inputs. A concrete counterexample below shows why this distinction matters. The unresolved counts describe a necessary-condition screen, not solution counts.

## Recommended next experiment

1. Work on the **1,938 unresolved asymmetric representatives** after symmetry reduction. Use the saved deletion and mask list. For each candidate, solve the unknown affine output on the four free coordinates together with the last few gates. Require one assignment of the gate controls and output directions across all rows. Rank alone permits different assignments at successive cuts.
2. In parallel, widen the initial filter to include nonzero affine readout. For a cross pair a,b, whenever a=b=0 we have (aₓ(x),bₓ(x)) = (aᵧ(y),bᵧ(y)). The zero-axis equations force the residual output on this intersection to be a linear function of these two bits. This gives a per-edge rejection condition. Then require one common affine map on the union of the four cross intersections. The per-edge maps need not agree automatically.
3. Before any native work, require full Boolean equality on 2²⁴ inputs. Then test both physical layouts, restoration, phase and executed price. The earlier [score model](dqi-93-multilayer-14-12-2026-02-58-14.md) still puts a hypothetical 40-product multiplier at 33.78725 with two errors and Q900, about 350 additional mean gate savings short of 33.8. No new score was measured here.

## Method and audit trail

Created 14-12-2026-04-33-58, Asia/Qyzylorda on `codex/dqi-bounded-synthesis` at `18022bac`. [Previous investigation](dqi-joint-suffix-14-12-2026-03-07-37.md) · [Results](evidence/score338-20261213/joint-four-to-two.json) · [Reproduction](evidence/score338-20261213/joint-four-to-two-replay.md)

### What the enumeration covers

Fix four distinct omissions D among the [42 original terms](evidence/dqi-product-audit-20261212/constraints.json). Keep the other 38 direct products and add two seeds uv and wz, each formed from two binary linear forms on the combined 24 input bits. The seed is the direct product with earlier AND outputs zero after constants have been normalized. Both controls can receive XORs of earlier ANDs in any acyclic order. A candidate for arbitrary dirty outputs must also work when the target and external inputs are zero.

Let T contain nonaxis inputs on which all 38 retained seeds vanish. If both new seeds also vanish, induction forces every AND to zero. Only an affine map of the inputs remains, with constant zero from the origin. First require the two new products to cover T, meaning at least one fires on every such input. This is necessary for zero affine readout, and suffices only for this initial test. The field product is nonzero on nonaxis inputs. We later allow any compatible affine correction, and separately test an example where covering T would be unnecessarily restrictive.

The [previous invertible maps](evidence/score338-20261213/joint-suffix.json) identify the two layouts algebraically. The replay rechecks all 42 controls and output labels under the maps. The enumeration runs on the 2,187-call layout and transfers to the 1,308-call layout by a basis change. Thus counts are per layout and do not represent independent native builds.

### Exhausting the covering pairs

1. There are 111,930 choices of D. For each, build a graph on nonzero binary forms. An edge joins two forms if they have no common zero in T. Then uv OR wz covers T precisely when all four cross edges uw, uz, vw and vz exist. Seek four-cycles, pairing opposite vertices as ANDs. Factor order and product order are free.
2. For any edge (a,b), exactly two of a, b and a XOR b fire on every required row. On the four singleton classes alone, one of these three forms h must fire on at least two thirds of the rows. For each h, sort all 42 classes by three times their active count minus twice their row count. Enumerate every four-class selection with nonnegative sum, keeping ties. Input exchange halves the search and is reversed on output. This is a necessary inequality, with no heuristic cutoff.
3. On **all** rows in T with h zero, a second form must be one. Binary elimination enumerates all solutions. Every solution gives the three edges of a two-dimensional plane. The minimum consistent system rank was 16, so no mask is one on all of T. This also disposes of a shared factor across products, which would have to be one everywhere, and a redundant seed with identical controls, which normalizes to an affine term and leaves only one productive seed.
4. The native scan examined 46,396,089 systems and found 80,229 distinct planes across 18,309 omission sets. Joining the edges gave 14,877 unordered covers across 2,184 sets. A separate Python check evaluated all 2,825,862 required ordered input and cover combinations. The two representations of the old shortlist matched all 972 previous covers. The independent XOR-only enumeration recovered 2,187 covers in total.

### Testing the new XOR choices

The 1,215 additions use just 27 omission sets with 45 choices each. Of them, 162 contain two products absent from the earlier 54, 918 contain one and 135 reuse two listed products with a different assignment of omissions. For example, drop (15,16,20,23) and let r = x XOR y. Use products of the parities (431,757) and (1455,2805) on r. Neither is on the old list. At least one fires on each of the 222 required ordered nonaxis inputs. Both can be zero on an axis, and those zeros span the axis, forcing zero affine readout.

The order-three symmetry reduces the additions to 405 representatives. For each we checked that common zeros span each axis. We then applied the [previous projection and gate-order test](dqi-joint-suffix-14-12-2026-03-07-37.md), recomputing ordinary and exceptional singleton classes for the actual products. The initial projection can discard possible terminal output directions. When that relaxation was inconclusive, we enumerated one shared assignment of actual outgoing shifts from the latest source and retained its ordering implications. The detailed record contains 645 tested first branches. No representative survived. This excludes those seed sets at any acyclic depth.

### Why the asymmetric family is different

All 12,690 remaining covers have four independent controls but use the same two-dimensional space on each separate input. Its three nonzero masks form a retained triple. In contrast to the XOR cases, the zero points on each axis span only ten dimensions. An affine correction can depend on the remaining four input coordinates. Carrying over the zero-readout conclusion here would introduce an unjustified exclusion.

Input exchange and the order-three map reduce these cases to 2,820 representatives, half of orbit size three and half of size six. We count actual orbit sizes when converting to layout totals. On rows with just one mixed seed active and all retained seeds zero, a network's first layer is constant and its second layer is affine because direct products are fixed. Removing the affine input columns leaves output rank three or four for every representative. This rules out depth two and requires at least that many gates at depth three or later, inside the same 40-gate budget.

We used two necessary tests that preserve the freedom to choose the affine readout.

- **Output span at the end of the circuit.** Work backwards from no later outputs. For a seed k firing alone, all earlier gates are zero. A gate whose four free input coordinates vanish on its singleton rows can join the possible final gates only if its required output differences lie in the span already available. Add one of its singleton outputs to that span. For other gates, grant an arbitrary affine fit on those rows. Treat a passing fit or a missing singleton class as inconclusive. If no further expansion is possible and all remaining fits conflict, the order cannot exist. This relaxation permits union of mutually incompatible output directions.
- **Last five positions.** For cases still open, let A be a possible terminal set and try each earlier gate k. Use inputs where all direct signals outside A and k vanish. Then k equals its seed. Modulo the four free input coordinates and a column indicating k, the output rank cannot exceed the number of gates in A. This follows because only the outputs of A remain available in the readout. Keep every passing set and merge identical sets. An empty frontier is an exclusion. Stop as inconclusive at five positions or the frontier cap of 48 sets. Cutting off expansion never counts as a rejection. The old-input bank uses up to five active original products. Omitting additional inputs only weakens the test.

The span test excluded 828 representatives (3,726 choices). The five-position test excluded another 36 (162 choices). For the 36 representatives completing five positions below the cap, we repeated the calculation through eight positions with a cap of 128. Eighteen more were excluded (81 choices), including six whose frontier sizes ran 6, 16, 38, 42, 27, 9, 1, 0. The remaining 1,938 representatives reached the screening limits. No cap was treated as an impossibility.

### Counterexample to assuming a zero affine map

For the 2,187-call template omit (15,19,23,38). A control (a,b) means parity(a AND x) XOR parity(b AND y). Choose two direct products as follows.

| Product | First control | Second control |
|---|---|---|
| A | (449,110) | (449,449) |
| B | (2048,2048) | (431,431) |

The required linear readout is the 12-bit word 3256 when parity(449 AND x) is one, and zero otherwise. The common-zero inputs have rank 24, so the map is unique. Among 3,591 common zeros, eight are nonaxis inputs. A pure coverage filter would reject the pair even though the linear readout gives the correct answer at every common zero.

We checked all 16,777,216 inputs per layout for this example and its transformed counterpart. Every one of the 40 possible last gates has at least two different residual outputs on its singleton rows. A true last gate would have just one output direction there. This refutes the circuit at any depth. It also proves the zero-coverage enumeration cannot be called exhaustive for general affine readouts.

## Review and change record

The parent Cognitive Research investigation used strong inference and model-based reasoning. The hypothesis that the previous shortlist exhausted all jointly valid seeds predicted no additional covers. The 1,215 additional XOR covers alone falsified it. The hypothesis that every cover could be scheduled failed on the gate-order tests. The affine counterexample separates the two questions even further.

Three Astra 6.3 reviewers challenged the coverage reduction, affine freedom and constructive examples. An independent research-investigator used bisociation to turn simultaneous product coverage into a graph, and trisociation to connect coverage with axis rank and gate order. Strong inference and multiple working hypotheses distinguished an actual new cover from a functional circuit. Separate checks on the local block, all 24-bit masks, both input orders and the transformed affine example are included in the evidence.

The dated report, replay and result table extend the investigation. The Rust calculation ran in temporary space with cargo check and a release build. No production source, native circuit, archive, verifier receipt or cloud resource changed.
