import frappe
from frappe import _


def validate(doc, method=None):
	if doc.vf_driver_kind != "Customer":
		doc.vf_customer = None
	elif not doc.vf_customer:
		frappe.throw(_("Customer is required for a customer's driver."))
