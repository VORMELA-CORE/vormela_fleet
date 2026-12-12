# Business rules

Defaults marked (setting) can be changed in Fleet Settings or Vehicle Category.

## Availability

1. Two allocations of one vehicle or driver never overlap. Intervals are half open; the exact
   condition, including open-ended and overdue blocks, is in ADR-0002.
2. A turnaround time after each rental is part of the blocked period (setting).
3. A draft blocks nothing. A hold blocks until its expiry. Confirmed documents block until released.
4. A vehicle that is out and past its due time takes no new booking until it is returned or
   extended. Existing later bookings are flagged.
5. Maintenance without an end date blocks all later time.
6. A booking by category is given a specific free vehicle at once; the agent may change it.
7. Vehicles out of service, sold, or with expired registration or insurance cannot be handed over. Booking them warns.

## Pricing

8. Rates are ERPNext Item Prices of the category's rental Item (a non-stock item measured in Day) per unit Day,
   Week and Month, customer-specific and dated prices as ERPNext resolves them.
9. A rental day is each started 24 hours after the grace period. The estimate is the cheapest mix of the three rates,
   so six days never cost more than a week.
10. The price is fixed on the contract at confirmation. Later price changes do not alter it.
11. Late, excess km, fuel difference, damage and cleaning are separate charge rows, each editable only by a
    rental manager, with the reason kept.

## Money

12. A deposit is a liability, never revenue, and is never netted against rent without a recorded action.
13. One charge row is invoiced once. Cancelling the invoice makes it billable again.
14. Corrections are credit notes, not edits of submitted invoices.
15. A charge found after closing (fine, toll) is billed on a further invoice linked to the contract.

## Internal use

16. An internal assignment is never a rental contract and produces no customer invoice.

## Vehicles and documents (built in Phase 2)

17. Vehicle rules apply only to vehicles with a category. Others behave as plain ERPNext.
18. A fleet vehicle needs a company. A leased or third-party vehicle needs its lessor or owner.
19. Sold applies only to owned vehicles, Returned to Owner only to the others.
20. Chassis numbers are unique among fleet vehicles. Model year is 1900 to next year.
21. The newest expiry of one document type replaces older ones in reports. "Other" documents never replace each other.
22. Scanned copies must be private files.

## Reservations (built in Phase 3)

23. Enquiry blocks nothing. Held and Confirmed block. Cancelled, No Show and Expired are final.
24. A reservation moves Enquiry to Held or Confirmed, Held to Confirmed or Expired, Confirmed to No Show (only after
    the pickup time). Any open one can be cancelled.
25. A chauffeur must be active, not a customer's own driver, with a licence valid until the return.
26. Registration or insurance expiring before the return warns; it does not block a booking.
27. The estimate changes only when the customer, category, dates or price list change.

## Contracts, handover and return (built in Phase 4)

28. A contract takes over its reservation's booking and marks it Converted. If the contract is cancelled, the
    reservation stays Converted; a new or amended contract can be made for it.
29. Rates, included km, excess km rate and deposit are copied to the contract. They are recalculated only while it is a
    draft and the customer, category, price list or dates change. Category terms must be in the contract's currency.
30. Handover needs a confirmed contract, a vehicle in service, registration and insurance not expired (missing ones
    warn), and either a chauffeur or a renter's driver with a licence number valid until the return.
31. A vehicle cannot be handed over while another rental has it or during another's turnaround.
32. At return the vehicle is free after the turnaround, whether early or late.
33. Extra time is the price of the days used less the price of the days agreed, at the contract's rates. Handing over
    early counts. An early return keeps the agreed price; a rental manager may add a negative Adjustment.
34. Excess km are those over the included km per day for the days used or agreed, whichever is more.
35. Fuel, damage, cleaning and other charges are entered by a rental manager. One damage is charged once.
36. Extending checks availability again and adds the difference in price at the contract's rates.
37. A return inspection can be cancelled while the vehicle is still free; a handover only after its return is cancelled.

## Internal assignments (built in Phase 5)

38. An assignment names an employee or a department, a fleet vehicle and a purpose. It shares the rental calendar:
    one blocks the other. A fleet vehicle stays rentable whenever it is not assigned.
39. Without an end date it blocks all later time. The return date can be changed, checked again for availability.
40. Check-out needs a vehicle in service with unexpired registration and insurance. Check-in records the distance.
41. Cancelling releases the vehicle and takes back the assignment's own odometer reading.
42. A user who is only a Fleet Driver sees their own assignments, booked times (also as chauffeur) and documents.

## Maintenance, fuel and costs (built in Phase 6)

43. Maintenance blocks its vehicle like a booking; without an end date, all later time. A job still in progress keeps
    blocking after its end.
44. Maintenance is refused while the vehicle is booked, naming the booking, also for a breakdown. Move or end the
    booking first, or set the vehicle Out of Service meanwhile. Nothing is moved automatically.
45. A planned service falls due by months or km, whichever comes first, counted from its last completed maintenance
    or, before that, from the date and reading in the plan.
46. A Fleet Manager and a Maintenance Manager are notified once for each due service and for each document expiring
    within 30 days.
47. Costs are ERPNext's: Purchase Invoices and expense rows of Journal Entries that name the vehicle. Returns and
    reversals reduce them. Maintenance and fuel records hold no money.
48. A driver records fuel only for a vehicle they have at that moment, and sees only their own entries.
49. A periodic inspection has no rental. Only users who may see rentals can inspect a handover or return.

## Billing and deposits (built in Phase 7)

50. A confirmed contract is billed with Sales Invoices, drafted for what is not yet billed and saved by the user.
51. All invoices of a contract, drafts included, cannot exceed its total before tax. A cancelled invoice or a credit
    note frees its amount. They carry the contract's company, customer and currency.
52. A charge or price that is already invoiced cannot be removed; cancel or credit the invoice first.
53. Taxes, payments, part payments and balances are ERPNext's own. The app calculates no tax.
54. A deposit is held in the company's Security Deposit Account, up to the agreed amount. It can be refunded or used
    against an invoice of the rental only as far as it was received.
55. Only users with ERPNext rights on Sales Invoice or Journal Entry see the billing actions.

## Reports and prints (built in Phase 8)

56. Revenue is the net total of submitted rental invoices, credit notes included. Tax and deposits are never revenue.
57. Utilisation counts actual time out and back, up to now. A return is overdue once its due time has passed; the
    grace period only affects charging.
58. Money reports need accounting rights. Every report keeps to the companies the user may see.
59. Prints use the letter head chosen when printing, else the Company's default, else the site's default, else the
    Company's own logo and details.

## Demo data, onboarding and support (built in Phase 9)

60. Demo data is optional, installed once by a System Manager into a company of its own. Invoices and payments are
    included only on a site that has no accounting entries yet.
61. Removal deletes only what the demo created, after a preview. It removes nothing while a demo transaction was
    changed or something was added to the demo company. A master that real records use, or that was changed, is kept.
62. The app cannot be uninstalled while demo transactions exist.
63. Each role sees its own getting-started checklist.
64. A support request carries what the user typed, the Frappe, ERPNext and app versions, and, only if ticked, the
    installed apps. It is sent to the https address in Fleet Settings; with no address nothing is sent. Attachments
    are pictures or PDFs the user uploaded, up to 5 MB.
