# Risk register

| ID | Risk | Impact | Response |
|---|---|---|---|
| R2 | Double booking under concurrency | High | ADR-0002, built; two-connection tests |
| R3 | Deposit accounting differs by company and country | Wrong ledger | ADR-0003; prove on ERPNext and get an accountant's view before Phase 7 |
| R4 | No permanent local test site | Phase 2 relies on CI only | Owner creates `fleet-test.localhost` |
| R6 | Renter licence data readable by standard Delivery roles through Driver | Privacy | Closed in Phase 3: hidden from non-fleet users. Fleet staff of any company see them, as ERPNext drivers and customers are shared |
| R7 | ERPNext updates change Vehicle, Driver or accounting behaviour | Breakage | Integration tests; CI against latest `version-16` |
| R8 | Marketplace documentation pages disagree on required links | Rejected submission | Prepare all five; re-check at release |
| R9 | The name `vormela_fleet` may be taken | Rename after release is costly | Owner checks on Frappe Cloud before Phase 1 ends |
| R10 | One time zone per site | Wrong times across zones | Document as a limitation |
| R11 | The scope is large for one release | Long time to first usable version | Phase gates; owner may split the release |
