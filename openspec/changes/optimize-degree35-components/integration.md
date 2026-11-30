# Coordination with the existing change

Apply this package as a new, unarchived companion change under `openspec/changes/optimize-degree35-components/`. Keep `openspec/changes/qualify-degree35-portfolio/specs/degree35-portfolio/spec.md` unchanged. The existing change is pending and its task list is not the archived canonical spec; do not create a duplicate `degree35-portfolio` delta or archive either change prematurely.

At base `7028d879d9bc9f54e94b101e364f2b1030f6f4be`, replace only task 2.1 of `openspec/changes/qualify-degree35-portfolio/tasks.md`:

```markdown
- [ ] 2.1 Qualify a complete, source-backed raw-syndrome DQI decoder with
  full native value, phase, scratch, and measured cost; require correct
  handling of every legal chart and exceptional path used by that decoder.
  Select a qualified existing-source improvement or a new architecture.
  The bespoke degree-35 quotient-extraction route is optional and may
  proceed only after its complete symbolic resource gate passes.
```

Keep 1.1/1.2 checked, 2.2–2.4 unchecked, and all release requirements. Append a short coordination paragraph in the existing design referencing the companion change, the unchanged release gate and the optional lane. Do not mark the existing release tasks complete on the basis of component screens. If HEAD moved, review the actual diff and reconcile before applying this wording. No existing historical evidence is overwritten.

Suggested preflight from a clean branch checkout (the commands for the existing tools are grounded in their inspected interfaces; any new tools must be implemented first):

```bash
git status --short
git rev-parse HEAD
uv sync --locked --group dev
uv run --locked pytest -q tests/test_degree35_plan.py tests/test_chem_projector_merge.py
openspec validate qualify-degree35-portfolio --strict
openspec validate optimize-degree35-components --strict
```

Use the installed repository OpenSpec CLI; if unavailable, install the project-approved version or report the blocker. Verify the clean worktree, pinned assets and approved Cloud Shell setup before expensive execution. All cloud operations preview by default under AGENTS.md. Do not reserve official salts until an immutable candidate is ready. This package is a proposed change, not authorization to run paid cloud jobs, push code, publish archives or submit to Kaggle.
