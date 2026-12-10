# Degree-35 integrated return and source budget

## Connected 35-wire return

The two verified slices now run in one **35-wire** KMX spanning native
lines **12,093–12,348**. At the first splice, physical `q30` holds
logical `q35`. The intervening unconditional SWAPs relabel the logical
wires and move the unused slot to `q27`. Immediately before line 12,277,
the bridge clears logical `q22` using its one-product decode and gives
that physical slot to `q27`. The suffix then keeps `q22` omitted.

The combined replay preserves relative phase, retained outputs and
the downstream `b534`, `b535` and `b536` bits. It checks **1,048,576**
matched cases, **8,192** randomized legal-entry cases and **3,072**
official Kickmix trajectories. The original slice costs **10** mean
Toffoli-like gates. The 35-wire slice costs **54**. Cloud Shell reproduces
the emitted KMX and receipt byte for byte.
[Connected circuit](evidence/aggregate36-20261126/invsqrt-q35-integrated-return-cloud.kmx) · [Verification](evidence/aggregate36-20261126/invsqrt-q35-integrated-return-cloud.json)

An adjacent 35-wire slice handles the next two carries through native
line **12,435**. The first pivot repurposes the clean old `q34` slot for
logical `q22`. The second makes `q27` literal before its next phase
reader. This adds **8 CCX gates**, preserves phase in **1,048,576**
exhaustive local cases, and leaves logical `q34` omitted. Each removed
HMR has a unique, immediately canceling phase repair and no later
classical reader. The next local obstacle is the new `q34` product at
line **12,438**. The earlier rotation window still has separate
width constraints.
[Adjacent carry circuit](evidence/aggregate36-20261126/invsqrt-q35-adjacent-carries-cloud.kmx) · [Verification](evidence/aggregate36-20261126/invsqrt-q35-adjacent-carries-cloud.json)

The composed circuit now covers **12,093–12,435** using the same
35 physical wires. A symbolic check proves the three required clean
values at the junction in both `b603` branches. The final physical
`q20` holds logical `q22`; logical `q34` is zero and omitted. The replay
passes **262,144** matched cases, **8,192** randomized legal-entry cases
and **3,072** official Kickmix trajectories. The combined cost is
**66** mean Toffoli-like gates versus **14** for the original. The
composed KMX and verification receipt match between WSL and Cloud Shell.
[Composed circuit](evidence/aggregate36-20261126/invsqrt-q35-return-12435-cloud.kmx) · [Verification](evidence/aggregate36-20261126/invsqrt-q35-return-12435-cloud.json)

## Portfolio cost consequences

With the earlier bridge's 0.75 mean overhead, the newly composed
interval accounts for **52.75 additional mean charged gates**. At the
measured reference rotation margin this gives a 35-wire projection of
**60,303.82** before the remaining prefix and tail changes. The modeled
64-projector chemistry price leaves about **14.14** further mean gates
for release with the held DQI price. The corresponding Q36 public
comparison costs **60,127.79**. A complete 35-wire arithmetic schedule
would need an additional cost reduction to improve that component price.
[Bridge overhead](degree35-encoded-measurement-10-12-2026-09-02-47.md) · [Combined resource budget](degree35-guard-and-angle-layout-10-12-2026-09-53-57.md)

The independently rebuilt Rithvik Redrouthu Q37 component has a modeled
price of **60,955.33** at its measured margin. With the modeled B64
chemistry and the held DQI it projects to **34.96999**. Conditional
ways to close that specific gap include **4.24 fewer mean charged gate
equivalents** at Q37, or chemistry at **213.111M**. At the projected
B64 normalization this chemistry ceiling allows **3,208 ANGLE gates
per pass**, 15 below the incumbent charge. Alternatively the same
loader price would require effective normalization at or below
**47.26565**. These thresholds guide a source-backed component screen.
[Q37 source replay and credits](degree35-quantized-projectors-10-12-2026-07-06-00.md) · [Portfolio budget](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)

On the pinned semantics-preserving Q38 relabeling of the Q37 circuit,
the full legal-domain fixed-outcome replay reproduces the original
minimum phase margin of **36,584,657** phase64 units. The fixed-predicate
refit allows all 33 fine angles to move by up to `20 * 2^32` phase64
units. Its exact certificate caps the margin at **36,584,677**, so
within this range the refit cannot supply the needed charge reduction.
The comparison prices the original Q37 width using its exact arithmetic
mean. Source regeneration, emitted arithmetic changes and native
certification are separate gates.
[Phase refit receipt](evidence/aggregate36-20261126/invsqrt-rithvik-q37-fixed-phase-cloud.json) · [Replay sources](evidence/aggregate36-20261126/invsqrt-q35-integrated-replay-sources.tgz)

The resize and return replays use the Q36 circuit credited to Ertuğrul
Özer and its recorded source lineage. [Circuit credits](degree35-q36-creative-review-10-12-2026-08-12-00.md)

The best complete cloud comparison remains **33.20483975**. The B64
factorization still needs passing decoded factors and a native ANGLE
family. Verified local slices cannot establish the complete score gate.
