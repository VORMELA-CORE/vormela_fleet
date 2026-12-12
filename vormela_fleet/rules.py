"""Checks shared by the app's records."""

import frappe
from frappe import _
from frappe.utils import getdate

from vormela_fleet.vormela_fleet.doctype.fleet_document.fleet_document import get_current_documents

ROADWORTHY = ("Registration", "Insurance")
PRIVATE_ATTACHMENTS = (
	"Rental Contract",
	"Vehicle Inspection",
	"Vehicle Damage",
	"Fleet Assignment",
	"Vehicle Maintenance",
	"Fleet Fuel Entry",
)


def restore_server_fields(doc, fieldnames):
	# Read only in the form does not stop a value sent through the API.
	previous = doc.get_doc_before_save()
	for fieldname in fieldnames:
		doc.set(fieldname, previous.get(fieldname) if previous else None)


def lock_in_status(doc, statuses: tuple[str, ...], message: str):
	"""The submitted record, read under a lock so that two actions cannot both pass its status check."""
	record = frappe.get_doc(doc.doctype, doc.name, for_update=True)
	# The stored record, not the copy the browser sent.
	record.check_permission("submit")
	if record.status not in statuses:
		frappe.throw(message)
	return record


def check_vehicle(vehicle: str, category: str, company: str):
	values = frappe.db.get_value("Vehicle", vehicle, ["vf_category", "company", "vf_status"])
	if values[:2] != (category, company):
		frappe.throw(_("Vehicle {0} is not a {1} vehicle of {2}.").format(vehicle, category, company))
	if values[2] != "In Service":
		frappe.throw(_("Vehicle {0} is not in service.").format(vehicle))


def check_chauffeur(driver: str, until):
	values = frappe.db.get_value("Driver", driver, ["status", "expiry_date", "vf_driver_kind"], as_dict=True)
	if values.status != "Active" or values.vf_driver_kind == "Customer":
		frappe.throw(_("{0} is not an active chauffeur.").format(driver))
	if values.expiry_date and getdate(values.expiry_date) < getdate(until):
		frappe.throw(_("The driving licence of {0} expires before the return.").format(driver))


def roadworthy_documents(vehicle: str) -> dict:
	filters = {
		"reference_type": "Vehicle",
		"reference_name": vehicle,
		"document_type": ("in", ROADWORTHY),
	}
	return {row.document_type: row.expires_on for row in get_current_documents(filters)}


def warn_expiring_documents(vehicle: str, until):
	for document_type, expires_on in roadworthy_documents(vehicle).items():
		if expires_on and getdate(expires_on) < getdate(until):
			frappe.msgprint(
				_("{0} of vehicle {1} expires on {2}, before the return.").format(
					_(document_type), vehicle, frappe.format(expires_on, "Date")
				),
				indicator="orange",
			)


def check_roadworthy(vehicle: str, until):
	"""Expired papers stop a handover; missing ones are only reported."""
	documents = roadworthy_documents(vehicle)
	for document_type in ROADWORTHY:
		if document_type not in documents:
			frappe.msgprint(
				_("No {0} is recorded for vehicle {1}.").format(_(document_type), vehicle),
				indicator="orange",
			)
		elif documents[document_type] and getdate(documents[document_type]) < getdate():
			frappe.throw(_("{0} of vehicle {1} has expired.").format(_(document_type), vehicle))
	warn_expiring_documents(vehicle, until)


def record_odometer(vehicle: str, value: int, at_least_current: bool = False) -> int:
	"""Move the vehicle's odometer forward and return the reading it had. Take after booking locks."""
	previous = frappe.db.get_value("Vehicle", vehicle, "last_odometer", for_update=True)
	if at_least_current and value < previous:
		frappe.throw(_("The odometer cannot be below {0} km.").format(previous))
	frappe.db.set_value("Vehicle", vehicle, "last_odometer", max(value, previous))
	return previous


def revert_odometer(vehicle: str, value: int, previous: int):
	# A later reading stays; only the cancelled record's own value is taken back.
	if frappe.db.get_value("Vehicle", vehicle, "last_odometer") == value:
		frappe.db.set_value("Vehicle", vehicle, "last_odometer", previous)


def require_private_attachment(file, method=None):
	if file.attached_to_doctype in PRIVATE_ATTACHMENTS and not file.is_private:
		frappe.throw(_("Upload files for fleet records as private files."))
