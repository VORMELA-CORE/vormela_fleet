# System architecture

A modular monolith: one Frappe app on top of ERPNext. No services, queues or frontends of its own.

```mermaid
flowchart TB
    subgraph app[Vormela Fleet]
      ops[Reservation, Contract, Inspection, Assignment, Maintenance]
      avail[Availability: Fleet Allocation]
      price[Pricing and charges]
      bill[Billing adapter]
    end
    subgraph erp[ERPNext]
      masters[Vehicle, Driver, Customer, Item, Item Price, Location, Supplier, Employee]
      acc[Quotation, Sales Invoice, Payment Entry, Journal Entry, Purchase Invoice]
    end
    subgraph frappe[Frappe]
      fw[Permissions, Workflow, Notification, File, Print, Report, Workspace, Onboarding]
    end
    ops --> avail
    ops --> price
    ops --> bill
    bill --> acc
    ops --> masters
    app --> fw
    hrms[HRMS, optional: Vehicle Log, Expense Claim] -.-> ops
    support[Vormela Core support endpoint, not yet defined] -.-> app
```

Rules:

- Operational records never post to the ledger. `billing/` creates ERPNext documents and links them back.
- Only `availability/` writes allocations.
- The app works fully when the support endpoint is absent or down.
