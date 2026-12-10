# Joint omission bound for the v222 and v227 chemistry dictionaries

The pair-compatibility graph allows 32 omissions within every v222 group.
The full-target greedy trial fails after 50 omissions across the entire
dictionary. Astra proposed a lower bound that charges all nine omission
counts together and does not select a subset in advance.
[Earlier clique and greedy results](degree35-chemistry-clique-screen-30-11-2026-03-52-03.md)

Let `M` be the shifted target compressed into the full joint projector
span, and let `d_i` be the unit dual of row `i`. Any fit omitting that row
has compressed residual `E` with `E d_i = M d_i`. Put `a_i = M d_i` and
`b_i = d_i^T a_i`. Then the symmetric witness
`N_i = a_i d_i^T + d_i a_i^T - b_i d_i d_i^T` obeys
`<N_i,E> = ||N_i||_F^2`. Its squared norm is
`h_i = 2 ||a_i||^2 - b_i^2`.

Normalize the nonzero witnesses and form their Gram `K`. For any omitted
set, the sum of its `h_i` is at most `lambda_max(K) * ||E||_F^2`.
The sum of the 32 smallest `h_i` within each group bounds the required
sum from below, regardless of the subset. The code bounds `lambda_max(K)`
by the largest row sum of a positively scaled `abs(K)` and adds the
outside-span residual in quadrature. The global bound uses all rows.
The tighter cutoff-specific calculation may discard rows that individually
exceed 0.020000001 Ha. The underlying inequalities are exact. The cloud
calculation uses floating-point QR, target compression and matrix products,
so its result remains a working-precision exclusion.
[Finite frame bound](https://web.math.pmf.unizg.hr/~bakic/frames/notes%20on%20frames%20final.pdf)
· [Implementation](../tools/chem_fixed_dictionary_prune.py)

| Frozen table | All-row spectral upper bound | Two-body residual floor with 95 rows per group |
| --- | ---: | ---: |
| v222 | 25.24362452 | 0.02196521666 Ha |
| v227 | 25.24301291 | 0.02196763803 Ha |

Both cloud calculations exceed the **0.020 Ha** gate even when the fit
can use arbitrary symmetric coefficients across the retained spans.
The all-row calculation first excludes **27 omissions per group**, so
at least **101 rows per group** are required within these frozen
dictionaries at working precision. The tighter cutoff-specific screen
first excludes **26** uniform omissions on both tables, raising the
necessary count to **102**. These bounds leave reoptimized projectors
open. Seven regression tests and Pyright passed.
[v222 cloud receipt](evidence/aggregate36-20261126/chem-shape-joint-v222-cloud.json)
· [v227 cloud receipt](evidence/aggregate36-20261126/chem-shape-joint-v227-cloud.json)

The pinned PREPARE model leaves one resource transition relevant at
smaller omission counts. At 105 rows per group there are **1,021** legal
addresses and the ANGLE selection register is **10 bits**, down from
11 at 106 rows. With five-word batches, the task still costs **405**
qubits and **6,042** fixed gates. The optimistic 230M chemistry target
allows **3,048.11** ANGLE gates per pass at that shape. A passing 105-row
dictionary and a loader below that ceiling are separate requirements.
[Cost model](../tools/chem_shape_resource_budget.py)
