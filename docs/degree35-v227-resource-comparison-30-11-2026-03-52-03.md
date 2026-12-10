# Public component comparison and score-35 budgets

Catalog v227 records an inverse-square-root improvement from 60,927.55
to **60,639.92** at 37 qubits. Its least expensive chemistry assembly uses
**13,108** charged gates at **405** task qubits and costs **249,036,492.05**.
The best published expected DQI cost among the 96-draw sweeps is
**305,778,717,495.14** at 900 qubits.
[Version 227 manifest and assembly](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/227)

| Component | Selected record | Evidence |
| --- | --- | --- |
| Inverse square root | `5d6f5f723a03`, Kydyrbek Kozykorpesh | [Source notebook](https://www.kaggle.com/code/kozykappa/vqcc-shorter-loaders-verified-post-processing) |
| DQI | `6f292c66cf0b`, The Loose Goose | [Source notebook](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051) |
| Chemistry | `7e1d1d91fe04`, Atakan Aldemir | [Factorization and source notebook](https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks) |

The chemistry assembly also credits Ertuğrul Özer, YALICKJ, goodpjw2008,
and maoxin123 for its loader components. The manifest SHA-256 is
`f6d17d1394886a45e2ecf38e85287b021cb55c0447222b13ff86acf19385ed42`.
The assembly record SHA-256 is
`af8ac5051ff136df4e2a96260f6eb79e4eadda995fa706ea39835a78a06c1c3e`.

The selected costs project **33.28695**. The best complete cloud comparison
remains **33.20483975**. This projection combines a pooled DQI estimate
with individual inverse-square-root and chemistry prices. The remaining
cost-product reduction is **13.9763%**. Holding the other two prices
fixed gives a score-35 ceiling of **52,164.70** for inverse square root,
**263.042B** for DQI, or **214.230M** for chemistry. Combining the joint
chemistry target of 230M with the new DQI estimate allows inverse square
root to cost at most **56,482.23**. At the derived chemistry normalization
floor, the chemistry-only target at 405 qubits allows about **11,305.99**
total mean charged gates, against the published **13,108**.
[Complete measured comparison](evidence/aggregate34-20261126/public-cloud-audit.json)
· [Normalization floor](degree35-chemistry-gram-bound-27-11-2026-15-00-55.md)

Cloud Shell compared the pinned v222 and v227 chemistry NPZs. The tree
edges are identical, while **2,000** angle words differ across the table,
including **609** changed two-body word rows. The older frozen-dictionary
omission screen therefore does not transfer by table identity. The v227
factorization SHA-256 is
`cb4ff0b9874b5939800771691cd546242d4df2ac81f90697ded147ac30461dcf`.
