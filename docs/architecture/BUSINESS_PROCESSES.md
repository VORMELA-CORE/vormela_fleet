# Business processes

## Rental

```mermaid
flowchart LR
    E[Enquiry: Lead] --> Q[Quotation]
    Q --> R{Reservation}
    R -->|hold expires| X[Expired]
    R -->|cancel / no show| C[Released, fees if configured]
    R -->|confirm| A[Allocate vehicle]
    A --> K[Rental Contract]
    K --> D[Deposit received]
    D --> H[Handover inspection]
    H -->|extend: recheck availability| H
    H --> T[Return inspection]
    T --> F[Charges: late, km, fuel, damage, cleaning]
    F --> I[Sales Invoice and payment]
    I --> S[Deposit applied or refunded]
    S --> Z[Closed]
```

## Internal fleet

```mermaid
flowchart LR
    N[Request] --> V[Check availability] --> G[Fleet Assignment: employee or department] --> O[Out, odometer] --> B[Return, odometer] --> M[Usage and cost reports]
```

## Maintenance

```mermaid
flowchart LR
    P[Service plan due, or breakdown] --> W[Vehicle Maintenance: downtime allocated] --> J[Work] --> U[Purchase Invoice] --> Y[Completed: downtime released]
```
