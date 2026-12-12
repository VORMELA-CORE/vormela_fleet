# Test cases

Automated tests are the list: `vormela_fleet/tests/` and each DocType's `test_*.py`. Manual user journeys are
added from Phase 2, when there are tasks to walk through.

## Manual: add a leased vehicle (Phase 2)

1. As Fleet Manager with Purchase User, create a Vehicle Category.
2. Create a Vehicle, set Category, Ownership "Leased", Lessor, agreement dates.
3. From the vehicle's connections add an Insurance document with an expiry and a scan.
4. Check Fleet Register shows the next expiry, and Fleet Document Expiry lists it when within 30 days.

## Manual: take a booking (Phase 3)

1. Give the user the role profile "Fleet Rental Agent".
2. Set a Rental Item on the category and its Day and Week prices in the price list.
3. New Rental Reservation: customer, category, pickup, return. Save: status Enquiry, estimate shown.
4. Press Confirm: a vehicle is assigned. Press Quotation: a draft quotation with the same total.
5. Check Vehicle Availability and the reservation calendar. Cancel and check the vehicle is free again.

## Phase 4 (`tests/test_contract.py`)

| Area | Cases |
|---|---|
| Contract | fixed rates and terms; takes over its reservation; cancel frees the vehicle and allows a new one |
| Handover | licence missing or expiring; another customer's driver; expired insurance; odometer going back |
| Return | early return frees the time; late and excess km charges; cancelling both inspections restores everything |
| Availability | overdue vehicle takes no booking; extension keeps the vehicle out, adds the price, respects later bookings |
| Money and access | damage charged once; negative amounts; agent cannot change money or backdate; files private |

## Phase 5 (`tests/test_assignment.py`)

| Area | Cases |
|---|---|
| Usage | check out and in with distance; cancel releases and restores the odometer |
| Availability | open-ended blocks all later time; return date changed; shared calendar with rentals; race with a category booking |
| Rules | employee or department required; other company; vehicle without category; expired insurance |
| Access | rental staff see no assignments; drivers see only their own; chauffeur sees booked times, not the contract |

## Phase 6 (`tests/test_maintenance.py`)

| Area | Cases |
|---|---|
| Downtime | blocks until completed, also when overrunning; open end; booked vehicle names the booking; cancel; race |
| Service plan | due by km or date, restarts when completed; interval and unique name required; reminders sent once |
| Costs | invoice, its return and a journal row; other company refused; cancelling the job keeps the bill |
| Access | Maintenance Manager without rentals, periodic inspection; driver fuel for the held vehicle only |

## Phase 7 (`tests/test_billing.py`)

| Area | Cases |
|---|---|
| Invoices | posted once; copy refused; later charges; cancel and credit note; adjustment; part payment |
| Tax and currency | default sales tax applied; foreign currency rental |
| Deposits | liability only, never an advance; applied and refunded; limits; account type |
| Rights and races | rental manager refused; two invoices at once; two refunds at once |

## Phase 8 (`test_rental_reports.py`, `test_prints.py`, `test_install.py`)

| Area | Cases |
|---|---|
| Reports | revenue equals posted income; credit note; profit; billing and deposit columns; utilisation; overdue |
| Rights | money reports refused to rental staff; company restriction |
| Prints | company details; letter head and pre-printed paper; escaping; missing optional fields; record access |
| Dashboard | every card and chart computes |

## Phase 9 (`test_demo.py`, `test_onboarding.py`, `test_support.py`)

| Area | Cases |
|---|---|
| Demo | installs once; ledger matches documents; real records and ledger survive removal; used records kept; |
| | nothing removed while in use; preview commits nothing; no invoices beside existing accounting; admin only |
| Onboarding | every step is allowed for every role shown; tour fields exist; workspaces show the checklists |
| Support | no request without an address; https only; only listed fields; failure keeps secrets out of logs; |
| | only the user's own picture or PDF; guests refused |

## Phase 10 (`test_security.py`, additions to `test_demo.py`)

| Area | Cases |
|---|---|
| Security | no method open to guests; forged form cannot change a quotation; readers cannot run actions |
| Companies | lists, records, actions and every report keep to the user's company |
| Demo | a used customer keeps its contact and driver; a used category keeps its prices; added files and comments are never deleted |
