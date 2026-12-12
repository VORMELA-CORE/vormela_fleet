# Standard versus custom register

Based on the DocType definitions of Frappe, ERPNext 16.61.0 and HRMS 16.60.0 on this bench.

## Reused as they are

| Need | Standard feature |
|---|---|
| Customer, contacts, credit, terms | Customer, Contact, Address, Payment Terms |
| Enquiry and estimate | Lead, Opportunity, Quotation |
| Rates | Item, Item Price (`uom`, `customer`, `valid_from`, `valid_upto`), Price List, Pricing Rule |
| Billing | Sales Invoice (`is_return` for credit notes), Payment Entry, Journal Entry, tax templates |
| Long-rental revenue | Item `enable_deferred_revenue`, Process Deferred Accounting |
| Costs | Purchase Invoice, Journal Entry; Expense Claim only with HRMS |
| Cost and revenue per vehicle | Accounting Dimension on Vehicle (opt-in at setup, as it adds fields across accounting) |
| Third-party and lease owner | Supplier |
| Branches | Location |
| Owned vehicle accounting | Asset and Asset Repair, optional, only if the company capitalises vehicles |
| Terms | Terms and Conditions |
| Reminders, approvals, files, prints, audit | Notification, Workflow, File, Print Format, Version, Comment |
| Desk | Workspace, Workspace Sidebar, Number Card, Dashboard Chart, Module Onboarding, Form Tour |

## Standard DocTypes extended with custom fields

| DocType | Gap | Fields (prefix `vf_`) | Effect on standard behaviour | Upgrade note |
|---|---|---|---|---|
| Vehicle | No category, ownership, status or specification fields. `location` is free text. No make or model master | category, ownership type, owner supplier, lease dates, operational status, transmission, seats, model year, engine no, home Location, linked Asset, photo, service plan table | None on vehicles without a category | VIN uses standard `chassis_no`; odometer uses `last_odometer`; insurance history goes to Fleet Document |
| Vehicle `fuel_type` | Options are Petrol, Diesel, Natural Gas, Electric only | Property Setter adding Hybrid and LPG | Extra options visible to all users of Vehicle | Re-check on each ERPNext upgrade |
| Driver | Does not separate staff drivers from renting customers; no customer link | driver kind, customer | Renter drivers would appear in Delivery Trip pickers: filter them out. Delivery roles can read Driver records, see risk R6 | |
| Sales Invoice, Journal Entry | No link to the rental | link to Rental Contract | Empty unless used | Copied to returns and reversals |
| Purchase Invoice | No link to a vehicle or its maintenance | Vehicle, Vehicle Maintenance | Empty unless used | Copied to debit notes, so returns reduce the cost |
| Journal Entry Account | No link to a vehicle | Vehicle | Empty unless used | Copied to reversals |

Vehicle is named by licence plate, so a plate change is a rename.

## Role permissions on standard DocTypes

The rental roles need rights on `Vehicle`, `Driver` and `Location`. Frappe's `add_permission` first copies every
standard rule of that DocType into `Custom DocPerm` (`frappe/permissions.py`, `setup_custom_perms`). From then on the
site uses the copies, so later ERPNext permission changes on those DocTypes do not apply by themselves. ERPNext's
`v16_0/mirror_select_perms_to_custom_docperm` patch back-fills some rules for such DocTypes, which shows the problem
is real but is not a general guarantee.

- Add rules only where a role cannot work without them, only on those three DocTypes. ERPNext's Fleet Manager
  also gets Location read. Uninstall leaves that one rule.
- Choosing a lessor needs a standard role that can read Supplier (such as Purchase User); linking an Asset needs
  Accounts User.
- Customer, Item and Quotation access comes from also giving users the standard Sales User role, not from new rules.
- Fleet Driver gets no rule on a standard DocType; drivers see vehicle details copied onto their own app records.
- Rules are added once, at install (`install.py`). Uninstall removes the app's rules; the copied rows remain.
  Tell administrators in the user manual.
- Test on every ERPNext upgrade.

## New DocTypes

| DocType | Standard investigated | Why it is not enough |
|---|---|---|
| Vehicle Category | Item Group, Asset Category | No rental terms; both drive stock or asset behaviour |
| Fleet Allocation | Event, Assignment (ToDo) | No locking, no resource interval, user editable |
| Rental Reservation | Sales Order, Quotation | No datetime range, hold, no-show or vehicle; Sales Order implies delivery and billing status |
| Rental Contract | Contract (CRM), Sales Order | Contract is a legal text with a signature and fulfilment list; no vehicle, period pricing or return |
| Vehicle Inspection | Quality Inspection | Bound to items and stock documents through `reference_type`, `item_code` |
| Vehicle Damage | Issue, Asset Repair | Damage has its own charge and repair life; Asset Repair needs an Asset |
| Fleet Assignment | Vehicle `employee`, Asset Movement, Vehicle Log | A single field keeps no history; Asset Movement needs an Asset; Vehicle Log is HRMS and records no period |
| Vehicle Maintenance | Asset Maintenance, Asset Repair, Maintenance Schedule | The first two need an Asset (leased and third-party cars have none); Maintenance Schedule is for servicing customers' items |
| Vehicle Service Plan | Vehicle Service (HRMS) | Expense rows, no due date or km |
| Fleet Document | File | No type, expiry or renewal history |
| Fleet Fuel Entry | Vehicle Log (HRMS) | HRMS is optional and requires an Employee. When HRMS is installed, use Vehicle Log and revisit in Phase 6 |
| Fleet Settings | Selling Settings and similar | App configuration |
| Fleet Demo Record | Data Import log | Needs exact ownership of demo records |

## Support requests

ERPNext `Issue` stays on the customer's site and does not reach Vormela Core, so it cannot meet Master section 12
alone. Plan: a dialog that sends to a configurable endpoint after showing what will be sent. No DocType unless
the endpoint design needs one. The endpoint does not exist yet.

## Built in Phase 2

- `Vehicle` fields are in `custom_fields.py`. The service plan table comes in Phase 6.
- Vehicle history uses ERPNext's own change tracking; documents show in the Vehicle's connections
  (`override_doctype_dashboards`).
- Fleet Register and Fleet Document Expiry are Script Reports: both join vehicles to their current documents, which
  Report Builder cannot do.
- Uninstall removes the custom fields and the fuel types. The values stay in the database, but the app's own records
  (categories, documents) are deleted, so a reinstalled site can hold vehicles whose category no longer exists.

## Built in Phase 3

- `Driver`: `vf_driver_kind`, `vf_customer`. Renters' own driver records are hidden from non-fleet users through
  `permission_query_conditions` and `has_permission`, with no change to Driver's role rules.
- `Item`: choosing a rental item on a category adds the Week (7) and Month (30) units to it, which ERPNext requires
  before it accepts those prices. This is the only automatic change to a standard record.
- `Role Profile` "Fleet Rental Agent" and "Fleet Rental Manager" bundle the app role with ERPNext's Sales User.
- Estimates use ERPNext `get_item_price`; quotations are ordinary ERPNext Quotations, linked from the reservation.
  ERPNext accepts two rows of one item only when their descriptions differ, so each row names its rate.
- The calendar is Frappe's calendar view. Vehicle Availability is a Script Report over the allocations.

## Built in Phase 4

- Rental Contract, Vehicle Inspection and Vehicle Damage, with child tables `Rental Contract Driver`, `Rental Contract
  Charge` and `Vehicle Inspection Item`. The child tables hold rows of those records; no standard table fits them.
- Terms use ERPNext `Terms and Conditions`. Photos are ordinary private attachments. The signature is Frappe's
  Signature field. Rates come from Item Price and are copied to the contract.
- Odometer readings update ERPNext's `Vehicle.last_odometer`. No field was added to a standard DocType.
- The only new hook on a standard DocType: `File` refuses public attachments on contracts, inspections and damage.

## Built in Phase 5

- Fleet Assignment. HRMS Vehicle Log was checked again: it is optional, logs one reading with its expenses, and has no
  period, so it cannot block a vehicle. Employee and Department are ERPNext's own.
- No rule was added to Department. A Fleet Manager picks one through ERPNext's Employee role, which linked users have.
- Fleet Driver has rights only on the app's records, narrowed to their own by `permission_query_conditions` and
  `has_permission`, matched on `Driver.user` (and `Employee.user_id` for assignments).

## Built in Phase 6

- Vehicle Maintenance, its child table Vehicle Service Plan (on Vehicle) and Fleet Fuel Entry.
- Costs stay in ERPNext: a vehicle is chosen on the Purchase Invoice or Journal Entry row. An Accounting Dimension was
  considered; it changes every accounting DocType of the whole site, so it is left to the site to decide.
- HRMS Vehicle Log was checked again: HRMS is optional and its log needs an Employee. No HRMS integration was built;
  Expense Claim costs are therefore not in the cost report.
- Read on Vehicle was added for Maintenance Manager and the Accounts roles.
- Reminders are Notification Log entries from a daily job; a Notification rule cannot read due dates of child rows.

## Built in Phase 7

- No new DocType. Billing is Sales Invoice, payment is Payment Entry, deposits are Journal Entries.
- Links: Rental Contract on Sales Invoice and Journal Entry; a hidden charge reference on Sales Invoice Item; a Security
  Deposit Account on Company. Payment Entry needs none: it pays the invoice.
- Fleet Settings has an optional Charge Item, so damage, fuel and cleaning can post to their own income account.
- Both links are copied by credit notes and reversals, so these stay traceable and count against the rental.

## Built in Phase 8

No new DocType or field. Standard Script Reports, Report Builder, Number Cards, Dashboard Charts, workspaces and Jinja
print formats. Invoices and receipts keep ERPNext's formats.

| Reporting need | Where |
|---|---|
| Availability, maintenance due, operating expenses | Vehicle Availability, Vehicle Service Due, Vehicle Operating Costs |
| Reservation pipeline, active rentals, upcoming and overdue returns | Rental Activity |
| Utilisation, downtime, internal usage | Vehicle Utilization |
| Revenue by vehicle, category, customer; rental duration | Rental Revenue |
| Cost and profitability per vehicle | Vehicle Profitability |
| Outstanding invoices, deposits and refunds | Rental Billing, ERPNext's Accounts Receivable |
| Driver assignments | Driver Assignments |

| Document | Print format |
|---|---|
| Quotation and reservation confirmation | Reservation Confirmation |
| Rental agreement | Rental Agreement |
| Handover, return and periodic inspection | Vehicle Inspection Report |
| Maintenance | Maintenance Job Sheet |

## Built in Phase 9

- **Fleet Demo Record** (new DocType): one row per record the demo data created, so that removal touches nothing else.
  Nothing standard records this; ERPNext's own demo removes by deleting every transaction of a company.
- Fleet Settings: a support address and token.
- Onboarding uses standard Module Onboarding and Onboarding Step; support is a Help menu entry and a dialog, with no
  ticket DocType.
- Day, Week and Month units (standard UOM) are added when missing, because rates are priced per unit.
