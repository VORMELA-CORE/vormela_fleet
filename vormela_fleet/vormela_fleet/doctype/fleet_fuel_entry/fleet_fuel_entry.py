import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_to_date, get_datetime, now_datetime

from vormela_fleet import permissions, rules


class FleetFuelEntry(Document):
	def validate(self):
		rules.restore_server_fields(self, ("previous_odometer",))
		if permissions.sees_own_only(self.doctype, frappe.session.user):
			self.limit_driver()
		if get_datetime(self.filled_at) > add_to_date(now_datetime(), minutes=5):
			frappe.throw(_("The time is in the future."))
		vehicle = frappe.db.get_value("Vehicle", self.vehicle, ["vf_category", "company"], as_dict=True)
		if not vehicle.vf_category:
			frappe.throw(_("Give vehicle {0} a category to manage it in the fleet.").format(self.vehicle))
		self.company = vehicle.company
		self.validate_invoice()

	def limit_driver(self):
		"""A driver records fuel now, for a vehicle they have now, and cannot move it in time."""
		if previous := self.get_doc_before_save():
			self.filled_at = previous.filled_at
			return
		if self.vehicle not in permissions.held_vehicles(frappe.session.user):
			frappe.throw(_("You can record fuel only for a vehicle you have now."), frappe.PermissionError)
		self.filled_at = now_datetime()

	def validate_invoice(self):
		if not self.purchase_invoice:
			return
		company, docstatus, vehicle = frappe.db.get_value(
			"Purchase Invoice", self.purchase_invoice, ["company", "docstatus", "vf_vehicle"]
		)
		if company != self.company or docstatus == 2:
			frappe.throw(_("Choose a Purchase Invoice of {0} that is not cancelled.").format(self.company))
		if vehicle and vehicle != self.vehicle:
			frappe.throw(_("Purchase Invoice {0} is for vehicle {1}.").format(self.purchase_invoice, vehicle))

	def after_insert(self):
		self.db_set("previous_odometer", rules.record_odometer(self.vehicle, self.odometer))

	def on_trash(self):
		rules.revert_odometer(self.vehicle, self.odometer, self.previous_odometer)
