# Compatibility matrix

| App version | Frappe | ERPNext | Python | Database | Verified |
|---|---|---|---|---|---|
| 0.0.1 | >= 16.61.0 | >= 16.61.0 | 3.14 | MariaDB | 10.11 locally; 11.8 in CI |

The table gives the oldest tested releases. `pyproject.toml` allows any version 16 release, because the Marketplace
rejects a range that excludes 16.0.0.
