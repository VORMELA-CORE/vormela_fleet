# 9. Example data

A System Manager can fill a site with a believable example business, to learn the product or to try a change.

## Installing

Open **Fleet Settings** and press **Install Demo Data**. It creates the company **Bluewater Car Hire**: four
categories, fourteen vehicles (owned, leased and third-party; petrol, diesel, hybrid and electric) with their papers,
ten customers and their drivers, a chauffeur, five months of rentals with returns, damage and extra charges, current,
overdue and upcoming rentals, reservations, maintenance, assignments and fuel.

Sales and purchase invoices, payments and deposits are created only on a site with no accounting entries yet. On a site
that already trades, the example business is built without any money records, so your books are untouched.

Everything created is listed in **Fleet Demo Record**. Pressing the button again changes nothing.

## Removing

Press **Remove Demo Data**. A preview lists what will go and what will stay, and nothing is deleted until you confirm.

![Removal preview](images/36-removal-preview.png)

What the removal never does:

- It never deletes a record you changed, or one you attached a file, comment or to-do to. These are kept and listed.
- It never deletes a customer, vehicle or category that real data now uses; the contact, driver, documents and prices
  that belong to it stay with it.
- It deletes money records first and all together; if any of them cannot go, none go.

If something is kept, the preview names it and what to do: delete the record that uses it yourself, then remove again.

**Remove the example data before the first real invoice**: example invoices use the same numbering as yours.
Removing the app (`bench uninstall-app`) is refused while example rentals exist.
