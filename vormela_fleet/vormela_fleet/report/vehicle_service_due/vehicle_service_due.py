import frappe
from frappe import _
from frappe.utils import cint

from vormela_fleet.service import get_due_services
from vormela_fleet.utils import column


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	rows = get_due_services(
		cint(filters.get("within_days", 30)), cint(filters.get("within_km", 500)), filters.company
	)
	return get_columns(), sorted(rows, key=lambda row: (row.get("days_left", 10**6), row.vehicle))


def get_columns():
	return [
		column("vehicle", _("Vehicle"), "Link", options="Vehicle"),
		column("service", _("Service"), width=180),
		column("due_on", _("Due On"), "Date", 110),
		column("days_left", _("Days Left"), "Int", 90),
		column("due_km", _("Due At (Km)"), "Int", 110),
		column("km_left", _("Km Left"), "Int", 90),
		column("company", _("Company"), "Link", options="Company"),
	]
