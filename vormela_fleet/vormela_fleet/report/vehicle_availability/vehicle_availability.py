import frappe
from frappe import _
from frappe.utils import get_datetime

from vormela_fleet import availability
from vormela_fleet.utils import column


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	if not (filters.from_datetime and filters.to_datetime):
		return get_columns(), []
	return get_columns(), get_rows(filters)


def get_rows(filters):
	conditions = {"vf_category": filters.category or ("is", "set")}
	if filters.company:
		conditions["company"] = filters.company
	vehicles = frappe.get_list(
		"Vehicle",
		filters=conditions,
		fields=["name", "make", "model", "vf_category", "vf_status", "vf_home_location"],
		order_by="vf_category asc, name asc",
	)
	bookings = get_bookings(vehicles, get_datetime(filters.from_datetime), get_datetime(filters.to_datetime))
	for vehicle in vehicles:
		booking = bookings.get(vehicle.name)
		if vehicle.vf_status != "In Service":
			vehicle.availability = _(vehicle.vf_status)
		elif booking:
			vehicle.update(availability=_("Booked"), source_type=booking[0], source_name=booking[1])
		else:
			vehicle.availability = _("Available")
	return vehicles


def get_bookings(vehicles, start, end):
	categories = {vehicle.vf_category for vehicle in vehicles}
	bookings = {}
	for category in categories:
		names = [vehicle.name for vehicle in vehicles if vehicle.vf_category == category]
		until = availability.blocked_until(category, end)
		for resource, source_type, source_name in availability.overlapping(
			"Vehicle", names, start, until
		).run():
			bookings[resource] = (source_type, source_name)
	return bookings


def get_columns():
	return [
		column("name", _("Vehicle"), "Link", options="Vehicle"),
		column("make", _("Make")),
		column("model", _("Model")),
		column("vf_category", _("Category"), "Link", options="Vehicle Category"),
		column("vf_home_location", _("Location"), "Link", options="Location"),
		column("availability", _("Availability")),
		{**column("source_type", _("Booked By")), "hidden": 1},
		column("source_name", _("Booking"), "Dynamic Link", 160, "source_type"),
	]
