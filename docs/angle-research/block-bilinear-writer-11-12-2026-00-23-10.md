# ANGLE block-bilinear writer checkpoint

The block screen starts on `codex/angle-writer-consumption` from merge
`74da483` after the foundation checks and review passed.
[Foundation PR #2](https://github.com/Execotryx/quantum/pull/2)

The compiler expands each mapped transition in six low address bits and
factors the resulting five-high-bit coefficient rows over GF(2). It
executes each product into a fixed XOR output direction. A low row XOR
updates the coefficients by the inverse-transpose rule, then the tape
restores the original low basis before cleanup. Identical high truth
columns share their preparation and repayment while their low block is
live. Per-block lifetimes record preparation, shared products and
recreation. The emitter uses at most four high work wires.

The synthesis extension is zero outside the legal folded addresses.
The separate legal-domain ranks use witnesses from complete legal banks
and eligible rows of the partial bank. An applicable floor uses each
member's own rank, allocation and disjoint wrapper overhead before the
two traversal costs are added.

The registered screen compares natural order and degree order with
identity and two deterministic elementary row-XOR proposals. The
available allocations are drawn from `(14,7)`, `(14,8)`, `(5,7)`
and `(5,8)`, where each pair specifies high work and low caches.
Affine, selected560 and retained232 use their own transition tables.
The qualified original pair and completed triple are used in slot 0
only. Their four other slots use the matched affine members. Both
common maps reopened from their archived parity schedules and matched
the original full-support lease proofs.

Synthetic tests exercise all 2,048 addresses, including dirty output
words and repeat application. Adding the eighth cache saves two CCX
when it avoids recreating a shared high function. A distinct-column
control costs the same. In the rank-proxy counterexample the row change
lowers rank from four to three while raising charge from eight to eleven.

## Matched actual-table results

| Complete writer family | Original combined charge | Completed combined charge |
| --- | ---: | ---: |
| Paired-child affine control | 12,470 | 12,470 |
| Block-bilinear affine | 935,888 | 929,330 |
| Block-bilinear selected560 | 936,864 | 930,306 |
| Block-bilinear retained232 | 932,292 | 931,546 |
| Block-bilinear common slot 0 with affine slots 1–4 | 936,872 | 930,310 |

The screen evaluated all **708** registered proposals. The two lanes each
recorded 90 slot-0 proposals and 66 proposals for each remaining slot.
The best full families and paired-child controls replayed both visits at
all 2,380 physical addresses per member and restored the complete ordered
forward and return sequence. The winner costs reconcile with independent
sums of the recorded stage counts and per-member attempted minima.

The original lane responded to the row-XOR ablation. Its strongest
contrast saved **120** charged gates in retained232 slot 0, all accounted
for by high-function preparation and cleanup. The completed lane was
correct and insensitive under the registered response criterion.
Rebalancing to five high work positions gives the affine control equal
access to eight low caches. The recovered coordinates gave no
demonstrated advantage over the best no-recovered-wire allocation.

High-function preparation and cleanup cost 457,524 of 466,146 gates per
traversal for the best original block family, and 456,320 of 464,665 for
the best completed block family. The best complete reference remains the
paired-child affine control. Every emitted family exceeds the exact
held combined allowance of about **2,500.725**.

| Outcome | Result |
| --- | --- |
| Engineering done | Yes |
| Complete portable family functional | Yes, for both lanes |
| Responsive | Original lane |
| Net improvement or budget admission | No |
| Useful recovered-coordinate consumer for continuation | No |
| Candidate native, source, release verified | No |

The final run retained 33,895,559 bytes in 835 records below the 64 MiB
cumulative cap, with no unretained attempts. It consumed about 399
seconds between worker start and closeout under the 5,400-second limit.
The longest recorded per-member compute time was about 41 seconds of
the 600-second limit. Peak worker RSS was 382,076 KiB under the 1 GiB
address-space cap. The first launch stopped at an obsolete reporter field
before the first proposal was retained. The corrected successor froze
new source bytes and kept the same proposal and resource limits.

The affected suites passed 115 tests with one optional archive-backed
test skipped. Required Ruff, changed-file Pyright and strict OpenSpec
validation passed. [Frozen registration and complete trial evidence](../evidence/angle-writer-block-20261211/README.md)

Tasks 4.1–4.5 remain open because the recovered-coordinate consumer gate
did not pass. Tasks 5.3–5.8 remain open because the complete writer did
not meet the exact budget. The phase ends at a reviewed engineering
checkpoint, with the next branch created from merged main.
