import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, now_datetime

from vormela_fleet import availability, rules

SERVER_FIELDS = ("started_at", "completed_at", "odometer", "previous_odometer", "work_done")


class VehicleMaintenance(Document):
	def validate(self):
		rules.restore_server_fields(self, SERVER_FIELDS)
		self.status = "Draft"
		if self.maintenance_type != "Service":
			self.service = None
		if self.to_datetime and get_datetime(self.to_datetime) <= get_datetime(self.from_datetime):
			frappe.throw(_("Until must be after From."))
		self.validate_vehicle()

	def validate_vehicle(self):
		vehicle = frappe.db.get_value(
			"Vehicle", self.vehicle, ["vf_category", "company", "vf_status"], as_dict=True
		)
		if not vehicle.vf_category:
			frappe.throw(_("Give vehicle {0} a category to manage it in the fleet.").format(self.vehicle))
		if vehicle.vf_status in ("Sold", "Returned to Owner"):
			frappe.throw(_("Vehicle {0} has left the fleet.").format(self.vehicle))
		self.vehicle_category, self.company = vehicle.vf_category, vehicle.company

	def before_submit(self):
		if self.to_datetime and get_datetime(self.to_datetime) <= now_datetime():
			frappe.throw(_("A period in the past cannot be booked."))
		self.status = "Scheduled"
		self.booking().reserve()

	def before_cancel(self):
		self.status = "Cancelled"

	def on_cancel(self):
		# The workshop's bill stays real when the record is withdrawn.
		self.ignore_linked_doctypes = ["Purchase Invoice"]
		with availability.locked(self.vehicle_category, self.vehicle):
			availability.release(self.doctype, self.name)
			if self.completed_at:
				rules.revert_odometer(self.vehicle, self.odometer, self.previous_odometer)

	def booking(self, **values):
		start = get_datetime(self.from_datetime)
		if self.started_at:
			start = min(start, get_datetime(self.started_at))
		return availability.Booking(
			**{
				"source_type": self.doctype,
				"source_name": self.name,
				"company": self.company,
				"category": self.vehicle_category,
				"vehicle": self.vehicle,
				"start": start,
				"end": get_datetime(self.to_datetime) if self.to_datetime else None,
				**values,
			}
		)

	@frappe.whitelist(methods=["POST"])
	def start_work(self):
		job = rules.lock_in_status(self, ("Scheduled",), _("Only scheduled work can be started."))
		now = now_datetime()
		if job.to_datetime and get_datetime(job.to_datetime) <= now:
			frappe.throw(_("The period is over. Change the end first."))
		job.started_at = now
		job.booking(is_out=True).reserve()
		job.db_set({"status": "In Progress", "started_at": now})

	@frappe.whitelist(methods=["POST"])
	def complete(self, odometer: int, work_done: str | None = None):
		job = rules.lock_in_status(self, ("In Progress",), _("Only work in progress can be completed."))
		now = now_datetime()
		availability.check_in(self.doctype, self.name, job.vehicle_category, job.vehicle, now)
		previous = rules.record_odometer(job.vehicle, odometer, at_least_current=True)
		job.db_set(
			{
				"status": "Completed",
				"completed_at": now,
				"odometer": odometer,
				"previous_odometer": previous,
				"work_done": work_done,
			}
		)

	@frappe.whitelist(methods=["POST"])
	def change_end(self, to_datetime: str | None = None):
		job = rules.lock_in_status(self, ("Scheduled", "In Progress"), _("This work is closed."))
		end = get_datetime(to_datetime) if to_datetime else None
		if end and end <= max(get_datetime(job.from_datetime), now_datetime()):
			frappe.throw(_("The new date must be later than now and From."))
		job.booking(end=end, is_out=job.status == "In Progress").reserve()
		job.db_set("to_datetime", end)
		job.add_comment(
			"Info",
			_("Until changed to {0}.").format(frappe.format(end, "Datetime") if end else _("no end")),
		)
