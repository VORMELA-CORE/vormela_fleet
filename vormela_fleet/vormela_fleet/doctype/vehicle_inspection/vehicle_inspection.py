import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_to_date, get_datetime, now_datetime

from vormela_fleet import rules

CHECKLIST = (
	"Exterior",
	"Interior",
	"Tyres and Spare Wheel",
	"Jack and Tools",
	"Keys",
	"Vehicle Documents",
)


class VehicleInspection(Document):
	def validate(self):
		if self.inspection_type == "Periodic":
			self.set_from_vehicle()
		else:
			self.set_from_contract()
		if get_datetime(self.inspected_at) > add_to_date(now_datetime(), minutes=5):
			frappe.throw(_("The inspection time is in the future."))
		if not self.items:
			self.set_checklist()

	def set_from_vehicle(self):
		self.rental_contract = None
		category, self.company = frappe.db.get_value("Vehicle", self.vehicle, ["vf_category", "company"])
		if not category:
			frappe.throw(_("Give vehicle {0} a category to manage it in the fleet.").format(self.vehicle))

	def check_contract_access(self):
		# Whoever cannot see rentals must not move one through its inspections.
		if not self.flags.ignore_permissions:
			frappe.has_permission("Rental Contract", "read", self.rental_contract, throw=True)

	def set_from_contract(self):
		self.check_contract_access()
		contract = frappe.db.get_value(
			"Rental Contract", self.rental_contract, ["docstatus", "vehicle", "company"], as_dict=True
		)
		if contract.docstatus != 1:
			frappe.throw(_("Confirm the contract first."))
		self.vehicle, self.company = contract.vehicle, contract.company

	def set_checklist(self):
		if self.inspection_type == "Return" and (handover := self.handover()):
			for row in frappe.get_doc(self.doctype, handover).items:
				self.append("items", {"item": row.item, "is_ok": row.is_ok, "remarks": row.remarks})
		else:
			for item in CHECKLIST:
				self.append("items", {"item": _(item), "is_ok": 1})

	def handover(self):
		filters = {"rental_contract": self.rental_contract, "inspection_type": "Handover", "docstatus": 1}
		return frappe.db.get_value(self.doctype, filters)

	def before_submit(self):
		# A backdated return would drop the late charge, so only a manager may set the time.
		if 1 not in self.get_permlevel_access():
			self.inspected_at = now_datetime()

	def on_submit(self):
		if self.inspection_type == "Handover":
			self.contract().hand_over(self)
		elif self.inspection_type == "Return":
			self.contract().receive_back(self)
			self.warn_less_fuel()
		previous = rules.record_odometer(self.vehicle, self.odometer, self.inspection_type != "Return")
		self.db_set("previous_odometer", previous)

	def before_cancel(self):
		# Cancelling does not run validate.
		if self.inspection_type != "Periodic":
			self.check_contract_access()

	def on_cancel(self):
		if self.inspection_type == "Handover":
			self.contract().undo_handover()
		elif self.inspection_type == "Return":
			self.contract().undo_return()
		rules.revert_odometer(self.vehicle, self.odometer, self.previous_odometer)

	def contract(self):
		return frappe.get_doc("Rental Contract", self.rental_contract, for_update=True)

	def warn_less_fuel(self):
		handover = self.handover()
		before = handover and frappe.db.get_value(self.doctype, handover, "fuel_level")
		levels = self.meta.get_field("fuel_level").options.split("\n")
		if before and levels.index(self.fuel_level) < levels.index(before):
			frappe.msgprint(
				_("Fuel was {0} at handover and is {1} now. A rental manager can add a Fuel charge.").format(
					_(before), _(self.fuel_level)
				),
				indicator="orange",
			)
