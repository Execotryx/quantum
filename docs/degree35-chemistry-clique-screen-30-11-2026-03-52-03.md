# The 95-row chemistry feasibility screen

The previous cloud pair-omission screen gave a 40-color bound for the
third group of the v222 dictionary. Reducing that group from 127 to 95
rows requires 32 omissions, so the bound left the shape open. The
follow-up searches the numerical compatibility graph for a clique of
size 32, allowing up to 100,000 search nodes per group. It uses a proper
coloring of the remaining vertices to bound each branch. A found clique
passes pair screening. Exhaustion excludes the size for that fixed
graph, while hitting the cap leaves the graph search unresolved.
[Prior shape and pair results](degree35-chemistry-shape-resource-27-11-2026-15-12-36.md)
· [Exact clique search reference](https://arxiv.org/abs/1207.4616)

If every group remains eligible, the trial tries to find one complete
relaxed witness. It projects the shifted target into the span of all
decoded projectors, then removes the row giving the least incremental
full-target residual subject to each group's omission count. After each
removal, it projects the remaining dual directions and the reduced target
onto the surviving subspace. Any completed witness is checked again by
forming a fresh QR factorization of the retained dictionary. The trial
stops the greedy lane at the first residual above 0.020000001 Ha. That
event applies to the selected sequence and leaves alternate subsets open.
[Screen source](../tools/chem_fixed_dictionary_prune.py)

Google Cloud Shell found a 32-vertex clique in **all nine groups**.
Every search visited 32 nodes. In the joint relaxed lane, the first
failed residual was **0.02004901462 Ha** at **50 omissions**. The target
requires **288 omissions** across the nine groups. This leaves no
validated retained subset. The graph search establishes only pairwise
compatibility, while the greedy curve establishes only the result of
its own omission sequence. The 0.020 Ha gate for the complete problem
remains open for other 95-row subsets.

All six cloud fixtures passed, including exact clique decisions against
brute force on small graphs and comparisons with direct projection.
Pyright and strict OpenSpec validation passed. The frozen matrix was
v222. The v227 word table changes 609 two-body rows, so any bound for
that table needs a fresh witness.
[Cloud receipt](evidence/aggregate36-20261126/chem-shape-clique-cloud.json)
· [v227 comparison](degree35-v227-resource-comparison-30-11-2026-03-52-03.md)
