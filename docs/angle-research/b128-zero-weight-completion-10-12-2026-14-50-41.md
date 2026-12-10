# B128 zero-weight row completion

The registered one-control, one-completion run bound the padded NPZ, the original compact-router and six-cache rank receipts, the decoder inventory, and the execution sources before evaluating the candidate. The existing zero channels make it possible to vary nine folded rows without changing either physical sibling’s weighted projector contributions. The staged command and its pure algebra live in [the runner](../../tools/chem_b128_complete_padding.py) and [the completion module](../../src/qcompile/chemistry/padding_completion.py).

## Result

- The nine editable folded rows each have two physical aliases. Both siblings have exact zeros in all 23 channels at group-local row 51. The deterministic completion changed 667 cells across all 75 word columns. The declaration updates those 18 physical vectors using the pinned ordered Givens tree. The control file and all unaffected arrays stayed intact.
- The original exact ranks reproduced. Mask 63 fell from rank 18 to 9 in all five packet deltas and every other mask was unchanged. Each of the 10 original common affine relations per slot held at both complete endpoints on all 2,380 physical addresses.
- The six-cache lower bound is 1,300 gates under the registered separated-writer, fixed-router and free-cleanup assumptions. The rank sum per slot was 1,024 and the incidence floor was 171. The lifetime constraint raised the repeat-plus-mixed floor to 173. Writer-specific basis, coding, native emission, measured charge and width remain open.
- Official decoded control and candidate both passed in 34.35 seconds total on E-backed WSL. Their measured outputs were exactly equal in this environment. One-body residual was 0.019999990000000512 Ha, two-body residual was 0.019903430876783805 Ha and the gap was 3.914898005001305 Ha. The effective normalization was 47.42216863569229. The gap margin was 5.0013e-9 Ha and the one-body residual margin was 1.0e-8 Ha.
- Both research and official-schema NPZ exports reproduced byte-for-byte on repeat serialization. The research NPZ retains the angle words. The official-schema export contains the five declared factor arrays and ordered tree.

The newer Q37 and DQI development measurements tighten the chemistry ceiling to 213.638M. With the fixed 478-qubit task model, 6,924 PREPARE and Givens gates, and the measured candidate normalization, that ceiling allows at most **1,250 ANGLE gates per pass**. The scoped six-cache floor exceeds it by 50 gates per pass. It implies a **215.888M** lower chemistry cost bound and a **34.87797** conditional upper score in this model. The recorded **1,303** cap still describes the earlier catalog-companion projection.

## Evidence and reproduction

The candidate is ready for loader design under the decoded table gate. Its native verifier coverage still requires 152,320 address-shots through the full outward and return family, and parent tasks 3.8, 3.9 and 3.12 remain open. No native family price or aggregate score was measured.

| Record on the E-backed checkout | SHA-256 |
| --- | --- |
| Original padded NPZ | `c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca` |
| `padding-shared-registration.json` | `3c8a67ae6683c56e3cf07d7b78fb95572384d7915779da5f27c74e30370743b7` |
| `b128-completion-registration.json` | `1959f82a0c894735cca25060a8cd66f62d191045b0dc75e8099d9dc5cba18bfd` |
| `b128-completion-attempt-01/preflight.json` | `14fa17e91d78f601168433b56862379ffff018ead5e694b17fa5d4f53f4ad429` |
| `b128-completion-attempt-01/receipt.json` | `3c091916fcf8dbaa4c536b29ce667033490dd30bddb4dce7f5cb5b058fa4e8af` |
| `b128-completion-attempt-01/algebra.json` | `b3da8098eeec314c0ed0af78d221927476a5fab90419d7ca80f7ddd7b07ca16e` |
| `b128-completion-attempt-01/decoded.json` | `7c160a38ae6b1e80147442ef0255317ee41f12e6edf5872093cd8322841deb4f` |
| `b128-completion-audit-01/receipt.json` | `36c162b3cbaff0bf61fa3212c2d612632ec049a774378f2c1208f31787b2f0a5` |
| `b128-completion-attempt-01/candidate-table.npz` | `8135499808c04fd940b2a5663581d1d6e8f4872d5a93e6d1bc984d953e0a9004` |
| `b128-completion-attempt-01/submission.npz` | `84122b5e71904c3d85dbd8eb7880ed81b7d5f85d681a7b695affee33291d9b8d` |
| Completed folded word table | `b2cde9734bc2484d97607f4e2820d7af60ce3143eb788c5e6819646a8cd9b090` |
| `b128-completion-negative-weight-probes.json` | `30f264efa65127dbad7eefc73cd2add0f15c4e65b2492f650328a258cb1164bf` |
| `b128-completion-conditioned-reprice.json` | `5fa90f28acaeaed0c16d23d48f73e46fac5304e340d358024cc98a1f11ef462d` |

The attempt files are under `runs/angle-research-2026-12-10/`. The original NPZ is under `runs/aggregate36-public-v245/chemistry/b128-compact-header-wsl/`. Use the runner’s `register`, `complete` and `audit` stages with a hash-verified shared decoded manifest and a fresh output directory. The registered run used one BLAS thread, a 6 GiB address-space cap, a 30-minute wall cap and a 128 MiB per-output-file cap. The consumer audit accepted the actual decoded receipt and the shared native-family gate rejected that receipt at native scope. All 14 portable tests passed, including support, XOR algebra, physical endpoints, serialization declaration, bad hashes and malformed inputs. Changed-file Pyright and Ruff and strict OpenSpec validation passed. Pinned-input negative probes independently rejected an ordinary nonzero coefficient and the smallest positive binary64 coefficient on one sibling.
