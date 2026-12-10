# Registered block-bilinear comparison

The [execution registration](execution.json), [review intake](intake.json)
and [frozen method](methods.json) bind both exact-table lanes to the block
orders, allocation opportunities and row-XOR proposal policy.

The [closeout](final.json) contains the independent outcome fields. The
[original lane](original.json) and [completed lane](completed.json)
reports retain matched costs, family tape identities and selection
dispositions. The [complete campaign ZIP](campaign.zip) retains every
attempt record, legal-rank witnesses, matched comparisons and the
regenerated finalist tapes. Its [member manifest](campaign-manifest.json)
gives the exact bytes and SHA-256 for each entry.

For reproduction, use the execution base in the registration with the
exact implementation bytes listed in the source closure. Restore the
registered fixture and asset locations and use the frozen Linux Python
3.13 environment. The runner takes the execution registration and its
trusted SHA-256, the review fixture directory, the asset root and a new
result directory.

```bash
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  prlimit --as=1073741824 -- timeout 5400 \
  python -m tools.chem_angle_block_campaign REGISTRATION SHA256 REVIEW ASSETS OUTPUT
```

Measured candidates use complete physical replay and emitted directional
gate totals. Conditional floors and zero-extended synthesis ranks keep
their own scope. The native control smoke belongs to the foundation
checkpoint. [Foundation control evidence](../angle-writer-foundation-20261211/)
