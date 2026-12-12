import frappe
from frappe.desk.query_report import run
from frappe.tests import IntegrationTestCase
from frappe.utils import add_to_date, get_datetime, now_datetime

from vormela_fleet.tests.utils import (
	make_category,
	make_company,
	make_document,
	make_driver,
	make_fleet_vehicle,
	make_reservation,
	make_user,
)
from vormela_fleet.vormela_fleet.doctype.rental_reservation.rental_reservation import expire_holds


class IntegrationTestReservation(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def setUp(self):
		self.category = make_category(f"Class {self._testMethodName}")
		frappe.db.set_value("Vehicle Category", self.category, "turnaround_minutes", 0)
		self.vehicle = self.add_vehicle("A")

	def tearDown(self):
		frappe.db.rollback()

	def test_overlap_is_rejected_and_back_to_back_is_not(self):
		first = self.reserve(vehicle=self.vehicle)
		self.assertRaises(frappe.ValidationError, self.reserve, vehicle=self.vehicle, start=2)
		self.reserve(vehicle=self.vehicle, pickup_datetime=first.return_datetime, start=3)

	def test_turnaround_blocks_the_next_pickup(self):
		frappe.db.set_value("Vehicle Category", self.category, "turnaround_minutes", 120)
		first = self.reserve()
		soon = add_to_date(first.return_datetime, minutes=60)
		self.assertRaises(frappe.ValidationError, self.reserve, pickup_datetime=soon, start=3)
		self.reserve(pickup_datetime=add_to_date(first.return_datetime, minutes=120), start=3)

	def test_any_free_vehicle_of_the_category_is_assigned(self):
		second = self.add_vehicle("B")
		self.assertEqual(self.reserve().vehicle, self.vehicle)
		self.assertEqual(self.reserve().vehicle, second)
		self.assertRaises(frappe.ValidationError, self.reserve)

	def test_enquiry_blocks_nothing(self):
		self.reserve(status="Enquiry")
		self.reserve()

	def test_cancelling_and_deleting_release_the_vehicle(self):
		first = self.reserve()
		first.status = "Cancelled"
		first.save()
		self.reserve().delete()
		self.reserve()

	def test_expired_hold_is_free_and_gets_closed(self):
		held = self.reserve(status="Held")
		self.assertTrue(held.hold_expires_at)
		self.assertRaises(frappe.ValidationError, self.reserve)

		past = add_to_date(now_datetime(), hours=-1)
		held.db_set("hold_expires_at", past)
		frappe.db.set_value("Fleet Allocation", {"source_name": held.name}, "hold_expires_at", past)
		self.reserve(status="Enquiry")
		expire_holds()
		self.assertEqual(frappe.db.get_value("Rental Reservation", held.name, "status"), "Expired")
		self.reserve()

	def test_server_set_values_cannot_be_forged(self):
		held = self.reserve(status="Held")
		expires, amount = held.hold_expires_at, held.estimated_amount
		held.update({"hold_expires_at": add_to_date(now_datetime(), days=365), "estimated_amount": 1})
		held.save()
		held.reload()
		self.assertEqual((held.hold_expires_at, held.estimated_amount), (get_datetime(expires), amount))

	def test_overdue_vehicle_takes_no_new_booking(self):
		first = self.reserve()
		frappe.db.set_value(
			"Fleet Allocation",
			{"source_name": first.name},
			{
				"from_datetime": add_to_date(now_datetime(), days=-3),
				"to_datetime": add_to_date(now_datetime(), hours=-1),
				"is_out": 1,
			},
		)
		self.assertRaises(frappe.ValidationError, self.reserve, start=10)

	def test_extension_is_checked(self):
		first = self.reserve()
		self.reserve(start=5)
		first.return_datetime = add_to_date(first.return_datetime, days=1)
		first.save()
		first.return_datetime = add_to_date(first.return_datetime, days=3)
		self.assertRaises(frappe.ValidationError, first.save)

	def test_status_moves_only_forward(self):
		reservation = self.reserve()
		reservation.status = "Held"
		self.assertRaises(frappe.ValidationError, reservation.save)
		reservation.reload()
		reservation.status = "No Show"
		self.assertRaises(frappe.ValidationError, reservation.save)
		reservation.reload()
		reservation.status = "Cancelled"
		reservation.save()
		reservation.return_datetime = add_to_date(reservation.return_datetime, days=1)
		self.assertRaises(frappe.ValidationError, reservation.save)

	def test_period_must_be_ordered_and_not_past(self):
		self.assertRaises(frappe.ValidationError, self.reserve, days=-1)
		self.assertRaises(frappe.ValidationError, self.reserve, start=-5)

	def test_vehicle_must_fit_the_booking(self):
		other = make_fleet_vehicle("FIT-OTHER", self.company).name
		self.assertRaises(frappe.ValidationError, self.reserve, vehicle=other)
		frappe.db.set_value("Vehicle", self.vehicle, "vf_status", "Out of Service")
		self.assertRaises(frappe.ValidationError, self.reserve, vehicle=self.vehicle)
		self.assertRaises(frappe.ValidationError, self.reserve)

	def test_chauffeur_rules(self):
		driver = make_driver("Bilal Ahmed")
		self.add_vehicle("B")
		self.reserve(driver=driver)
		self.assertRaises(frappe.ValidationError, self.reserve, driver=driver)

		expired = make_driver("Old Licence", expiry_date=now_datetime().date())
		self.assertRaises(frappe.ValidationError, self.reserve, driver=expired, start=5)

	def test_expiring_insurance_warns(self):
		make_document(self.vehicle, expires_on=add_to_date(now_datetime().date(), days=1))
		frappe.clear_messages()
		self.reserve(start=3)
		self.assertIn("Insurance", str(frappe.get_message_log()))

	def test_availability_report(self):
		free = self.add_vehicle("B")
		booking = self.reserve()
		filters = {
			"company": self.company,
			"category": self.category,
			"from_datetime": booking.pickup_datetime,
			"to_datetime": booking.return_datetime,
		}
		rows = run("Vehicle Availability", filters=filters, ignore_prepared_report=True)["result"]
		self.assertEqual(
			[(row["name"], row["availability"], row.get("source_name")) for row in rows],
			[(self.vehicle, "Booked", booking.name), (free, "Available", None)],
		)

	def test_agent_with_role_profile_books_but_cannot_touch_allocations(self):
		agent = make_user("res.agent@example.com", "Fleet Rental Agent", "Sales User")
		with self.set_user(agent):
			reservation = self.reserve()
			self.assertTrue(reservation.has_permission("write"))
			for ptype in ("create", "write", "delete"):
				self.assertFalse(frappe.has_permission("Fleet Allocation", ptype), ptype)
		driver = make_user("res.driver@example.com", "Fleet Driver")
		self.assertFalse(frappe.has_permission("Rental Reservation", "read", user=driver))

	def reserve(self, start=1, days=2, **values):
		return make_reservation(self.company, self.category, start, days, **values)

	def add_vehicle(self, suffix):
		plate = f"{self._testMethodName[5:25]}-{suffix}".upper()
		return make_fleet_vehicle(plate, self.company, vf_category=self.category).name
