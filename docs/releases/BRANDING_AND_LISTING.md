# Branding and listing

Identity and listing text supplied by the owner on 2026-12-09, with every capability checked against the code on
`phase-12-branding`. **Nothing is submitted or published.** Brand rules come from the Vormela Core brand book
(Malachite palette, Manrope, British English).

## Identity

| Item | Value |
|---|---|
| Product | Vormela Fleet |
| Publisher | Vormela Core |
| Category | Vehicle Rental & Fleet Management |
| Tagline | Every Vehicle. Every Rental. One Connected Fleet. |
| Descriptor | Vehicle Rental & Fleet Management for ERPNext |
| Brand statement | A connected vehicle operations platform for rental businesses and corporate fleets. |
| Attribution line | A product by Vormela Core. |
| Slug, package | `vormela_fleet` (repository name is the owner's choice: `vormela-fleet` was suggested) |
| Routes | `/products/vormela-fleet`, `/docs/vormela-fleet` (not created; the owner owns the website) |

In-app attribution: "Vormela Fleet. Developed by Vormela Core. © 2026 Vormela Core." The MIT licence (`license.txt`)
governs; it wins over any wider wording. The year is the first release year, so extend it only when a later release ships.
Vormela Core branding stays out of customer documents: print formats use the customer's Company logo.

## Logo and icons (`vormela_fleet/public/images`)

The mark is the V and F shape from the logo the owner chose, traced to vector from the supplied image (about 0.25 px
at source size) and recoloured in the Vormela palette. The supplied colours (navy, electric blue), tagline,
descriptive lines and gradient app icon are not used: the brand allows no gradients or effects. The wordmark is Manrope,
drawn as outlines so no font loads.

| File | Use |
|---|---|
| `vormela-fleet-icon.svg` | Night rounded square, mist mark, jade facet. Apps screen (`app_logo_url`) and desktop icon |
| `vormela-fleet-mark.svg`, `-mark-on-dark.svg` | Mark alone for light and dark backgrounds |
| `vormela-fleet-lockup.svg`, `-lockup-on-dark.svg` | Name with "A product by Vormela Core" below, for the README, documentation and website |
| `marketplace-logo.png` | 512 x 512, square, no text, mark inside the circle the Marketplace crops to |
| `favicon.ico`, `apple-touch-icon.png` | Documentation and website. **Not set in the app**: see below |

Colours: mist `#EEF3EC` or ink `#0B1A14` for the body, jade `#34C489` or `#1A8A5C` for the facet, night `#07110D`
for the icon ground. These are the brand's logo colours, not new ones.

The app does not set a favicon: ERPNext's `website_context` would replace the favicon of every app on the site, and a
Marketplace app should not change a customer's site-wide identity. Use `favicon.ico` on the documentation and website.

Still to make (final branding stage): screenshots with the new logo in the apps screen, a banner if the publisher form
asks for one, the demo video, website and documentation graphics.

## Listing

**Title:** Vormela Fleet

**Summary** (one sentence, 40 to 80 characters, does not repeat the name):
Rent out vehicles and run your own fleet inside ERPNext.

**Long description** (no install steps, no screenshots in it):

> Vormela Fleet brings vehicle rentals and fleet operations into your ERPNext, so one system holds your vehicles,
> your bookings and your accounts.
>
> **For vehicle rental businesses.** Take a booking from enquiry to confirmed reservation, give it a vehicle, and
> turn it into a rental contract. Record the handover and the return with condition, mileage and fuel, note damage,
> add extra charges, and extend a rental. Vehicles and drivers cannot be booked twice for the same period.
>
> **For corporate fleets.** Keep owned, leased and third-party vehicles in one register, assign them to employees or
> departments, record fuel, servicing and repairs, and see which documents are about to expire.
>
> **What it covers**
> - Vehicles and categories, with documents and expiry reminders
> - Reservations, availability and rental contracts with fixed prices and deposits
> - Handover and return inspections, damage records and additional charges
> - Drivers: licence details, self-drive and chauffeur rentals, assignments
> - Maintenance, service plans and fuel
> - Sales Invoices, deposits and refunds through standard ERPNext accounting
> - 11 reports, 2 dashboards, 4 print formats, onboarding checklists and removable example data
>
> **Built on Frappe and ERPNext.** It reuses standard ERPNext records (Vehicle, Driver, Customer, Item Price, Sales
> Invoice) instead of copying them, and works only through hooks.
>
> Not included: GPS, telematics, a public booking website and a customer portal.
>
> Needs ERPNext 16.61 or newer on MariaDB. Developed by Vormela Core.

Use "open source" in the repository description only after the owner confirms the MIT licence and the repository is public.

## Website and search text (owner's website)

| Item | Text |
|---|---|
| Page title | Vehicle Rental & Fleet Management for ERPNext \| Vormela Fleet |
| Meta description | Manage vehicle rentals, reservations, fleet operations, maintenance, drivers and rental financial workflows with Vormela Fleet for Frappe and ERPNext. |
| Open Graph title | Vormela Fleet \| Vehicle Rental & Fleet Management |
| Open Graph description | One connected platform for vehicle rentals and fleet operations. Manage vehicles, reservations, contracts, maintenance and financial workflows with ERPNext. |
| Primary keyword | Vehicle Rental Management for ERPNext |
| Secondary | fleet management for ERPNext, vehicle rental software, car rental management system, Frappe fleet management, ERPNext vehicle rental, car rental ERP software, rental reservation management |

Hero eyebrow: VEHICLE RENTAL & FLEET MANAGEMENT. Headline: Every Vehicle. Every Rental. One Connected Fleet.
Supporting lines: Manage your fleet · Organise every rental · Keep your vehicles operational · Understand fleet
performance. Close: "Bring your fleet operations together." Sign-off: "Vormela Fleet. A product by Vormela Core."

Repository description: Vehicle rental and fleet management for Frappe and ERPNext: reservations, rental contracts,
fleet operations, maintenance, drivers and finance. Topics: frappe, erpnext, vehicle-rental, fleet-management,
car-rental, rental-management, vehicle-management, fleet-operations, python.

## Not applied, for the owner

- The proposed UI labels (Fleet Overview, Rental Operations, Fleet Analytics, and so on) differ from the shipped
  workspace, which is already named "Vormela Fleet" with Reservations, Contracts, Inspections, Damage and Assignments.
  Renaming touches workspaces, sidebars, number cards, tests and the manual, so it needs a decision first.
- Documentation structure (Getting Started, User Guide, Administration, Developer Guide, Support): `docs/user` has 11
  chapters today; the developer guide and FAQ do not exist yet.
- "A product by Vormela Core" follows the owner's wording. The brand book's form is "Name — a Vormela Core product".
