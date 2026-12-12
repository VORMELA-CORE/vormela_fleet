import frappe
from frappe.utils import now_datetime

APP_ROLES = {"System Manager", "Fleet Manager", "Fleet Rental Manager", "Fleet Rental Agent"}
DRIVER_ROLE = "Fleet Driver"
# These open the app but, unlike APP_ROLES, not renters' licence details.
OTHER_APP_ROLES = {DRIVER_ROLE, "Maintenance Manager", "Accounts Manager", "Accounts User"}


def has_app_permission() -> bool:
	return is_fleet_staff() or not OTHER_APP_ROLES.isdisjoint(frappe.get_roles())


def driver_query(user: str | None = None) -> str:
	# Renters' licence details are not for ERPNext's delivery staff.
	if is_fleet_staff(user):
		return ""
	return "ifnull(`tabDriver`.vf_driver_kind, '') != 'Customer'"


def has_driver_permission(doc, ptype=None, user=None) -> bool:
	return doc.vf_driver_kind != "Customer" or is_fleet_staff(user)


def is_fleet_staff(user: str | None = None) -> bool:
	return not APP_ROLES.isdisjoint(frappe.get_roles(user))


def own_records_query(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if not sees_own_only(doctype, user):
		return ""
	matches = []
	for match in own_matches(doctype, user):
		if all(match.values()):
			matches.append(
				" and ".join(
					f"`tab{doctype}`.`{field}` in ({', '.join(frappe.db.escape(str(v)) for v in values)})"
					for field, values in match.items()
				)
			)
	return " or ".join(f"({match})" for match in matches) or "1 = 0"


def has_own_record_permission(doc, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	# A new record has no owner yet; what a driver may create is checked when it is saved.
	if ptype == "create" or not sees_own_only(doc.doctype, user):
		return True
	return any(
		all(doc.get(field) in values for field, values in match.items())
		for match in own_matches(doc.doctype, user)
	)


def sees_own_only(doctype: str, user: str) -> bool:
	"""A Fleet Driver whom no other role lets read the DocType."""
	roles = set(frappe.get_roles(user))
	readers = {row.role for row in frappe.get_meta(doctype).permissions if row.read and not row.permlevel}
	return DRIVER_ROLE in roles and not roles & (readers - {DRIVER_ROLE})


def own_matches(doctype: str, user: str) -> list[dict]:
	"""A record is the user's when every field of any one match holds one of its values."""
	if doctype == "Fleet Fuel Entry":
		return [{"owner": [user]}]
	drivers = own_drivers(user)
	if doctype == "Fleet Assignment":
		return [{"driver": drivers, "docstatus": [1]}, {"employee": own_employees(user), "docstatus": [1]}]
	if doctype == "Fleet Allocation":
		return [{"resource_type": ["Driver"], "resource": drivers}]
	return [{"reference_type": ["Driver"], "reference_name": drivers}]


def own_drivers(user: str) -> list[str]:
	return frappe.get_all("Driver", filters={"user": user}, pluck="name")


def own_employees(user: str) -> list[str]:
	return frappe.get_all("Employee", filters={"user_id": user}, pluck="name")


def held_vehicles(user: str) -> list[str]:
	"""Vehicles the user drives now: booked as the driver, or checked out to them as an employee."""
	now = now_datetime()
	bookings = frappe.get_all(
		"Fleet Allocation",
		filters={
			"resource_type": "Driver",
			"resource": ("in", own_drivers(user)),
			"from_datetime": ("<=", now),
			"hold_expires_at": ("is", "not set"),
		},
		fields=["source_name", "to_datetime", "is_out"],
	)
	current = [
		row.source_name for row in bookings if row.is_out or not row.to_datetime or row.to_datetime > now
	]
	driven = frappe.get_all(
		"Fleet Allocation",
		filters={"resource_type": "Vehicle", "source_name": ("in", current)},
		pluck="resource",
	)
	assigned = frappe.get_all(
		"Fleet Assignment",
		filters={"employee": ("in", own_employees(user)), "status": "Out"},
		pluck="vehicle",
	)
	return sorted({*driven, *assigned})


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def held_vehicle_query(
	doctype: str, txt: str, searchfield: str, start: int, page_len: int, filters: dict | None = None
):
	vehicles = held_vehicles(frappe.session.user)
	return [(vehicle,) for vehicle in vehicles if txt.lower() in vehicle.lower()]
