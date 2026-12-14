# Initial public verification

CI 49276481902 at aafa3fba46fc334fa68c63ab135d6a81f3d8f90e passed four unit tests and the container/CLI smoke check. Resolved Dutchman 0.5.3 image: `ghcr.io/dutchman-cad/dutchman@sha256:fa8201865821ceb439326655f947f8dce6e51243c0b82bb45c8347280acdf713`. The command help confirms `onshape fetch`, `--out`, `--version` and `--max-calls`. No keys or actual CAD document were used. This is a tested engine identity, not a completed source/security audit. A separate owner approval is required before credentials are provided. The next CI uses this exact digest.

Evidence: https://github.com/brainboxemb/tool.cad.onshape/actions/runs/49276481902
