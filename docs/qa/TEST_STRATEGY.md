# Test strategy

| Layer | What | How |
|---|---|---|
| Unit | Pricing, charges, interval overlap, status transitions | `UnitTestCase`, no database |
| Integration | DocType rules, ERPNext invoices, payments, ledger balances | `IntegrationTestCase`, no mocks |
| Concurrency | Same vehicle, same driver, last unit of a category | Separate processes with their own connections and real commits, on a disposable site. `IntegrationTestCase` cannot show this: it runs in one rolled-back transaction |
| Permission | Each role and a second company, through documents, lists, reports and APIs | Real test users |
| Security | Semgrep (Frappe rules), `pip-audit`, guest access, file privacy, markup escaping in prints | CI and review |
| Lifecycle | Fresh install, existing data, migrate twice, upgrade from previous tag, uninstall, reinstall | CI jobs on a disposable site |
| User journey | Each role's main task in a browser | Written steps and results in `docs/qa/` |

A phase passes only with the commands and results recorded in `REGRESSION_RESULTS.md`. Rules are never disabled
to get a pass.

CI does not yet test an upgrade from the previous version; it is run by hand on the local test site.

**Where tests run:** `fleet-test.localhost` (disposable, approved by the owner) and GitHub Actions on MariaDB 11.8.
Do not run tests on `vormela-core.localhost`. MariaDB 11.8 has stricter snapshot isolation than 10.11, so Phase 3
concurrency tests must pass on both.
