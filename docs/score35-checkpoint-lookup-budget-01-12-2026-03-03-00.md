# Checkpoint coefficient lookup budget

The refitted six-bit curvature lane passes the numerical guard, and the
39-qubit arithmetic leaves 245.51 charged equivalents under the 56,000
component target. This screen replays the exact refit and prices ordinary
lookup and phase schedules before attempting to emit a complete circuit.
It binds the coefficient table, fit receipt, native arithmetic receipt,
source assembly and simulator by SHA-256.
[Previous 39-qubit results](score35-fourteen-bit-curvature-01-12-2026-02-51-00.md)

## Lookup cost

All 256 root codes appear in the legal domain. The 61-bit coefficient
words are distinct, and the address truth tables use every one of the
247 nonlinear algebraic-normal-form monomials. The forward walk used by
the repository's unary-iteration probe needs 254 nonlinear gates at
eight address bits. Even a schedule that constructs each occupied
nonlinear monomial exactly once incurs 247 gates. Either schedule
spends the 245.51 allowance before applying the phase arithmetic.

The full coefficient word also needs 61 storage bits. There are eight
clean wires before curvature computation and zero after the 14-bit
curvature word is formed. A packet calculation gives a more favorable
schedule access to all eight clean wires and all 23 non-address live
wires as dirty workspace. Under those assumptions, the best partition
for independent SelectCopy loads is 21 packets costing 2,408 forward
Toffolis. This uses Eq. 9 with the output register and clean flag
workspace included, and grants free cleanup of coefficient outputs
between packets. It prices the published table-loader construction
over independent packets. Integrated table arithmetic or circuits
synthesized for the specific coefficient relations fall outside it.
[SelectCopy resource model, Appendix A](https://arxiv.org/html/2605.20334v1)

## Separate versus shared phase

The fitted table's exact three terms can also be added in phase without
the final rounding. This alternative passes every legal tolerance but
uses 97.5122% at worst. For separate phasing the observed phase residues
modulo one eighth of a turn require at least 52 fixed binary rotation
sites. At the observed margin, pricing 52 unconditional sites leaves
98.46 equivalents beyond the prefix, return and curvature arithmetic.

A deterministic legal-input panel includes all of the first 2,048
inputs and 32,768 seeded legal inputs sampled without replacement.
Even granting the original live registers and the 14-bit curvature
for free, materializing the ordinary coefficient columns adds 61
independent Boolean functions. The two exact product words add another
67. On the fixed zero-measurement trajectory, a Toffoli-like Boolean
gate can introduce at most one independent function. The two changed
CSWAP outputs share one nonlinear XOR term. The ordinary
coefficient-and-product schedule therefore needs at least 128 such
gates before cleanup and exceeds the separate-phase allowance.

Combining the intercept and slope into one separately phased value
lowers the fixed-site bound to 41 and leaves 182.12 equivalents after
rotation pricing. This arithmetic and routing still need construction.
For the registered once-rounded variant, materializing both full products,
all coefficient bits, and the ordinary binary phase word raises the
rank by 161. Even with the optimistic 33-site phase charge, that leaves
at most 84.51 equivalents beyond those necessary Boolean functions.
The rank argument concerns schedules that explicitly produce the stated
words. Fusing loading and arithmetic can avoid some of those words.
[Cloud budget receipt](evidence/aggregate36-20261126/score35-checkpoint-load-budget-cloud.json)
· [Reproduction driver](../tools/invsqrt_checkpoint_load_budget.py)

Cloud Shell replayed all 3,133,452 legal inputs and passed five
checkpoint tests. Local E-backed Ubuntu passed 22 checkpoint and
portfolio regressions. Changed-file Pyright, Ruff and strict OpenSpec
validation passed.

The complete cloud comparison remains 33.20483975. These results rule out
the screened standalone lookup schedules for this target and preserve
the registered 39-qubit phase candidate for a materially different
implementation.
