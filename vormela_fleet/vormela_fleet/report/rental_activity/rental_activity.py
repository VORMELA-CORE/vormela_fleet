import frappe
from frappe import _
from frappe.utils import add_days, now_datetime, time_diff_in_hours

from vormela_fleet.utils import column

OPEN_RESERVATIONS = ("Enquiry", "Held", "Confirmed")
DUE_SOON_DAYS = 7


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	if not filters.view:
		return get_columns(), []
	rows = get_reservations(filters) if filters.view == "Reservations" else get_rentals(filters)
	return get_columns(), rows


def of_company(filters) -> dict:
	return {"company": filters.company} if filters.company else {}


def get_reservations(filters):
	reservations = frappe.get_list(
		"Rental Reservation",
		filters={**of_company(filters), "status": ("in", OPEN_RESERVATIONS)},
		fields=[
			"name",
			"customer",
			"vehicle_category",
			"vehicle",
			"pickup_datetime as starts",
			"return_datetime as due",
			"status",
		],
		order_by="pickup_datetime asc",
	)
	for row in reservations:
		row.update(document_type="Rental Reservation", document=row.name)
	return reservations


def get_rentals(filters):
	now = now_datetime()
	due = {
		"Out Now": None,
		"Due Back Soon": ("between", [now, add_days(now, DUE_SOON_DAYS)]),
		"Overdue": ("<", now),
	}[filters.view]
	conditions = {**of_company(filters), "docstatus": 1, "status": "Active"}
	if due:
		conditions["end_datetime"] = due
	rentals = frappe.get_list(
		"Rental Contract",
		filters=conditions,
		fields=[
			"name",
			"customer",
			"vehicle_category",
			"vehicle",
			"start_datetime as starts",
			"end_datetime as due",
			"status",
		],
		order_by="end_datetime asc",
	)
	for row in rentals:
		row.update(document_type="Rental Contract", document=row.name)
		if row.due < now:
			row.hours_late = round(time_diff_in_hours(now, row.due), 1)
	return rentals


def get_columns():
	return [
		{**column("document_type", _("Document Type")), "hidden": 1},
		column("document", _("Document"), "Dynamic Link", 160, "document_type"),
		column("customer", _("Customer"), "Link", 180, "Customer"),
		column("vehicle_category", _("Category"), "Link", 130, "Vehicle Category"),
		column("vehicle", _("Vehicle"), "Link", options="Vehicle"),
		column("starts", _("Starts"), "Datetime", 160),
		column("due", _("Due Back"), "Datetime", 160),
		column("status", _("Status"), width=100),
		column("hours_late", _("Hours Late"), "Float", 100),
	]
