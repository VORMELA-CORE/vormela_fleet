import frappe
from frappe import _


def validate_purchase_invoice(doc, method=None):
	if doc.vf_maintenance:
		vehicle, docstatus = frappe.db.get_value(
			"Vehicle Maintenance", doc.vf_maintenance, ["vehicle", "docstatus"]
		)
		if not docstatus:
			frappe.throw(_("Submit {0} before billing it.").format(doc.vf_maintenance))
		doc.vf_vehicle = vehicle
	check_company(doc.vf_vehicle, doc.company)


def validate_journal_entry(doc, method=None):
	for row in doc.accounts:
		check_company(row.vf_vehicle, doc.company)


def check_company(vehicle, company):
	if vehicle and frappe.db.get_value("Vehicle", vehicle, "company") not in (None, "", company):
		frappe.throw(_("Vehicle {0} belongs to another company.").format(vehicle))
