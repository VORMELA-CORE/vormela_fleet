# Permission matrix

Implemented for every record listed. Checked against the DocType rights on 2026-12-09 (Phase 10).

**Open:** Fleet Driver access to assigned contracts and their inspections was planned and is not given. Frappe shows a
document's change history unfiltered, so a driver who can open a contract can read its charges and totals.

| Record | Rental Manager | Rental Agent | Fleet Manager | Maintenance Manager | Accounts User / Manager | Fleet Driver |
|---|---|---|---|---|---|---|
| Fleet Settings | R | - | R | - | R | - |
| Vehicle Category | RCW | R | RCW | R | R | - |
| Vehicle | R | R | RCW and delete | R | R | - |
| Driver | RCW | RCW | RCW and delete | - | - | - |
| Location | R | R | R | - | as ERPNext | - |
| Fleet Allocation | R | R | R | R | - | R own |
| Rental Reservation | RCW | RCW | R | - | R | - |
| Rental Contract | RCWSX | RCWS | R | - | R | - (open) |
| Vehicle Inspection | RCWSX | RCWS | RCWSX | RCWSX, cancels periodic ones only | R | - (open) |
| Vehicle Damage | RCW | RC | RCW | RCW | R | - |
| Fleet Assignment | - | - | RCWSX | - | R | R own |
| Vehicle Maintenance | R | R | RCWSX | RCWSX | R | - |
| Fleet Document | RCW | RC | RCW | R | - | R own |
| Fleet Fuel Entry | R | - | RCW and delete | R | R | RCW own |
| Sales Invoice, Payment Entry | as ERPNext | no new rights | as ERPNext | as ERPNext | as ERPNext | - |

- Rules on Vehicle, Driver and Location have an upgrade cost; see the register.
- Only System Manager changes Fleet Settings and installs or removes demo data. System Manager has full access
  to the app's records except that allocations are never hand edited.
- Company restriction uses User Permission on Company; every transaction carries `company`.
- "Assigned" and "own" are enforced by `permission_query_conditions` and `has_permission`, matched on `Driver.user`.
- Agents cannot change prices or waive charges: those fields use permission level 1.
- Reports check the same roles and apply company and record filters.
- Customer Portal User: no access unless the owner brings the portal into scope.
