# Privacy

Effective 12 December 2026. This covers the Vormela Fleet app. The Vormela Core website has its own
[privacy policy](https://vormelacore.com/privacy).

## Your data stays on your site

Vormela Fleet runs inside your own Frappe and ERPNext site. Vehicles, customers, drivers, contracts, inspections,
invoices and every other record are stored in your site's database, under your control. Vormela Core does not host
your data, cannot read it, and receives none of it.

The app has no analytics, no tracking and no telemetry, and it does not contact any server of Vormela Core on its own.

## The one thing that can be sent: a support request

A user can open **Help > Vormela Fleet Support** and send a request. This happens only when that person presses
send, and only if a System Manager has set a **Support Address** in **Fleet Settings**. With the field empty,
nothing can be sent.

A request contains what the person typed (the kind of request, title, description and the optional detail fields),
the versions of Frappe, ERPNext and Vormela Fleet, and, only if ticked, the versions of all apps installed on the
site. A picture or PDF can be attached; no other file type is accepted. The request goes to the address you set,
over HTTPS, with the access token you set if any.

If the address is the Vormela Core support address, we use the request only to answer it, keep it for as long as
the conversation or the fix needs it, and delete it on request. Do not put customer records, passwords or payment
details in a request. Contact: support@vormelacore.com.

## Your customers' data

You are the controller of the personal data of your own customers and drivers that you enter into the app
(for example names, phone numbers, driving licence details and addresses). Vormela Core is not a processor of that
data. Protect it as you would any ERPNext data: use roles, User Permissions and backups, and delete it when you no
longer need it. [People and rights](docs/user/08-roles-and-permissions.md) explains the access the app gives.

## Changes

Changes are made in this file and dated above. Questions: support@vormelacore.com.
