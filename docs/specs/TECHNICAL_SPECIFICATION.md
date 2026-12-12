# Technical specification

Status: the original specification, written before the build. The code and the architecture documents are current.

## Platform (inspected 2026-12-08)

| Item | Version |
|---|---|
| Frappe | 16.61.0 (`version-16`) |
| ERPNext | 16.61.0 (`version-16`) |
| HRMS | 16.60.0, optional |
| Python | 3.14.3 |
| Node / Yarn | 24.21.0 / 1.22.22 |
| MariaDB | 10.11.14, REPEATABLE READ, `innodb_snapshot_isolation` OFF by default |
| Redis | 7.0.15 |

`pilot` is not installed; this bench uses `bench`.

## Dependencies

- `required_apps = ["erpnext"]`. HRMS is never required: `Vehicle Log` and `Expense Claim` come from HRMS and
  are used only when it is installed.
- No new Python or JavaScript packages.
- Supported database: MariaDB. SQLite and PostgreSQL are not supported until their locking is tested.

## Code layout

```
vormela_fleet/
  vormela_fleet/doctype|sidebar|workspace/   one Frappe module, "Vormela Fleet"
  install.py       roles, rights on standard DocTypes, default settings
  permissions.py   permission hooks
  availability.py  the only writer of Fleet Allocation
  pricing.py       rate calculation
  custom_fields.py fields added to standard DocTypes
  overrides/       doc_events on standard DocTypes
  patches/         one-time changes for installed sites
  tests/           tests not tied to one DocType
```

Added by later phases when they have content: `billing/`, `demo/`.

**Branding.** Publisher and logo are set in `hooks.py`. The title "Vormela Fleet" is also the module name and the
desk route, so a title change touches `hooks.py`, `modules.txt`, the module folder files, the desktop icon and
`app_home`. The desktop icon also repeats the logo path (`test_branding.py` keeps the two equal). Assets and colours:
`docs/releases/BRANDING_AND_LISTING.md`.

## Installation and migration

`after_install` sets up a new site. Frappe does not run it again, so every later setup change ships as an
idempotent patch in `patches.txt`. Nothing is re-applied on each migrate, so an administrator's changes stay.
No fixtures are used.

## Availability and double booking

MariaDB has no range exclusion constraint, so safety comes from one transactional write path.

1. All blocking time (hold, reservation, contract, assignment, maintenance, driver booking) is a row in
   `Fleet Allocation`. Only `availability.py` writes it; no role can create it from the desk.
2. To allocate: lock in a fixed order (Vehicle Category, Vehicle, Driver) with `SELECT ... FOR UPDATE`.
3. Run the overlap query **also with `FOR UPDATE`**, then insert, in the same transaction.
4. Index `(resource_type, resource, from_datetime)`. The overlap condition, including empty end, overdue and
   expired hold, is defined in ADR-0002.
5. A deadlock or lock timeout is reported to the user as "try again", never swallowed.

Step 3 is required. A row lock followed by a plain overlap read still double-books, because the plain read
uses the transaction's earlier snapshot. Reproduced on a private MariaDB 10.11.14 instance with two
connections; see `docs/qa/REGRESSION_RESULTS.md`.

Details: `decisions/ADR-0002-allocation-ledger.md`.

## Time

Frappe stores datetimes in the site's time zone without an offset. The first release assumes one time zone per
site; branches in different zones are a recorded limitation.

## Money

Currency, price list, tax template and payment terms come from the ERPNext document and Company. Rounding uses
Frappe `flt` with field precision. No amount is stored in a second ledger.

## Server rules

- Every whitelisted method declares `methods=`, has type hints and checks permission.
- `frappe.qb.get_query` is called with `ignore_permissions=False` in user-facing code.
- Validations on standard DocTypes act only on fleet-managed records (a Vehicle with a category, a document
  linked to a rental), so other ERPNext use is unaffected.
- Custom fields on standard DocTypes use the prefix `vf_` and are created in `setup/` with `module` set.

## Quality tooling (Phase 1)

Ruff, Prettier, ESLint (already in pre-commit), Frappe semgrep rules, `pip-audit`, GitHub Actions running
install, migrate twice and the test suite on MariaDB.
