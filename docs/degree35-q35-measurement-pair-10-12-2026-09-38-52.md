# Degree-35 inverse-square-root return through two resets

At entry to native line 12,117, the omitted wire is `t=q35` and the
encoded wires include `u20=q20⊕t`, `u21=q21⊕t` and `u22=q22⊕t`.
The earlier measurement at line 12,093 leaves `q30` clean. Storing either
of these values in `q30` requires one product of affine controls, with
Clifford preparation and restoration of the control parity.

- `h = q19 ⊕ u20*(u22⊕q27)`
- `h = u20 ⊕ q19*(q18⊕u21⊕q27)`

After discarding `q19` and `u20`, the unmodified survivors have **3,620**
ambiguous keys for `t`. Appending either evaluated `h` removes all these
collisions over **3,133,452** legal inputs in the fixed earlier
measurement branch. `h` is also uniquely determined by the unmodified
survivors and `t`. Keeping either measured bit alone, or their XOR,
leaves collisions. The native instructions between the late measurements
are diagonal. The value replay of all four `b535,b536` outcome pairs
checks the same survivors after the second reset.
[Separation receipt](evidence/aggregate36-20261126/invsqrt-q35-measurement-pair-wsl.json) · [Readout receipt](evidence/aggregate36-20261126/invsqrt-q35-measurement-pair-readout-wsl.json)

The retained bit still needs a coherent readout and cleanup. For each
encoding in both directions, adjoining the target to all **562** Boolean
monomials through degree two gives GF(2) rank **563** on the retained
8,434-input sample. That sample rules out a degree-two expression over
the tested coordinate sets. It leaves higher-degree expressions and
direct transport in the new coordinates open.

The first reset reads literal `q19`. Evaluating the intervening diagonal
gates in the encoded coordinates changes their phase exponent by
`b535*t*(q17⊕q27⊕u20⊕u21)`. Expansion in GF(2) gives this identity and
the scalar truth check covers all 128 assignments including the guard.
The second reset reads `u20` in place of `q20`, adding phase exponent
`b536*t`. An emitted schedule must repay both terms and preserve the
original guarded `NEG` at line 12,126.
Even granting free handoff and cleanup at Q35 with the original
arithmetic and phase margins gives inverse-square-root cost **58,457.57**
and projected full score **34.60065** with 230M chemistry and the held
DQI price. Charging the existing 0.75 mean repair and the one extra
product gives **58,518.82**. The resulting evidence covers value
encoding and the price constraint. Native phase repayment and full
circuit verification remain open.
[Earlier emitted bridge](degree35-encoded-measurement-10-12-2026-09-02-47.md) · [Exact companion budgets](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)

The replay uses the pinned Ertuğrul Özer Q36 member and its published
lineage. [Circuit credits](degree35-q36-creative-review-10-12-2026-08-12-00.md) · [Replay sources](evidence/aggregate36-20261126/invsqrt-q35-measurement-pair-replay-sources.tgz)
