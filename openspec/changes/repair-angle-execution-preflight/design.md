# Design: distinguish execution readiness from circuit qualification

## Context

The investigation recorded nine I001 import-order diagnostics in Linux/macOS jobs and a plugin job exit 127. In the workflow, uv sync --project plugins/quantum-operations uses a relative UV_PROJECT_ENVIRONMENT. That path resolves relative to the selected project, while later steps invoke vendor/plugin-linux-env from the repository root.

The production preflight API already accepts check_serialization and serializes the largest ANGLE member through the native temporary-file path. The standalone parser exposes only archive, backend and output positional arguments. The November 26 failure with 128 KiB remaining disk space was a separate infrastructure incident; an infrastructure retry later produced byte-identical serialization. These observations do not explain the 2,515-gate writer.

Use the current source and fresh logs before changing code. The run IDs in the investigation are historical observations, not proof of the next CI result.

## Goals / Non-Goals

Make supported preflight behavior reachable from the CLI, make CI invoke its actual installed environment, and preserve clear failure attribution. Do not upgrade the backend, replace pinned native dependencies, change scientific validation strength, suppress failing lint rules or rewrite old receipts.

## Decisions

### Resolve one plugin environment location

Prefer an absolute UV_PROJECT_ENVIRONMENT formed from GITHUB_WORKSPACE plus /vendor/plugin-linux-env for the plugin synchronization step, with every subsequent Ruff, Pyright and pytest invocation using that same resolved path. The main project environment remains separate.

An alternative is to retain a project-relative installation and invoke that actual path consistently. Choose one scheme, document it and test it from a working directory different from the plugin project. Do not mix the two.

Preserve plugin-specific Python 3.13 and its own dependency lock. Keep portable jobs on their intended versions. An unavailable Linux-only backend must not be interpreted as a failing macOS-native requirement.

### Expose the existing serialization flag

Add a documented --check-serialization flag to tools/hybrid_preflight.py and pass it to preflight(..., check_serialization=args.check_serialization). Preserve the default false for backward compatibility. Existing production callers that already pass true continue doing so.

A diagnostic receipt should state whether serialization was requested and actually completed, selected ANGLE member identity, native/backend identity, target temporary filesystem and available-space observation when available. Preserve legacy receipt fields and consumers; add optional versioned information rather than silently changing the meaning of kind=structural_preflight. Never label serialization success as phase or chemistry verification.

When native serialization throws an exception, retain its original traceback/log, exact inputs and guard origin. The existing wrapped diagnostic should identify native ANGLE serialization through temporary storage. A failed operation must not leave a success receipt.

### Keep infrastructure retry identity

For a retry that only fixes temporary storage, preserve the original candidate bytes and development salt, retain the first raw failure record, and issue a new linked attempt receipt. If source or candidate bytes change, this is a new candidate rather than an infrastructure retry. A retry is not independent confirmation.

Record the chosen scratch path and available space without inventing a universal minimum disk requirement. Use a user-approved existing environment; follow current cloud-operation previews and session authorization. No new cloud provisioning is required by this planning package.

### Fix only observed lint failures

Run the exact current Ruff check and record failing paths/rules. Apply import sorting to the affected files, then rerun the gate. If findings differ from the historical nine diagnostics, report the fresh result. Do not suppress I001 or apply a broad repository formatting rewrite.

The workflow must still test that contract validation exits with the expected missing-assets code in an ordinary public checkout. Green portable CI does not establish native availability.

## Tests and verification

- A CLI parser/pass-through test proves --check-serialization reaches the existing function and the absent flag retains compatibility.
- Retain the injected serialization-error test; add a check that a failed attempt cannot produce a pass receipt.
- A workflow/environment smoke test resolves the actual installed executable from the shared path. Use the existing plugin test job and its protocol tests; do not build a parallel job runner.
- Run the affected Ruff/Pyright/pytest gates. Record which steps execute rather than inferring success from a prior lint failure.
- If official assets are absent, verify clean blocked behavior portably and leave native serialization smoke unchecked. Run that smoke only in the pinned Linux x86-64 Python 3.13 environment once available.

## Risks / Trade-offs

- Changing an environment path can orphan a prior environment -> use a fresh CI workspace and explicit invocation; do not delete user environments.
- Optional diagnostic fields can affect strict consumers -> keep existing schema compatible and test receipt readers.
- An infrastructure fix can be mistaken for scientific progress -> close only these readiness tasks and retain separate native family gates.

## Migration Plan

Land the environment and flag changes independently of circuit optimization. Reproduce current portable gates, then run one pinned native serialization smoke when assets exist. Preserve historical incident receipts and the source of the original evidence. Coordinate with freeze-angle-research-contract for diagnostics; portable setup work need not wait for missing native assets.
