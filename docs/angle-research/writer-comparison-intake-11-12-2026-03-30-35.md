# Shared ANGLE comparison intake

The three options start from the same implementation of the
[comparison contract](../evidence/angle-main-three-plan-20261211/comparison-contract.md).
The scientific baseline is `14d65c109018e299742e45580e423c5443888683`.
The original intake ZIP is retained with SHA-256
`3c36b8dde0b4ce1bb7e6cf94197b61cac3b714f99a2e64968936b276ec29a60e`.
All sixteen payload hashes were checked at intake.

The shared runner retains a new source and dependency registration for
each option. Slot inputs replay the existing paired-child control and
bind 2,048 folded words, 1,228 legal folded addresses, 2,380 physical
addresses and the actual available interior wires. Emitted portable
members retain separate artifacts and circuit-source sidecars.

The primary comparison uses the original lane and the paired-child
affine family at 12,470 charges. The completed lane is recorded
separately. Full admission still requires a verified ordered family
and exact combined cost within the bound. Partial counts may reject a
specific schedule, and complete eligible families still need the
existing native and paired portfolio gates.

## Reproduce an option

Run `python -m tools.chem_angle_comparison register` with the option,
registration path, `--fixture-root`, and `--asset-root`. Add
`--dependency ROLE=PATH` for explicitly supported external inputs.
Use `run` with the registration, SHA-256, result directory and the same
two roots. Use the frozen Python 3.13 environment,
`prlimit --as=1073741824:1073741824`, and set the OpenMP, OpenBLAS and
MKL thread limits to one before starting the process.

## Circuit and author acknowledgments

The shared portable control retains the temporary logical AND of
Craig Gidney and records Cody Jones's Toffoli lineage. The full catalog
records the researchers, papers and tool pins for each option. Each
emitted option records its actual use through the source sidecar.
[Circuit source catalog](circuit-sources.json)
