import frappe
from frappe.model.document import Document


class FleetAllocation(Document):
	pass


def on_doctype_update():
	# Without it the locking overlap check would lock far more than one resource.
	frappe.db.add_index("Fleet Allocation", ["resource_type", "resource", "from_datetime"])
