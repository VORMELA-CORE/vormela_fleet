<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="vormela_fleet/public/images/vormela-fleet-lockup-on-dark.svg">
  <img src="vormela_fleet/public/images/vormela-fleet-lockup.svg" alt="Vormela Fleet, a product by Vormela Core" height="84">
</picture>

### Every Vehicle. Every Rental. One Connected Fleet.

Vehicle rental and fleet management for ERPNext, built as a native Frappe app.

[![CI](https://github.com/VORMELA-CORE/vormela_fleet/actions/workflows/ci.yml/badge.svg?branch=version-16)](https://github.com/VORMELA-CORE/vormela_fleet/actions/workflows/ci.yml)
[![Linters](https://github.com/VORMELA-CORE/vormela_fleet/actions/workflows/linters.yml/badge.svg?branch=version-16)](https://github.com/VORMELA-CORE/vormela_fleet/actions/workflows/linters.yml)
![Frappe](https://img.shields.io/badge/Frappe-v16-0089FF)
![ERPNext](https://img.shields.io/badge/ERPNext-16.61%2B-0089FF)
![Python](https://img.shields.io/badge/Python-3.14-3776AB)
![MariaDB](https://img.shields.io/badge/MariaDB-required-003545)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](license.txt)

[User manual](https://arc.vormelacore.com/fleet) · [Install](#install) · [Features](#features) · [Screenshots](#screenshots) · [Support](#support-and-contact)

</div>

<p align="center">
  <img src="docs/user/images/01-operations-dashboard.png" alt="The Vormela Fleet operations dashboard for the example company Bluewater Car Hire" width="900">
</p>

## What it is

Vormela Fleet is open-source **car rental software and fleet management** for **ERPNext and Frappe** (version 16). It runs a car rental business, or a company's own vehicles, inside ERPNext. A reservation becomes a
contract, the contract is handed over and returned with inspections, and the rental is invoiced and its deposit
settled through the standard ERPNext accounts. Workshop jobs, fuel, running costs and corporate vehicle assignments
sit in the same place, so the fleet, the rental desk and the accounts all read the same records.

It extends ERPNext's own Vehicle, Driver, Customer, Sales Invoice and Payment Entry rather than copying them. Where
ERPNext already has the answer, the app uses it.

## Features

| Area | What you get |
|---|---|
| **Reservations** | Enquiry, hold, confirm. Estimates and quotations, chauffeur bookings, a calendar. Price lists with day, week and month rates. |
| **Availability** | One allocation ledger written under locks, so two agents cannot book the same car for the same hours. Free cars by category, location and period. |
| **Rental contracts** | From a reservation in one click. Drivers on the contract, charges, discounts, extensions, cancellation. Overdue returns are flagged. |
| **Handover and return** | Inspections with odometer, fuel level and a checklist. Damage records, extra charges for fuel, mileage or late return. |
| **Money** | Rental invoices from the contract with protection against billing twice. Security deposits held and settled in the books. |
| **Workshop** | Maintenance jobs with downtime, service plans and due reminders, periodic inspections, fuel entries, operating costs. |
| **Company vehicles** | Assign a vehicle to an employee with check-out and check-in. Drivers see only their own records. |
| **Fleet documents** | Insurance, registration and licences with expiry tracking. |
| **Reports** | Availability, utilization, revenue, billing, profitability, service due, document expiry, operating costs, rental activity, fleet register, driver assignments. |
| **Dashboards** | An operations home page, a finance page and charts for reservations and vehicles. |
| **Prints** | Rental Agreement, Reservation Confirmation, Vehicle Inspection Report, Maintenance Job Sheet. |
| **Rights** | Three new roles beside ERPNext's own, company-level restriction with User Permission, a separate view for drivers. |
| **Example data** | An installable example company, Bluewater Car Hire, that can be removed again without touching real records. |

Not included: GPS or telematics, a public booking website, a customer portal.

## Screenshots

All screens come from the product with the example company. Square corners, no mock-ups.

<table>
  <tr>
    <td width="50%"><img src="docs/user/images/13-reservation.png" alt="A rental reservation with dates, category, price list and estimate"><br><sub>Reservation with a live estimate</sub></td>
    <td width="50%"><img src="docs/user/images/14-availability.png" alt="Vehicle availability report showing booked and available cars"><br><sub>Availability by vehicle</sub></td>
  </tr>
  <tr>
    <td><img src="docs/user/images/16-contract-out.png" alt="A rental contract that is out with the customer"><br><sub>Contract while the car is out</sub></td>
    <td><img src="docs/user/images/17-handover-inspection.png" alt="A handover inspection with odometer, fuel level and checklist"><br><sub>Handover inspection</sub></td>
  </tr>
  <tr>
    <td><img src="docs/user/images/21-sales-invoice.png" alt="A rental invoice created from the contract"><br><sub>Invoice made from the contract</sub></td>
    <td><img src="docs/user/images/03-finance-dashboard.png" alt="The finance dashboard"><br><sub>Finance dashboard</sub></td>
  </tr>
  <tr>
    <td><img src="docs/user/images/22-maintenance.png" alt="Maintenance jobs"><br><sub>Maintenance jobs</sub></td>
    <td><img src="docs/user/images/23-service-due.png" alt="Vehicles with a service due"><br><sub>Service due</sub></td>
  </tr>
  <tr>
    <td><img src="docs/user/images/28-revenue.png" alt="Rental revenue chart"><br><sub>Revenue</sub></td>
    <td><img src="docs/user/images/30-profitability.png" alt="Profitability by vehicle"><br><sub>Profitability by vehicle</sub></td>
  </tr>
  <tr>
    <td><img src="docs/user/images/34-rental-agreement-print.png" alt="The rental agreement print format"><br><sub>Rental agreement print</sub></td>
    <td><img src="docs/user/images/33-agent-dashboard.png" alt="The rental agent's home page"><br><sub>The rental agent's home page</sub></td>
  </tr>
</table>

All 38 screenshots are in [`docs/user/images`](docs/user/images), each used in the [user manual](docs/user/README.md).

## Who it is for

- Car, van and motorbike **rental companies** that want reservations, contracts, handover and return and invoicing in
  the same system as their accounts.
- **Corporate fleets** that assign vehicles to employees and track documents, service and running costs.
- Businesses already on **ERPNext** that do not want a separate rental tool and a second set of books.
- Implementers and **Frappe developers** who need a clean, tested base to extend.

## Frequently asked questions

**Is there open-source car rental software for ERPNext?**
Yes. Vormela Fleet is an MIT-licensed car rental and fleet management app for ERPNext and Frappe v16.

**Does it double-book vehicles?**
No. Every reservation and contract writes to one allocation ledger under database locks, so two agents cannot book
the same car for the same period.

**Does it work with ERPNext accounting?**
Yes. Rental invoices are standard Sales Invoices and security deposits are standard Payment Entries, so the books,
taxes and reports are ERPNext's own.

**Can I try it without risking real data?**
Yes. **Install Demo Data** in Fleet Settings adds the example company Bluewater Car Hire, and **Remove Demo Data**
takes it away again without touching your own records.

**Which versions does it need?**
Frappe and ERPNext version 16, 16.61 or later, on MariaDB.

**Does it send my data anywhere?**
No. It has no analytics or telemetry. See [PRIVACY.md](PRIVACY.md).

**Does it include GPS tracking, a booking website or a customer portal?**
No. It covers the rental desk, the workshop, the fleet and the money.

**Who builds it, and how do I get help?**
Vormela Core, led by Hassan Ali. Email support@vormelacore.com or [book a call](https://cal.com/vormela-core).

## Requirements

| | |
|---|---|
| Frappe and ERPNext | version 16, 16.61 or later |
| Database | MariaDB |
| Python | 3.14 |
| Other apps | none |

## Install

On your own bench:

```bash
bench get-app https://github.com/VORMELA-CORE/vormela_fleet --branch version-16
bench --site <site> install-app vormela_fleet
bench --site <site> migrate
```

On Frappe Cloud: add the app from the Marketplace, or from the repository and the `version-16` branch, then install
it on a site that has ERPNext.

After installing, open **Vormela Fleet** from the apps screen and follow the setup checklist on the home page. To
look around first, press **Install Demo Data** in **Fleet Settings** for the example company; remove it again when you are done.

## Roles

| Role | For | From |
|---|---|---|
| Fleet Rental Manager | Head of the rental desk | Vormela Fleet |
| Fleet Rental Agent | Rental desk staff | Vormela Fleet |
| Fleet Driver | Employees who drive company vehicles | Vormela Fleet |
| Fleet Manager | Owner of the fleet | ERPNext |
| Maintenance Manager | Workshop | ERPNext |
| Accounts User / Manager | Invoices and deposits | ERPNext |
| System Manager | Settings and example data | ERPNext |

Details and limits: [People and rights](docs/user/08-roles-and-permissions.md).

## Documentation

The manual is written for the people who run the rental, not for developers.

| # | Chapter |
|---|---|
| 1 | [Getting started](docs/user/01-getting-started.md) |
| 2 | [Vehicles, customers and drivers](docs/user/02-vehicles-customers-drivers.md) |
| 3 | [Reservations and availability](docs/user/03-reservations-availability.md) |
| 4 | [Rentals: contract, handover, return](docs/user/04-rentals.md) |
| 5 | [Money](docs/user/05-money.md) |
| 6 | [Workshop and company vehicles](docs/user/06-workshop-and-assignments.md) |
| 7 | [Dashboards, reports and prints](docs/user/07-dashboards-reports-prints.md) |
| 8 | [People and rights](docs/user/08-roles-and-permissions.md) |
| 9 | [Example data](docs/user/09-demo-data.md) |
| 10 | [Help](docs/user/10-help.md) |
| 11 | [Administrators' guide](docs/user/11-administration.md) |

Read it online at <https://arc.vormelacore.com/fleet>.

For developers: [architecture](docs/architecture/SYSTEM_ARCHITECTURE.md), [data model](docs/architecture/DATA_MODEL.md),
[business rules](docs/architecture/BUSINESS_RULES.md), [permission matrix](docs/architecture/PERMISSION_MATRIX.md),
[decision records](docs/architecture/decisions), [functional](docs/specs/FUNCTIONAL_SPECIFICATION.md) and
[technical](docs/specs/TECHNICAL_SPECIFICATION.md) specifications, and the [changelog](docs/releases/CHANGELOG.md).

## Quality

- 160 automated tests, run in CI on every push against a fresh site with ERPNext.
- Linting with Ruff, Prettier and ESLint through pre-commit; Semgrep with the Frappe rules.
- Security review and permission tests recorded in [`docs/qa`](docs/qa).

## Develop

```bash
cd apps/vormela_fleet && pre-commit install
bench --site <test site> set-config allow_tests true
bench --site <test site> run-tests --app vormela_fleet
```

Use a disposable site for tests, never one with real data. [How to build a test site](docs/qa/LOCAL_TESTING.md).
Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). To report a vulnerability, see
[SECURITY.md](SECURITY.md).

## Support and contact

| | |
|---|---|
| Product support | support@vormelacore.com |
| General | hello@vormelacore.com · contact@vormelacore.com |
| WhatsApp | +92 340 7653754 |
| Book a call | [cal.com/vormela-core](https://cal.com/vormela-core) |
| Website | [vormelacore.com](https://vormelacore.com) |
| Hours | 10:00 to 19:00 Pakistan time (PKT) |

## Vormela Core channels

Vormela Core is a technology company that builds SaaS products, custom software and Frappe and ERPNext systems for
growing businesses in the UK, Europe, the Gulf and the US.

| Channel | Link |
|---|---|
| Website | [vormelacore.com](https://vormelacore.com) |
| LinkedIn | [linkedin.com/company/vormela-core](https://linkedin.com/company/vormela-core) |
| X | [x.com/vormela_core](https://x.com/vormela_core) |
| GitHub | [github.com/VORMELA-CORE](https://github.com/VORMELA-CORE) |
| Product Hunt | [producthunt.com/@vormela_core](https://www.producthunt.com/@vormela_core) |
| TikTok | [tiktok.com/@vormelacore](https://www.tiktok.com/@vormelacore) |
| Newsletter | The Core Dispatch, on the website and on LinkedIn |
| Documentation | [arc.vormelacore.com](https://arc.vormelacore.com) |

## Developer

Built and maintained by **Hassan Ali**, founder of Vormela Core, Frappe and ERPNext developer, Lahore, Pakistan.

| | |
|---|---|
| Portfolio | [hassanalifrappe.dev](https://hassanalifrappe.dev/) |
| GitHub | [github.com/Hassan0703](https://github.com/Hassan0703) |

Need ERPNext implementation, a custom Frappe app, a migration or support? [Book a call](https://cal.com/vormela-core).

## License

MIT, Copyright (c) 2026 Vormela Core. See [license.txt](license.txt).
