import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, get_datetime, getdate, now_datetime

from vormela_fleet import availability, billing, deposits, pricing, rules

PRICE_FIELDS = ("customer", "vehicle_category", "price_list", "start_datetime", "end_datetime")
SERVER_FIELDS = ("handed_over_at", "odometer_out", "returned_at", "odometer_in")
RATE_FIELDS = {"Day": "day_rate", "Week": "week_rate", "Month": "month_rate"}


class RentalContract(Document):
	def validate(self):
		rules.restore_server_fields(self, SERVER_FIELDS)
		self.status = "Draft"
		self.validate_period()
		self.validate_reservation()
		if self.vehicle:
			rules.check_vehicle(self.vehicle, self.vehicle_category, self.company)
		if self.driver:
			rules.check_chauffeur(self.driver, self.end_datetime)
		self.validate_drivers()
		if self.is_new() or any(self.has_value_changed(fieldname) for fieldname in PRICE_FIELDS):
			self.set_price()
		self.set_totals()

	def before_submit(self):
		if get_datetime(self.end_datetime) <= now_datetime():
			frappe.throw(_("Due Back is in the past."))
		if not self.rental_amount:
			frappe.throw(_("There is no price. Add rates to the Price List or ask a rental manager."))
		self.status = "Confirmed"
		replaces = ("Rental Reservation", self.reservation) if self.reservation else None
		self.vehicle = self.booking(replaces=replaces).reserve()
		rules.warn_expiring_documents(self.vehicle, self.end_datetime)

	def on_submit(self):
		if self.reservation:
			frappe.db.set_value("Rental Reservation", self.reservation, "status", "Converted")

	def onload(self):
		if self.docstatus == 1 and frappe.has_permission("Sales Invoice", "read"):
			summary = billing.get_summary(self)
			summary["deposit_held"] = deposits.held(self.name, self.company)
			self.set_onload("billing", summary)

	def before_update_after_submit(self):
		self.validate_charges()
		self.set_totals()
		self.check_billed()

	def check_billed(self):
		if flt(billing.billed_amount(self.name) - self.total_amount, 2) > 0:
			frappe.throw(_("More than this is already invoiced. Cancel or credit the invoice first."))

	def on_update_after_submit(self):
		self.mark_damage()

	def before_cancel(self):
		if self.handed_over_at:
			frappe.throw(_("The vehicle was handed over. Cancel its inspections first."))
		self.status = "Cancelled"

	def on_cancel(self):
		availability.release(self.doctype, self.name)

	def validate_period(self):
		if get_datetime(self.end_datetime) <= get_datetime(self.start_datetime):
			frappe.throw(_("Due Back must be after Start."))

	def validate_reservation(self):
		if not self.reservation:
			return
		# Locked so that two contracts cannot take one reservation at the same moment.
		reservation = frappe.db.get_value(
			"Rental Reservation",
			self.reservation,
			["status", "customer", "company"],
			as_dict=True,
			for_update=True,
		)
		if (reservation.customer, reservation.company) != (self.customer, self.company):
			frappe.throw(_("Reservation {0} is for another customer or company.").format(self.reservation))
		# Converted is allowed so that a cancelled contract can be replaced.
		if reservation.status not in ("Confirmed", "Converted"):
			frappe.throw(_("Reservation {0} is not confirmed.").format(self.reservation))
		filters = {"reservation": self.reservation, "name": ("!=", self.name), "docstatus": ("<", 2)}
		if other := frappe.db.get_value(self.doctype, filters, "name", for_update=True):
			frappe.throw(_("Reservation {0} already has contract {1}.").format(self.reservation, other))

	def validate_drivers(self):
		for row in self.drivers:
			kind, customer = frappe.db.get_value("Driver", row.driver, ["vf_driver_kind", "vf_customer"])
			if kind == "Customer" and customer != self.customer:
				frappe.throw(_("Driver {0} belongs to another customer.").format(row.driver))

	def check_licences(self, until):
		if not self.drivers and not self.driver:
			frappe.throw(_("Add the renter's driver, or a chauffeur, before handover."))
		for row in self.drivers:
			driver = frappe.db.get_value(
				"Driver", row.driver, ["status", "license_number", "expiry_date"], as_dict=True
			)
			if driver.status != "Active":
				frappe.throw(_("Driver {0} is not active.").format(row.driver))
			if not driver.license_number or not driver.expiry_date:
				frappe.throw(_("Record the licence number and expiry of driver {0}.").format(row.driver))
			if getdate(driver.expiry_date) < getdate(until):
				frappe.throw(_("The driving licence of {0} expires before the return.").format(row.driver))

	def set_price(self):
		self.price_list = self.price_list or frappe.db.get_single_value(
			"Selling Settings", "selling_price_list"
		)
		category = frappe.get_cached_doc("Vehicle Category", self.vehicle_category)
		self.currency = (
			(self.price_list and frappe.db.get_value("Price List", self.price_list, "currency"))
			or category.terms_currency
			or frappe.get_cached_value("Company", self.company, "default_currency")
		)
		if (category.deposit_amount or category.excess_km_rate) and category.terms_currency != self.currency:
			frappe.throw(
				_("The terms of {0} are in {1}. Choose a Price List in that currency.").format(
					category.name, category.terms_currency
				)
			)
		for fieldname in ("deposit_amount", "included_km_per_day", "excess_km_rate"):
			self.set(fieldname, category.get(fieldname))

		rates = {}
		if category.rental_item and self.price_list:
			rates = pricing.get_rates(
				category.rental_item, self.price_list, self.customer, getdate(self.start_datetime)
			)
		for unit, fieldname in RATE_FIELDS.items():
			self.set(fieldname, rates.get(unit, 0))
		self.rental_amount = pricing.total(self.days(self.start_datetime, self.end_datetime), rates)

	def rates(self):
		return {unit: flt(self.get(field)) for unit, field in RATE_FIELDS.items() if self.get(field)}

	def days(self, start, end):
		grace = cint(frappe.db.get_single_value("Fleet Settings", "return_grace_minutes"))
		return pricing.rental_days(get_datetime(start), get_datetime(end), grace)

	def set_totals(self):
		self.total_charges = sum(flt(row.amount) for row in self.charges)
		self.total_amount = flt(self.rental_amount) + self.total_charges

	def validate_charges(self):
		damages = [row.damage for row in self.charges if row.damage]
		if len(damages) != len(set(damages)):
			frappe.throw(_("Each damage can be charged once."))
		for row in self.charges:
			if not flt(row.amount) or (flt(row.amount) < 0 and row.charge_type != "Adjustment"):
				frappe.throw(
					_("Row {0}: only an Adjustment may be negative, and no charge zero.").format(row.idx)
				)
			if row.damage:
				self.validate_damage_charge(row)

	def validate_damage_charge(self, row):
		if frappe.db.get_value("Vehicle Damage", row.damage, "vehicle") != self.vehicle:
			frappe.throw(_("Damage {0} is of another vehicle.").format(row.damage))
		filters = {"damage": row.damage, "parent": ("!=", self.name), "docstatus": 1}
		if other := frappe.db.get_value("Rental Contract Charge", filters, "parent"):
			frappe.throw(_("Damage {0} is already charged on {1}.").format(row.damage, other))

	def mark_damage(self):
		previous = {row.damage for row in self.get_doc_before_save().charges if row.damage}
		current = {row.damage for row in self.charges if row.damage}
		for damage in current - previous:
			frappe.db.set_value("Vehicle Damage", damage, "status", "Charged")
		for damage in previous - current:
			frappe.db.set_value("Vehicle Damage", {"name": damage, "status": "Charged"}, "status", "Open")

	def booking(self, end=None, **values):
		start = get_datetime(self.start_datetime)
		if self.handed_over_at:
			start = min(start, get_datetime(self.handed_over_at))
		return availability.Booking(
			**{
				"source_type": self.doctype,
				"source_name": self.name,
				"company": self.company,
				"category": self.vehicle_category,
				"vehicle": self.vehicle,
				"driver": self.driver,
				"start": start,
				"end": get_datetime(end or self.end_datetime),
				**values,
			}
		)

	@frappe.whitelist(methods=["POST"])
	def extend_rental(self, end_datetime: str):
		contract = frappe.get_doc(self.doctype, self.name, for_update=True)
		contract.check_permission("submit")
		end = get_datetime(end_datetime)
		if contract.status not in ("Confirmed", "Active"):
			frappe.throw(_("Only a confirmed or active rental can be extended."))
		if end <= max(get_datetime(contract.end_datetime), now_datetime()):
			frappe.throw(_("The new date must be later than now and the current Due Back."))
		if contract.driver:
			rules.check_chauffeur(contract.driver, end)
		if contract.status == "Active":
			contract.check_licences(end)

		contract.booking(end=end, is_out=contract.status == "Active").reserve()
		rules.warn_expiring_documents(contract.vehicle, end)
		added = pricing.total(contract.days(contract.start_datetime, end), contract.rates()) - pricing.total(
			contract.days(contract.start_datetime, contract.end_datetime), contract.rates()
		)
		note = _("Extended from {0} to {1}.").format(
			frappe.format(contract.end_datetime, "Datetime"), frappe.format(end, "Datetime")
		)
		rental_amount = flt(contract.rental_amount) + added
		contract.db_set(
			{
				"end_datetime": end,
				"rental_amount": rental_amount,
				"total_amount": rental_amount + flt(contract.total_charges),
			}
		)
		contract.add_comment("Info", note)

	def hand_over(self, inspection):
		if self.status != "Confirmed":
			frappe.throw(_("Only a confirmed contract can be handed over."))
		at = get_datetime(inspection.inspected_at)
		if get_datetime(self.end_datetime) <= at:
			frappe.throw(_("The rental period is over. Extend the contract first."))
		rules.check_vehicle(self.vehicle, self.vehicle_category, self.company)
		rules.check_roadworthy(self.vehicle, self.end_datetime)
		if self.driver:
			rules.check_chauffeur(self.driver, self.end_datetime)
		self.check_licences(self.end_datetime)
		self.handed_over_at = at
		self.booking(is_out=True).reserve()
		self.db_set({"status": "Active", "handed_over_at": at, "odometer_out": inspection.odometer})

	def undo_handover(self):
		if self.status != "Active":
			frappe.throw(_("Cancel the return inspection first."))
		self.db_set({"status": "Confirmed", "handed_over_at": None, "odometer_out": 0})
		self.booking().reserve()

	def receive_back(self, inspection):
		if self.status != "Active":
			frappe.throw(_("Only a handed over vehicle can be returned."))
		at = get_datetime(inspection.inspected_at)
		if at < get_datetime(self.handed_over_at):
			frappe.throw(_("The return cannot be before the handover."))
		if inspection.odometer < self.odometer_out:
			frappe.throw(_("The odometer cannot be below {0} km.").format(self.odometer_out))
		availability.check_in(self.doctype, self.name, self.vehicle_category, self.vehicle, at)
		self.db_set({"status": "Returned", "returned_at": at, "odometer_in": inspection.odometer})
		for charge_type, amount, reason in self.calculated_charges():
			self.append(
				"charges",
				{"charge_type": charge_type, "amount": amount, "reason": reason, "is_automatic": 1},
			)
		self.save(ignore_permissions=True)

	def undo_return(self):
		if self.status != "Returned":
			frappe.throw(_("This rental is not returned."))
		self.booking(is_out=True).reserve()
		self.db_set({"status": "Active", "returned_at": None, "odometer_in": 0})
		self.set("charges", [row for row in self.charges if not row.is_automatic])
		self.save(ignore_permissions=True)

	def calculated_charges(self):
		agreed = self.days(self.start_datetime, self.end_datetime)
		start = min(get_datetime(self.start_datetime), get_datetime(self.handed_over_at))
		used = max(self.days(start, self.returned_at), agreed)
		extra = pricing.total(used, self.rates()) - pricing.total(agreed, self.rates())
		if extra > 0:
			yield "Extra Time", extra, _("{0} days used, {1} agreed.").format(used, agreed)

		if not self.included_km_per_day:
			return
		km = self.odometer_in - self.odometer_out - self.included_km_per_day * used
		if km > 0 and self.excess_km_rate:
			yield (
				"Excess Km",
				km * flt(self.excess_km_rate),
				_("{0} km over the included distance.").format(km),
			)
