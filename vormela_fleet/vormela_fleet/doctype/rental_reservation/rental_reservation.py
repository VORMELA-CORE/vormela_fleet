import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_to_date, cint, flt, get_datetime, getdate, now_datetime

from vormela_fleet import availability, pricing, rules

BLOCKING = ("Held", "Confirmed")
NEXT_STATUSES = {
	None: {"Enquiry", "Held", "Confirmed"},
	"Enquiry": {"Held", "Confirmed", "Cancelled"},
	"Held": {"Confirmed", "Cancelled", "Expired"},
	"Confirmed": {"Cancelled", "No Show"},
}
BOOKING_FIELDS = (
	"status",
	"company",
	"vehicle_category",
	"vehicle",
	"driver",
	"pickup_datetime",
	"return_datetime",
)
PRICE_FIELDS = ("customer", "vehicle_category", "price_list", "pickup_datetime", "return_datetime")
SERVER_FIELDS = ("hold_expires_at", "currency", "estimated_amount", "quotation")


class RentalReservation(Document):
	def validate(self):
		rules.restore_server_fields(self, SERVER_FIELDS)
		self.validate_status_change()
		self.validate_period()
		if self.needs_booking():
			if self.vehicle:
				rules.check_vehicle(self.vehicle, self.vehicle_category, self.company)
			if self.driver:
				rules.check_chauffeur(self.driver, self.return_datetime)
		self.set_hold_expiry()
		self.set_estimate()

	def before_save(self):
		if self.needs_booking():
			self.vehicle = self.booking().reserve()
			rules.warn_expiring_documents(self.vehicle, self.return_datetime)
		elif self.status not in BLOCKING:
			availability.release(self.doctype, self.name)

	def on_trash(self):
		availability.release(self.doctype, self.name)

	def needs_booking(self):
		return self.status in BLOCKING and self.changed(BOOKING_FIELDS)

	def changed(self, fieldnames):
		return self.is_new() or any(self.has_value_changed(fieldname) for fieldname in fieldnames)

	def booking(self):
		return availability.Booking(
			source_type=self.doctype,
			source_name=self.name,
			company=self.company,
			category=self.vehicle_category,
			vehicle=self.vehicle,
			driver=self.driver,
			start=get_datetime(self.pickup_datetime),
			end=get_datetime(self.return_datetime),
			hold_expires_at=self.hold_expires_at,
		)

	def validate_status_change(self):
		previous = self.get_doc_before_save()
		old = previous.status if previous else None
		if old != self.status and self.status not in NEXT_STATUSES.get(old, ()):
			frappe.throw(
				_("A reservation cannot change from {0} to {1}.").format(_(old or "New"), _(self.status))
			)
		if old and old not in NEXT_STATUSES and self.changed(BOOKING_FIELDS):
			frappe.throw(_("This reservation is closed. Create a new one."))
		if self.status == "No Show" and get_datetime(self.pickup_datetime) > now_datetime():
			frappe.throw(_("The pickup time has not passed yet."))

	def validate_period(self):
		end = get_datetime(self.return_datetime)
		if end <= get_datetime(self.pickup_datetime):
			frappe.throw(_("Return must be after Pickup."))
		if self.needs_booking() and end <= now_datetime():
			frappe.throw(_("A period in the past cannot be booked."))

	def set_hold_expiry(self):
		if self.status != "Held":
			self.hold_expires_at = None
		elif self.is_new() or self.has_value_changed("status"):
			hours = cint(frappe.db.get_single_value("Fleet Settings", "reservation_hold_hours"))
			self.hold_expires_at = add_to_date(now_datetime(), hours=hours)

	def set_estimate(self):
		if not self.changed(PRICE_FIELDS):
			return
		self.price_list = self.price_list or frappe.db.get_single_value(
			"Selling Settings", "selling_price_list"
		)
		self.currency = self.price_list and frappe.db.get_value("Price List", self.price_list, "currency")
		self.estimated_amount = sum(quantity * rate for _unit, quantity, rate in self.price_lines())

	def price_lines(self):
		item = frappe.db.get_value("Vehicle Category", self.vehicle_category, "rental_item")
		if not item or not self.price_list:
			return []
		grace = cint(frappe.db.get_single_value("Fleet Settings", "return_grace_minutes"))
		days = pricing.rental_days(
			get_datetime(self.pickup_datetime), get_datetime(self.return_datetime), grace
		)
		rates = pricing.get_rates(item, self.price_list, self.customer, getdate(self.pickup_datetime))
		return pricing.cheapest_lines(days, rates)

	@frappe.whitelist(methods=["POST"])
	def make_quotation(self) -> str:
		# The stored record, not the copy the browser sent, and locked so a double click cannot quote twice.
		reservation = frappe.get_doc(self.doctype, self.name, for_update=True)
		reservation.check_permission("write")
		existing = reservation.quotation
		if existing and frappe.db.get_value("Quotation", existing, "docstatus") != 2:
			return existing

		lines = reservation.price_lines()
		if not lines:
			frappe.throw(_("Set a Rental Item on the category and its prices in the Price List."))
		item = frappe.db.get_value("Vehicle Category", reservation.vehicle_category, "rental_item")
		quotation = frappe.get_doc(
			{
				"doctype": "Quotation",
				"quotation_to": "Customer",
				"party_name": reservation.customer,
				"company": reservation.company,
				"order_type": "Sales",
				"selling_price_list": reservation.price_list,
				"items": [reservation.quotation_row(item, *line) for line in lines],
			}
		).insert()
		self.db_set("quotation", quotation.name)
		return quotation.name

	def quotation_row(self, item, unit, quantity, rate):
		# ERPNext refuses two rows of one item unless their descriptions differ.
		description = _("{0} rental, {1} rate, {2} to {3}").format(
			self.vehicle_category,
			_(unit),
			frappe.format(self.pickup_datetime, "Datetime"),
			frappe.format(self.return_datetime, "Datetime"),
		)
		return {
			"item_code": item,
			"description": description,
			"uom": unit,
			"qty": quantity,
			"rate": flt(rate),
		}


def expire_holds():
	filters = {"status": "Held", "hold_expires_at": ("<=", now_datetime())}
	for name in frappe.get_all("Rental Reservation", filters=filters, pluck="name"):
		frappe.db.savepoint("expire_hold")
		try:
			reservation = frappe.get_doc("Rental Reservation", name)
			reservation.status = "Expired"
			reservation.save(ignore_permissions=True)
		except Exception:
			frappe.db.rollback(save_point="expire_hold")
			reservation.log_error("Could not expire the hold")
