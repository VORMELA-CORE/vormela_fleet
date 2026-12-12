import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class FleetDocument(Document):
	def validate(self):
		self.validate_reference_access()
		self.validate_dates()
		self.validate_attachment()
		self.validate_duplicate()
		self.set_company()

	def validate_reference_access(self):
		if not self.flags.ignore_permissions:
			frappe.has_permission(self.reference_type, "read", self.reference_name, throw=True)

	def validate_dates(self):
		if self.issued_on and self.expires_on and getdate(self.expires_on) < getdate(self.issued_on):
			frappe.throw(_("Expires On cannot be before Issued On."))

	def validate_attachment(self):
		if self.attachment and not self.attachment.startswith("/private/files/"):
			frappe.throw(_("Upload the scanned copy as a private file."))

	def validate_duplicate(self):
		if not self.document_number:
			return
		filters = {
			"name": ("!=", self.name),
			"reference_type": self.reference_type,
			"reference_name": self.reference_name,
			"document_type": self.document_type,
			"document_number": self.document_number,
			"expires_on": self.expires_on or ("is", "not set"),
		}
		if existing := frappe.db.exists("Fleet Document", filters):
			frappe.throw(
				_("This document is already recorded in {0}.").format(existing), frappe.DuplicateEntryError
			)

	def set_company(self):
		self.company = (
			frappe.db.get_value("Vehicle", self.reference_name, "company")
			if self.reference_type == "Vehicle"
			else None
		)


def get_current_documents(filters: dict) -> list[dict]:
	"""Documents the user may read, without those a later renewal replaced."""
	rows = frappe.get_list(
		"Fleet Document",
		filters=filters,
		fields=[
			"name",
			"reference_type",
			"reference_name",
			"document_type",
			"document_number",
			"expires_on",
			"company",
		],
	)
	current = {}
	for row in sorted(rows, key=lambda row: getdate(row.expires_on or "9999-12-31")):
		kind = row.name if row.document_type == "Other" else row.document_type
		current[(row.reference_type, row.reference_name, kind)] = row
	return list(current.values())
