# Fresh physical challenge to the 232-charge encoding claim

Date: 2026-12-10, Asia/Almaty. Repository snapshot:
`bca8fdbfdfb5223e32d96fbd97b5aaba4f8993cf`.

## Result

The **232 charged-gate encode/decode subtotal survived this fresh portable
physical-composition check**. It is no longer supported only by summing
individual witness costs. All ten selected maps were emitted on explicit
physical wires and checked against the reconstructed, hash-matched endpoint
word tables. Each exposes one additional clean coordinate beyond the ten
affine-clean coordinates. Their five-member forward and return compositions
also restore the original words, selection and workspace.

This remains a portable result. No new native KMB family, native phase run,
original NPZ-container recovery, decoded factorization verification, or
portfolio qualification is claimed.

## 1. Inputs reconstructed and independently matched

The existing control gate tapes determine their complete encoded XOR-delta
tables. The saved global affine frame has no address offset or constant.
Inverting that frame and accumulating the five deltas from the required
initial zero word reconstructs the 75 angle-word columns. The physical B128
router map expands the 1,228 unique folded addresses to 2,380 physical rows.

The resulting arrays match the retained identities in
`docs/evidence/angle-post-review-execution-20261210/post-review-table-final.json`:

| Reconstructed array | Shape / dtype | SHA-256 |
| --- | --- | --- |
| Original angle words | 2,380 × 75 / `<i8` | `213db9c34e806cbb690705545974befbb054fcdbd43faa1849be591227c46f45` |
| Completed angle words | 2,380 × 75 / `<i8` | `2121788e65014977d80aaf16d13280446d550a120d8af59657eda2f97b6e1e48` |

The folded-address map also matches its retained array identity. These checks
establish exact angle-word-array recovery. They do not recover the NPZ ZIP
container or its remaining factorization arrays.

## 2. Hidden-cost and physical-map hypotheses tested

For each retained cheapest witness, the probe loaded its registered
`AffineReduction`, recovered its `WordRecovery`, and emitted a production
`FramedRecovery`. This includes the full affine frame, word-direction recode,
quadratic correction, quotient-coordinate lifting and inverse.

A second implementation absorbed the direction recode into a full affine
frame, lifted the correction into the full 116-coordinate folded domain, and
constructed a one-correction `CommonRecovery`. The two emitted maps agree on
all reconstructed endpoint states. Lifting preserved the compiled CCX and
correction CX counts; neither path required hidden clean ancillas.

| Slot | Charge for one application | Original new physical wire | Completed new physical wire |
| --- | ---: | ---: | ---: |
| 0 | 12 | q27 | q23 |
| 1 | 26 | q40 | q37 |
| 2 | 26 | q39 | q39 |
| 3 | 26 | q37 | q37 |
| 4 | 26 | q41 | q40 |

Both lanes therefore have `2 × (12 + 26 + 26 + 26 + 26) = 232` charged gates
for encode plus decode across one five-member traversal. The 26-charge maps
remain above the old search admission cap of 12; this audit does not rewrite
that historical status or promote them under the old registration.

All ten maps passed `CommonRecovery` qualification, including injectivity
after the proposed coordinates are removed. The 11 clean word wires plus 11
external wires admit an explicit 14-high / 8-low partition within 128 total
wires, disjoint from the 94 active output coordinates and raw-child wire.
Different members recover different physical targets, so this is a per-member
layout; each map is reversed before the next member receives its raw words.

## 3. Exact physical replay coverage

For every member in both table lanes and both writer variants, the same
portable program was replayed from both legal endpoints at all **2,380
physical addresses**. It exchanges the endpoint words, restores selection,
preserves the raw-child bit, and clears all temporary and leased wires before
the inverse map.

Each lane and writer variant therefore covers 23,800 deterministic
`member × physical address × endpoint` cases. Both lanes and both writer
variants total 95,200 such cases. These are deterministic Boolean cases, not
native stochastic address-shots.

Separately, all 2,380 physical addresses were passed through the complete
five-member forward traversal and the same five members in reverse order,
starting from zero word registers. All four lane/backend combinations restore
zero words, original selection and clean scratch. Thus the changing per-member
recovery targets do not produce a composition or lease-lifetime failure in
this replay.

## 4. Complete writer costs remain over budget

The actual maps were composed with the existing prefix trie and with the
previous audit's paired-child diagnostic. Routing costs 80 per traversal.

| Composition, either table lane | Encode/decode | Writer | Routing | Per traversal | Combined |
| --- | ---: | ---: | ---: | ---: | ---: |
| 232 maps + existing prefix trie | 232 | 24,570 | 80 | **24,882** | **49,764** |
| 232 maps + paired-child diagnostic | 232 | 6,155 | 80 | **6,467** | **12,934** |

The 232 maps improve the selected560 compositions by 328 charged gates per
traversal. They still add 232 to the corresponding encoding-free control,
because neither writer consumes the newly recovered lease. The combined
allowance remains approximately 2,500.725 under the held resource tuple.

## 5. Clifford work is recorded, not silently discarded

The charged metric does not count X/CX as CCX, but the emitted work was counted:

| Five forward maps | X | CX | CCX |
| --- | ---: | ---: | ---: |
| Original, direct FramedRecovery | 3 | 20,011 | 116 |
| Completed, direct FramedRecovery | 2 | 20,017 | 116 |
| Original, equivalent CommonRecovery | 3 | 20,213 | 116 |
| Completed, equivalent CommonRecovery | 2 | 20,088 | 116 |

The inverse adds the same counts. The CommonRecovery row reduction changes
the free-CX schedule while preserving the map and charged subtotal. Full
CommonRecovery-plus-prefix traversals emit 328,979 CX in the original lane
and 329,066 in the completed lane; the paired-child writer adds 6,130 CX per
traversal. These costs matter for a different physical objective, but do not
disprove the stated 232 CCX subtotal.

## 6. Bounds must be reattached to the new maps

The new maps have different targets, directions, polynomial corrections and
encoded delta tables. Lower bounds tied to selected560 must not be transferred
by substituting 232 for 560. This probe retains the fresh tables in
`encoded-232-deltas.json` for independent bound reconstruction.

The existing zero-extension rank routine still reports nonlinear low-six sums
of 1,140 in every original slot and 1,131 in every completed slot. These are
properties of that extension and chart. They are not, by themselves, a new
native circuit lower bound or an emitted writer cost.

## Reproduction and provenance

From the pinned repository root, with the required portable Python dependencies:

```bash
QUANTUM_REVIEW_REPO="$PWD" PYTHONPATH="$PWD/src:$PWD" \
  python -B /path/to/audit/focused-232/composition/probe_232.py
PYTHONPATH="$PWD/src:$PWD" \
  python -B /path/to/audit/focused-232/composition/extract_232_deltas.py
```

The script locates the audit root relative to itself. The distributed probe
was made relocatable after the successful execution; only path handling and
additional provenance output changed. Its syntax was checked without repeating
the full probe. `probe-execution-provenance.json` retains both script hashes,
the unchanged successful result hash, Python/NumPy versions and imported
repository source hashes.

Those repository hashes are explicitly **post-run sidecar metadata** collected
from the unchanged pinned checkout. The successful result receipt itself has
no `source_files` field and has not been rewritten to imply otherwise. The
distributed script will include that additional field in future runs.

The exact executed source is preserved as `probe_232_executed.py`. Reversing
only the recorded edits reproduced its pre-edit SHA-256
`f4354944a8a461bbb8fb6137329547ce41b9d6aef6e3eaacfbbe709f75d19be7`.
The source was retained only after that equality check; no probe rerun occurred.

Detailed counts, maps, leases, table identities and proof flags are in
`composition-232-results.json`; all twenty complete member tapes are retained
as compressed JSON files alongside it.
