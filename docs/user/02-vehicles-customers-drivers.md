# 2. Vehicles, customers and drivers

## Vehicle set-up

**Vehicle Category** groups vehicles that rent at the same price (for example SUV (IFAR)). It holds the rental item
(whose Day, Week and Month prices are the rates), turnaround minutes, security deposit, included km per day and the
rate per extra km.

![Vehicle category](images/06-vehicle-category.png)

A **Vehicle** is ERPNext's Vehicle with fleet fields: category, company, location, ownership (owned, leased or
third-party), chassis number and status (In Service, Out of Service, Sold, Returned to Owner). Rules to know:

- A fleet vehicle needs a company and a category. A leased or third-party vehicle needs its lessor or owner.
- Chassis numbers are unique. Sold applies to owned vehicles only.
- A vehicle that is out of service, sold, or has an expired registration or insurance cannot be handed over.

![Vehicle](images/07-vehicle.png)

**Fleet Document** records the registration, insurance, road tax, fitness certificate, permit, lease agreement and
similar papers with an expiry date. Attach scans as private files. The newest document of one type counts; older ones
are ignored. Managers are told of documents expiring within 30 days.

![Documents](images/09-vehicle-documents.png)

The **Fleet Register** report lists every vehicle with its category, location and the expiry of its papers.

![Fleet register](images/08-fleet-register.png)

## Customer management

Customers are ERPNext Customers, with their Contacts and Addresses. Create the customer first, then the contact, then
the driver record if the customer will drive. No Vormela-specific fields are needed.

![Customer](images/10-customer.png)

## Driver management

A **Driver** (ERPNext) is either a **chauffeur** employed by you, an employee driver, or the **customer's own driver**
who rents the car. Fill in the licence number and its expiry. A chauffeur must be Active and have a licence valid until
the return. Handover needs either a chauffeur, or a renter's driver with a licence number valid until the return.

![Driver](images/11-driver.png)
