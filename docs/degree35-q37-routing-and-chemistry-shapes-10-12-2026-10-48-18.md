# Degree-35 Q37 source replay and chemistry shape screens

## Inverse square root

The original Q37 generator intake pins 634 files. All 31 historical inputs
previously served by a compatibility shim were found in the repository's
Syed vendor tree and matched the original hashes. The generator made no
missing-input shim reads after restoration. E-backed WSL and Cloud Shell
independently regenerated the published KMX (`bb0d6611…e3af`) and KMB
(`d2148a7c…a307`) byte for byte. The generators and underlying circuits are
credited to Rithvik Redrouthu and the existing Syed vendor lineage respectively.
[Generator intake](evidence/aggregate36-20261126/invsqrt-q37-generator-intake.json) · [Restoration](evidence/aggregate36-20261126/invsqrt-q37-authentic-source-restoration.json) · [Matching builds](evidence/aggregate36-20261126/invsqrt-q37-authentic-rebuild-cloud.json) · [Syed provenance](../third_party/invsqrt-syed-v12/SOURCE.json)

The fixed-predicate rotation replay attained a minimum phase64 margin of
36,584,657. Exact collisions exclude 29 of the 33 fine rotations from being
removed. Four independent dual certificates exclude the rest with the
registered coefficient shifts of up to `20 * 2^32` phase64 units. The
bounded refit also excludes simultaneous deletions. The measurements apply
to the pinned predicate and phase lattice.
[Rotation replay](evidence/aggregate36-20261126/invsqrt-q37-single-rotation-cloud.json)

The source `s15` normalization program uses 13 products. All 8,192 subsets
were tested over the 56 active chart basis inputs with arbitrary XOR
readout. Only the complete recipe spans every required output. The stronger
span-closure screen allows new chart predicates, operands and schedules. A
12-product program must leave the entire input, output and intermediate span
of the source recipe. In the native forward routing at lines 727–812, exact
search also exhausts each block's minimum-length transvections. The joint
chart-mask product search over all 3,133,452 legal input states has initial
rank 33, target rank 42, and closes at 34. This excludes a nine-product
schedule in that model, including schedules borrowing unchanged spectator
inputs. Separating charged products from reversibility and workspace follows
the XOR–AND synthesis framework of Meuli et al. Fixed block permutations are
amenable to shortest-path search as in Chattopadhyay et al.
[Source deletion replay](evidence/aggregate36-20261126/invsqrt-q37-normalization-care-screen-cloud.json) · [Source product-span replay](evidence/aggregate36-20261126/invsqrt-q37-s15-saturation-wsl.json) · [Router replay](evidence/aggregate36-20261126/invsqrt-q37-transvection-reachable-cloud.json) · [XOR–AND and workspace](https://arxiv.org/abs/1908.01609) · [Reversible paths](https://arxiv.org/abs/1402.0491)

Each of the two guarded return groups still needs 14 conditional swaps when
rewrites can exploit the reachable values but remain inside the original
three blocks. Exact rank-minimal transvection searches on the same domains
give a lower bound of 24 charged operations across both groups. With their
shared half-probability guard, changing only these return blocks can save at
most two mean gates in the tested transvection model. Product sharing across
blocks is a different hypothesis.
[Return chart and swap replay](evidence/aggregate36-20261126/invsqrt-q37-return-router-swaps-wsl.json) · [Transvections](evidence/aggregate36-20261126/invsqrt-q37-return-router-affine-transvections-wsl.json)

The final published compiler stage costs 1,408.4375 mean Toffoli-like and
quarter-T equivalents before fine rotations. The earlier `k17` return alone
has 1.375 fewer mean Toffoli-like operations, but its additional T charge
raises the return cost by 1.46875 equivalents. Its full non-rotation charge
is 2.71875 equivalents higher. The Q37 control still prices at about
60,955.33. With projected B64 chemistry and held DQI, it needs about 4.24
fewer mean equivalents at this width and phase margin. The four-window
target of 12, 12, 12 and 13 products would save 4.5 only under unchanged
width, phase, scratch and branch routing.
[Compiler-stage prices](evidence/aggregate36-20261126/invsqrt-q37-final-stage-families-wsl.json) · [Conditional joint budget](degree35-integrated-return-and-source-budget-10-12-2026-10-15-14.md#portfolio-cost-consequences)

## Chemistry

Working-precision bounds on the shifted two-body target at 0.020 Ha give
positive-semidefinite rank at least 290 over free geometry and 303 within the
full fixed B125 projector span. For the existing decoded table, separated
three-, five- and seven-word loaders require at least 7,275, 4,365 and
3,201 gates per pass in the adaptive low-three or low-four layouts, even
granting free cleanup. The nominal `(27,79,15)` three-word shape prices at
214.824M with 3,223 ANGLE gates per pass. It needs at least 36 children to
preserve the existing parent Gram interactions, so the exact regrouping is
infeasible. A separate B79 overlapping dictionary has a 0.02780944 Ha
working-precision bound on the same assigned supports, even with signed
coefficients and unrestricted rank. A different dictionary can change both
the support and price bounds.
[B125 rank and resource replay](evidence/aggregate36-20261126/chem-b125-rank-resource-cloud.json) · [B79 support certificate](evidence/aggregate36-20261126/chem-b79-overlap-dual-cloud.json) · [v245 chemistry source credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md)

The B64 weighted residual pursuit starts from the same continuous checkpoint
and greedily selects rank-one projector directions in all 18 physical support
spaces. Weighting residuals by the physical channel Gram reduces the exact
two-body loss to 0.46915995 Ha. The unweighted run reaches 0.76121693 Ha and
the earlier explicit seed reached 1.548667 Ha. The new initializer misses the
0.1 Ha admission threshold, so the full fit and native loader remain open.
[Prior initializer and cost](degree35-b64-continuation-10-12-2026-09-16-17.md) · [Cloud Shell weighted pursuit](evidence/aggregate36-20261126/chem-b64-residual-projector-pursuit-cloud.json) · [WSL weighted pursuit](evidence/aggregate36-20261126/chem-b64-residual-projector-pursuit-wsl.json)

[Replay source bundle](evidence/aggregate36-20261126/degree35-q37-chemistry-replay-sources.tgz)

The best complete cloud comparison remains 33.20483975. The integrated
score-35 gate requires a compatible source-qualified component set and two
independent complete verification roles on the same archive bytes.
[Qualification checklist](../openspec/changes/qualify-degree35-portfolio/tasks.md)
