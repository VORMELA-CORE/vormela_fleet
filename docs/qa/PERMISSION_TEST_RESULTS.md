# Permission test results

## 2026-12-08, Phase 1 (automated, real users)

| Role | Checked | Result |
|---|---|---|
| Fleet Rental Manager | reads Fleet Settings, cannot change it | passed |
| Fleet Rental Agent | no Fleet Settings; Vehicle and Location read only; Driver create, no delete | passed |
| Fleet Driver | no Fleet Settings, Vehicle, Driver or Location | passed |
| Fleet Manager (ERPNext) | keeps Vehicle create and Driver write | passed |
| Sales User only | app not shown | passed |

Multi-company isolation: not applicable yet, no company records of our own.

## 2026-12-08, Phase 2 (automated)

| Checked | Result |
|---|---|
| Agent adds a document but cannot edit it | passed |
| Fleet Driver sees no documents | passed |
| Fleet Manager, Rental Manager and Agent run both reports; Sales User cannot | passed |
| A user limited to one company sees only its vehicles and vehicle documents, and cannot add a document to the other's vehicle | passed |

Driver and Customer documents carry no company, so company limits do not hide them (see known issues).

## 2026-12-08, Phase 3 (automated)

| Checked | Result |
|---|---|
| Agent with Sales User books; cannot create, change or delete allocations | passed |
| Fleet Driver cannot read reservations | passed |
| Delivery User cannot list or open a renter's driver record; Rental Agent can | passed |

## 2026-12-08, Phase 4

| Role | Verified by test |
|---|---|
| Rental Agent | creates, confirms, hands over and returns; price, deposit and charges unchanged by their saves; no cancel; inspection time is the server's |
| Rental Manager | edits charges on a returned contract |
| Fleet Driver | no read on contracts, inspections or damage |

Not tested with users: Fleet Manager and Accounts access to the new records, and a second company.

## 2026-12-09, Phase 5

| Role | Verified by test |
|---|---|
| Fleet Manager | assigns, checks out |
| Rental Agent, Rental Manager | no read on assignments |
| Fleet Driver | own assignments, bookings and driver documents only, also through report view; no read on contracts, inspections or damage |

Not tested with users: Accounts access to assignments.

## 2026-12-09, Phase 6

| Role | Verified |
|---|---|
| Maintenance Manager only | schedules, starts and completes work, periodic inspection; no rentals (test and screen) |
| Fleet Driver | fuel for the held vehicle only, own entries only (test and screen) |
| Accounts User | picks vehicle and maintenance on an invoice, cost report (screen) |
| Fleet Manager | sees the service plan; refused the cost report without an accounting role (screen) |

## 2026-12-09, Phase 7

| Role | Verified |
|---|---|
| Accounts User | invoices a rental, receives, applies and refunds a deposit (test and screen) |
| Fleet Rental Manager | no billing actions or summary (test and screen) |

## 2026-12-09, Phase 8 (screen)

| User | Verified |
|---|---|
| Owner (system, accounts, fleet and rental roles) | both dashboards and all six reports, no errors |
| Accounts User | finance dashboard, money reports |
| Fleet Rental Manager | operations dashboard, activity and utilisation |
| Fleet Manager | activity, utilisation, assignments |
| System Manager only | permission messages on finance and utilisation, as ERPNext grants no rights to that role |
| Fleet Driver | no cards or charts |

## Phase 9, 2026-12-09 (screens on a wizard-built site)

| User | Verified |
|---|---|
| Fleet Manager | sees Fleet Setup only |
| Fleet Rental Agent | sees Rental Desk only; support dialog; unreachable address keeps the text |
| Maintenance Manager | sees Fleet Workshop only |
| Accounts Manager | no checklist on the operations page, Fleet Billing on the finance page |
| System Manager | support address, demo preview, removal and reinstall |
