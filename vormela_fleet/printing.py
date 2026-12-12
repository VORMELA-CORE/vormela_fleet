"""What the print formats need from other records. Every detail is optional."""

import frappe
from frappe.contacts.doctype.address.address import get_default_address

ADDRESS_LINES = ("address_line1", "address_line2", "city", "state", "pincode", "country")


def use_company_letter_head(doc, method=None, settings=None):
	# Without this Frappe prints the site's default, which may be another company's.
	doc.letter_head = frappe.get_cached_value("Company", doc.company, "default_letter_head")


def company_identity(company: str) -> dict:
	doc = frappe.get_cached_doc("Company", company)
	address = get_default_address("Company", company)
	lines = frappe.db.get_value("Address", address, ADDRESS_LINES) if address else []
	return frappe._dict(
		name=doc.company_name,
		logo=doc.company_logo,
		address=", ".join(line for line in lines if line),
		contact=" | ".join(value for value in (doc.phone_no, doc.email, doc.website) if value),
		tax_id=doc.tax_id,
	)


def vehicle_label(vehicle: str) -> str:
	values = frappe.db.get_value("Vehicle", vehicle, ["make", "model", "license_plate"]) if vehicle else None
	if not values:
		return ""
	make, model, plate = values
	return " ".join(value for value in (make, model, f"({plate})") if value)
