# Security model

Public development is credential-free. The fetch job is gated on private repository visibility, MAIN, manual dispatch by the repository owner, and a dedicated environment. Never populate repository-wide secrets during public development. Restrict changes to trusted workflow code. Repository visibility is not itself a security boundary against trusted collaborators who can edit workflows.

The image must be an immutable digest from the documented upstream registry. Digest pinning prevents silent changes but does not prove that the image is safe; review provenance and trust before granting access. The Docker process receives only the two Onshape API variables, a writable output directory, and no GitHub token or repository mount. It runs without added privileges, with no capabilities and with a read-only root filesystem. A temporary filesystem supports runtime needs. Do not enable debug tracing. Suppress upstream stdout and stderr for authenticated fetches because they may contain document identifiers or names. A failed fetch reports only a generic failure. Private artifacts are limited to seven days. No automatic transfer to catalog repositories.

Input accepts only HTTPS cad.onshape.com document URLs with 24-character hexadecimal document, workspace/version and element IDs; no query, fragment, credentials or other host. Validate before invoking Docker. Never place a private document URL in workflow names or run names. The Actions input itself is visible to authorized repository readers.

Use read-profile and read-documents permissions only; Onshape API keys may have broader document access than a single tab. Revoke the keys in Onshape if exposure is suspected. Do not share keys in chat. GitHub secrets are made available only to the fetch step.
