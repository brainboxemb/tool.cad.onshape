# Onshape retrieval tool

Read-only retrieval of Onshape designs for offline CAD analysis. Dutchman is the upstream fetch/conversion engine. This repository starts public for credential-free testing; authenticated retrieval is allowed only after it becomes private and an immutable engine image has been reviewed and pinned.

## Workflows

- **CI** runs on pushes and pull requests without credentials. It validates the bundle inventory code and checks the published Dutchman container and command interface. The initial public smoke test resolved Dutchman 0.5.3; subsequent CI uses the immutable digest in `dutchman-image.txt`. See [verification](docs/verification.md).
- **Fetch Onshape** is manually dispatched on MAIN only, in a private repository. It requires the protected `onshape-read` environment and a reviewed immutable image digest in repository variable `DUTCHMAN_IMAGE`. It saves a bundle and a structural inventory as a short-lived private artifact. No catalog publication or automatic conversion is performed.

## Private setup (after public CI and owner review)

1. Change repository visibility to Private; optionally rename to `tool.cad.onshape.PRV`.
2. Verify GitHub integration access after the change. Create environment `onshape-read` and restrict deployments to MAIN if supported. Private environment secrets require an eligible GitHub plan; if unavailable, stop and review the repository-secret alternative before adding credentials. Owner-only manual dispatch remains mandatory; required-reviewer protection is not available on all plans.
3. Review the upstream engine and configure the exact digest from `dutchman-image.txt` as repository variable `DUTCHMAN_IMAGE`. The workflow rejects a different digest.
4. Create an Onshape API key with read profile and read documents permissions only. Add `ONSHAPE_ACCESS_KEY` and `ONSHAPE_SECRET_KEY` as environment secrets. Never paste their values into source, logs, URLs or chat.
5. In Actions, run **Fetch Onshape**, supplying a specific Part Studio or assembly URL. Retrieve the private artifact for analysis. Fetching uses the default configuration of the requested tab. An immutable Onshape version URL is preferable for repeatability.

The bundle holds API data, not a guarantee of recovered feature history. Conversion and feature mapping need separate verification. The existing STEP reference remains independent.

## Local checks

```sh
python3 -m unittest discover -s tests -v
```

See [security model](docs/security.md) and [requirements](docs/requirements.md).

Upstream: https://github.com/dutchman-cad/dutchman (Apache-2.0; this wrapper is MIT).
