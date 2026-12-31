# DQI99 refit submission

Created 31-12-2026-14-32-24 (UTC+05:00). Kaggle received the archive at 2026-12-31 09:28:45.483 UTC.

## Release

[Kaggle submission 60764034](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/submissions) scored **33.93633**, exceeding 33.7 by **0.23633** and improving on 60761443 by **0.35139**. We verified the [receipt](evidence/dqi99-20261231/kaggle-refit.json) at 2026-12-31 15:02:00 +05:00. Kaggle reported the aggregate score without a per-component error count.

The first [restoration](restore-dqi99-31-12-2026-13-09-06.md) fixed the two known regressions but scored 33.58494 on [submission 60761443](evidence/dqi99-20261231/kaggle.json). The [paired comparison](dqi99-portfolio-31-12-2026-14-04-00.md) identified a cheaper inverse as the largest improvement compatible with the original decoder. This release uses the refit from [commit 23205af](https://github.com/Execotryx/quantum/commit/23205afe346dc7563b20906392d2747c68116bfa). The two releases have separate archives.

| Files in the new ZIP | Count | Source and reason |
| --- | ---: | --- |
| `dqi.kmb` | 1 | Unchanged from 60761443. All 428 blocks use 99 products. Both guard repairs and the classical masks are preserved at 900 qubits. |
| `invsqrt.kmb` | 1 | Sargis Khachatryan’s inverse reduces the measured mean charge from about 1,666.78 to 1,623.62 at 36 qubits. |
| `dfthcsos/angle_k_*.kmb` | 15 | Kydyrbek Kozykorpesh’s loaders implement the selected chemistry family. |
| `dfthcsos/submission.npz` | 1 | The [refit](evidence/dqi99-20261231/fit.json) changes only `W` and `H2_I` in that family. It saves 0.00172 chemistry cost units, too little to change the displayed estimate. |

The inverse and chemistry source is [Ertuğrul Özer’s J5 v44](https://www.kaggle.com/code/ozertuu/qcc-j5-portfolio-gm-33-824940/output). The decoder derives from [Tony Li and Areeb Ali’s release](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2). We excluded the other public decoder because it changed the classical masks on all 1,536 replay shots. The [cancellation experiment](dqi99-cancellation-31-12-2026-14-16-32.md) did not reduce the charged count, so its rewritten circuits are also excluded.

## Checks

The [targeted replay](evidence/dqi99-20261231/regression.json) passed all 1,536 shots including cases 22435 and 58979. Broader checks can still find errors. Each of the two independent samples covered 200,540,928 inverse shots, 78,016 chemistry shots and 102,400 DQI shots. The [estimates](evidence/dqi99-20261231/comparison.json) use the measured component costs with the project reference values.

| Private sample | DQI value errors | DQI phase errors | Portfolio estimate |
| --- | ---: | ---: | ---: |
| [Development](evidence/dqi99-20261231/development.json) | 1 | 0 | 33.93646 |
| [Confirmation](evidence/dqi99-20261231/confirmation.json) | 0 | 0 | 33.98832 |

## Archive identity

The release was rebuilt from the three sources below in a fresh directory. Each member was read back and checked by SHA-256. The rebuilt ZIP, the tested `dqi99-refit.zip` and the downloaded Kaggle file `60764034.raw` each contained 151,517,195 bytes and had SHA-256 `02a084d752e21ed2dc0f82f8a056e5734392de3d9e90442e2180c52c7ecc1d77`. The submission history gained exactly one entry.

1. Rebuild the [restored archive](restore-dqi99-31-12-2026-13-09-06.md) and keep its `dqi.kmb`.
2. Use the inverse and 15 loaders from the [pinned public archive](evidence/dqi99-20261231/public.json). Reproduce the [refitted coefficients](dqi99-portfolio-31-12-2026-14-04-00.md#original-optimization) with Python 3.13 and one OpenBLAS thread. Check the resulting file against `fitted` in [chemistry.json](evidence/dqi99-20261231/chemistry.json).
3. Start with the public file inventory and apply the two substitutions in the [dqi99-refit.zip entry](evidence/dqi99-20261231/archives.json). Write exactly those 18 paths in sorted order with Python 3.13 `zipfile.ZipInfo(name)`, `create_system = 3`, `external_attr = 0o100644 << 16` and `ZIP_DEFLATED` at default compression. Keep license files, notices and evidence outside the ZIP.
4. Call [verify](../tools/restore_dqi99.py) with the resulting ZIP and expected member mapping. Compare the whole ZIP digest separately. A different compression library can change the ZIP digest while preserving every member.
