# Repository instructions

Keep this tool specific to Onshape. Reuse Dutchman rather than implement a second CAD converter. Use clear engineering English. Keep public CI independent of credentials and private CAD data. Never print or store secrets, private URLs or raw document data in logs. Authenticated access must be read-only, owner-authorized and use reviewed, digest-pinned code from MAIN. Never run secret-bearing workflows on PRs. Do not copy private outputs to public repositories without explicit owner approval. Do not weaken verification to get a green build. Report exact test evidence and remaining limitations. No automatic merge or release.

OAuth login, refresh, local credential storage and Windows application packaging belong to the separate `tool.rs.onshape.login` repository. This repository consumes externally supplied access tokens or API keys only.
