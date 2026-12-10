## Why

The current head's recorded CI failures stop before scientific tests, while the standalone archive preflight does not expose its existing native serialization option. These execution problems need independent fixes so that an unavailable backend, a filesystem failure and an expensive loader produce different, truthful outcomes.

## What Changes

- Reproduce and correct the recorded Ruff import-order failures without unrelated source rewrites.
- Use one consistent absolute plugin environment path for installation and every workflow invocation.
- Expose the existing serialization check through the preflight CLI while preserving its library API and current production callers.
- Record native serialization diagnostics and environment availability without changing circuit bytes, salts or scientific evidence.
- Preserve the intentional portable-CI check that release validation fails when official assets are absent.

## Capabilities

### New Capabilities

- angle-execution-preflight: reproducible execution readiness and observable native serialization checks for ANGLE work.

### Modified Capabilities

None. This change repairs tooling and adds a user-visible preflight option; it does not certify the B128 family or alter the portfolio acceptance contract.

## Impact

Affected existing files: .github/workflows/test.yml, tools/hybrid_preflight.py, tests/test_portfolio.py and the specific Python imports reported by a fresh Ruff run. Plugin environment setup must agree with plugins/quantum-operations/pyproject.toml and its separate lock. Documentation and CLI/plugin catalog updates are limited to the supported user-facing option.
