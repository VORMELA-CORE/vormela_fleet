import frappe
from frappe import _
from frappe.utils import add_days, flt, get_datetime, now_datetime, time_diff_in_seconds

from vormela_fleet.utils import column

# What takes a vehicle off the yard: (column, DocType, left at, back at). Actual times, not bookings.
USES = (
	("rented", "Rental Contract", "handed_over_at", "returned_at"),
	("internal", "Fleet Assignment", "out_at", "returned_at"),
	("workshop", "Vehicle Maintenance", "started_at", "completed_at"),
)


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	if not (filters.from_date and filters.to_date):
		return get_columns(), []
	start = get_datetime(filters.from_date)
	# Days still to come are neither used nor idle.
	end = min(get_datetime(add_days(filters.to_date, 1)), now_datetime())
	if end <= start:
		return get_columns(), []
	conditions = {"company": filters.company} if filters.company else {}
	if filters.vehicle_category:
		conditions["vf_category"] = filters.vehicle_category
	vehicles = frappe.get_list("Vehicle", filters=conditions, fields=["name", "vf_category"], order_by="name")
	used = get_used_days([row.name for row in vehicles], start, end)
	period = days_between(start, end)
	return get_columns(), [get_row(vehicle, used, period) for vehicle in vehicles]


def get_used_days(vehicles, start, end) -> dict:
	used = {}
	for key, doctype, left, back in USES:
		# Only totals leave this function, so the vehicle's visibility is what grants them.
		records = frappe.get_all(
			doctype,
			filters=[
				["vehicle", "in", vehicles],
				["docstatus", "=", 1],
				[left, "is", "set"],
				[left, "<", end],
			],
			fields=["vehicle", left, back],
		)
		for record in records:
			days = days_between(max(record[left], start), min(record[back] or end, end))
			used[record.vehicle, key] = used.get((record.vehicle, key), 0) + max(days, 0)
	return used


def days_between(start, end) -> float:
	return time_diff_in_seconds(end, start) / 86400


def get_row(vehicle, used, period):
	row = {key: flt(used.get((vehicle.name, key)), 1) for key, *_unused in USES}
	row.update(
		vehicle=vehicle.name,
		vehicle_category=vehicle.vf_category,
		idle=flt(max(period - sum(used.get((vehicle.name, key), 0) for key, *_unused in USES), 0), 1),
		utilization=flt(
			(used.get((vehicle.name, "rented"), 0) + used.get((vehicle.name, "internal"), 0)) / period * 100,
			1,
		),
	)
	return row


def get_columns():
	return [
		column("vehicle", _("Vehicle"), "Link", options="Vehicle"),
		column("vehicle_category", _("Category"), "Link", 130, "Vehicle Category"),
		column("rented", _("Days on Rent"), "Float", 120),
		column("internal", _("Days in Internal Use"), "Float", 160),
		column("workshop", _("Days in Maintenance"), "Float", 160),
		column("idle", _("Days Idle"), "Float", 100),
		column("utilization", _("Utilization %"), "Percent", 120),
	]
