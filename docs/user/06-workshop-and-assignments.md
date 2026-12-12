# 6. Workshop and company vehicles

## Maintenance and inspections

A **Vehicle Maintenance** job (Draft, Scheduled, In Progress, Completed, Cancelled) blocks its vehicle like a booking.
Buttons: **Start Work**, **Complete**, **Change End**. A job is refused while the vehicle is booked, and the message
names the booking; move or end that booking first, or set the vehicle Out of Service. Nothing is moved automatically.

![Maintenance](images/22-maintenance.png)

**Service plans** make a service fall due by months or kilometres, whichever comes first. **Vehicle Service Due** lists
what is due soon; the Fleet Manager and Maintenance Manager are also notified once for each.

![Service due](images/23-service-due.png)

Inspections are of type Handover, Return or Periodic. A periodic inspection has no rental.

## Fuel and operating costs

**Fleet Fuel Entry** records litres, odometer and date for a vehicle. A driver records fuel only for a vehicle they
have at that moment and sees only their own entries. Money is not stored in fuel or maintenance records: costs are
ERPNext Purchase Invoices and Journal Entry expense rows that name the vehicle, shown in **Vehicle Operating Costs**.

![Fuel](images/24-fuel.png)

## Corporate fleet assignments

A **Fleet Assignment** lends a fleet vehicle to an employee or a department for a purpose. It shares the rental
calendar, so a rental and an assignment never overlap. Statuses: Draft, Reserved, Out, Returned, Cancelled. Buttons:
**Check Out** (needs a vehicle in service with valid registration and insurance, and the odometer), **Check In**
(distance is recorded) and **Change Return Date**. No customer invoice is ever produced.

![Assignment](images/25-assignment.png)

A user who is only a Fleet Driver sees their own assignments, booked times and documents.
