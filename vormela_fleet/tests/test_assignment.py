import frappe
from frappe.desk.reportview import execute as reportview
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime, nowdate

from vormela_fleet.tests.utils import (
	ensure,
	make_category,
	make_company,
	make_document,
	make_driver,
	make_fleet_vehicle,
	make_reservation,
	make_user,
	make_vehicle,
)


class IntegrationTestAssignment(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def setUp(self):
		self.category = make_category(f"Pool {self._testMethodName}")
		frappe.db.set_value("Vehicle Category", self.category, "turnaround_minutes", 0)
		self.vehicle = self.add_vehicle("A")
		self.employee = self.add_employee("Nadia")

	def tearDown(self):
		frappe.db.rollback()

	def test_check_out_and_in_records_the_usage(self):
		assignment = self.assign()
		self.assertEqual(assignment.status, "Reserved")
		assignment.check_out(1010)
		assignment.reload()
		self.assertEqual((assignment.status, self.allocation(assignment).is_out), ("Out", 1))
		self.assertRaises(frappe.ValidationError, assignment.check_in, 1005)
		assignment.check_in(1200)
		assignment.reload()
		self.assertEqual((assignment.status, assignment.distance), ("Returned", 190))
		self.assertEqual(frappe.db.get_value("Vehicle", self.vehicle, "last_odometer"), 1200)
		self.assertEqual(self.allocation(assignment).is_out, 0)
		self.reserve(start=1)

	def test_open_ended_assignment_blocks_all_later_time(self):
		assignment = self.assign(to_datetime=None)
		self.assertIsNone(self.allocation(assignment).to_datetime)
		self.assertRaises(frappe.ValidationError, self.reserve, start=400)
		self.assertRaises(frappe.ValidationError, self.assign, from_datetime=add_days(now_datetime(), 90))
		assignment.check_out(1000)
		assignment.reload()
		assignment.change_return(str(add_days(now_datetime(), 5)))
		self.reserve(start=10)
		assignment.reload()
		self.assertEqual(self.allocation(assignment).is_out, 1)
		self.assertRaises(frappe.ValidationError, assignment.change_return, None)

	def test_open_ended_cannot_start_before_a_later_rental(self):
		self.reserve(start=30)
		self.assertRaises(frappe.ValidationError, self.assign, to_datetime=None)
		self.assign()

	def test_rentals_and_assignments_share_one_calendar(self):
		self.assign()
		self.assertRaises(frappe.ValidationError, self.reserve, start=0)
		free = self.add_vehicle("B")
		self.assertEqual(self.reserve(start=0).vehicle, free)
		self.assertRaises(frappe.ValidationError, self.assign, vehicle=free)

	def test_cancel_releases_and_takes_back_its_reading(self):
		assignment = self.assign()
		assignment.check_out(5000)
		assignment.reload()
		assignment.cancel()
		self.assertEqual(assignment.status, "Cancelled")
		self.assertIsNone(self.allocation(assignment))
		self.assertEqual(frappe.db.get_value("Vehicle", self.vehicle, "last_odometer"), 1000)

	def test_assignee_and_vehicle_rules(self):
		self.assertRaises(frappe.ValidationError, self.assign, employee=None)
		self.assertRaises(frappe.ValidationError, self.assign, to_datetime=add_days(now_datetime(), -1))
		plain = make_vehicle(f"{self._testMethodName[5:20]}-PLAIN", company=self.company).name
		self.assertRaises(frappe.ValidationError, self.assign, vehicle=plain)
		other = self.add_employee("Elsewhere", company=make_company("South Fleet", "SF"))
		self.assertRaises(frappe.ValidationError, self.assign, employee=other)

	def test_expired_insurance_stops_check_out(self):
		make_document(self.vehicle, expires_on=add_days(nowdate(), -1))
		self.assertRaisesRegex(frappe.ValidationError, "expired", self.assign().check_out, 1000)

	def test_rental_staff_cannot_see_assignments(self):
		for role in ("Fleet Rental Agent", "Fleet Rental Manager"):
			user = make_user(f"asg.{role[-5:].lower()}@example.com", role)
			self.assertFalse(frappe.has_permission("Fleet Assignment", "read", user=user), role)
		manager = make_user("asg.fleet@example.com", "Fleet Manager", "Employee")
		with self.set_user(manager):
			self.assign().check_out(1000)

	def test_fleet_driver_sees_only_their_own(self):
		user = make_user("asg.driver@example.com", "Fleet Driver")
		mine = make_driver("Own Driver", user=user)
		theirs = make_driver("Other Driver")
		own = self.assign(driver=mine, employee=None, department=self.department())
		other = self.assign(driver=theirs, vehicle=self.add_vehicle("B"))
		for driver in (mine, theirs):
			frappe.get_doc(
				{
					"doctype": "Fleet Document",
					"reference_type": "Driver",
					"reference_name": driver,
					"document_type": "Other",
				}
			).insert()

		with self.set_user(user):
			self.assertEqual(frappe.get_list("Fleet Assignment", pluck="name"), [own.name])
			self.assertTrue(own.has_permission("read"))
			self.assertFalse(other.has_permission("read"))
			self.assertFalse(own.has_permission("write"))
			self.assertEqual(frappe.get_list("Fleet Allocation", pluck="resource"), [mine])
			self.assertEqual(frappe.get_list("Fleet Document", pluck="reference_name"), [mine])
			rows = reportview("Fleet Assignment", fields=["name"])
			self.assertEqual([row.name for row in rows], [own.name])
			self.assertFalse(frappe.has_permission("Vehicle", "read"))

	def assign(self, submit=True, **values):
		start = values.get("from_datetime") or now_datetime().replace(microsecond=0)
		assignment = frappe.get_doc(
			{
				"doctype": "Fleet Assignment",
				"company": self.company,
				"vehicle": self.vehicle,
				"employee": self.employee,
				"purpose": "Site visits",
				"from_datetime": start,
				"to_datetime": add_days(start, 2),
				**values,
			}
		).insert()
		return assignment.submit() if submit else assignment

	def reserve(self, start):
		return make_reservation(self.company, self.category, start=start, days=2)

	def allocation(self, assignment):
		return frappe.db.get_value(
			"Fleet Allocation",
			{"source_name": assignment.name, "resource_type": "Vehicle"},
			["is_out", "to_datetime"],
			as_dict=True,
		)

	def add_vehicle(self, suffix):
		plate = f"{self._testMethodName[5:25]}-{suffix}".upper()
		return make_fleet_vehicle(plate, self.company, vf_category=self.category).name

	def add_employee(self, name, company=None):
		ensure({"doctype": "Gender", "gender": "Female"}, "Female")
		return (
			frappe.get_doc(
				{
					"doctype": "Employee",
					"first_name": name,
					"company": company or self.company,
					"gender": "Female",
					"date_of_birth": "1990-01-01",
					"date_of_joining": "2020-01-01",
				}
			)
			.insert()
			.name
		)

	def department(self):
		existing = frappe.db.get_value(
			"Department", {"department_name": "Operations", "company": self.company}
		)
		if existing:
			return existing
		doc = {"doctype": "Department", "department_name": "Operations", "company": self.company}
		return frappe.get_doc(doc).insert().name
