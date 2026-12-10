# ANGLE certified submission workflow

`ANGLE certified submission` starts after a push to `main` changes the
certification handoff or the workflow. With no handoff, the check closes
without an artifact. Manual runs use `main` and require both the exact
checked-out commit and the SHA-256 of the config at that commit. The job
checks those inputs before downloading anything.
[GitHub Actions trigger documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)

The official metric and independent confirmation certify a single, frozen
ZIP. The hosted runner can replay the evidence audit without installing the
native backend. It verifies both roles at full coverage using the
`portfolio-v5` inclusive score-35 floor, the pinned metric and tracked
baseline. It reopens the ZIP and validates the member hashes and chemistry
coverage before releasing the exact input bytes. Keeping the original ZIP
preserves the SHA-256 certified by both runs.

## Hand off a certified run

1. After both verification roles pass, collect the files from the same
   certification run in the directory structure below. Keep their original
   names and bytes.

   ```text
   submission.zip
   registration.json
   structural/preflight.json
   metric/preflight.json
   metric/decision.json
   metric/verification/request.json
   metric/verification/verification.json
   confirmation/preflight.json
   confirmation/decision.json
   confirmation/verification/request.json
   confirmation/verification/verification.json
   ```

2. From that directory, create the transport ZIP with just those files.
   Its members use the paths shown above.

   ```bash
   zip -0 angle-certification-input.zip submission.zip registration.json structural/preflight.json \
     {metric,confirmation}/{preflight.json,decision.json,verification/request.json,verification/verification.json}
   sha256sum angle-certification-input.zip
   ```

3. Keep the transport ZIP in the existing artifact storage, provide a
   runner-accessible HTTPS download URL, and set it as the GitHub Actions
   repository secret `ANGLE_CERTIFICATION_BUNDLE_URL`. For a signed URL,
   allow enough time for workflow queuing and download. Keep it out of Git.
   [GitHub Actions secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)
4. Set `configs/angle-submission.json` on the ANGLE branch to the reviewed
   SHA-256 of that transport ZIP and take it through the normal PR to
   `main`. To replay the same handoff manually, select `main` and use the
   merged commit SHA and `sha256sum configs/angle-submission.json` from that
   commit.

   ```json
   {"bundle_sha256": "<64 lowercase hexadecimal characters>"}
   ```

5. Download the `angle-certified-submission-*` artifact from the successful
   Actions run. It contains `submission.zip` and `certificate.json` and is
   retained for 30 days. Use the inner `submission.zip` for submission.

The handoff digest is the trust anchor for the external bundle. The Action
checks evidence integrity and the paired release gate. The certification
runner remains responsible for running the official metric and confirmation.
Only the frozen ZIP and the result of the paired audit enter the final
artifact.

## Validation

The packaging and portfolio suites passed all 35 tests in
`Ubuntu-Quantum-E` with Python 3.13. The fixtures include a byte-identical
successful delivery and failures for incomplete roles, invalid salts,
changed archive bytes, wrong member hashes and mismatched coverage. The
positive fixture exercises the packaging gate with synthetic receipts.
Ruff, changed-file Pyright, and Actionlint with ShellCheck passed.
