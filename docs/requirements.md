# Initial functional requirements

| ID | Requirement | Acceptance |
| --- | --- | --- |
| R01 | Public CI needs no API credentials | Push and PR tests use synthetic data only |
| R02 | Validate Onshape tab URL | Accept canonical workspace and version links; reject other hosts, fragments and malformed IDs |
| R03 | Retrieve using upstream Dutchman | Confirm CLI contract, then fetch one authorized document after private setup |
| R04 | Preserve original bundle | Keep archive unchanged and record SHA-256, structural inventory and retrieval status |
| R05 | Prevent public authenticated retrieval | Private visibility, MAIN and owner dispatch; missing credentials/digest fail closed |
| R06 | Inventory only, without leaking data to logs | Validate ZIP structure, count features by type, note STEP availability; report file is private |
| R07 | Verify conversion separately | Compare recovered features and actual geometry with independent STEP before claiming editable fidelity |
| R08 | Accept external OAuth access token or API-key pair | Select one authentication method; map the neutral OAuth secret at the engine boundary; no login or token renewal in this repository |

The current phase is public infrastructure and synthetic tests. Real retrieval, conversion, and NRK feature mapping are not yet accepted.
