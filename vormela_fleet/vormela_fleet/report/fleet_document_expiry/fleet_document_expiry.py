import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate

from vormela_fleet.utils import column
from vormela_fleet.vormela_fleet.doctype.fleet_document.fleet_document import get_current_documents


def execute(filters: dict | None = None):
	return get_columns(), get_rows(frappe._dict(filters or {}))


def get_rows(filters):
	conditions = {
		key: filters[key] for key in ("company", "reference_type", "document_type") if filters.get(key)
	}
	limit = getdate(add_days(None, cint(filters.get("within_days", 30))))
	rows = [
		row
		for row in get_current_documents(conditions)
		if row.expires_on and getdate(row.expires_on) <= limit
	]
	for row in rows:
		row.days_left = date_diff(row.expires_on, getdate())
	return sorted(rows, key=lambda row: row.days_left)


def get_columns():
	return [
		column("reference_type", _("For"), width=90),
		column("reference_name", _("Vehicle / Driver / Customer"), "Dynamic Link", 200, "reference_type"),
		column("document_type", _("Document")),
		column("document_number", _("Number")),
		column("expires_on", _("Expires On"), "Date", 110),
		column("days_left", _("Days Left"), "Int", 90),
		column("name", _("Record"), "Link", options="Fleet Document"),
		column("company", _("Company"), "Link", options="Company"),
	]
