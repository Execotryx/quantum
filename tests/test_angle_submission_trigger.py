"""Replay the workflow's handoff check without downloads or GitHub credentials."""

import hashlib
import os
import subprocess
from pathlib import Path
from textwrap import dedent

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/angle-submission.yml"


@pytest.mark.parametrize(
    ("event", "config", "match", "ready", "status"),
    [
        ("push", False, "none", False, 0),
        ("push", True, "none", True, 0),
        ("workflow_dispatch", True, "both", True, 0),
        ("workflow_dispatch", True, "only_commit", False, 1),
        ("workflow_dispatch", True, "only_digest", False, 1),
        ("workflow_dispatch", False, "both", False, 1),
    ],
)
def test_workflow_handoff(
    tmp_path: Path, event: str, config: bool, match: str, ready: bool, status: int
) -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "branches:\n      - main\n" in workflow
    assert "if: github.ref == 'refs/heads/main'" in workflow
    step = workflow.split("id: handoff\n", 1)[1].split("      - uses:", 1)[0]
    script = dedent(step.split("        run: |\n", 1)[1])
    contents = b'{"bundle_sha256":"test"}\n'
    if config:
        settings = tmp_path / "configs/angle-submission.json"
        settings.parent.mkdir()
        settings.write_bytes(contents)
    output = tmp_path / "output"
    digest = hashlib.sha256(contents).hexdigest()
    result = subprocess.run(
        ["bash", "-c", script],
        cwd=tmp_path,
        env={
            **os.environ,
            "GITHUB_EVENT_NAME": event,
            "GITHUB_SHA": "a" * 40,
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"),
            "EXPECTED_COMMIT": "a" * 40 if match in {"both", "only_commit"} else "b" * 40,
            "CONFIG_SHA256": digest if match in {"both", "only_digest"} else "0" * 64,
        },
        capture_output=True,
        check=False,
    )
    assert result.returncode == status, result.stderr
    if ready:
        assert output.read_text() == "ready=true\n"
    else:
        assert not output.exists()
