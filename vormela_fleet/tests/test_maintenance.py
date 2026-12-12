import frappe
from erpnext.controllers.sales_and_purchase_return import make_return_doc
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, add_to_date, now_datetime, nowdate

from vormela_fleet import reminders, service
from vormela_fleet.tests.utils import (
	ensure,
	make_category,
	make_company,
	make_customer,
	make_document,
	make_driver,
	make_fiscal_year,
	make_fleet_vehicle,
	make_priced_category,
	make_reservation,
	make_supplier,
	make_user,
)
from vormela_fleet.vormela_fleet.report.vehicle_operating_costs.vehicle_operating_costs import (
	execute as operating_costs,
)


class IntegrationTestMaintenance(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def setUp(self):
		self.category = make_category(f"Shop {self._testMethodName}")
		frappe.db.set_value("Vehicle Category", self.category, "turnaround_minutes", 0)
		self.vehicle = self.add_vehicle("A")

	def tearDown(self):
		frappe.db.rollback()

	def test_work_blocks_the_vehicle_until_completed(self):
		job = self.maintain()
		self.assertEqual(job.status, "Scheduled")
		self.assertRaisesRegex(frappe.ValidationError, job.name, self.reserve, start=0, vehicle=self.vehicle)
		job.start_work()
		job.reload()
		# Overrunning work still blocks.
		frappe.db.set_value(
			"Fleet Allocation", {"source_name": job.name}, "to_datetime", add_days(now_datetime(), -1)
		)
		self.assertRaises(frappe.ValidationError, self.reserve, start=5)
		job.complete(1500, "Pads replaced")
		job.reload()
		self.assertEqual((job.status, job.work_done), ("Completed", "Pads replaced"))
		self.assertEqual(self.odometer(), 1500)
		self.reserve(start=1)

	def test_open_ended_work_blocks_all_later_time(self):
		job = self.maintain(maintenance_type="Breakdown", to_datetime=None)
		self.assertRaises(frappe.ValidationError, self.reserve, start=300)
		job.change_end(str(add_days(now_datetime(), 3)))
		self.reserve(start=10)

	def test_booked_vehicle_names_the_booking(self):
		booking = self.reserve(start=1)
		self.assertRaisesRegex(frappe.ValidationError, booking.name, self.maintain, to_datetime=None)

	def test_cancel_releases_and_takes_back_its_reading(self):
		job = self.maintain()
		job.start_work()
		job.reload()
		job.complete(4000)
		job.reload()
		job.cancel()
		self.assertEqual((job.status, self.odometer()), ("Cancelled", 1000))
		self.assertFalse(frappe.db.exists("Fleet Allocation", {"source_name": job.name}))

	def test_out_of_service_vehicle_can_be_repaired_but_a_sold_one_cannot(self):
		frappe.db.set_value("Vehicle", self.vehicle, "vf_status", "Out of Service")
		self.maintain(maintenance_type="Repair")
		sold = self.add_vehicle("B")
		frappe.db.set_value("Vehicle", sold, "vf_status", "Sold")
		self.assertRaises(frappe.ValidationError, self.maintain, vehicle=sold)

	def test_service_falls_due_by_date_or_distance_and_restarts_when_done(self):
		self.plan(service="Oil Change", every_months=6, every_km=5000)
		self.plan(service="Brakes", every_km=20000)
		self.assertEqual(self.due(), [])
		frappe.db.set_value("Vehicle", self.vehicle, "last_odometer", 5800)
		[row] = self.due()
		self.assertEqual((row.service, row.due_km, row.km_left), ("Oil Change", 6000, 200))
		self.assertEqual(row.due_on, add_months(frappe.utils.getdate(), 6))

		job = self.maintain(service="oil change")
		job.start_work()
		job.reload()
		job.complete(5900)
		self.assertEqual(self.due(), [])
		self.assertEqual(self.due(within_km=6000)[0].due_km, 10900)

	def test_plan_needs_an_interval_and_a_unique_name(self):
		self.assertRaises(frappe.ValidationError, self.plan, service="Check")
		self.plan(service="Check", every_months=1)
		self.assertRaises(frappe.ValidationError, self.plan, service="check", every_months=2)

	def test_managers_are_reminded_once(self):
		manager = make_user("mnt.manager@example.com", "Maintenance Manager")
		self.plan(service="Tyres", every_months=1, last_done_on=add_months(nowdate(), -2))
		make_document(self.vehicle, expires_on=add_days(nowdate(), 10))
		make_document(self.vehicle, document_type="Registration", expires_on=add_days(nowdate(), 90))
		filters = {"for_user": manager, "document_name": self.vehicle}
		reminders.send_reminders()
		reminders.send_reminders()
		subjects = sorted(frappe.get_all("Notification Log", filters=filters, pluck="subject"))
		self.assertEqual([subject.split()[0] for subject in subjects], ["Insurance", "Tyres"])

	def test_bills_and_their_returns_make_the_cost(self):
		make_fiscal_year()
		job = self.maintain()
		bill = self.bill(300, vf_maintenance=job.name)
		self.assertEqual(bill.vf_vehicle, self.vehicle)
		credit = make_return_doc("Purchase Invoice", bill.name)
		credit.items[0].qty = -1
		credit.items[0].rate = 100
		credit.insert().submit()
		self.journal(40)
		self.assertEqual(sorted(row.amount for row in self.costs()), [-100, 40, 300])
		self.assertEqual({row.maintenance for row in self.costs()} - {None}, {job.name})
		self.assertEqual({row.currency for row in self.costs()}, {"USD"})
		job.reload()
		job.cancel()
		self.assertEqual(frappe.db.get_value("Purchase Invoice", bill.name, "docstatus"), 1)

	def test_cost_stays_in_the_vehicle_company(self):
		make_fiscal_year()
		other = make_company("South Fleet", "SF")
		self.assertRaisesRegex(
			frappe.ValidationError, "another company", self.bill, 10, company=other, vf_vehicle=self.vehicle
		)

	def test_maintenance_manager_works_without_rental_access(self):
		user = make_user("mnt.only@example.com", "Maintenance Manager")
		rental = self.contract()
		handover = self.inspect(
			inspection_type="Handover", rental_contract=rental, vehicle=None, odometer=1000
		)
		with self.set_user(user):
			self.assertRaises(frappe.PermissionError, frappe.get_doc(handover.doctype, handover.name).cancel)
			self.assertEqual(frappe.db.get_value("Rental Contract", rental, "status"), "Active")
			job = self.maintain()
			job.start_work()
			job.reload()
			job.complete(1100)
			inspection = self.inspect(odometer=1200)
			self.assertEqual(inspection.company, self.company)
			self.assertEqual(self.odometer(), 1200)
			self.assertRaises(
				frappe.PermissionError, self.inspect, inspection_type="Return", rental_contract=rental
			)
			self.assertFalse(frappe.has_permission("Rental Contract", "read"))
		inspection.cancel()
		self.assertEqual(self.odometer(), 1100)

	def test_driver_records_fuel_only_for_a_held_vehicle(self):
		user = make_user("fuel.driver@example.com", "Fleet Driver")
		driver = make_driver("Fuel Driver", user=user)
		other = self.add_vehicle("B")
		theirs = self.fuel(vehicle=other, odometer=1100)
		self.assign(driver)
		with self.set_user(user):
			entry = self.fuel(odometer=1300, filled_at=add_days(now_datetime(), -30))
			self.assertGreater(entry.filled_at, add_to_date(now_datetime(), minutes=-1))
			self.assertRaises(frappe.PermissionError, self.fuel, vehicle=other, odometer=1400)
			self.assertEqual(frappe.get_list("Fleet Fuel Entry", pluck="name"), [entry.name])
			self.assertFalse(theirs.has_permission("read"))
			self.assertFalse(theirs.has_permission("write"))
			recorded = entry.filled_at
			entry.update({"litres": 42, "filled_at": add_days(now_datetime(), -30)}).save()
			self.assertEqual(entry.filled_at, recorded)
		self.assertEqual(self.odometer(), 1300)
		entry.delete()
		self.assertEqual(self.odometer(), 1000)

	def add_vehicle(self, suffix):
		plate = f"M-{self._testMethodName[5:25]}-{suffix}".upper()
		return make_fleet_vehicle(plate, self.company, vf_category=self.category).name

	def maintain(self, **values):
		start = now_datetime().replace(microsecond=0)
		job = frappe.get_doc(
			{
				"doctype": "Vehicle Maintenance",
				"vehicle": self.vehicle,
				"maintenance_type": "Service",
				"description": "Workshop visit",
				"from_datetime": start,
				"to_datetime": add_days(start, 2),
				**values,
			}
		).insert()
		return job.submit()

	def reserve(self, start, **values):
		return make_reservation(self.company, self.category, start=start, days=2, **values)

	def odometer(self):
		return frappe.db.get_value("Vehicle", self.vehicle, "last_odometer")

	def plan(self, **row):
		vehicle = frappe.get_doc("Vehicle", self.vehicle)
		vehicle.append("vf_service_plan", row)
		vehicle.save()

	def due(self, within_km=500):
		rows = service.get_due_services(within_days=30, within_km=within_km)
		return [row for row in rows if row.vehicle == self.vehicle]

	def bill(self, amount, company=None, **values):
		company = company or self.company
		ensure({"doctype": "UOM", "uom_name": "Nos"}, "Nos")
		ensure({"doctype": "Party Type", "party_type": "Supplier", "account_type": "Payable"}, "Supplier")
		invoice = frappe.get_doc(
			{
				"doctype": "Purchase Invoice",
				"supplier": make_supplier("City Garage"),
				"currency": "USD",
				"company": company,
				"items": [
					{
						"item_name": "Workshop work",
						"description": "Workshop work",
						"qty": 1,
						"uom": "Nos",
						"rate": amount,
						"expense_account": self.expense_account(company),
					}
				],
				**values,
			}
		).insert()
		return invoice.submit()

	def journal(self, amount):
		cash = frappe.db.get_value(
			"Account", {"company": self.company, "account_type": "Cash", "is_group": 0}
		)
		frappe.get_doc(
			{
				"doctype": "Journal Entry",
				"company": self.company,
				"posting_date": nowdate(),
				"accounts": [
					{
						"account": self.expense_account(self.company),
						"debit_in_account_currency": amount,
						"vf_vehicle": self.vehicle,
						"cost_center": frappe.db.get_value("Company", self.company, "cost_center"),
					},
					{"account": cash, "credit_in_account_currency": amount},
				],
			}
		).insert().submit()

	def expense_account(self, company):
		return frappe.db.get_value("Company", company, "default_expense_account") or frappe.db.get_value(
			"Account", {"company": company, "root_type": "Expense", "is_group": 0}
		)

	def costs(self):
		filters = {
			"company": self.company,
			"from_date": nowdate(),
			"to_date": nowdate(),
			"vehicle": self.vehicle,
		}
		return operating_costs(filters)[1]

	def inspect(self, **values):
		inspection = frappe.get_doc(
			{
				"doctype": "Vehicle Inspection",
				"inspection_type": "Periodic",
				"vehicle": self.vehicle,
				"fuel_level": "Full",
				**values,
			}
		).insert()
		return inspection.submit()

	def contract(self):
		"""A confirmed rental of a second vehicle."""
		category = make_priced_category("Shop Rental", {"Day": 50}, terms_currency="USD")
		start = now_datetime()
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": make_customer(),
				"company": self.company,
				"vehicle_category": category,
				"vehicle": make_fleet_vehicle("M-RENTED", self.company, vf_category=category).name,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
				"drivers": [
					{
						"driver": make_driver(
							"Shop Renter",
							vf_driver_kind="Customer",
							vf_customer=make_customer(),
							license_number="LIC-1",
							expiry_date=add_days(nowdate(), 400),
						)
					}
				],
			}
		).insert()
		return contract.submit().name

	def fuel(self, **values):
		return frappe.get_doc(
			{"doctype": "Fleet Fuel Entry", "vehicle": self.vehicle, "litres": 40, **values}
		).insert()

	def assign(self, driver):
		start = now_datetime().replace(microsecond=0)
		department = frappe.db.get_value("Department", {"company": self.company})
		frappe.get_doc(
			{
				"doctype": "Fleet Assignment",
				"company": self.company,
				"vehicle": self.vehicle,
				"department": department,
				"driver": driver,
				"purpose": "Deliveries",
				"from_datetime": start,
				"to_datetime": add_days(start, 1),
			}
		).insert().submit()
