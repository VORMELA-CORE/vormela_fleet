from collections import Counter

import frappe
from frappe import _
from frappe.utils import flt

from vormela_fleet import billing
from vormela_fleet.utils import column
from vormela_fleet.vormela_fleet.report.vehicle_operating_costs.vehicle_operating_costs import (
	get_invoice_costs,
	get_journal_costs,
)


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	if not (filters.company and filters.from_date and filters.to_date):
		return get_columns(), []
	revenue = get_revenue_by_vehicle(filters)
	costs = Counter()
	for row in get_invoice_costs(filters) + get_journal_costs(filters):
		costs[row.vehicle] += row.amount

	currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	rows = [
		{
			"vehicle": vehicle,
			"revenue": flt(revenue[vehicle], 2),
			"cost": flt(costs[vehicle], 2),
			"profit": flt(revenue[vehicle] - costs[vehicle], 2),
			"currency": currency,
		}
		for vehicle in revenue.keys() | costs.keys()
		if not filters.vehicle or vehicle == filters.vehicle
	]
	return get_columns(), sorted(rows, key=lambda row: -row["profit"])


def get_revenue_by_vehicle(filters) -> Counter:
	revenue = billing.get_revenue(filters.company, filters.from_date, filters.to_date)
	vehicles = frappe.get_all(
		"Rental Contract", filters={"name": ("in", list(revenue))}, fields=["name", "vehicle"]
	)
	totals = Counter()
	for contract in vehicles:
		totals[contract.vehicle] += revenue[contract.name]
	return totals


def get_columns():
	return [
		column("vehicle", _("Vehicle"), "Link", 160, "Vehicle"),
		column("revenue", _("Rental Revenue"), "Currency", 150, "currency"),
		column("cost", _("Operating Costs"), "Currency", 150, "currency"),
		column("profit", _("Revenue less Costs"), "Currency", 160, "currency"),
	]
