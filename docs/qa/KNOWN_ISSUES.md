# Known issues

- Driver and Customer documents are visible to fleet staff of every company, as ERPNext shares those records.
- Reminders are in-app notifications; emails follow each user's notification settings.
- Fleet Status is typed by hand; booked periods show in Vehicle Availability, not on the vehicle.
- A booking can be refused although rearranging other bookings would make room (ADR-0002).
- On MariaDB 11.8, two simultaneous category bookings may ask the second user to try again even though another
  vehicle is free. Not yet covered by a test.
- Category deposit and excess km rate are in one currency; contracts in another are refused for that category.
- Fuel differences are only pointed out at return; a rental manager enters the charge.
- No renewal action: extend the contract, or make a new one.
- A late vehicle does not mark later bookings; the next handover is refused until it is back, and the contract list
  shows it as Overdue.
- Deposits are handled only for rentals in the company currency.
- Choose the rental on an invoice or journal entry before saving it first; it cannot be added or changed afterwards.
- A rental is invoiced when someone presses the button; there is no automatic or periodic billing.
- The rent is one invoice line for the whole period; extensions after invoicing are billed as a further rental line.
- A credit note lets the same amount be invoiced again; reduce the contract with an Adjustment if it should not be.
- Contracts and inspections have no print formats yet (Phase 8).
- Assignments have no usage report beyond the list and Report Builder (Phase 8).
- A Maintenance Manager picks a Workshop only with a role that can read Suppliers, such as Purchase User.
- Only users with accounting roles can open Vehicle Operating Costs or link a fuel entry to its invoice.
- The cost report has net amounts, so a tax that cannot be reclaimed is not included. HRMS Expense Claims are not
  included.
- A Purchase Invoice names one vehicle; split a bill for several through a Journal Entry. A fuel entry's invoice link
  adds no cost by itself.
- A driver's change history of their own fuel entry can show the number of the linked invoice.
- Maintenance Managers cannot edit service plans, which are on Vehicle.
- A fuel entry with a mistyped high odometer moves the vehicle's reading; a Fleet Manager deletes it to take it back.
- A Fleet Manager without ERPNext's Employee role cannot pick a Department.
- Drivers cannot open their chauffeured contracts or draft inspections; they see only the booked times.
- Rental agents cannot record an earlier handover or return time; a rental manager can.
- The availability report needs a company; it is prefilled only when the user has a default company.
- Expired holds are closed by the hourly scheduler. They stop blocking at once, even if the scheduler is off.
- The concurrency tests leave a test company on the site: run tests only on disposable sites.
- Uninstalling deletes the app's records (Frappe asks first and backs up by default).

Test cases and permission results are added by the phase that creates the feature.
- A user whose only role is System Manager cannot open money reports or the finance figures: ERPNext grants those to
  accounting roles.
- With several companies and one site-wide letter head, set a Default Letter Head on each company.
- Profitability counts only costs posted against a vehicle.
- Demo invoices and payments use the site's ordinary numbering series. Remove the demo data before the first real
  invoice; the real numbers then start after the demo ones.
- A support request is sent once; there is no queue or history. The attached file stays in the user's private files.
- Onboarding progress is shared by the whole site, as in Frappe: steps already done by anyone show as done.
- The demo removal preview performs the removal and rolls it back, in the web request: about a minute on the test
  site. On a slow server it can pass the web timeout; the removal itself is unaffected.
- A Fleet Manager without access to Company sees an error when a report link names the company. Without
  one, the report covers every company the user can see.
- The demo company gets an address only on a site that has a default Address Template (the setup wizard makes one).
