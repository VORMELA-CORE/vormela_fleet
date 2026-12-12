"""Daily notices of services falling due and documents about to expire, each sent once."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate
from frappe.utils.user import get_users_with_role

from vormela_fleet.service import get_due_services
from vormela_fleet.vormela_fleet.doctype.fleet_document.fleet_document import get_current_documents

MANAGERS = ("Fleet Manager", "Maintenance Manager")
DOCUMENT_DAYS = 30


def send_reminders():
	managers = {user for role in MANAGERS for user in get_users_with_role(role)}
	# The subject carries the due date, so the next interval or renewal is announced again.
	for row in get_due_services():
		notify(managers, "Vehicle", row.vehicle, describe_service(row))
	limit = getdate(add_days(None, DOCUMENT_DAYS))
	for row in get_current_documents({"expires_on": ("is", "set")}):
		if getdate(row.expires_on) <= limit:
			subject = _("{0} of {1} {2} expires on {3}").format(
				_(row.document_type),
				_(row.reference_type),
				row.reference_name,
				frappe.format(row.expires_on, "Date"),
			)
			notify(managers, row.reference_type, row.reference_name, subject)


def notify(users, doctype: str, name: str, subject: str):
	for user in users:
		notice = {"for_user": user, "document_name": name, "subject": subject}
		if not frappe.db.exists("Notification Log", notice) and frappe.has_permission(
			doctype, "read", name, user=user
		):
			frappe.get_doc({"doctype": "Notification Log", "document_type": doctype, **notice}).insert(
				ignore_permissions=True
			)


def describe_service(row) -> str:
	if not row.due_km:
		return _("{0} of vehicle {1} is due on {2}").format(
			row.service, row.vehicle, frappe.format(row.due_on, "Date")
		)
	if not row.due_on:
		return _("{0} of vehicle {1} is due at {2} km").format(row.service, row.vehicle, row.due_km)
	return _("{0} of vehicle {1} is due on {2} or at {3} km").format(
		row.service, row.vehicle, frappe.format(row.due_on, "Date"), row.due_km
	)
