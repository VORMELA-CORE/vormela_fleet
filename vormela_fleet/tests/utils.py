import frappe
from frappe.utils import add_to_date, now_datetime, nowdate


def make_user(email: str, *roles: str) -> str:
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": roles[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		user.add_roles(*roles)
	return email


def make_company(name: str, abbr: str) -> str:
	ensure({"doctype": "Warehouse Type", "name": "Transit"})
	return ensure(
		{
			"doctype": "Company",
			"company_name": name,
			"abbr": abbr,
			"default_currency": "USD",
			"country": "United States",
		},
		name,
	)


def before_tests():
	# Most test classes share these; one test's rollback must not take them away from the next.
	make_company("North Fleet", "NF")
	make_company("South Fleet", "SF")
	frappe.db.commit()  # nosemgrep


def make_fiscal_year():
	today = nowdate()
	if not frappe.db.exists(
		"Fiscal Year", {"year_start_date": ("<=", today), "year_end_date": (">=", today)}
	):
		year = today[:4]
		ensure(
			{
				"doctype": "Fiscal Year",
				"year": year,
				"year_start_date": f"{year}-01-01",
				"year_end_date": f"{year}-12-31",
			},
			year,
		)


def make_accounting(company: str):
	"""The masters a bare site lacks for posting, and the accounts the tests read."""
	make_fiscal_year()
	for party, kind in (("Customer", "Receivable"), ("Supplier", "Payable")):
		ensure({"doctype": "Party Type", "party_type": party, "account_type": kind}, party)
	ensure({"doctype": "UOM", "uom_name": "Nos"}, "Nos")

	def account(**values):
		return frappe.db.get_value("Account", {"company": company, "is_group": 0, **values})

	def liability(name, **values):
		parent = frappe.db.get_value("Account", {"company": company, "account_name": "Current Liabilities"})
		existing = account(account_name=name)
		doc = {"doctype": "Account", "account_name": name, "company": company, **values}
		return existing or frappe.get_doc({**doc, "parent_account": parent}).insert().name

	accounts = frappe._dict(
		cash=account(account_type="Cash"),
		receivable=frappe.get_cached_value("Company", company, "default_receivable_account"),
		payable=frappe.get_cached_value("Company", company, "default_payable_account"),
		income=frappe.get_cached_value("Company", company, "default_income_account"),
		deposit=liability("Security Deposits"),
		tax=liability("Rental VAT", account_type="Tax"),
	)
	doc = frappe.get_doc("Company", company)
	doc.vf_deposit_account = accounts.deposit
	doc.save()
	return accounts


def make_category(name: str = "Sedan") -> str:
	return ensure({"doctype": "Vehicle Category", "category_name": name}, name)


def make_supplier(name: str = "City Leasing") -> str:
	return ensure({"doctype": "Supplier", "supplier_name": name, "supplier_type": "Company"}, name)


def make_vehicle(plate: str, **values):
	ensure({"doctype": "UOM", "uom_name": "Litre"}, "Litre")
	return frappe.get_doc(
		{
			"doctype": "Vehicle",
			"license_plate": plate,
			"make": "Toyota",
			"model": "Corolla",
			"last_odometer": 1000,
			"fuel_type": "Petrol",
			"uom": "Litre",
			**values,
		}
	).insert()


def make_fleet_vehicle(plate: str, company: str, **values):
	return make_vehicle(plate, company=company, **{"vf_category": make_category(), **values})


def make_document(vehicle: str, **values):
	return frappe.get_doc(
		{
			"doctype": "Fleet Document",
			"reference_type": "Vehicle",
			"reference_name": vehicle,
			"document_type": "Insurance",
			**values,
		}
	).insert()


def make_customer(name: str = "Ayesha Khan") -> str:
	return ensure({"doctype": "Customer", "customer_name": name, "customer_type": "Individual"}, name)


def make_driver(name: str, **values) -> str:
	existing = frappe.db.get_value("Driver", {"full_name": name})
	return existing or frappe.get_doc({"doctype": "Driver", "full_name": name, **values}).insert().name


def make_reservation(company: str, category: str, start: int = 1, days: int = 2, **values):
	pickup = add_to_date(now_datetime().replace(microsecond=0), days=start)
	return frappe.get_doc(
		{
			"doctype": "Rental Reservation",
			"customer": make_customer(),
			"company": company,
			"vehicle_category": category,
			"pickup_datetime": pickup,
			"return_datetime": add_to_date(pickup, days=days),
			"status": "Confirmed",
			**values,
		}
	).insert()


def make_priced_category(name: str, rates: dict[str, float], **terms) -> str:
	"""A category with its own rental item and prices in the "Rental Rates" price list."""
	for unit in ("Day", "Week"):
		ensure({"doctype": "UOM", "uom_name": unit}, unit)
	ensure({"doctype": "Item Group", "item_group_name": "Rentals"}, "Rentals")
	item = ensure(
		{
			"doctype": "Item",
			"item_code": f"{name} Rental",
			"item_group": "Rentals",
			"stock_uom": "Day",
			"is_stock_item": 0,
		},
		f"{name} Rental",
	)
	ensure(
		{"doctype": "Price List", "price_list_name": "Rental Rates", "currency": "USD", "selling": 1},
		"Rental Rates",
	)
	category = frappe.get_doc("Vehicle Category", make_category(name))
	category.update({"rental_item": item, **terms})
	category.save()
	for unit, rate in rates.items():
		filters = {"item_code": item, "uom": unit, "customer": ("is", "not set")}
		if not frappe.db.exists("Item Price", filters):
			make_price(item, unit, rate)
	return category.name


def make_price(item: str, unit: str, rate: float, **values):
	frappe.get_doc(
		{
			"doctype": "Item Price",
			"item_code": item,
			"price_list": "Rental Rates",
			"uom": unit,
			"price_list_rate": rate,
			**values,
		}
	).insert()


def ensure(doc: dict, name: str | None = None) -> str:
	name = name or doc["name"]
	if not frappe.db.exists(doc["doctype"], name):
		frappe.get_doc(doc).insert(ignore_permissions=True)
	return name
