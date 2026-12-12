# Security findings

2026-12-08, Phase 1: Semgrep with Frappe rules and Python correctness rules, 0 findings. The app has no
whitelisted methods, guest access or raw SQL. `pip-audit` runs in CI; the app declares no Python dependencies.

2026-12-08, Phase 2: Semgrep 0 findings. Identity scans must be private files; a document can only be added for a
record the user may read; reports use permission-aware queries.

2026-12-08, Phase 3: Semgrep 0 findings. One whitelisted method (`make_quotation`, POST, write permission checked).
Allocations are written only by the server. Renter driver records are hidden from non-fleet users.

2026-12-08, Phase 3, fixed: server-set reservation values were writable through the API. Read-only fields are only a
form setting. Every later DocType with calculated money or status fields needs the same server-side protection.

## Phase 10 review, 2026-12-09

Every method that can be called from the browser, checked for who may call it, what it trusts and what it returns.
Semgrep (Frappe rules and `r/python.lang.correctness`): 0 findings. No guest access, no raw SQL with user input, no
Python dependencies of its own.

| Method | Check | Finding |
|---|---|---|
| Contract: `extend_rental`; assignment: `check_out`, `check_in`, `change_return`; maintenance: `start_work`, `complete`, `change_end` | Right to submit, POST only | **Medium, fixed.** Frappe checks only read before running a document action, and the right was tested on the copy the browser sends. It is now tested on the stored record, under lock |
| Reservation: `make_quotation` | Right to write, POST only | **Medium, fixed.** The quotation was priced from the copy the browser sends, so forged customer, company or dates could change it. It now uses the stored record. Test: `test_security` |
| `make_sales_invoice`, `make_deposit_entry` | Read on the contract; create right on the invoice or journal; the user saves the result | None. They return unsaved documents, so ERPNext's own rules apply on save |
| `held_vehicle_query` | Logged in; returns only vehicles the driver holds | None |
| `demo.install`, `demo.remove` | System Manager, POST only | **High, fixed.** Removal could keep a customer that real records use and still delete its contact and driver, or delete the prices of a kept category, and it did not notice files or comments added to demo records. Records now stay together with what describes them, and anything with added content is kept. Tests: `test_demo` |
| `support.get_options`, `support.send` | Fleet users only, POST, 10 an hour | None open. The address is set by a System Manager and must be https; redirects are not followed; the token is a Password field and never logged or sent in the body; only listed fields, three versions and, when ticked, the app list are sent; an attachment must be the user's own picture or PDF up to 5 MB. A System Manager could point the address at an internal host: accepted, as they can also change any server setting |

Also verified: reports and lists keep to the user's companies (`test_security`); renters' licence details are hidden
from other roles; scans are private files; prints and the support dialog escape what users typed.

Other apps on the owner's bench (read only): NxT Car Rental hooks Vehicle, Sales Invoice and Payment Entry but does
nothing to fleet vehicles; its fields use `custom_` names. `vorflare` uses `vf_status` on Campaign only. No other app
changes the fuel type options. The full suite and the demo install and removal pass on a site that also has HRMS.
