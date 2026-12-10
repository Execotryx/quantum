# Paired ANGLE window synthesis

The bounded solver searches physical X/CX/CCX schedules and accounts for
the creation, use and restoration of clean wire leases. It screens candidates
with packed truth columns and checks witnesses independently with scalar
execution on every recorded outward and return state. Exhaustive exclusion,
affine exclusion and resource caps produce separately scoped receipts.

The real B128 controls use slot zero of the verified banked reference.
Its KMB SHA-256 is
`e4fd4b5421d6cfa6368600ef559685a9d65daad0203f67cfc0207b2c77e63008`.
The NPZ SHA-256 is
`c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca`.
Each window covers **4,760 cut states**, two per physical address including
padding. The retained prefix has unconditional value gates and resets, native
HMR resets, and diagonal phase repairs. Its quantum values at the cut are
independent of measurement outcomes. The pure local grammar preserves every
physical boundary value and every classical reader of the retained suffix.

| Source lines, zero-based | Independent input functions | Original CCX | Search | Independent proof |
| --- | ---: | ---: | --- | --- |
| `[178,183)` | 5 | 1 | 250,000-node cap, one held-out counterexample | Zero-CCX excluded |
| `[178,184)` | 6 | 1 | 250,000-node cap | Zero-CCX excluded |

For both windows, outward cut states at physical addresses **0, 1, 2 and 3**
XOR to zero across all active inputs, and their count is even. The corresponding
outputs on `q16` XOR to one. Any affine schedule preserves the input relation,
so this independently excludes the zero-CCX grammar on the frozen interface.
The certificates retain the exact states and a scalar check of the relation.
The separate compact writer and changed interfaces remain open. No real
replacement advanced to native composition.

- [Five-input registration](evidence/angle-research-20261210/endpoint-window-5input-registration.json) · [Bounded run](evidence/angle-research-20261210/endpoint-window-5input-cegis.json) · [Affine proof](evidence/angle-research-20261210/endpoint-window-5input-affine-proof.json)
- [Six-input registration](evidence/angle-research-20261210/endpoint-window-6input-registration.json) · [Bounded run](evidence/angle-research-20261210/endpoint-window-6input-cegis.json) · [Affine proof](evidence/angle-research-20261210/endpoint-window-6input-affine-proof.json)
- [Original reference execution sources](evidence/angle-research-20261210/reference-v2-execution-source.tgz)

The conditional composer preserves the retained prefix and suffix, emits
and reopens a KMB, and compares actual declared width, paired values, phase,
scratch and charged operations under matching seeds. A pinned WSL fixture
reduced a three-CCX window to one CCX across 16 paired visit-shots. The fixture
checks the emission and comparison path on synthetic data. Twelve focused
tests passed, including finite-exhaustion and cap distinctions, held-out
counterexamples, stale support, removed observers, uncleared leases, and
guarded or phase-changing window mutations. Changed-file Ruff and Pyright
passed. The strict OpenSpec validator accepted the change.

| Requirement | Evidence and remaining gate |
| --- | --- |
| Source-bound support and same program on both visits | Both registered actual cut supports and synthetic native paired-slot comparison |
| Nonlinear scheduling, cleanup and solver bounds | Focused fixtures cover composed products, native serialization and exact limits |
| Native cost and family handoff | The scoped actual exclusion is retained. A real candidate would need matched full-slot native verification and complete family integration. |

[Checklist](../openspec/changes/synthesize-angle-endpoint-windows/tasks.md)
