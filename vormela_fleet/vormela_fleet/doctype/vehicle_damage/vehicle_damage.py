import frappe
from frappe import _
from frappe.model.document import Document


class VehicleDamage(Document):
	def validate(self):
		if self.is_new():
			self.status = "Open"
		if self.inspection:
			contract = frappe.db.get_value("Vehicle Inspection", self.inspection, "rental_contract")
			self.rental_contract = self.rental_contract or contract
			if self.rental_contract != contract:
				frappe.throw(_("The inspection belongs to another contract."))
		if (
			self.rental_contract
			and frappe.db.get_value("Rental Contract", self.rental_contract, "vehicle") != self.vehicle
		):
			frappe.throw(_("The contract is for another vehicle."))
