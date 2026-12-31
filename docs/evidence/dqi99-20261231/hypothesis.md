# What can improve the restored portfolio?

Prepared 31-12-2026-13-27-00 by Execotryx.

## Conditions for a useful change

Hold the decoder from commit 60dbd91 fixed for comparisons involving another benchmark. It contains 428 instances of the original 99-product block and both guard repairs. The maximum decoder width is 900. Keep the uploaded file frozen. Compare effects individually and together. Separate existing public work from any new transformation. A useful new transformation should reduce the actual benchmark cost against its own starting circuit. A leaderboard effect from a different test sample alone does not count as an improvement.

## Questions to test

1. Will a lower-cost 36-qubit inverse pass the full phase and scratch checks with different verification seeds? It must preserve all 17 siblings exactly in the isolated comparison.
2. Can cheaper chemistry alone cross 33.7? Treat all 15 loaders and their tensor file as one unit. Check both residuals and the spectral gap because the public values approach strict boundaries.
3. Which changes still clear the target when the decoder records three or more errors? Count each failed shot once, including a wrong phase on a shot with a wrong value.
4. Can an original change to a counted operation or peak qubit usage improve the result beyond component selection? Require a valid schedule, phase correction and cleanup. For any decoder change, retain the original 99 products and rerun both repair cases. Keep modeled budgets separate from observed savings.

## Evidence and rejection tests

The submitted portfolio projects to 33.63638 with zero observed errors and 33.50262 with three. With the earlier reference costs, removing three qubits at unchanged execution count would clear 33.7 at zero errors. With three errors it takes eight. A marginal chemistry gain by itself would still miss the target even at zero errors. The public alternative inverse would project above 33.7 through five errors and the combined alternative through seven. These estimates fix the shot count at 102,400 and the original average charge near 316,639. Reject any candidate failing a verifier. In two independent tests retain both results. Do not use the best draw as the estimate of the other draw.

Receipts that share byte digests and identical cost estimates count as one lead. A public score for a different decoder cannot qualify this one. Only the requested restoration has authorization for a competition submission.
