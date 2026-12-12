import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, now_datetime

from vormela_fleet import availability, rules

SERVER_FIELDS = (
	"out_at",
	"odometer_out",
	"returned_at",
	"odometer_in",
	"distance",
	"previous_odometer",
)


class FleetAssignment(Document):
	def validate(self):
		rules.restore_server_fields(self, SERVER_FIELDS)
		self.status = "Draft"
		if self.to_datetime and get_datetime(self.to_datetime) <= get_datetime(self.from_datetime):
			frappe.throw(_("Until must be after From."))
		self.validate_vehicle()
		self.validate_assignee()
		if self.driver:
			rules.check_chauffeur(self.driver, self.to_datetime)

	def before_submit(self):
		if self.to_datetime and get_datetime(self.to_datetime) <= now_datetime():
			frappe.throw(_("A period in the past cannot be booked."))
		self.status = "Reserved"
		self.booking().reserve()

	def before_cancel(self):
		self.status = "Cancelled"

	def on_cancel(self):
		with availability.locked(self.vehicle_category, self.vehicle):
			availability.release(self.doctype, self.name)
			if self.out_at:
				reading = self.odometer_in or self.odometer_out
				rules.revert_odometer(self.vehicle, reading, self.previous_odometer)

	def validate_vehicle(self):
		self.vehicle_category = frappe.db.get_value("Vehicle", self.vehicle, "vf_category")
		if not self.vehicle_category:
			frappe.throw(_("Give vehicle {0} a category to manage it in the fleet.").format(self.vehicle))
		rules.check_vehicle(self.vehicle, self.vehicle_category, self.company)

	def validate_assignee(self):
		if not self.employee and not self.department:
			frappe.throw(_("Choose an Employee or a Department."))
		if self.employee:
			company, status = frappe.db.get_value("Employee", self.employee, ["company", "status"])
			if company != self.company or status != "Active":
				frappe.throw(_("{0} is not an active employee of {1}.").format(self.employee, self.company))
		if self.department:
			company = frappe.db.get_value("Department", self.department, "company")
			if company and company != self.company:
				frappe.throw(_("Department {0} belongs to another company.").format(self.department))

	def booking(self, **values):
		start = get_datetime(self.from_datetime)
		if self.out_at:
			start = min(start, get_datetime(self.out_at))
		return availability.Booking(
			**{
				"source_type": self.doctype,
				"source_name": self.name,
				"company": self.company,
				"category": self.vehicle_category,
				"vehicle": self.vehicle,
				"driver": self.driver,
				"start": start,
				"end": get_datetime(self.to_datetime) if self.to_datetime else None,
				**values,
			}
		)

	@frappe.whitelist(methods=["POST"])
	def check_out(self, odometer: int):
		assignment = rules.lock_in_status(
			self, ("Reserved",), _("Only a reserved vehicle can be checked out.")
		)
		now = now_datetime()
		if assignment.to_datetime and get_datetime(assignment.to_datetime) <= now:
			frappe.throw(_("The period is over. Change the return date first."))
		rules.check_vehicle(assignment.vehicle, assignment.vehicle_category, assignment.company)
		rules.check_roadworthy(assignment.vehicle, assignment.to_datetime)
		if assignment.driver:
			rules.check_chauffeur(assignment.driver, assignment.to_datetime)
		assignment.out_at = now
		assignment.booking(is_out=True).reserve()
		previous = rules.record_odometer(assignment.vehicle, odometer, at_least_current=True)
		assignment.db_set(
			{"status": "Out", "out_at": now, "odometer_out": odometer, "previous_odometer": previous}
		)

	@frappe.whitelist(methods=["POST"])
	def check_in(self, odometer: int):
		assignment = rules.lock_in_status(self, ("Out",), _("Only a checked out vehicle can be checked in."))
		if odometer < assignment.odometer_out:
			frappe.throw(_("The odometer cannot be below {0} km.").format(assignment.odometer_out))
		now = now_datetime()
		availability.check_in(self.doctype, self.name, assignment.vehicle_category, assignment.vehicle, now)
		rules.record_odometer(assignment.vehicle, odometer)
		assignment.db_set(
			{
				"status": "Returned",
				"returned_at": now,
				"odometer_in": odometer,
				"distance": odometer - assignment.odometer_out,
			}
		)

	@frappe.whitelist(methods=["POST"])
	def change_return(self, to_datetime: str | None = None):
		assignment = rules.lock_in_status(self, ("Reserved", "Out"), _("This assignment is closed."))
		end = get_datetime(to_datetime) if to_datetime else None
		if end and end <= max(get_datetime(assignment.from_datetime), now_datetime()):
			frappe.throw(_("The new date must be later than now and From."))
		if assignment.driver:
			rules.check_chauffeur(assignment.driver, end)
		assignment.booking(end=end, is_out=assignment.status == "Out").reserve()
		assignment.db_set("to_datetime", end)
		assignment.add_comment(
			"Info",
			_("Until changed to {0}.").format(frappe.format(end, "Datetime") if end else _("no end")),
		)
