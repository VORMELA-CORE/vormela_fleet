# Data model

Proposed. Each DocType is created in its phase, after checking it again against
`STANDARD_VS_CUSTOM_REGISTER.md`. None of these names collides with a DocType in the 20 apps on this bench.

```mermaid
erDiagram
    VEHICLE_CATEGORY ||--o{ VEHICLE : groups
    VEHICLE_CATEGORY }o--|| ITEM : "billed as"
    ITEM ||--o{ ITEM_PRICE : "day, week, month rates"
    VEHICLE ||--o{ FLEET_DOCUMENT : has
    VEHICLE ||--o{ FLEET_ALLOCATION : "blocked by"
    DRIVER ||--o{ FLEET_ALLOCATION : "blocked by"
    CUSTOMER ||--o{ RENTAL_RESERVATION : makes
    QUOTATION |o--o| RENTAL_RESERVATION : "priced by"
    RENTAL_RESERVATION |o--o| RENTAL_CONTRACT : becomes
    RENTAL_CONTRACT }o--|| VEHICLE : uses
    RENTAL_CONTRACT ||--o{ RENTAL_CONTRACT_DRIVER : lists
    RENTAL_CONTRACT ||--o{ RENTAL_CONTRACT_CHARGE : charges
    RENTAL_CONTRACT ||--o{ VEHICLE_INSPECTION : "handover and return"
    VEHICLE_INSPECTION ||--o{ VEHICLE_DAMAGE : records
    RENTAL_CONTRACT ||--o{ SALES_INVOICE : "billed by"
    RENTAL_CONTRACT ||--o{ PAYMENT_ENTRY : "paid and deposit"
    VEHICLE ||--o{ FLEET_ASSIGNMENT : "internal use"
    VEHICLE ||--o{ VEHICLE_MAINTENANCE : serviced
    VEHICLE_MAINTENANCE }o--o{ PURCHASE_INVOICE : costs
    VEHICLE ||--o{ FLEET_FUEL_ENTRY : fuelled
```

## Custom DocTypes

| DocType | Kind | Notes |
|---|---|---|
| Fleet Settings | Single | With child `Fleet Company Default` for accounts and items per company |
| Vehicle Category | Master | Name, description, rental Item, turnaround; included km, excess km rate, deposit and their currency (built) |
| Fleet Allocation | System ledger (built) | resource, from, until, source document, hold expiry, is out, company |
| Rental Reservation | Transaction (built) | Category required; vehicle assigned on Hold or Confirm; estimate and Quotation |
| Rental Contract | Submittable (built) | Children `Rental Contract Driver`, `Rental Contract Charge`; fixes rates and terms |
| Vehicle Inspection | Submittable (built) | Handover and Return move the contract; Periodic has none. Child `Vehicle Inspection Item` |
| Vehicle Damage | Record (built) | Open, Charged, Repaired, Written Off; photos as private attachments |
| Fleet Assignment | Submittable (built) | Internal use only; employee or department, optional end, odometer out and back |
| Vehicle Maintenance | Submittable (built) | Planned service, repair or breakdown; downtime; no money |
| Vehicle Service Plan | Child of Vehicle (built) | Interval in km or months and where to count from; next due is calculated |
| Fleet Document | Record (built) | For a Vehicle, Driver or Customer; type, number, dates, private scan, company from the vehicle |
| Fleet Fuel Entry | Record (built) | Quantity, odometer, optional Purchase Invoice; posts nothing |
| Fleet Demo Record | System (built) | One row per record the demo data created, for safe removal |

Billing adds no DocType: Sales Invoice and Journal Entry carry the Rental Contract.

Custom fields on standard DocTypes are listed in the register.
