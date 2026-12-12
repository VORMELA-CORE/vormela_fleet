import frappe
from frappe import _
from frappe.model.document import Document

from vormela_fleet.pricing import TIER_DAYS


class VehicleCategory(Document):
	def validate(self):
		if self.rental_item and self.has_value_changed("rental_item"):
			add_rental_units(self.rental_item)


def add_rental_units(item_code: str):
	"""ERPNext takes a weekly or monthly price only for units the item lists."""
	item = frappe.get_doc("Item", item_code)
	if item.is_stock_item or item.stock_uom != "Day":
		frappe.throw(_("The Rental Item must be a non-stock item with Day as its unit of measure."))
	listed = {row.uom for row in item.uoms}
	missing = [unit for unit in TIER_DAYS if unit not in listed]
	for unit in missing:
		# ERPNext does not ship every one of these, Month among them.
		if not frappe.db.exists("UOM", unit):
			frappe.get_doc({"doctype": "UOM", "uom_name": unit}).insert(ignore_permissions=True)
		item.append("uoms", {"uom": unit, "conversion_factor": TIER_DAYS[unit]})
	if missing:
		item.save(ignore_permissions=True)
