"""Optional example data in a company of its own. Every record is listed, so that it alone can be removed."""

import hashlib
from collections import Counter, defaultdict
from contextlib import contextmanager

import frappe
from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
from erpnext.accounts.utils import get_fiscal_year
from frappe import _
from frappe.utils import add_days, add_months, cint, get_datetime, getdate, now_datetime, nowdate, strip_html

from vormela_fleet import availability
from vormela_fleet.billing import make_sales_invoice
from vormela_fleet.deposits import make_deposit_entry

COMPANY = "Bluewater Car Hire"
# Business activity. Use of any of these means the example data is in use, so nothing is removed.
TRANSACTIONS = (
	"Rental Reservation",
	"Rental Contract",
	"Vehicle Inspection",
	"Vehicle Damage",
	"Vehicle Maintenance",
	"Fleet Assignment",
	"Fleet Fuel Entry",
	"Sales Invoice",
	"Purchase Invoice",
	"Payment Entry",
	"Journal Entry",
)
LEDGERS = ("GL Entry", "Payment Ledger Entry", "Advance Payment Ledger Entry")

# Named the way rental firms do, after their ACRISS code, so they do not clash with a site's own categories.
CATEGORIES = {
	# name: daily, weekly, monthly, deposit, km per day, rate per extra km
	"Economy (ECMR)": (32, 189, 690, 200, 250, 0.18),
	"Compact (CDMR)": (41, 245, 890, 250, 250, 0.2),
	"SUV (IFAR)": (68, 410, 1490, 350, 200, 0.3),
	"Executive (PDAR)": (105, 630, 2290, 500, 150, 0.45),
}
CATEGORY_TEXT = {
	"Economy (ECMR)": "Small five-door cars for city trips. Four seats, two small bags.",
	"Compact (CDMR)": "Family hatchbacks and estates. Five seats, two large bags.",
	"SUV (IFAR)": "Intermediate SUVs, automatic. Five seats, three large bags.",
	"Executive (PDAR)": "Premium saloons for business travel, automatic. Chauffeur on request.",
}
VEHICLES = (
	# plate, make, model, category, ownership, odometer, fuel, model year
	("LK23 XRT", "Toyota", "Yaris Hybrid", "Economy (ECMR)", "Company Owned", 18240, "Hybrid", 2023),
	("LK72 HDF", "Kia", "Picanto", "Economy (ECMR)", "Company Owned", 25410, "Petrol", 2022),
	("MA23 PZO", "Hyundai", "i20", "Economy (ECMR)", "Leased", 9125, "Petrol", 2023),
	("YD73 KLN", "Vauxhall", "Corsa", "Economy (ECMR)", "Company Owned", 14980, "Petrol", 2023),
	("LD23 WMV", "Volkswagen", "Golf", "Compact (CDMR)", "Company Owned", 21365, "Petrol", 2023),
	("LN73 BTU", "Ford", "Focus", "Compact (CDMR)", "Leased", 17720, "Diesel", 2023),
	("BK72 RSO", "Skoda", "Octavia Estate", "Compact (CDMR)", "Company Owned", 33850, "Diesel", 2022),
	("LT23 FGA", "Toyota", "RAV4 Hybrid", "SUV (IFAR)", "Company Owned", 31045, "Hybrid", 2023),
	("LR72 OXE", "Hyundai", "Tucson", "SUV (IFAR)", "Leased", 28760, "Hybrid", 2022),
	("WN73 CJY", "Kia", "Sportage", "SUV (IFAR)", "Third Party", 40310, "Diesel", 2023),
	("LS24 DHM", "Nissan", "Qashqai", "SUV (IFAR)", "Company Owned", 8930, "Petrol", 2024),
	("LF23 MVZ", "Mercedes-Benz", "E 220 d", "Executive (PDAR)", "Company Owned", 26600, "Diesel", 2023),
	("LG73 NPK", "BMW", "520i", "Executive (PDAR)", "Company Owned", 22055, "Petrol", 2023),
	("LB24 TEV", "Tesla", "Model 3", "Executive (PDAR)", "Leased", 11480, "Electric", 2024),
)
PURCHASES = {
	# plate: colour, price paid
	"LK23 XRT": ("Silver", 19850),
	"LK72 HDF": ("White", 13400),
	"MA23 PZO": ("Blue", 18200),
	"YD73 KLN": ("Grey", 17650),
	"LD23 WMV": ("Black", 26900),
	"LN73 BTU": ("White", 24300),
	"BK72 RSO": ("Grey", 27450),
	"LT23 FGA": ("Silver", 36800),
	"LR72 OXE": ("Blue", 33950),
	"WN73 CJY": ("White", 31200),
	"LS24 DHM": ("Grey", 29750),
	"LF23 MVZ": ("Black", 47900),
	"LG73 NPK": ("Blue", 45600),
	"LB24 TEV": ("White", 41990),
}
# The maker's world manufacturer identifier, the first three characters of a VIN.
MAKERS = {
	"Toyota": "SB1",
	"Kia": "U5Y",
	"Hyundai": "TMA",
	"Vauxhall": "W0V",
	"Volkswagen": "WVW",
	"Ford": "WF0",
	"Skoda": "TMB",
	"Nissan": "SJN",
	"Mercedes-Benz": "W1K",
	"BMW": "WBA",
	"Tesla": "LRW",
}
OWNERS = {"Leased": "Northbridge Leasing", "Third Party": "Harbourline Vehicle Partners"}
CUSTOMERS = (
	# name, type, the person who drives for a company
	("Amelia Hart", "Individual", None),
	("Daniel Mensah", "Individual", None),
	("Sofia Marino", "Individual", None),
	("Oliver Bennett", "Individual", None),
	("Hannah Kowalski", "Individual", None),
	("Rahul Desai", "Individual", None),
	("Northgate Consulting", "Company", "Priya Raman"),
	("Cedar Events", "Company", "Lucas Weber"),
	("Thameside Engineering", "Company", "Mark Ellison"),
	("Harbour Lights Productions", "Company", "Chloe Adebayo"),
)
PAST_RENTALS = (
	# plate, customer, days ago, rental days, km driven
	("LK23 XRT", "Amelia Hart", 138, 3, 410),
	("LT23 FGA", "Northgate Consulting", 131, 7, 1850),
	("LF23 MVZ", "Cedar Events", 124, 2, 260),
	("LD23 WMV", "Oliver Bennett", 118, 5, 690),
	("LK72 HDF", "Daniel Mensah", 109, 4, 520),
	("WN73 CJY", "Thameside Engineering", 101, 14, 2380),
	("LG73 NPK", "Harbour Lights Productions", 94, 3, 310),
	("LR72 OXE", "Sofia Marino", 86, 6, 940),
	("BK72 RSO", "Hannah Kowalski", 79, 10, 1620),
	("LB24 TEV", "Northgate Consulting", 71, 4, 780),
	("YD73 KLN", "Rahul Desai", 64, 2, 180),
	("LT23 FGA", "Cedar Events", 57, 3, 450),
	("LN73 BTU", "Oliver Bennett", 50, 7, 1130),
	("LS24 DHM", "Thameside Engineering", 43, 7, 1410),
	("LK23 XRT", "Hannah Kowalski", 36, 5, 640),
	("LF23 MVZ", "Northgate Consulting", 29, 2, 230),
	("LD23 WMV", "Amelia Hart", 23, 3, 390),
	("LR72 OXE", "Harbour Lights Productions", 17, 4, 560),
	("LG73 NPK", "Daniel Mensah", 12, 2, 210),
	("BK72 RSO", "Sofia Marino", 8, 3, 350),
)
RETURN_FUEL = ("Full", "3/4", "Full", "7/8", "1/2", "Full", "5/8")
# What came back with a rental: damage found on return and the extra charged for it.
RETURN_FINDINGS = {
	("LT23 FGA", 131): (
		"Scratch along the rear left door",
		120,
		("Cleaning", 25, "Interior valet: sand and pet hair"),
	),
	("LN73 BTU", 50): (
		"Stone chip on the windscreen, driver's side",
		85,
		("Fuel", 38, "Returned with a quarter tank"),
	),
}


def mobile(index):
	# Ofcom keeps 07700 900000 to 900999 for fiction: these numbers reach no one.
	return f"+44 7700 900{100 + index * 37:03d}"


def registered_on(plate: str, index: int) -> str:
	"""A UK plate's two digits give its half year: 23 is March 2023, 73 is September 2023."""
	age = int(plate[2:4])
	year, month = (2000 + age, 3) if age < 50 else (1950 + age, 9)
	return f"{year}-{month:02d}-{index + 1:02d}"


def licence_number(name: str, index: int) -> str:
	"""Laid out like a UK driving licence: surname, birth date digits, initials, check letters."""
	first, _space, last = name.partition(" ")
	born = 1968 + index * 3
	return (
		f"{last.upper()[:5]:9<5}{born % 100 // 10}{index % 12 + 1:02d}{index * 7 % 28 + 1:02d}{born % 10}"
		f"{first[0]}{last[0]}9{chr(65 + index * 5 % 26)}{chr(65 + index * 11 % 26)}"
	)


@frappe.whitelist(methods=["POST"])
def install() -> str:
	frappe.only_for("System Manager")
	if frappe.db.count("Fleet Demo Record"):
		return _("Demo data is already installed.")
	if frappe.db.exists("Company", COMPANY):
		frappe.throw(_("A company named {0} already exists.").format(COMPANY))
	with as_administrator():
		with_accounting = not has_accounting()
		DemoData(with_accounting).build()
		# The warnings a user would get while entering these by hand.
		frappe.clear_messages()
	for row in tracked():
		modified = frappe.db.get_value(row.reference_doctype, row.reference_name, "modified")
		# This also dates the row: what is added to the record later is the user's.
		frappe.db.set_value("Fleet Demo Record", row.name, "stamp", modified)
	if with_accounting:
		return _("Demo data is installed in company {0}.").format(COMPANY)
	return _(
		"Demo data is installed in company {0}, without invoices and payments: this site already has"
		" accounting entries, and examples would leave gaps in their numbering."
	).format(COMPANY)


def has_accounting() -> bool:
	# Ledger rows outlive deleted vouchers. A demo voucher reusing such a number would reverse them on cancel.
	doctypes = (*LEDGERS, "Sales Invoice", "Purchase Invoice", "Journal Entry", "Payment Entry")
	return any(frappe.db.exists(doctype, {}) for doctype in doctypes)


def is_installed() -> bool:
	return bool(frappe.db.count("Fleet Demo Record"))


def has_transactions() -> bool:
	return bool(frappe.db.exists("Fleet Demo Record", {"reference_doctype": ("in", TRANSACTIONS)}))


def tracked() -> list:
	"""Newest first, which is the order they can be removed in."""
	return frappe.get_all(
		"Fleet Demo Record",
		fields=["name", "reference_doctype", "reference_name", "stamp", "modified as installed_at"],
		order_by="name desc",
	)


@contextmanager
def as_administrator():
	# The records span modules a System Manager need not hold roles for.
	user, sid, data = frappe.session.user, frappe.session.sid, frappe.session.data
	frappe.set_user("Administrator")  # nosemgrep
	try:
		yield
	finally:
		frappe.set_user(user)  # nosemgrep
		frappe.session.sid, frappe.session.data = sid, data


class DemoData:
	def __init__(self, with_accounting: bool):
		self.with_accounting = with_accounting
		# Bookings start on the hour, as a rental desk takes them.
		self.now = now_datetime().replace(minute=0, second=0, microsecond=0)
		self.currency = frappe.db.get_single_value("Global Defaults", "default_currency") or "USD"
		# Postings must stay inside the open fiscal year.
		self.history = (getdate() - getdate(get_fiscal_year(nowdate())[1])).days
		self.odometers = {row[0]: row[5] for row in VEHICLES}

	def build(self):
		self.add_company()
		self.add_masters()
		self.add_vehicles()
		self.add_people()
		for index, rental in enumerate(PAST_RENTALS):
			self.add_past_rental(index, *rental)
		self.add_current_rentals()
		self.add_reservations()
		self.add_workshop()
		self.add_assignments()
		self.add_fuel()

	def add(self, doctype: str, **values):
		return self.track(frappe.get_doc({"doctype": doctype, **values}).insert())

	def track(self, doc):
		frappe.get_doc(
			{"doctype": "Fleet Demo Record", "reference_doctype": doc.doctype, "reference_name": doc.name}
		).insert()
		return doc

	def submit(self, doctype: str, **values):
		return self.add(doctype, **values).submit()

	def add_company(self):
		country = frappe.db.get_single_value("System Settings", "country") or "United States"
		# Ofcom keeps 020 7946 0000 to 0999 for fiction, as with mobile().
		company = self.add(
			"Company",
			company_name=COMPANY,
			abbr="BCH",
			default_currency=self.currency,
			country=country,
			phone_no="+44 20 7946 0412",
		)
		# An address needs the default Address Template, which the setup wizard creates.
		if frappe.db.exists("Address Template", {"is_default": 1}):
			self.add(
				"Address",
				address_title=COMPANY,
				address_type="Office",
				address_line1="Unit 7, Kestrel Court",
				address_line2="Airport Way",
				city="London",
				pincode="TW6 2GW",
				country=country,
				phone="+44 20 7946 0412",
				is_your_company_address=1,
				links=[{"link_doctype": "Company", "link_name": company.name}],
			)
		parent = frappe.db.get_value(
			"Account", {"company": company.name, "root_type": "Liability", "is_group": 1}
		)
		deposit = frappe.get_doc(
			{
				"doctype": "Account",
				"company": company.name,
				"account_name": "Security Deposits",
				"parent_account": parent,
			}
		).insert()
		company.reload()
		company.vf_deposit_account = deposit.name
		company.save()
		self.cash = frappe.db.get_value(
			"Account", {"company": company.name, "account_type": "Cash", "is_group": 0}
		)

	def add_masters(self):
		self.price_list = self.add(
			"Price List", price_list_name="Bluewater Standard Tariff", currency=self.currency, selling=1
		).name
		root = frappe.db.get_value("Item Group", {"is_group": 1, "parent_item_group": ("is", "not set")})
		group = self.add("Item Group", item_group_name="Bluewater Services", parent_item_group=root).name
		self.locations = [
			self.add("Location", location_name=name).name
			for name in ("Bluewater Airport Desk", "Bluewater City Branch")
		]
		self.workshop = self.add(
			"Supplier", supplier_name="Dockside Motor Works", supplier_type="Company"
		).name
		for owner in OWNERS.values():
			self.add("Supplier", supplier_name=owner, supplier_type="Company")
		self.workshop_item = self.add_item("Bluewater Workshop Labour", group, "Nos")
		self.categories = {}
		for name, (day, week, month, deposit, km, extra) in CATEGORIES.items():
			item = self.add_item(f"{name} Rental", group, "Day")
			for unit, rate in (("Day", day), ("Week", week), ("Month", month)):
				self.add(
					"Item Price", item_code=item, price_list=self.price_list, uom=unit, price_list_rate=rate
				)
			self.categories[name] = self.add(
				"Vehicle Category",
				category_name=name,
				description=CATEGORY_TEXT[name],
				rental_item=item,
				terms_currency=self.currency,
				deposit_amount=deposit,
				included_km_per_day=km,
				excess_km_rate=extra,
			).name

	def add_item(self, name, group, unit):
		units = [{"uom": uom, "conversion_factor": days} for uom, days in (("Week", 7), ("Month", 30))]
		return self.add(
			"Item",
			item_code=name,
			item_name=name,
			item_group=group,
			stock_uom=unit,
			is_stock_item=0,
			uoms=units if unit == "Day" else [],
		).name

	def add_vehicles(self):
		fuel_unit = frappe.db.exists("UOM", "Litre") or frappe.db.get_value("UOM", {})
		for index, (plate, make, model, category, ownership, odometer, fuel, year) in enumerate(VEHICLES):
			documents = [
				# One policy runs out soon, so the expiry report and reminder have something to show.
				(
					"Insurance",
					f"FLT-2210457/{index + 1:02d}",
					add_days(nowdate(), 20 if index == 4 else 200 + index * 10),
				),
				("Registration", f"{40238815172 + index * 91373:011d}", add_months(nowdate(), 30 + index)),
				("Road Tax", f"VED-{plate.replace(' ', '')}", add_months(nowdate(), 1 + index % 11)),
			]
			values = {}
			if owner := OWNERS.get(ownership):
				values = {"vf_owner": owner, "vf_agreement_end": add_months(nowdate(), 10 + index)}
				documents.append(("Lease Agreement", f"NBL-{26031 + index * 17}", values["vf_agreement_end"]))
			service = (
				{"service": "Annual service", "every_months": 12, "every_km": 25000}
				if fuel == "Electric"
				else {"service": "Oil and filter", "every_months": 12, "every_km": 15000}
			)
			service["last_done_on"] = add_days(nowdate(), -40 - index * 23)
			service["last_done_km"] = max(odometer - 1800 - index * 650, 0)
			colour, price = PURCHASES[plate]
			self.add(
				"Vehicle",
				license_plate=plate,
				make=make,
				model=model,
				company=COMPANY,
				color=colour,
				vehicle_value=price,
				acquisition_date=registered_on(plate, index),
				chassis_no=MAKERS[make] + hashlib.sha1(plate.encode()).hexdigest()[:14].upper(),
				vf_category=self.categories[category],
				vf_ownership=ownership,
				vf_home_location=self.locations[index % 2],
				vf_model_year=year,
				last_odometer=odometer,
				fuel_type=fuel,
				uom=fuel_unit,
				vf_service_plan=[service],
				**values,
			)
			for kind, number, expires_on in documents:
				self.add(
					"Fleet Document",
					reference_type="Vehicle",
					reference_name=plate,
					document_type=kind,
					document_number=number,
					expires_on=expires_on,
				)

	def add_people(self):
		self.drivers = {}
		for index, (name, kind, driver) in enumerate(CUSTOMERS):
			customer = self.add("Customer", customer_name=name, customer_type=kind).name
			person = driver or name
			first, _space, last = person.partition(" ")
			self.add(
				"Contact",
				first_name=first,
				last_name=last,
				phone_nos=[{"phone": mobile(index), "is_primary_mobile_no": 1}],
				links=[{"link_doctype": "Customer", "link_name": customer}],
			)
			self.drivers[customer] = self.add_driver(person, index, "Customer", customer)
		self.chauffeur = self.add_driver("Karim Haddad", len(CUSTOMERS), "Staff")

	def add_driver(self, name, index, kind, customer=None):
		expiry_date = add_months(nowdate(), 14 + index * 5)
		return self.add(
			"Driver",
			full_name=name,
			status="Active",
			cell_number=mobile(index),
			license_number=licence_number(name, index),
			issuing_date=add_months(expiry_date, -120),
			expiry_date=expiry_date,
			vf_driver_kind=kind,
			vf_customer=customer,
		).name

	def add_contract(self, plate, customer, days, ahead=0, **values):
		start = add_days(self.now, ahead)
		return self.submit(
			"Rental Contract",
			customer=customer,
			company=COMPANY,
			vehicle_category=frappe.db.get_value("Vehicle", plate, "vf_category"),
			vehicle=plate,
			price_list=self.price_list,
			start_datetime=start,
			end_datetime=add_days(start, days),
			pickup_location=self.locations[0],
			return_location=self.locations[0],
			drivers=[{"driver": self.drivers[customer]}],
			**values,
		)

	def inspect(self, contract, inspection_type, km=0, fuel_level="Full"):
		self.odometers[contract.vehicle] += km
		return self.submit(
			"Vehicle Inspection",
			rental_contract=contract.name,
			inspection_type=inspection_type,
			odometer=self.odometers[contract.vehicle],
			fuel_level=fuel_level,
		)

	def add_past_rental(self, index, plate, customer, ago, days, km):
		finding = RETURN_FINDINGS.get((plate, ago))
		ago = min(ago, self.history)
		contract = self.add_contract(plate, customer, days)
		handover = self.inspect(contract, "Handover")
		returned = self.inspect(contract, "Return", km, RETURN_FUEL[index % len(RETURN_FUEL)])
		# A finished rental no longer blocks anything; only then can it move into the past.
		availability.release("Rental Contract", contract.name)
		start = min(get_datetime(add_days(self.now, -ago)).replace(hour=8 + index % 5 * 2), self.now)
		end = min(add_days(start, days), self.now)
		frappe.db.set_value(
			"Rental Contract",
			contract.name,
			{"start_datetime": start, "end_datetime": end, "handed_over_at": start, "returned_at": end},
		)
		for inspection, at in ((handover, start), (returned, end)):
			inspection.db_set("inspected_at", at)
		if finding:
			self.add_damage(contract.reload(), returned, *finding)
		if self.with_accounting:
			self.bill(contract.reload(), getdate(start), getdate(end), paid=ago > 20)

	def add_damage(self, contract, inspection, description, cost, charge):
		# Not charged by link: contract and damage would then point at each other and neither could be removed.
		self.add(
			"Vehicle Damage",
			vehicle=contract.vehicle,
			rental_contract=contract.name,
			inspection=inspection.name,
			description=description,
			estimated_cost=cost,
		)
		charge_type, amount, reason = charge
		contract.append("charges", {"charge_type": charge_type, "amount": amount, "reason": reason})
		contract.save()

	def bill(self, contract, start, end, paid):
		deposit = contract.deposit_amount
		self.post(make_deposit_entry(contract.name, "receive", deposit, self.cash), start)
		invoice = make_sales_invoice(contract.name)
		invoice.set_posting_time = 1
		invoice.posting_date = end
		invoice.posting_time = "17:30:00"
		invoice.due_date = add_days(end, 30)
		invoice.payment_schedule = []
		self.track(invoice.insert()).submit()
		if paid:
			payment = get_payment_entry("Sales Invoice", invoice.name, bank_account=self.cash)
			self.post(payment, end)
			self.post(make_deposit_entry(contract.name, "refund", deposit, self.cash), end)

	def post(self, entry, date):
		entry.posting_date = date
		self.track(entry.insert()).submit()

	def add_current_rentals(self):
		for plate, customer, days, values in (
			("LG73 NPK", "Cedar Events", 3, {"driver": self.chauffeur}),
			("LD23 WMV", "Oliver Bennett", 4, {}),
			("LS24 DHM", "Thameside Engineering", 14, {}),
		):
			self.inspect(self.add_contract(plate, customer, days, **values), "Handover")

		late = self.add_contract("LK72 HDF", "Sofia Marino", 2)
		handover = self.inspect(late, "Handover")
		start = add_days(self.now, -min(4, self.history))
		frappe.db.set_value(
			"Rental Contract",
			late.name,
			{"start_datetime": start, "end_datetime": add_days(self.now, -1), "handed_over_at": start},
		)
		handover.db_set("inspected_at", start)
		late.reload().booking(is_out=True).reserve()

		self.add_contract("WN73 CJY", "Amelia Hart", 5, ahead=3)

	def add_reservations(self):
		for customer, category, ahead, days, status in (
			("Hannah Kowalski", "Compact (CDMR)", 2, 4, "Confirmed"),
			("Daniel Mensah", "Economy (ECMR)", 6, 3, "Confirmed"),
			("Rahul Desai", "SUV (IFAR)", 10, 7, "Confirmed"),
			("Northgate Consulting", "Executive (PDAR)", 12, 2, "Confirmed"),
			("Amelia Hart", "SUV (IFAR)", 20, 7, "Enquiry"),
			("Harbour Lights Productions", "Executive (PDAR)", 27, 3, "Enquiry"),
		):
			pickup = add_days(self.now, ahead)
			self.add(
				"Rental Reservation",
				customer=customer,
				company=COMPANY,
				vehicle_category=self.categories[category],
				price_list=self.price_list,
				pickup_datetime=pickup,
				return_datetime=add_days(pickup, days),
				status=status,
			)

	def add_workshop(self):
		done = self.add_job("LF23 MVZ", "Service", "Annual service and brake check", 0, 1)
		done.start_work()
		self.odometers["LF23 MVZ"] += 15
		done.complete(self.odometers["LF23 MVZ"], "Oil, filters and front pads replaced")
		availability.release("Vehicle Maintenance", done.name)
		start = add_days(self.now, -min(12, self.history))
		finished = add_days(start, 1)
		done.db_set(
			{"from_datetime": start, "to_datetime": finished, "started_at": start, "completed_at": finished}
		)
		if self.with_accounting:
			self.add_workshop_bill(done, getdate(finished))

		self.add_job("MA23 PZO", "Repair", "Air conditioning not cooling", 0, 2).start_work()
		self.add_job("LR72 OXE", "Service", "30,000 km service", 8, 1)
		self.add_job("LN73 BTU", "Repair", "Replace the chipped windscreen", 14, 1)
		self.submit(
			"Vehicle Inspection",
			inspection_type="Periodic",
			vehicle="LK23 XRT",
			odometer=self.odometers["LK23 XRT"],
			fuel_level="3/4",
		)

	def add_job(self, plate, kind, description, ahead, days):
		start = add_days(self.now, ahead)
		return self.submit(
			"Vehicle Maintenance",
			vehicle=plate,
			maintenance_type=kind,
			description=description,
			supplier=self.workshop,
			from_datetime=start,
			to_datetime=add_days(start, days),
		)

	def add_workshop_bill(self, job, date):
		self.submit(
			"Purchase Invoice",
			company=COMPANY,
			supplier=self.workshop,
			set_posting_time=1,
			posting_date=date,
			vf_vehicle=job.vehicle,
			vf_maintenance=job.name,
			items=[{"item_code": self.workshop_item, "qty": 1, "rate": 240}],
		)

	def add_assignments(self):
		department = self.add("Department", department_name="Bluewater Operations", company=COMPANY).name
		values = {"company": COMPANY, "department": department, "from_datetime": self.now}
		errand = self.submit(
			"Fleet Assignment",
			vehicle="LT23 FGA",
			purpose="Collect spare keys and parts from Dockside Motor Works",
			to_datetime=add_days(self.now, 1),
			**values,
		)
		errand.check_out(self.odometers["LT23 FGA"])
		self.odometers["LT23 FGA"] += 85
		errand.check_in(self.odometers["LT23 FGA"])
		availability.release("Fleet Assignment", errand.name)
		start = get_datetime(add_days(self.now, -min(6, self.history)))
		end = add_days(start, 1)
		errand.db_set({"from_datetime": start, "to_datetime": end, "out_at": start, "returned_at": end})
		self.submit(
			"Fleet Assignment",
			vehicle="LK23 XRT",
			purpose="Branch manager's site visits",
			to_datetime=add_days(self.now, 5),
			**values,
		).check_out(self.odometers["LK23 XRT"])

	def add_fuel(self):
		for plate, ago, litres in (
			("WN73 CJY", 11, 51.3),
			("LK23 XRT", 8, 31.4),
			("BK72 RSO", 6, 44.9),
			("LT23 FGA", 5, 47.8),
			("LD23 WMV", 3, 38.6),
			("LG73 NPK", 2, 54.2),
			("LK72 HDF", 1, 29.7),
		):
			self.add(
				"Fleet Fuel Entry",
				vehicle=plate,
				filled_at=add_days(self.now, -min(ago, self.history)),
				litres=litres,
				odometer=self.odometers[plate],
			)


@frappe.whitelist(methods=["POST"])
def remove(preview: int = 0) -> dict:
	frappe.only_for("System Manager")
	with as_administrator():
		result = remove_records()
	if cint(preview):
		# A preview is the removal itself, undone, so that it cannot differ from the real run.
		frappe.db.rollback()
		frappe.clear_cache()
	return result


def remove_records() -> dict:
	rows = []
	for row in tracked():
		if frappe.db.exists(row.reference_doctype, row.reference_name):
			rows.append(row)
		else:
			frappe.delete_doc("Fleet Demo Record", row.name)
	# Looked at before anything is removed, because removal itself touches related records.
	changed = {row.name: reason for row in rows if (reason := change_of(row))}
	if blocked := reasons_in_use(rows, changed):
		return {"blocked": blocked}

	removed, kept = Counter(), []
	frappe.db.savepoint("demo_transactions")
	# Business records go together or not at all.
	for row in rows:
		if row.reference_doctype not in TRANSACTIONS:
			continue
		if error := delete_records([row]):
			frappe.db.rollback(save_point="demo_transactions")
			return {"blocked": [describe(row, error)]}
		removed[row.reference_doctype] += 1
	for group in master_groups(rows):
		error = next((changed[row.name] for row in group if row.name in changed), None)
		if error := error or delete_records(group):
			kept += [describe(row, error) for row in group]
		else:
			removed.update(row.reference_doctype for row in group)
	return {"removed": dict(removed), "kept": kept}


def describe(row, reason: str) -> str:
	return f"{_(row.reference_doctype)} {row.reference_name}: {reason}"


def change_of(row) -> str | None:
	doctype, name = row.reference_doctype, row.reference_name
	# ERPNext's daily jobs rewrite every Company; it is still kept while anything links to it.
	if doctype != "Company" and frappe.db.get_value(doctype, name, "modified") != row.stamp:
		return _("Changed since it was installed.")
	# Deleting a record takes these along.
	for added, type_field, name_field, extra in (
		("File", "attached_to_doctype", "attached_to_name", {}),
		("Comment", "reference_doctype", "reference_name", {"comment_type": "Comment"}),
		("Communication", "reference_doctype", "reference_name", {}),
		("ToDo", "reference_type", "reference_name", {}),
	):
		filters = {type_field: doctype, name_field: name, "creation": (">", row.installed_at), **extra}
		if frappe.db.exists(added, filters):
			return _("Something was added to it, such as a file or a comment.")


def reasons_in_use(rows, changed) -> list[str]:
	reasons = [
		describe(row, changed[row.name])
		for row in rows
		if row.name in changed and row.reference_doctype in TRANSACTIONS
	]
	listed = {(row.reference_doctype, row.reference_name) for row in rows}
	for doctype in TRANSACTIONS:
		for name in frappe.get_all(doctype, filters={"company": COMPANY}, pluck="name"):
			if (doctype, name) not in listed:
				reasons.append(_("{0} {1} was added to {2}.").format(_(doctype), name, COMPANY))
	return reasons


def master_groups(rows) -> list[list]:
	"""Each master with the records that only describe it: they are removed together, or all stay."""
	masters = [row for row in rows if row.reference_doctype not in TRANSACTIONS]
	position = {(row.reference_doctype, row.reference_name): index for index, row in enumerate(masters)}
	groups = defaultdict(list)
	for row in masters:
		groups[owner_of(row.reference_doctype, row.reference_name)].append(row)
	return [groups[key] for key in sorted(groups, key=lambda key: position.get(key, 0))]


def owner_of(doctype: str, name: str) -> tuple:
	owner = None
	if doctype == "Contact":
		filters = {"parenttype": "Contact", "parent": name, "link_doctype": "Customer"}
		owner = ("Customer", frappe.db.get_value("Dynamic Link", filters, "link_name"))
	elif doctype == "Driver":
		owner = ("Customer", frappe.db.get_value("Driver", name, "vf_customer"))
	elif doctype == "Fleet Document":
		owner = frappe.db.get_value(doctype, name, ["reference_type", "reference_name"])
	elif doctype in ("Item", "Item Price"):
		item = name if doctype == "Item" else frappe.db.get_value(doctype, name, "item_code")
		owner = ("Vehicle Category", frappe.db.get_value("Vehicle Category", {"rental_item": item}))
		if not owner[1]:
			owner = ("Item", item)
	return owner if owner and owner[1] else (doctype, name)


def delete_records(rows) -> str | None:
	frappe.db.savepoint("demo_record")
	try:
		for row in rows:
			delete_record(row)
	except Exception as error:
		frappe.db.rollback(save_point="demo_record")
		frappe.clear_messages()
		frappe.log_error(title=f"Demo data kept: {row.reference_doctype} {row.reference_name}")
		return strip_html(str(error))


def delete_record(row):
	doctype, name = row.reference_doctype, row.reference_name
	# Removing one record can take another with it, as a Customer does its contact.
	if frappe.db.exists(doctype, name):
		doc = frappe.get_doc(doctype, name)
		if doc.docstatus == 1:
			doc.cancel()
		for ledger in LEDGERS:
			frappe.db.delete(ledger, {"voucher_type": doctype, "voucher_no": name, "company": COMPANY})
		# Without force, so that Frappe keeps whatever a real record points to.
		frappe.delete_doc(doctype, name, delete_permanently=True)
	frappe.delete_doc("Fleet Demo Record", row.name)
