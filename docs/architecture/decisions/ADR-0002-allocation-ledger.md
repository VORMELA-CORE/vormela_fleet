# ADR-0002: One allocation ledger with locking reads

Status: accepted, built in Phase 3 (`availability.py`)

**Context.** Reservations, contracts, internal assignments and maintenance all block a vehicle. MariaDB has no
exclusion constraint. On this server's version the default isolation lets a plain read miss a booking that another
transaction just committed, even after a row lock was granted.

**Decision.** One `Fleet Allocation` table with a single writer. Lock Vehicle Category, then Vehicle, then Driver;
run the overlap query as a locking read; insert in the same transaction.

**Open-ended and overdue blocks.** `to_datetime` may be empty (no known end). A row has `is_out`, set at handover
and cleared at return. An existing row conflicts with a requested period when all of these hold:

```
other.from < new.to   (always true when new.to is empty)
and (other.to is empty  or  other.to > new.from  or  (other.is_out and other.to <= now))
and (other.hold_expires_at is empty  or  other.hold_expires_at > now)
```

So an overdue vehicle takes no new booking until it is returned or the contract is extended. Existing later
bookings stay and are flagged. All three conditions are part of the one locking query. The row being changed is
excluded.

**Rejected.** Checking each source DocType separately (several places to get wrong). A plain check after a row lock
(reproduced double booking). Time-slot rows with a unique key (coarse time steps, many rows for long rentals).

**Consequences.** Bookings within one category are serialised, which is acceptable at rental volumes. Tests need two
real database connections.

**Category bookings (changed in Phase 3).** A booking without a vehicle is given a specific free one at once, which the
agent may swap before handover. There are then no unassigned bookings and no capacity arithmetic: the single rule is no
overlap per vehicle and driver. The cost: a request can be refused although moving other bookings around would fit it.

**Contracts (added in Phase 4).** A contract's booking replaces its reservation's rows in the same locked step. The
rows carry `is_out` from handover, so an extension keeps it; for a vehicle that is out, the overlap check starts now.
Return (`check_in`) ends the rows, taking the same locks in the same order: Category, then Vehicle.
