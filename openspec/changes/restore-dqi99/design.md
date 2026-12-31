## Context
The failed trial was an isolated experiment. No tracked release needs an in-place edit. The repaired reference has the full original 99-term multiplication at 428 sites, both guard changes, and 900 qubits.

## Decisions
Use the existing Q36 archive with the verified inverse-square-root replacement as the parent. Store the tested binary change and the original circuit edit list separately. Check the parent hash, output member hashes and exact count before publishing a local ZIP. Match the upload by label, digest and submission ID. Keep follow-up research outside the upload.

## Risks / Trade-offs
The repaired decoder still has sample-dependent errors. Public scoring can differ from the two diagnostic panels. A change to the output decoder bytes or the installed metric needs a new check. Preserve every existing release and avoid duplicate uploads.
