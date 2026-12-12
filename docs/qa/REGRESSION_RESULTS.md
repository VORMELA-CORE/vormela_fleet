# Test results

## 2026-12-08, Phase 0

No application code exists, so no application, permission or security tests were run.

**Booking race, design check.** Raw SQL through PyMySQL on a private MariaDB 10.11.14 instance (not a site),
two connections, each having done an earlier read, then locking the vehicle row, checking overlap and inserting.

| Overlap check | Result |
|---|---|
| Plain `SELECT` | both booked, 2 rows: double booking |
| `SELECT ... FOR UPDATE` | second rejected, 1 row |

This imitates the pattern; it did not run Frappe. Phase 3 must repeat it against the real code.

## 2026-12-08, Phase 1

Site `fleet-test.localhost` (Frappe and ERPNext 16.61.0) on a temporary private MariaDB 10.11.14, because the
bench's MariaDB root password was not available. App code loaded from the branch with `PYTHONPATH`. The temporary site was removed afterwards.

| Check | Result |
|---|---|
| `bench --site fleet-test.localhost install-app vormela_fleet` | passed |
| Upgrade: install the scaffold (`8a28cf3`), then `migrate` to this branch | patch ran, defaults saved |
| `migrate` again | passed |
| `bench --site fleet-test.localhost run-tests --app vormela_fleet` | 12 passed |
| Uninstall, reinstall, run tests again | 12 passed, no tracebacks |
| `pre-commit run --all-files` | passed |
| Semgrep: Frappe rules and `r/python.lang.correctness` | 0 findings |
| Desk in headless Chromium as Administrator, Fleet Rental Manager, Fleet Rental Agent | pages correct per role |

Not verified: the logo in the desk (the bench serves assets from the main checkout), realtime, and the icon-grid
desktop mode.

**CI on `902035a`** (MariaDB 11.8, clean runner): install, migrate twice, 12 tests passed, uninstall and
reinstall passed. Linters, Semgrep and `pip-audit` passed. Runs:
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48086936738>,
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48086936681>.

Added afterwards: one test for uninstall cleanup (13 passed locally).

## 2026-12-08, Phase 2

Temporary `fleet-test.localhost` on a private MariaDB 10.11.14, as in Phase 1.

| Check | Result |
|---|---|
| Upgrade from Phase 1 (`0ede78a`) with an existing ERPNext vehicle | patch ran; vehicle unchanged, no category |
| `migrate` again | passed |
| `run-tests --app vormela_fleet` on the bare site | 34 passed, 1 failed: test compared a date with a datetime; fixed, 35 passed |
| Uninstall, reinstall | fields, fuel types and rules removed, then restored |
| `run-tests` on a site with a default company and other vehicles | 2 failed on test assumptions; fixed, 35 passed |
| `pre-commit`, Semgrep | passed, 0 findings |
| Desk as Fleet Manager and Rental Agent: vehicle form, document list, both reports | as expected |

Browser 404s were only `socket.io` (no realtime server).

**CI on `72ff074`** (MariaDB 11.8, clean runner): 35 tests, migrate twice, reinstall, linters, Semgrep and
`pip-audit` passed. Runs: <https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48092910029>,
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48092910017>.

## 2026-12-08, Phase 3

Temporary `fleet-test.localhost` on a private MariaDB 10.11.14.

| Check | Result |
|---|---|
| Upgrade from Phase 2 (`32b10c5`) with an existing driver, then `migrate` again | passed |
| First test run | 14 errors: allocation link check on unsaved reservations; Week unit missing on rental item. Fixed |
| Later runs | quotation refused two rows of one item (fixed with distinct descriptions); two test-code errors (fixed) |
| `run-tests --app vormela_fleet` | 61 integration and 3 unit tests passed |
| Same, on a populated site, and after uninstall and reinstall | passed |
| Race tests with the locking read removed on purpose | all 3 failed with two bookings, so they detect the fault |
| `pre-commit`, Semgrep | passed, 0 findings |
| Desk as Rental Agent (role profile): Confirm, Quotation, availability report, calendar | as expected |

**CI on `e8db91c`** (MariaDB 11.8): 64 tests passed, including the three race tests; linters passed.
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48099110100>.

**Review afterwards found two faults, both fixed:**

- ERPNext ships no "Month" unit, so choosing a rental item would have failed on a real site. The earlier desk check had
  created it by hand.
- As a Rental Agent, the hold expiry, estimate and currency could be overwritten through a plain save.

65 tests passed locally after the fixes.

## 2026-12-08, Phase 4

Temporary `fleet-test.localhost` on a private MariaDB 10.11.14 with private Redis.

| Check | Result |
|---|---|
| Upgrade from Phase 3 (`38c4717`) with a confirmed reservation, then `migrate` again | booking and allocation unchanged |
| First test run | 15 errors: the method `extend` replaced Frappe's `Document.extend`, now `extend_rental`. 2 race tests counted the seeded booking; they now count only their own vehicles |
| Second run | 1 error: a refused cancel stays written inside a test; the test now rolls it back as a request would |
| `run-tests --app vormela_fleet` | 79 integration and 3 unit tests passed, also after uninstall and reinstall |
| Desk as Rental Agent and Rental Manager: contract from reservation, confirm, handover, return, charge, extend, vehicle connections | as expected, no page errors; one missing sidebar icon fixed |
| After the review fixes below | 80 integration and 3 unit tests passed |
| Race tests with the locking read removed on purpose | all 3 failed with two bookings, so they detect the fault |
| `pre-commit`, Semgrep | passed, 0 findings |

**Review after the first commit found four faults, all fixed:**

- Handover and return locked the vehicle in another order than bookings, which could deadlock.
- A rental agent could backdate a return and lose the late charge. The inspection time is now the server's unless a
  rental manager sets it.
- Two simultaneous saves could give one reservation two contracts.
- Removing a damage charge could reopen a repaired damage.

The lock order and the two-contract case have no two-connection test. The desk check was made before these fixes.

**CI on `e7cf745`** (MariaDB 11.8): 80 integration and 3 unit tests passed; linters, Semgrep and `pip-audit` passed.
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48136243819>,
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48136244333>.

## 2026-12-09, Phase 5

Temporary `fleet-test.localhost` on a private MariaDB 10.11.14.

| Check | Result |
|---|---|
| Upgrade from Phase 4 (`24c095f`) with a confirmed reservation, then `migrate` again | booking and allocation unchanged |
| First test run | 8 errors: test data removed by a rollback. 2 failures: older tests expected no driver access at all; they now check that a driver sees nothing of others |
| Second run | 2 errors: the driver permission query could not escape a number. Fixed |
| `run-tests --app vormela_fleet` on the populated site, and after uninstall and reinstall | 90 integration and 3 unit tests passed |
| Race tests with the locking read removed on purpose | all 4 failed with two bookings, so they detect the fault |
| Desk as Fleet Manager: pickers, open-ended assignment, check out, check in | as expected |
| Desk as Fleet Driver: menu, list, own record, another's record | only their own; 403 on the other |
| `pre-commit`, Semgrep | passed, 0 findings |

**First driver check on screen failed:** the driver saw every assignment. Cause: the test site shared Redis with the
running bench, which had cached the hooks of the code it runs (Phase 4). With a Redis of its own the restriction held.
Sites running this code must be migrated and restarted, as for any update.

**Review after the first commit found two faults, both fixed:**

- A chauffeur could read charges on their own contract through the charges table and the change history. Drivers now
  have no access to contracts or inspections. Rows of other contracts were never returned.
- Cancelling an assignment changed the vehicle without the booking locks, which could deadlock. No two-connection test
  covers it.

After the fixes: 90 integration and 3 unit tests passed.

**CI on `d77218e`** (MariaDB 11.8): 90 integration and 3 unit tests passed; linters, Semgrep and `pip-audit` passed.
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48146521787>,
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48146521925>.

## 2026-12-09, Phase 6

Temporary `fleet-test.localhost` on a private MariaDB 10.11.14.

| Check | Result |
|---|---|
| Upgrade from Phase 5 (`4fbb4fd`) with a confirmed reservation, then `migrate` again | booking and allocation unchanged |
| First test run | 4 failures, all mistakes in the new tests |
| `run-tests --app vormela_fleet` on the populated site, and after uninstall and reinstall | 103 integration and 3 unit tests passed |
| Race tests with the locking read removed on purpose | all 5 failed, so they detect the fault |
| `pre-commit`, Semgrep | passed, 0 findings |
| Desk as Maintenance Manager, driver, Fleet Manager and Accounts User | as expected after the fixes below |

**Faults found on screen and fixed:** a new inspection opened with a rental search the Maintenance Manager may not
make; a driver's fuel entry could not read the company from the vehicle and had no Save button without write
permission; the cost report used the site's currency instead of the company's.

**Review after the first commit:** a Maintenance Manager could cancel a rental inspection and so undo the handover or
return, and uninstall left the new Vehicle read rules behind. Both fixed with tests; the suite passed again.

**CI on `c6616e5`** (MariaDB 11.8): 103 integration and 3 unit tests passed; linters, Semgrep and `pip-audit` passed.
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48187099538>,
<https://github.com/VORMELA-CORE/vormela_fleet/actions/runs/48187099606>.

## 2026-12-09, Phase 7

Temporary `fleet-test.localhost` on a private MariaDB 10.11.14.

| Check | Result |
|---|---|
| Upgrade from Phase 6 (released `version-16`) with a confirmed reservation, then `migrate` again | unchanged |
| First billing run | 6 failures: no posting date on the deposit entry and no default tax on the draft (both fixed), rest test mistakes |
| `run-tests --app vormela_fleet`, and after uninstall and reinstall | 116 integration and 3 unit tests passed |
| Uninstall with submitted invoices on the site | custom fields removed, invoices kept |
| Two-invoice and two-refund races with the locking reads removed on purpose | both failed, so they detect the fault |
| Desk as Accounts User: deposit, invoice, apply, refund, second invoice refused | as expected |
| Desk as Fleet Rental Manager | no billing actions |

A full refund left "Receive Deposit" on screen although the server refused it; the limit now applies to what is held.
The deliberate lock-removed run left two draft invoices behind (clean-up registered too late, since moved).

**Review after the first commit:** the advance test had no real advance to compare with; opening a contract locked
journal rows; a saved invoice could be re-pointed to another contract; charges were posted to the rental item. All
fixed with tests. Final run after a reinstall: 119 integration and 3 unit tests passed.

**CI run 48200164882 failed** both money races: MariaDB 11.8 (`innodb_snapshot_isolation` on) raised error 1020 where
10.11 waits. Nothing was booked twice, but the second user would have seen a database error. Reproduced locally with
the setting on, fixed, and every later local run uses it. CI runs 48201623317 and 48201623291 on `0e9d264` passed.

## 2026-12-09, Phase 8

Temporary `fleet-test.localhost`, MariaDB 10.11.14 with `innodb_snapshot_isolation` on as in CI.

| Check | Result |
|---|---|
| Uninstall | no reports, cards, charts, print formats, workspaces or fields left |
| Install released Phase 7, upgrade, `migrate` again | clean |
| `run-tests --app vormela_fleet` | 132 integration and 3 unit tests passed |
| PDF of all four formats; agreement with a long name and 30 charges | two pages, no split rows |

Found and fixed: utilisation counted rentals never handed over (Frappe's "less than" filter matches empty dates).
While writing tests an older test file was overwritten by mistake; it was restored from git before any commit.
Six contract tests failed once because screen-check data had priced a category they use; removed and passed.

**Review after the first commit:** a second company would have printed the site's default letter head; two image
addresses in prints were not escaped; the unpaid card summed mixed currencies under the wrong symbol (now a count); a
defaulted Company filter raised a permission message for Fleet Manager (also on the older availability report). All
fixed. Driver Assignments showed default columns until saved in version 16's format. Company header with logo checked as
PDF. Final run: 134 integration and 3 unit tests passed.

**CI run 48208718088 failed** five print tests: the CI site has no built assets and no Address Template. The tests now
render the format itself and create the template. CI runs 48210281969 and 48210281922 on `47ea04c` passed.

## 2026-12-09, Phase 9

Frappe and ERPNext 16.61.0, private MariaDB 10.11.14 with `innodb_snapshot_isolation=ON`.

| Check | Result |
|---|---|
| `run-tests --app vormela_fleet` on a freshly rebuilt site | 153 integration and 3 unit passed |
| Fresh site, ERPNext setup wizard, install demo data | 121 records, no errors |
| All queued jobs and every scheduled job of the installed apps, then preview removal | nothing blocked or kept |
| Preview with a real booking on a demo customer, then commit | nothing changed |
| Remove and reinstall demo data from Fleet Settings | passed |
| Uninstall with demo data installed | refused with a message |
| Uninstall without it | no reports, workspaces, fields, checklists, steps, tours or Help entry left |
| Upgrade from `version-16`, `migrate` twice, tests | passed |
| `pre-commit run --all-files`; Semgrep Frappe rules and `r/python.lang.correctness` | passed, 0 findings |

Found and fixed during the gate:

- ERPNext's setup creates no "Month" unit, so monthly rates could not be entered. The app now adds Day, Week and
  Month.
- ERPNext's daily jobs rewrite the Company, which would have kept the demo company forever.
- Onboarding steps stayed behind after uninstall.
- Twelve test modules relied on a test company that a rollback could remove.

Not verified: sending to a real support service (none exists yet). The script of the Help entry was served from the
branch during screen checks, because the bench's asset link points at the main checkout.

CI on `6422089`: run 48226965598 (153 integration, 3 unit) and linters 48226965704 passed.

## 2026-12-09, Phase 10

| Check | Result |
|---|---|
| Full suite, freshly rebuilt site | 160 integration and 3 unit passed |
| Full suite on a site that also has HRMS | 160 integration and 3 unit passed |
| CI on `b7c2a9a`, branch and `version-16` | passed (runs 48231321170 and 48232506707) |
| Fresh install, setup wizard, demo install and removal, with HRMS | nothing kept, no company records left |
| Existing data (vehicles, driver, customer, location, submitted invoice) then install, `migrate` twice | none of it changed; plain vehicles stay editable; fuel options kept; demo adds no invoices beside the real one |
| Uninstall after that | real records stay; fleet fields and the fuel type change removed |
| Upgrade from `version-16`, `migrate` twice, tests | passed (Phase 9 run; no schema change since) |
| Phone width (390 px), 12 screens as five roles | no horizontal overflow, no script errors |
| Permission matrix against the DocType rights | 4 rows of the document corrected, no right too wide |
| `pre-commit`, Semgrep | passed |

Fixed in this phase: the three findings in `SECURITY_FINDINGS.md`; a test-order failure on `version-16` caused by a
helper that committed unrelated test data (shared test companies are now created once, before the tests).

Not covered: a PDF renderer is absent on the test sites, so print formats are checked as rendered HTML.

## 2026-12-09, Phase 11

| Check | Result |
|---|---|
| Fresh site, setup wizard, demo data with invoices, six users (one per role) | built for the pictures |
| `docs/user/capture_screenshots.py` | 37 screens captured without error: dashboards, forms, dialogs, reports, print view, support dialog, removal preview |
| Pictures looked at one by one | two retaken: the revenue chart was empty, the first Company capture hit a permission message |
| Every button, status, field and report named in the manual | compared with the code and the DocType files; checklist steps, inspection fields, Fleet Settings rights and error wording corrected |
| Links and pictures in `docs/user` | all resolve |
| Code changes | none; the existing suite is unchanged |

Not verified: a person new to the product following the manual from start to end; the manual states no tax, fiscal or
legal advice. Hosting is not done (no approved address).

## 2026-12-09, Phase 12 branding

| Check | Result |
|---|---|
| Logo mark traced from the owner's image, overlaid on the source at 4 times | fringe of about a quarter of a pixel at source size; corner curves kept |
| Lockup, icon, mark, circle crop and 16 px to 64 px sizes rendered in headless Chrome and looked at | correct on light and dark; mark readable at 16 px |
| Brand scanner `scan_offbrand.py` over `public/images` | 0 off-palette colours, 0 off-brand fonts |
| Listing capabilities checked against the code (reports, print formats, workspaces, Enquiry status, driver kinds) | all present; "customer enquiries" and "downtime" reworded |
| Summary length | 56 characters (limit 40 to 80) |
| `pre-commit run` | passed |
| `test_branding.py` logic run outside Frappe | passed; the test itself runs in CI |

Not verified: the logo in the desk (needs `bench build` and a site; the bench serves assets from the main checkout), and
the Marketplace form's own logo rules.

## 2026-12-11, Phase 12 listing: example data and screenshots

Test site `fleet-test.localhost` (Frappe and ERPNext v16), code from branch `phase-12-listing-fixes`.

| Check | Result |
|---|---|
| `run-tests --module vormela_fleet.tests.test_demo` | 12 tests passed (727 s) |
| Install demo data on a fresh company | 14 vehicles, 25 contracts, 20 invoices, 6 reservations, 4 maintenance jobs, 17 payments |
| Remove demo data after install | nothing kept, nothing left |
| Removal preview, run in the console | 59 s, the same result as the removal |
| `capture_screenshots.py` after `prepare_capture_site.py` | 38 pictures, none failed; each looked at for errors, popups, empty fields and test-looking values |
| Ruff 0.14.10 on the changed Python files | passed |

Seen while capturing: a report link that names the company raises a permission message for a Fleet Manager
(KNOWN_ISSUES). One preview request stalled on the shared machine for about 50 minutes; retaken, it took 74 s.

## 2026-12-12, Phase 12 listing: product video

| Check | Result |
|---|---|
| `record_demo_video.py` on `fleet-test.localhost`, example company, 25 narrated beats | ran to the end: walk-in reservation, confirmation, contract, handover, return, invoice, reports, finance |
| Output | 3 min 44 s, 1920x1080, 30 fps H.264, AAC; mean volume -18 dB, peak -1.4 dB; longest silence 11 s |
| Frames looked at | no errors, popups or blank pages; pickup and handover times agree |

The run changes the site: restore the example data before recording again.
