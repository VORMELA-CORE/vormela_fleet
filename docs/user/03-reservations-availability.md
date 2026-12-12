# 3. Reservations and availability

## Reservation workflow

A **Rental Reservation** records a booking before the contract. Pick the customer, category, dates and, if wanted, a
vehicle or chauffeur; the estimated price follows the category's rates and the price list. The cheapest mix of Day,
Week and Month rates is used, so six days never cost more than one week.

![Reservations](images/12-reservations.png)

Statuses: **Enquiry** (blocks nothing), **Held** (blocks until its expiry), **Confirmed** (blocks), **Cancelled**,
**No Show**, **Expired** and **Converted** (a contract was made).

Buttons on the form: **Hold**, **Confirm**, **No Show** (only after pickup time), **Create Contract**, **Cancel
Reservation** and **Quotation** (makes an ERPNext Quotation from the stored reservation).

![Reservation](images/13-reservation.png)

If you give only a category, a free vehicle is assigned at once; the agent can change it. Registration or insurance
expiring before the return gives a warning, not a block.

## Vehicle availability

**Vehicle Availability** shows, for a company and a period, whether each vehicle is *Available* or *Booked*, and which
document books it.

![Availability](images/14-availability.png)

What blocks a vehicle: a Held or Confirmed reservation, a confirmed or active contract, an internal assignment, and
maintenance. Time after a return (the category's turnaround) is blocked too. A vehicle that is out and past its due
time takes no new booking until it is returned or extended. Maintenance without an end date blocks all later time.
