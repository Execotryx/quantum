## 1. Reproduce execution blockers

- [x] 1.1 Run the current Ruff check and inspect the plugin workflow paths; retain logs that distinguish reproduced failures from historical observations.
- [x] 1.2 Resolve the plugin installation directory and all invocation paths; verify the mismatch or record that a later commit already fixed it.
- [x] 1.3 Document portable and native environment prerequisites; verify missing official assets remain an explicit native-stage blocker.

## 2. Repair CI environment and imports

- [x] 2.1 Make plugin installation and execution use one absolute workspace-derived path; verify executable existence from the workflow working directory.
- [x] 2.2 Correct only the reproduced import-order diagnostics; verify the exact Ruff gate now passes with no lint-rule suppression.
- [x] 2.3 Run plugin Ruff, Pyright and existing protocol tests in the resolved environment; retain exit codes and test artifacts.
- [ ] 2.4 Run the portable test workflow gates and intentional missing-assets contract check; verify ordinary CI does not claim native qualification.
  - Missing assets returned exit code 2. The inherited whole-tree formatting gate reports 154 files at baseline. The independent extended run reported 818 passed, two DQI resource assertion failures and one local vendored bytecode inventory failure. See the [milestone](../../../docs/angle-execution-preflight-10-12-2026-14-53-09.md).
- [x] 2.5 Document the installed-path convention next to the workflow; verify the documented executable paths match the actual setup.

## 3. Expose and observe serialization preflight

- [x] 3.1 Add the optional CLI serialization flag and pass it to the existing API; verify parser/pass-through and unchanged-default tests.
- [x] 3.2 Extend diagnostics compatibly with requested/completed serialization state; verify existing readers and the injected serialization-error regression.
- [x] 3.3 Add an infrastructure-retry identity fixture; verify original raw records, circuit hashes and development salt remain linked and a retry is not called confirmation.
- [x] 3.4 Update actual CLI help and any existing delegated plugin command; verify the plugin catalog mirrors the supported option.
  - The standalone structural command is outside the plugin's current delegated catalog.
- [x] 3.5 Run a real serialization smoke in the pinned native environment when available; retain native receipts or leave this task blocked with exact missing assets.
- [x] 3.6 Run changed-file lint/type checks and strict OpenSpec validation; record readiness independently of all circuit and release qualification tasks.
