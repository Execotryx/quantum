# Public v245 chemistry cloud replay and score-35 budget

The December 9 v245 catalog contains a new chemistry family with 45
channels and 15 seven-bit angle loaders. I downloaded its published
factorization and every loader, checked their full SHA-256 digests
against the assembly record, and ran the pinned native verifier on
Google Cloud Shell with its default 64 shots per address.
[Version 245 catalog](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/245)

The native verifier passed all **78,016** trajectories and reproduced
the catalog's cost of **244,220,532.92**, a **1.93%** reduction from
v227. Both decoded residuals were **0.01999999 Ha** and the gap was
**3.914898005**. The loader used the full 128-qubit individual cap.
[Raw native receipt](evidence/aggregate36-20261126/chem-v245-full-cloud.json)

| Chemistry resource | v227 catalog | v245 Cloud Shell |
|---|---:|---:|
| Shape | (9,127,46) | (9,127,45) |
| Task qubits | 405 | 405 |
| Fixed PREPARE and Givens charge | 6,500 | 6,422 |
| ANGLE charge per pass | 3,304 | 3,223 |
| Total charge | 13,108 | 12,868 |
| Effective normalization | 46.91065904 | 46.86149064 |
| Cost | 249.037M | 244.221M |

The factorization is from **Ertuğrul Özer**. **maoxin123** supplied
all fifteen loaders. The catalog credits **奶龙 (dennis6886)**,
**goodpjw2008**, and **Ertuğrul Özer** in the loader and table lineage.
[Factorization source](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62700-sota-apex)
· [ANGLE loader source](https://www.kaggle.com/code/maoxin123/qcc-33-627-3-223-ccx-chemistry-loader)

The v245 catalog's lowest inverse-square-root entry is **60,127.73**
at 36 qubits, submitted by **Márcio Santos**. The catalog names
**Ertuğrul Özer**, **goodpjw2008**, **Elias T.-H. Shieh**, and
**maoxin123** in its lineage. The lowest 96-draw expected DQI cost is
still **305.779B** for the three-anchor member from **The Loose Goose**.
[Inverse-square-root source](https://www.kaggle.com/code/mos3santos/quantum-ai-vqcc-33-62344)
· [DQI lineage and measured stages](degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

Combining those two catalog prices with the measured chemistry
component gives a projection of **33.59920**, up from **33.28695**
for the v227 component projection. The cost product still needs
to fall by **11.53%**. Holding the other two prices fixed yields
score-35 ceilings of **53,193.37** for inverse square root,
**270.514B** for DQI, or **216.055M** for chemistry. The current best
complete cloud comparison remains **33.20483975**.
[v227 comparison](degree35-v227-resource-comparison-30-11-2026-03-52-03.md)

The catalog manifest SHA-256 is
`02d35b7046311ffeff48225e5237fc257f79ef21059ea9b1ebf03c5bc30630f7`.
The chemistry assembly record SHA-256 is
`c4e11af149dc58634c43eb1552d10a15462f76618bc243863bc76792b22fcdd8`.
The verifier's submission identity is
`3c53a75c46aa9cf4bb4fc58633b03335884241401f597d1ed6349b145c2a9368`.
The public bytes and component replay leave source regeneration and
paired complete archive verification open.
