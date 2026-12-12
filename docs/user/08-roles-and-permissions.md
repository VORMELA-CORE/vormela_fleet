# 8. People and rights

Give each person one or more roles in **User > Roles**.

| Role | For | Can do |
|---|---|---|
| Fleet Manager | Owner of the fleet | Vehicles, categories, drivers, documents, assignments, maintenance, fuel; reads rentals |
| Fleet Rental Manager | Head of the rental desk | Everything on reservations and contracts, including submit and cancel, charges and discounts |
| Fleet Rental Agent | Rental desk staff | Reservations and contracts (create, edit, submit); cannot change prices or waive charges |
| Maintenance Manager | Workshop | Maintenance jobs, damage, periodic inspections; reads vehicles |
| Fleet Driver | Employee driver | Sees own assignments, booked times and documents; records own fuel |
| Accounts User / Manager | Accounts (ERPNext roles) | Read rentals; make and submit invoices and deposit entries |
| System Manager | IT | Fleet Settings, demo data, everything else |

To keep one company's data from another's, add a **User Permission** on Company for the user. Every rental record
carries its company and the lists, reports and dashboards honour the restriction.

Good to know:

- A Fleet Driver cannot open contracts. A user who can open a contract can read its charges and totals.
- Reading is not changing: a user with read rights cannot run a document action such as submit or extend.
- The Customer Portal is not used.
