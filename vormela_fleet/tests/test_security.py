import frappe
from frappe.desk.query_report import run
from frappe.handler import run_doc_method
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime, set_request

from vormela_fleet import billing, demo, deposits, permissions, support
from vormela_fleet.tests.utils import (
	make_company,
	make_customer,
	make_fleet_vehicle,
	make_priced_category,
	make_reservation,
	make_user,
)

FUNCTIONS = (
	(billing.make_sales_invoice, ("x",)),
	(deposits.make_deposit_entry, ("x", "receive", 1)),
	(demo.install, ()),
	(demo.remove, ()),
	(support.get_options, ()),
	(support.send, ("Question", "t", "d")),
)


class IntegrationTestSecurity(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")
		cls.other = make_company("South Fleet", "SF")

	def setUp(self):
		self.category = make_priced_category("Secure Class", {"Day": 50})
		set_request(method="POST")
		frappe.local.request_ip = "127.0.0.1"
		self.addCleanup(delattr, frappe.local, "request")

	def tearDown(self):
		frappe.db.rollback()

	def test_nothing_is_open_to_guests(self):
		for method in (*(function for function, _ in FUNCTIONS), permissions.held_vehicle_query):
			self.assertNotIn(method, frappe.guest_methods, method.__name__)
		with self.set_user("Guest"):
			for function, args in FUNCTIONS:
				with self.subTest(function.__name__):
					self.assertRaises((frappe.PermissionError, frappe.DoesNotExistError), function, *args)

	def test_a_tampered_form_cannot_change_a_quotation(self):
		reservation = self.reserve()
		user = make_user("tamper.agent@example.com", "Fleet Rental Agent", "Sales User")
		forged = reservation.as_dict(convert_dates_to_str=True)
		forged.update(
			customer=make_customer("Someone Else"), company=self.other, return_datetime="2099-01-01"
		)
		with self.set_user(user):
			run_doc_method("make_quotation", docs=frappe.as_json(forged))
		quotation = frappe.get_doc(
			"Quotation", frappe.db.get_value("Rental Reservation", reservation.name, "quotation")
		)
		self.assertEqual(quotation.party_name, reservation.customer)
		self.assertEqual(quotation.company, self.company)
		self.assertEqual(quotation.net_total, 100)

	def test_readers_cannot_run_actions(self):
		reservation = self.reserve()
		reader = make_user("reader.accounts@example.com", "Accounts User")
		with self.set_user(reader):
			self.assertRaises(
				frappe.PermissionError,
				run_doc_method,
				"make_quotation",
				dt="Rental Reservation",
				dn=reservation.name,
			)

	def test_another_companys_records_stay_hidden(self):
		mine = self.reserve()
		make_fleet_vehicle("SEC-S", self.other, vf_category=self.category)
		theirs = make_reservation(self.other, self.category, price_list="Rental Rates")
		user = make_user("one.company@example.com", "Fleet Rental Manager", "Fleet Manager")
		frappe.permissions.add_user_permission("Company", self.company, user)
		with self.set_user(user):
			for doctype in ("Rental Reservation", "Fleet Allocation", "Vehicle"):
				companies = {row.company for row in frappe.get_list(doctype, fields=["company"])}
				self.assertNotIn(self.other, companies, doctype)
			self.assertTrue(frappe.has_permission("Rental Reservation", doc=mine.name))
			self.assertFalse(frappe.has_permission("Rental Reservation", doc=theirs.name))
			self.assertRaises(
				frappe.PermissionError,
				run_doc_method,
				"make_quotation",
				dt="Rental Reservation",
				dn=theirs.name,
			)

	def test_every_report_keeps_to_the_users_company(self):
		make_fleet_vehicle("SEC-S", self.other, vf_category=self.category)
		make_fleet_vehicle("SEC-N", self.company, vf_category=self.category)
		start = add_days(now_datetime(), 1)
		user = make_user(
			"report.company@example.com", "Fleet Manager", "Fleet Rental Manager", "Accounts Manager"
		)
		frappe.permissions.add_user_permission("Company", self.company, user)
		filters = {
			"from_date": start.date(),
			"to_date": add_days(start, 5).date(),
			"from_datetime": start,
			"to_datetime": add_days(start, 5),
			"view": "Reservations",
			"days": 30,
		}
		reports = frappe.get_all(
			"Report", filters={"module": "Vormela Fleet", "report_type": "Script Report"}, pluck="name"
		)
		with self.set_user(user):
			for name in reports:
				for company in (None, self.other):
					with self.subTest(name, company=company):
						self.assertNotIn("SEC-S", self.run_report(name, {**filters, "company": company}))

	def run_report(self, name, filters) -> str:
		try:
			result = run(name, filters=filters, ignore_prepared_report=True)
		except (frappe.PermissionError, frappe.ValidationError):
			return ""
		return frappe.as_json(result["result"])

	def reserve(self):
		make_fleet_vehicle(frappe.generate_hash(length=8), self.company, vf_category=self.category)
		return make_reservation(self.company, self.category, price_list="Rental Rates")
