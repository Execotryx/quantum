# ANGLE integration checks

GitHub Actions reproduced a Ruff formatting failure on Ubuntu and macOS for
the initial ANGLE commit. The plugin job passed. The formatting commit uses
the existing Ruff 0.14.3 configuration and the workflow's existing `src tests`
scope. The formatter does not change scientific code or receipt contents.
[Initial workflow run](https://github.com/Execotryx/quantum/actions/runs/48522149276)

The extended DQI test expected four 102-gate XOR inversions per shared
boundary. The subtower implementation already reduced each inversion to 75
gates. The fixture now expects four 75-gate inversions while retaining its
independent interpolation count and value, phase and scratch assertions.
The extended job disables Python bytecode writes so imports cannot add
untracked bytecode to a pinned vendored source inventory.
[Subtower measurements](degree35-subtower-27-11-2026-01-03-01.md)

After the formatter and reciprocal fixes, the hosted Ubuntu extended suite
reported 841 passes and a vendored inventory failure. Nine DQI provenance
JSON files were present in the workspace but absent from Git because their
directories are named `build`. Each was added using the exact bytes and
SHA-256 already declared by the vendored source manifest. The inventory test
and existing manifest remain intact.
[Hosted inventory failure](https://github.com/Execotryx/quantum/actions/runs/48522681882/job/149069231668)

The original ANGLE execution records pin source files by content. For a
byte-exact replay, retrieve the original code from commit
`352ff10f1b94e53e19619c793728998b95ff71a6` and the archived execution source
where an attempt predates that commit. Register current source hashes for
new attempts. Historical receipt hashes continue to identify their original
inputs. [ANGLE implementation and evidence](angle-research/angle-openspec-implementation-10-12-2026-14-58-30.md)
