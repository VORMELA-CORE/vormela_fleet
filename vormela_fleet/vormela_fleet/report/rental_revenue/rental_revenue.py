import frappe
from frappe import _
from frappe.utils import cint, flt

from vormela_fleet import billing, pricing
from vormela_fleet.utils import column

GROUPS = {"Vehicle": "vehicle", "Vehicle Category": "vehicle_category", "Customer": "customer"}


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	group_by = filters.group_by or "Vehicle"
	columns = get_columns(group_by)
	if not (filters.company and filters.from_date and filters.to_date):
		return columns, []
	rows = get_rows(filters, GROUPS[group_by])
	chart = {
		"data": {
			"labels": [row.group for row in rows[:10]],
			"datasets": [{"name": _("Revenue"), "values": [row.revenue for row in rows[:10]]}],
		},
		"type": "bar",
		"fieldtype": "Currency",
	}
	return columns, rows, None, chart


def get_rows(filters, fieldname):
	revenue = billing.get_revenue(filters.company, filters.from_date, filters.to_date)
	contracts = frappe.get_all(
		"Rental Contract",
		filters={"name": ("in", list(revenue))},
		fields=["name", fieldname, "start_datetime", "end_datetime", "handed_over_at", "returned_at"],
	)
	grace = cint(frappe.db.get_single_value("Fleet Settings", "return_grace_minutes"))
	currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	groups = {}
	for contract in contracts:
		row = groups.setdefault(
			contract[fieldname],
			frappe._dict(group=contract[fieldname], rentals=0, days=0, revenue=0, currency=currency),
		)
		row.rentals += 1
		row.days += pricing.rental_days(
			contract.handed_over_at or contract.start_datetime,
			contract.returned_at or contract.end_datetime,
			grace,
		)
		row.revenue = flt(row.revenue + revenue[contract.name], 2)
	for row in groups.values():
		row.average_days = flt(row.days / row.rentals, 1)
		row.per_day = flt(row.revenue / row.days, 2) if row.days else 0
	return sorted(groups.values(), key=lambda row: -row.revenue)


def get_columns(group_by):
	return [
		column("group", _(group_by), "Link", 200, group_by),
		column("rentals", _("Rentals"), "Int", 90),
		column("days", _("Rental Days"), "Int", 110),
		column("average_days", _("Average Days"), "Float", 120),
		column("revenue", _("Net Revenue"), "Currency", 140, "currency"),
		column("per_day", _("Per Rental Day"), "Currency", 140, "currency"),
	]
