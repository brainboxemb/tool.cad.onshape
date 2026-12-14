# Onshape retrieval tool

> [!WARNING]
> **Experimental — live Onshape integration is untested.** Credential-free CI and Dutchman CLI smoke tests have passed, but real API-key/OAuth authentication, document retrieval, bundle compatibility and CAD conversion have not been verified end to end. Do not configure real credentials until the repository is private and the security review is complete.

Read-only retrieval of Onshape designs for offline CAD analysis. Dutchman is the upstream fetch/conversion engine. This repository starts public for credential-free testing; authenticated retrieval is allowed only after it becomes private and an immutable engine image has been reviewed and pinned.

## Workflows

- **CI** runs on pushes and pull requests without credentials. It validates the bundle inventory code and checks the published Dutchman container and command interface. The initial public smoke test resolved Dutchman 0.5.3; subsequent CI uses the immutable digest in `dutchman-image.txt`. See [verification](docs/verification.md).
- **Fetch Onshape** is manually dispatched on MAIN only, in a private repository. It requires owner authorization and a reviewed immutable image digest in repository variable `DUTCHMAN_IMAGE`. It saves a bundle and a structural inventory as a short-lived private artifact. No catalog publication or automatic conversion is performed.

## Private setup (after public CI and owner review)

1. Change repository visibility to Private; optionally rename to `tool.cad.onshape.PRV`.
2. Verify GitHub integration access after the change. Use repository Actions secrets only after owner review of trusted MAIN workflow code. Restrict changes to MAIN.
3. Review the upstream engine and configure the exact digest from `dutchman-image.txt` as repository variable `DUTCHMAN_IMAGE`. The workflow rejects a different digest.
4. Choose OAuth or API keys. For OAuth, see [desktop login](docs/oauth.md) and add a temporary access token as repository secret `ONSHAPE_OAUTH_ACCESS_TOKEN`. For API-key authentication, add `ONSHAPE_ACCESS_KEY` and `ONSHAPE_SECRET_KEY` with read-only permissions. Never paste credentials into source, logs, URLs or chat.
5. In Actions, run **Fetch Onshape**, supplying a specific Part Studio or assembly URL. Retrieve the private artifact for analysis. Fetching uses the default configuration of the requested tab. An immutable Onshape version URL is preferable for repeatability.

The bundle holds API data, not a guarantee of recovered feature history. Conversion and feature mapping need separate verification. The existing STEP reference remains independent.

## Repository credential contract

Configure secrets only in the private repository under Settings → Secrets and variables → Actions.

| Repository secret | Purpose |
| --- | --- |
| `ONSHAPE_OAUTH_ACCESS_TOKEN` | Temporary Onshape OAuth access token |
| `ONSHAPE_ACCESS_KEY` | API-key authentication: access key |
| `ONSHAPE_SECRET_KEY` | API-key authentication: secret key |

Use either OAuth or the API-key pair. The workflow maps the neutral OAuth secret to the Dutchman-specific environment variable only at the engine boundary. No refresh token or OAuth client secret is needed in GitHub for the current manual handoff; automatic refresh is not implemented.

## Windows login

The standalone Rust login application is developed in [tool.rs.onshape.login](https://github.com/brainboxemb/tool.rs.onshape.login). Its unsigned Windows development build contains no credentials. The earlier Python prototype in this branch is not the recommended executable. See [OAuth instructions](docs/oauth.md) for the token handoff; use the neutral secret name above.

## Local checks

```sh
python3 -m unittest discover -s tests -v
```

See [security model](docs/security.md) and [requirements](docs/requirements.md).

Upstream: https://github.com/dutchman-cad/dutchman (Apache-2.0; this wrapper is MIT).
