# 1. Getting started

## Product overview

Vormela Fleet runs on ERPNext. It handles the whole life of a rented vehicle: price a booking, reserve a vehicle, write
the contract, hand the vehicle over with an inspection, take it back, charge extras, invoice, and keep the deposit
apart from income. The same vehicles can be lent to employees (assignments), serviced (maintenance) and costed.

Invoices, payments, customers, taxes and accounts are ERPNext's own. Vormela Fleet adds the rental parts and never
calculates tax.

![Rental desk](images/01-operations-dashboard.png)

*The Vormela Fleet home page for a rental manager: a checklist, the day's numbers and charts.*

## Installation and initial set-up

Done once by a System Manager on the server (see [Administrators' guide](11-administration.md) for upgrades):

1. `bench get-app` the repository, then `bench --site <site> install-app vormela_fleet`.
2. Complete ERPNext's setup wizard if the site is new. This creates your company, its chart of accounts and currency.
3. Open **Vormela Fleet** from the app switcher.

Installing creates the roles, the Day, Week and Month units used for prices, and the Vormela Fleet workspaces. It
changes nothing in existing data.

## First-time administrator checklist

The home page shows a short checklist for each kind of user, and each step opens the right screen. The Fleet
Manager's **Fleet Setup** has five steps: add a vehicle category, add a vehicle, record a vehicle document, add a
driver and see the Fleet Register. The others are **Rental Desk** (rental agents), **Fleet Billing** (accounts) and
**Fleet Workshop** (maintenance).

![Setup checklist](images/02-setup-checklist.png)

Before the first rental, also:

1. Check the company's **Security Deposit Account** (below).
2. Add locations (pickup and return places).
3. Create users and give them the Vormela roles ([chapter 8](08-roles-and-permissions.md)).
4. Review **Fleet Settings**.

The checklist belongs to the site, not to a user: a step done by one person shows as done for all.

## Company configuration

Open **Company** and the **Accounts** tab. **Security Deposit Account** must be a liability account of that company;
deposits are booked there and never counted as income. An Accounts Manager sets it (the Fleet Billing step
"Choose the Deposit Account" opens the company).

![Deposit account](images/04-company-deposit-account.png)

**Fleet Settings** (open to the Fleet Manager, Fleet Rental Manager and accounting roles; changed by the System Manager) holds:

| Setting | Meaning |
|---|---|
| Reservation Hold (Hours) | How long an unconfirmed reservation keeps its vehicle (default 24) |
| Return Grace Period (Minutes) | A return this late is not charged (default 60) |
| Charge Item | Invoice item for damage, fuel, cleaning and other charges. Empty means the rental item |
| Support Address and Token | Where help requests are sent ([chapter 10](10-help.md)). Empty turns sending off |

![Fleet settings](images/05-fleet-settings.png)
