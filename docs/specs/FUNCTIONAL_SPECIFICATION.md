# Functional specification

Status: the original specification, written before the build. What shipped is described in the user manual (`docs/user`).

## Purpose and users

One application for vehicle rental companies and corporate fleet operators, with company-owned, leased and
third-party vehicles. Rental and internal use share one fleet and one availability calendar.

Users: administrator, rental manager, rental agent, fleet manager, maintenance manager, accountant, driver.

## Scope of the first release

Every capability in Master section 4, grouped by the phase that delivers it.

| Area | Capabilities | Phase |
|---|---|---|
| Vehicles | Category, specifications, registration, VIN, engine no, ownership (owned, leased, third party), acquisition, documents with expiry, photos, location, odometer, operational status, history | 2 |
| Customers | Standard Customer, Contact, Address; verification documents; licence through the Driver record, checked at handover (Phase 4); terms and credit through ERPNext | 3 |
| Drivers | Employee and non-employee drivers, licence and expiry, documents, availability, assignment history | 3 |
| Enquiry and quote | ERPNext Lead / Opportunity and Quotation | 3 |
| Reservation | By category or vehicle, hold with expiry, confirm, allocate, change, extend, cancel, no-show, calendar | 3 |
| Contract | Period, price, deposit terms, included and excess km, additional drivers, with-driver rental, extend, renew, early end, cancel, customer signature | 4 |
| Handover and return | Odometer, fuel, condition checklist, damage, photos, accessories, signature; late, km, fuel, damage, cleaning and other charges | 4 |
| Internal fleet | Assignment to employee or department, purpose, odometer out and in, return, history | 5 |
| Maintenance | Service plan by date or km, service, repair, breakdown, inspection, downtime, reminders, attachments | 6 |
| Expenses | Fuel, tolls, parking, fines, cleaning, repairs, insurance, registration, posted in ERPNext | 6 |
| Finance | Invoices, advances, deposits, partial payment, refunds, extra charges, discounts, tax, periodic billing for long rentals | 7 |
| Reports, dashboards, prints | The lists in Master 4.11, 6.2 and 8 | 8 |
| Onboarding, demo, support | Master 9, 10, 12 | 9 |
| QA, user manual, release | Master 13 to 20 | 10 to 12 |

## Not in this release

GPS tracking, telematics, route or logistics planning, vehicle marketplace, a payroll for drivers,
a separate accounting ledger.

**Open:** a public booking website and a customer portal. The master prompt mentions portal access only
"where appropriate". This draft leaves both out.

## Lifecycles

| Record | States |
|---|---|
| Vehicle operational status | In Service, Out of Service, Sold / Returned to Owner. "Booked", "Rented" and "In Maintenance" are derived from allocations, never typed |
| Reservation | Enquiry, Held, Confirmed, Converted, Cancelled, No Show, Expired |
| Contract | Draft, Confirmed, Active (handed over), Returned, Cancelled; Closed comes with settlement (Phase 7). Overdue is Active past its end |
| Fleet assignment | Draft, Reserved, Out, Returned, Cancelled |
| Maintenance | Planned, In Progress, Completed, Cancelled |

## Acceptance

Each phase passes the gate in `docs/PROJECT_ROADMAP.md`. Business rules are in
`docs/architecture/BUSINESS_RULES.md`.
