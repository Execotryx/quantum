# B128 router, physical endpoint frames and bank screen

## Native routing and retained workspace

The opt-in router retains the comparator factors in their complemented frame
through the parent update. It erases the borrowed predicate before restoring
those factors. The default router kept byte-identical KMBs from the reviewed
revision for both directions in both header modes. Portable checks covered all
4,096 binary inputs in each mode. Native checks ran four trajectories for each
of the 2,380 legal addresses in each mode on the original and the completed
tables. The serialized router uses **19 qubits** and costs **8 charged gates per
direction**. The clean mode returns the predicate, carries and comparator work to
zero before the writer. [Historical compiled controls](../evidence/angle-research-20261210/router-historical-default-byte-match.json) · [Original lane registration](../evidence/angle-research-20261210/router-native-original-registration.json) · [Original native result](../evidence/angle-research-20261210/router-native-original-results.json) · [Completed lane registration](../evidence/angle-research-20261210/router-native-completed-registration.json) · [Completed native result](../evidence/angle-research-20261210/router-native-completed-results.json)

The portable proof matched every stored product to the live factors at erasure
and checked both X-measurement signs. Premature factor restoration and omitted
phase repayment made the proof fail. The serialized probe traced each HMR back
to its product creation and matched the subsequent guarded CZ to that product
and outcome. A changed guard, a changed factor and a stale outcome reader each
failed the proof fixture. The native phase checks report trajectory coverage.

## Complete development reference

The five reference members compose routing, physical affine encoding, a
phase-free reversible XOR trie, inverse encoding and selection restoration on
one wire map. Each selected frame provides **10 clean word coordinates**. The
writer uses router scratch and clean encoded coordinates, restores them before
inverse encoding, and keeps raw-child parity live. Each serialized member
declares **124 qubits** and passed **9,520 trajectories per endpoint** using the
same program in both directions. Each costs **4,930** charged gates per visit.
The source recipe emitted byte-identical members in fresh build directories.
[Reference registration](../evidence/angle-research-20261210/router-native-reference-family-registration.json) · [Reference native and decoded receipts](../evidence/angle-research-20261210/router-native-reference-family-full.json) · [Earlier build](../evidence/angle-research-20261210/router-native-reference-family-earlier.json)

| Complete official development reference | Result |
| --- | ---: |
| Physical addresses × official shots | 2,380 × 64 |
| Covered address-shots | 152,320 |
| ANGLE charge per pass | 24,650 |
| Total chemistry charge | 56,224 |
| Whole-task qubits | 478 |
| Effective normalization | 47.42216863569229 |
| Chemistry cost | 1,274,474,196.4803722 |

The native evaluator recovered every one of the registered 75 word columns and
reported an official numerical pass. The measured residuals were
**0.019999990000000512 Ha** and **0.019903430876783805 Ha**. The gap was
**3.914898005001305 Ha**. The full reference supplies a matched correctness and
cost control. Its ANGLE charge alone exceeds the held **1,303**-gate budget.
The optimistic 359 complete-slot and 343 writer-only cutoffs apply only to the
original seven-cache model with four remaining slots priced at its 236 bound.
The reference does not close router tasks 4.1, 4.3 or 4.5 for a budget-admitted
writer, nor the separate archive roles.

## Bank-local frames

The physical map covers **2,380** legal inputs and resolves to **1,228** folded
rows in **38 full 32-row banks** and **one 12-row bank**. Each slot used paired
address/word ranks. The full banks have address rank six and at least 47 clean
word coordinates are available in the linear algebra. The partial bank uses its
actual support. Every emitted frame uses a common set of physical clean
positions across banks.

The bounded screen compared direct local bases, a global-first full local basis
and a global-first basis with one additional local lease. The global-first
strategies compared two deterministic word orders per bank. Each candidate paid
for coherent bank selectors, controlled row operations and inverse cleanup.
The least expensive tested frame in each slot exposes **11** word coordinates.
With a zero writer charge, the cheapest tested family still costs **53,746**
encoding/decoding gates on the original table and **53,874** on the completed
table. Routing adds **80** in each lane. The original held budget is **1,303** and
the completed-table development budget used here is **1,250**. Those results
reject the searched plans under their registered cost model. [Original frames and scope](../evidence/angle-research-20261210/bank-frame-original-screen.json.gz) · [Completed frames and scope](../evidence/angle-research-20261210/bank-frame-completed-screen.json.gz) · [Completed table registration](../evidence/angle-research-20261210/bank-frame-completed-registration.json)

The least expensive original encoding fragment was also serialized and tested
on both endpoint families, including all physical aliases of the partial bank.
It declared **124 qubits** and cost **3,314** in each direction including the
router. The measured fragment confirmed the gate accounting before writer
work. Bank tasks 3.4 and 3.5 remain open because the bounded screen produced no
affordable encoding plan.

## Reproduction checks

The original table carries angle words in
`runs/aggregate36-public-v245/chemistry/b128-compact-header-wsl/b128-padded.npz`.
The completed representation stores the new words in
`runs/angle-research-2026-12-10/b128-completion-attempt-01/candidate-table.npz`.
Its separate submission NPZ carries the official chemistry arrays. Use the
table identity in the appropriate registration. Both runners accept
`--research-plan` and the independent `--research-sha256` for a registered lane.
The reference member files can be regenerated and checked through
`--family-salt` on the router tool. Archive verification and confirmation use
separate salts and roles.

```bash
PYTHONPATH=src:. vendor/linux-env/bin/python -B -m tools.chem_angle_router_workspace --help
PYTHONPATH=src:. vendor/linux-env/bin/python -B -m tools.chem_angle_bank_frames --help
PYTHONPATH=src:. vendor/linux-env/bin/python -B -m pytest -p no:cacheprovider -q \
  tests/test_chem_angle_native_frames.py tests/test_chem_b128_endpoint_controls.py
vendor/linux-env/bin/ruff check src/qcompile/chemistry/endpoint_frames.py \
  tools/chem_b128_pad_address.py tools/chem_angle_router_workspace.py \
  tools/chem_angle_bank_frames.py tests/test_chem_angle_native_frames.py
vendor/linux-env/bin/pyright --pythonpath vendor/linux-env/bin/python \
  src/qcompile/chemistry/endpoint_frames.py tools/chem_b128_pad_address.py \
  tools/chem_angle_router_workspace.py tools/chem_angle_bank_frames.py \
  tests/test_chem_angle_native_frames.py
openspec validate reuse-angle-router-workspace --strict
openspec validate screen-angle-bank-local-frames --strict
```

The focused WSL suite passed nine tests, Ruff and Pyright passed and both
strict OpenSpec validations succeeded. An initial worktree registry correctly
blocked a cross-table attempt and then detected two concurrently changed
source inputs. A fresh completed-table registration bound the actual sources
and preserved the earlier identity. The original and completed native router
results and bank plans used separate hashes throughout.
