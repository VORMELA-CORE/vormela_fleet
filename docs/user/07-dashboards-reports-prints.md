# 7. Dashboards, reports and prints

## Dashboards

The **Vormela Fleet** home page shows numbers for the day: Rentals Out Now, Due Back Today, Overdue Returns,
Reservations to Confirm, Vehicles in Maintenance and Open Damage, with charts of reservations and vehicles by status.
Each number opens the matching list.

![Agent home page](images/33-agent-dashboard.png)

**Fleet Finance** (accounting roles) shows Rental Revenue This Month, Unpaid Rental Invoices and revenue by month, with
links to the money reports.

![Finance](images/03-finance-dashboard.png)

Numbers follow your Default Company and the records you may see.

## Reports

All reports open from the left menu, filter by company and respect each user's rights.

| Report | Answers |
|---|---|
| Fleet Register | Every vehicle, its category, location and document expiry |
| Vehicle Availability | Which vehicles are free for a period, and what books the others |
| Rental Activity | Open reservations and contracts with start, due back and hours late |
| Vehicle Utilization | How long each vehicle was rented, used internally or in the workshop (actual times) |
| Vehicle Service Due | Services due within a number of days or km |
| Fleet Document Expiry | Papers that have expired or soon will |
| Driver Assignments | Who has which company vehicle |
| Rental Billing | Per contract: total, invoiced, still to invoice, unpaid and the deposit received, refunded, applied and held |
| Rental Revenue | Net rental invoices by period, credit notes included |
| Vehicle Profitability | Revenue less operating cost per vehicle |
| Vehicle Operating Costs | Purchase invoices and expense entries that name the vehicle |

![Rental activity](images/26-rental-activity.png)
![Utilization](images/27-utilization.png)
![Revenue](images/28-revenue.png)
![Profitability](images/30-profitability.png)
![Document expiry](images/31-document-expiry.png)

The money reports (billing, revenue, profitability, costs) need accounting rights, because they read ERPNext's invoices
and ledger.

## Print formats

| Print format | On | Use |
|---|---|---|
| Rental Agreement | Rental Contract | The paper the customer signs: vehicle, dates, drivers, price, deposit, included km |
| Reservation Confirmation | Rental Reservation | Sent to the customer after booking |
| Vehicle Inspection Report | Vehicle Inspection | Condition at handover or return, with signature |
| Maintenance Job Sheet | Vehicle Maintenance | The workshop's work order |

Use **Print** on the form, or **Get PDF** in the print view. Invoices and receipts use ERPNext's standard formats.

![Rental agreement](images/34-rental-agreement-print.png)
