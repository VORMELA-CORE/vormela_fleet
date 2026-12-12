import frappe
from frappe.desk.query_report import run
from frappe.permissions import add_user_permission
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from vormela_fleet.tests.utils import make_company, make_document, make_fleet_vehicle, make_user


class IntegrationTestReports(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.north = make_company("North Fleet", "NF")
		cls.south = make_company("South Fleet", "SF")
		make_fleet_vehicle("REP-N", cls.north)
		make_fleet_vehicle("REP-S", cls.south)
		make_document("REP-N", expires_on=add_days(nowdate(), -400), document_number="OLD")
		make_document("REP-N", expires_on=add_days(nowdate(), 10), document_number="NEW")
		make_document("REP-N", document_type="Registration", expires_on=add_days(nowdate(), 200))
		make_document("REP-S", expires_on=add_days(nowdate(), -5))

	def test_expiry_lists_only_the_latest_renewal(self):
		rows = self.rows("Fleet Document Expiry", within_days=30)
		self.assertEqual(
			[(row["reference_name"], row["days_left"]) for row in rows], [("REP-S", -5), ("REP-N", 10)]
		)

	def test_register_shows_next_expiry(self):
		row = next(row for row in self.rows("Fleet Register") if row["name"] == "REP-N")
		self.assertEqual(
			(row["expiring_document"], str(row["next_expiry"])), ("Insurance", add_days(nowdate(), 10))
		)

	def test_register_filters_by_company(self):
		self.assertEqual([row["name"] for row in self.rows("Fleet Register", company=self.south)], ["REP-S"])

	def test_every_staff_role_can_run_both_reports(self):
		for role in ("Fleet Manager", "Fleet Rental Manager", "Fleet Rental Agent"):
			with self.set_user(make_user(f"report.{frappe.scrub(role)}@example.com", role)):
				self.assertEqual(len(self.rows("Fleet Register")), 2, role)
				self.assertEqual(len(self.rows("Fleet Document Expiry")), 2, role)

	def test_company_restriction_applies_to_reports(self):
		user = make_user("north.only@example.com", "Fleet Rental Manager")
		add_user_permission("Company", self.north, user)
		with self.set_user(user):
			self.assertEqual([row["name"] for row in self.rows("Fleet Register")], ["REP-N"])
			self.assertEqual({row["reference_name"] for row in self.rows("Fleet Document Expiry")}, {"REP-N"})
			self.assertFalse(frappe.has_permission("Vehicle", "read", "REP-S"))
			self.assertRaises(frappe.PermissionError, make_document, "REP-S", document_type="Permit")

	def test_outsider_cannot_run_reports(self):
		with self.set_user(make_user("report.outsider@example.com", "Sales User")):
			self.assertRaises(frappe.PermissionError, self.rows, "Fleet Register")

	def rows(self, report, **filters):
		result = run(report, filters=filters, ignore_prepared_report=True)["result"]
		# The site may already hold other vehicles.
		return [row for row in result if (row.get("reference_name") or row["name"]).startswith("REP-")]
