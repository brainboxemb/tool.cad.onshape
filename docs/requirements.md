# Initial functional requirements

| ID | Requirement | Acceptance |
| --- | --- | --- |
| R01 | Public CI needs no API credentials | Push and PR tests use synthetic data only |
| R02 | Validate Onshape tab URL | Accept canonical workspace and version links; reject other hosts, fragments and malformed IDs |
| R03 | Retrieve using upstream Dutchman | Confirm CLI contract, then fetch one authorized document after private setup |
| R04 | Preserve original bundle | Keep archive unchanged and record SHA-256, structural inventory and retrieval status |
| R05 | Prevent public authenticated retrieval | Private visibility, MAIN, owner dispatch and protected environment; missing keys/digest fail closed |
| R06 | Inventory only, without leaking data to logs | Validate ZIP structure, count features by type, note STEP availability; report file is private |
| R07 | Verify conversion separately | Compare recovered features and actual geometry with independent STEP before claiming editable fidelity |

The current phase is public infrastructure and synthetic tests. Real retrieval, conversion, and NRK feature mapping are not yet accepted.
