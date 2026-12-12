# 4. Rentals: contract, handover, return

## Rental contracts

Press **Create Contract** on a confirmed reservation, or create a **Rental Contract** directly. The contract copies
the rates, included km, extra-km rate and deposit from the category and fixes the price when it is **Submitted**.
Later price changes do not alter it. Add the renter's drivers (and a chauffeur if the rental comes with one).

Statuses: **Draft**, **Confirmed** (submitted, vehicle not yet out), **Active** (out), **Returned**, **Cancelled**.

![Confirmed contract](images/15-contract-confirmed.png)

## Vehicle handover

On a Confirmed contract press **Hand Over**. A **Vehicle Inspection** of type Handover opens: record the odometer, fuel
level (Empty to Full), the checklist items and notes, take the customer's signature, then submit it. The contract becomes **Active** and the vehicle
is out.

Handover is refused when the vehicle is not in service, its registration or insurance has expired, another rental has
it, or there is no valid driver.

![A return inspection](images/17-handover-inspection.png)

## Vehicle return

On an Active contract press **Return Vehicle**: a Return inspection with odometer and fuel. The vehicle is free again
after the turnaround, early or late. At return the contract shows:

- **Extra time**: the price of the days used less the days agreed, at the contract's rates (an early return keeps the
  agreed price; a manager may add a negative Adjustment).
- **Excess km** above the included km for the days used or agreed.
- Charge rows a rental manager adds for fuel, damage, cleaning and other items. **Record Damage** on an inspection
  opens a Vehicle Damage record (Open, Charged, Repaired, Written Off); one damage is charged once.

![Returned](images/18-contract-returned.png)

An overdue rental is flagged on the home page and in Rental Activity; no new booking is accepted for that vehicle.

![Overdue](images/16b-contract-overdue.png)

## Extensions and cancellations

**Extend** asks for a new due-back time, checks availability again and adds the price difference at the contract's
rates. It needs the right to submit.

![Extend](images/19-extend-dialog.png)

A contract is cancelled with **Cancel**. Its reservation stays Converted; make a new contract for it. A return
inspection can be cancelled while the vehicle is still free; a handover only after its return is cancelled. A
reservation is cancelled with **Cancel Reservation**.
