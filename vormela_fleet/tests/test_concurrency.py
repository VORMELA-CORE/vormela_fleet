"""Two real connections booking at once. Records are committed, so the test removes them itself."""

import threading
import time

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime

from vormela_fleet.billing import make_sales_invoice
from vormela_fleet.deposits import make_deposit_entry
from vormela_fleet.tests.utils import (
	make_accounting,
	make_category,
	make_company,
	make_customer,
	make_driver,
	make_fleet_vehicle,
	make_priced_category,
	make_reservation,
)


def confirm(reservation):
	reservation.status = "Confirmed"
	reservation.save()


class IntegrationTestConcurrentBooking(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")
		cls.category = make_category("Race Class")
		cls.vehicles = [
			make_fleet_vehicle(plate, cls.company, vf_category=cls.category).name
			for plate in ("RACE-1", "RACE-2")
		]
		cls.driver = make_driver("Race Driver")
		cls.department = frappe.get_doc(
			{"doctype": "Department", "department_name": "Race Team", "company": cls.company}
		).insert()
		cls.department = cls.department.name
		frappe.db.commit()  # nosemgrep: other connections must see these

	@classmethod
	def tearDownClass(cls):
		for vehicle in cls.vehicles:
			frappe.delete_doc("Vehicle", vehicle, force=True)
		frappe.delete_doc("Driver", cls.driver, force=True)
		frappe.delete_doc("Department", cls.department, force=True)
		frappe.delete_doc("Vehicle Category", cls.category, force=True)
		frappe.db.commit()  # nosemgrep: remove committed test records
		super().tearDownClass()

	def tearDown(self):
		filters = {"vehicle_category": self.category}
		for name in frappe.get_all("Rental Reservation", filters=filters, pluck="name"):
			frappe.delete_doc("Rental Reservation", name, force=True)
		frappe.db.commit()  # nosemgrep: remove committed test records

	def test_same_vehicle(self):
		results = self.race({"vehicle": self.vehicles[0]}, {"vehicle": self.vehicles[0]})
		self.assertEqual(results.count("booked"), 1, results)
		self.assertEqual(self.booked("Vehicle"), [self.vehicles[0]])

	def test_last_vehicle_of_a_category(self):
		frappe.db.set_value("Vehicle", self.vehicles[1], "vf_status", "Out of Service")
		frappe.db.commit()  # nosemgrep: other connections must see this
		self.addCleanup(frappe.db.set_value, "Vehicle", self.vehicles[1], "vf_status", "In Service")
		results = self.race({}, {})
		self.assertEqual(results.count("booked"), 1, results)
		self.assertEqual(self.booked("Vehicle"), [self.vehicles[0]])

	def test_same_driver_on_two_vehicles(self):
		first, second = ({"vehicle": vehicle, "driver": self.driver} for vehicle in self.vehicles)
		results = self.race(first, second)
		self.assertEqual(results.count("booked"), 1, results)
		self.assertEqual(self.booked("Driver"), [self.driver])

	def test_assignment_against_a_category_booking(self):
		self.race_a_booking(
			"Fleet Assignment",
			company=self.company,
			vehicle=self.vehicles[0],
			department=self.department,
			purpose="Race",
		)

	def test_maintenance_against_a_category_booking(self):
		self.race_a_booking(
			"Vehicle Maintenance",
			vehicle=self.vehicles[0],
			maintenance_type="Repair",
			description="Race",
		)

	def test_two_invoices_of_one_rental(self):
		contract = self.billed_contract("RACE-BILL")

		def bill(rental):
			make_sales_invoice(rental.name).insert()

		filters = {"vf_contract": contract.name}
		self.addCleanup(self.discard, "Sales Invoice", filters)
		results = self.compete(*[("Rental Contract", contract.name, bill)] * 2)
		self.assertEqual(results, ["booked", "refused"])
		self.assertEqual(frappe.db.count("Sales Invoice", filters), 1)

	def test_two_refunds_of_one_deposit(self):
		contract = self.billed_contract("RACE-DEP")
		cash = make_accounting(self.company).cash
		make_deposit_entry(contract.name, "receive", 200, cash).insert().submit()
		filters = {"vf_contract": contract.name}
		self.addCleanup(self.discard, "Journal Entry", filters)

		def refund(rental):
			make_deposit_entry(rental.name, "refund", 200, cash).insert()

		results = self.compete(*[("Rental Contract", contract.name, refund)] * 2)
		self.assertEqual(results, ["booked", "refused"])
		self.assertEqual(frappe.db.count("Journal Entry", {**filters, "docstatus": 0}), 1)

	def billed_contract(self, plate):
		make_accounting(self.company)
		category = make_priced_category("Race Billed", {"Day": 50}, terms_currency="USD", deposit_amount=200)
		vehicle = make_fleet_vehicle(plate, self.company, vf_category=category).name
		start = add_days(now_datetime().replace(microsecond=0), 1)
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": make_customer(),
				"company": self.company,
				"vehicle_category": category,
				"vehicle": vehicle,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
			}
		).insert()
		contract.submit()
		self.addCleanup(frappe.delete_doc, "Vehicle", vehicle, force=True)
		self.addCleanup(self.remove, "Rental Contract", contract.name)
		return contract

	def discard(self, doctype, filters):
		# Drafts first: a receipt cannot be cancelled while a refund of it exists.
		for name in frappe.get_all(doctype, filters=filters, pluck="name", order_by="docstatus asc"):
			doc = frappe.get_doc(doctype, name)
			if doc.docstatus == 1:
				doc.cancel()
			doc.delete(force=True)
		frappe.db.commit()  # nosemgrep: remove committed test records

	def race_a_booking(self, doctype, **values):
		"""Submitting the record and confirming the last vehicle of its category cannot both succeed."""
		frappe.db.set_value("Vehicle", self.vehicles[1], "vf_status", "Out of Service")
		self.addCleanup(frappe.db.set_value, "Vehicle", self.vehicles[1], "vf_status", "In Service")
		start = add_days(now_datetime().replace(microsecond=0), 1)
		record = frappe.get_doc(
			{"doctype": doctype, "from_datetime": start, "to_datetime": add_days(start, 2), **values}
		).insert()
		self.addCleanup(self.remove, doctype, record.name)
		enquiry = make_reservation(self.company, self.category, status="Enquiry")

		results = self.compete(
			(doctype, record.name, lambda doc: doc.submit()),
			("Rental Reservation", enquiry.name, confirm),
		)
		self.assertEqual(results, ["booked", "refused"])
		self.assertEqual(self.booked("Vehicle"), [self.vehicles[0]])

	def remove(self, doctype, name):
		frappe.db.set_value(doctype, name, "docstatus", 0)
		frappe.db.delete("Fleet Allocation", {"source_name": name})
		frappe.delete_doc(doctype, name, force=True)
		frappe.db.commit()  # nosemgrep: remove committed test records

	def race(self, *requests) -> list[str]:
		names = [
			make_reservation(self.company, self.category, status="Enquiry", **values).name
			for values in requests
		]
		return self.compete(*(("Rental Reservation", name, confirm) for name in names))

	def compete(self, *jobs) -> list[str]:
		"""Run two bookings so that the second starts while the first is still uncommitted."""
		frappe.db.commit()  # nosemgrep: other connections must see these
		site, sites_path = frappe.local.site, frappe.local.sites_path
		results = ["", ""]
		both_reading = threading.Barrier(2, timeout=30)
		first_wrote = threading.Event()

		def book(index):
			doctype, name, action = jobs[index]
			frappe.init(site, sites_path=sites_path)
			frappe.connect()
			try:
				doc = frappe.get_doc(doctype, name)
				both_reading.wait()
				if index:
					first_wrote.wait(30)
				action(doc)
				if not index:
					first_wrote.set()
					time.sleep(1)
				frappe.db.commit()  # nosemgrep: ends the simulated request
				results[index] = "booked"
			# MariaDB 11.8 can refuse inside Frappe's own numbering, before any check of ours.
			except (frappe.ValidationError, frappe.QueryDeadlockError):
				frappe.db.rollback()
				results[index] = "refused"
			finally:
				first_wrote.set()
				frappe.destroy()

		threads = [threading.Thread(target=book, args=(index,)) for index in (0, 1)]
		for thread in threads:
			thread.start()
		for thread in threads:
			thread.join(60)
		frappe.db.commit()  # nosemgrep: refresh this connection's view
		return results

	def booked(self, resource_type):
		filters = {"resource_type": resource_type, "resource": ("in", [*self.vehicles, self.driver])}
		return frappe.get_all("Fleet Allocation", filters=filters, pluck="resource")
