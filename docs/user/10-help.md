# 10. Help

## Troubleshooting

| You see | Why | What to do |
|---|---|---|
| "Vehicle … is already booked for this period by …" | Another reservation, contract, assignment, maintenance or the turnaround after a return overlaps | Open **Vehicle Availability** for the dates and choose another vehicle or move the other booking |
| Handover refused | Vehicle not In Service, registration or insurance expired, or no valid driver | Record the renewed document, or set the right status; check the driver's licence date |
| Maintenance refused | The vehicle is booked | Move or end the named booking, or set the vehicle Out of Service first |
| No **Billing** menu on a contract | Your user has no right on Sales Invoice or Journal Entry | Ask for an accounting role |
| "Security Deposit Account" error when receiving a deposit | The company has none, or it is not a liability account | An Accounts Manager sets it on the Company |
| Invoice refused: exceeds the contract total | Invoices of the contract (drafts too) would pass its total before tax | Cancel the draft or credit note it, or change the contract |
| Charge cannot be removed | Already invoiced | Cancel or credit the invoice first |
| Report is empty | Filters or your company restriction | Clear the filters; check your Default Company |
| Support dialog says it is not set up | No Support Address in Fleet Settings | An administrator sets it, or contact your administrator directly |

## FAQ

**Does it calculate tax?** No. ERPNext does, on the invoice.

**Is the deposit income?** Never. It is a liability until refunded or applied.

**Can two bookings overlap?** Not for one vehicle or driver. The system refuses it.

**Why is a vehicle "Booked" when it looks idle?** Look at the Booking column of Vehicle Availability: it could be the
turnaround after a return, or maintenance without an end date.

**Can I change a price after the contract is submitted?** No. Cancel and make a new contract, or add a charge row or an
Adjustment.

**Can an early return give money back?** The agreed price stays; a rental manager may add a negative Adjustment.

**Can I use it for cars I do not own?** Yes: mark them leased or third-party and name the lessor or owner.

**Does it work with HR?** Yes. If the HRMS app is installed, ERPNext's Employee and Driver are used for assignments.

## Support and bug reporting

Press **Vormela Fleet Support** in the help menu. Choose what it is about (Problem, Customization Request, Question,
Technical Support, Documentation Feedback or Feature Suggestion), write a title and description and, for a problem, the
steps, what you expected and what happened. You may attach one picture or PDF (5 MB at most) and tick whether to send
the list of installed apps and their versions.

![Support dialog](images/35-support-dialog.png)

The request goes only to the **Support Address** an administrator has set in Fleet Settings. While it is empty,
nothing can be sent and the dialog says so. Nothing else, such as records, is sent. There is no ticket history in the
app: keep the reply you receive. A user may send ten requests an hour.
