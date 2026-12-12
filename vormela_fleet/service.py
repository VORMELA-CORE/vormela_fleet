"""When each vehicle's planned services fall due."""

import frappe
from frappe.utils import add_months, date_diff, getdate


def get_due_services(within_days: int = 30, within_km: int = 500, company: str | None = None) -> list[dict]:
	filters = {"vf_category": ("is", "set"), "vf_status": ("in", ("In Service", "Out of Service"))}
	if company:
		filters["company"] = company
	vehicles = {
		row.name: row
		for row in frappe.get_list("Vehicle", filters=filters, fields=["name", "company", "last_odometer"])
	}
	plans = frappe.get_all(
		"Vehicle Service Plan",
		filters={"parenttype": "Vehicle", "parent": ("in", list(vehicles))},
		fields=["parent", "service", "every_months", "every_km", "last_done_on", "last_done_km"],
	)
	done = get_completed_services(list(vehicles))
	rows = []
	for plan in plans:
		vehicle = vehicles[plan.parent]
		last = done.get((plan.parent, plan.service.casefold()), {})
		row = frappe._dict(vehicle=plan.parent, company=vehicle.company, service=plan.service)
		if plan.every_months:
			last_on = max(getdate(plan.last_done_on), last.get("on", getdate(plan.last_done_on)))
			row.due_on = getdate(add_months(last_on, plan.every_months))
			row.days_left = date_diff(row.due_on, getdate())
		if plan.every_km:
			row.due_km = max(plan.last_done_km, last.get("km", 0)) + plan.every_km
			row.km_left = row.due_km - vehicle.last_odometer
		if (plan.every_months and row.days_left <= within_days) or (
			plan.every_km and row.km_left <= within_km
		):
			rows.append(row)
	return rows


def get_completed_services(vehicles: list[str]) -> dict:
	"""The latest completed date and reading per vehicle and service."""
	jobs = frappe.get_all(
		"Vehicle Maintenance",
		filters={"vehicle": ("in", vehicles), "status": "Completed", "service": ("is", "set")},
		fields=["vehicle", "service", "completed_at", "odometer"],
		order_by="completed_at asc",
	)
	return {
		(job.vehicle, job.service.casefold()): {"on": getdate(job.completed_at), "km": job.odometer}
		for job in jobs
	}
