import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime
from frappe.www.printview import get_rendered_template

from vormela_fleet.tests.utils import (
	ensure,
	make_company,
	make_customer,
	make_fleet_vehicle,
	make_priced_category,
	make_reservation,
	make_user,
)


class IntegrationTestPrints(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def setUp(self):
		self.category = make_priced_category("Printed", {"Day": 50}, terms_currency="USD")
		self.vehicle = make_fleet_vehicle("PRN-1", self.company, vf_category=self.category).name
		self.customer = make_customer("Zed & Sons")
		frappe.db.set_value("Letter Head", {"is_default": 1}, "is_default", 0)

	def tearDown(self):
		frappe.db.rollback()

	def test_agreement_shows_the_company_and_escapes_what_users_type(self):
		frappe.db.set_value("Company", self.company, {"tax_id": "TAX-778", "phone_no": "+1 555 0100"})
		# ERPNext's setup creates this; a bare site has none and cannot save an address.
		ensure({"doctype": "Address Template", "country": "United States", "is_default": 1}, "United States")
		frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "North Fleet Yard",
				"address_line1": "12 Harbour Road",
				"city": "Portville",
				"country": "United States",
				"links": [{"link_doctype": "Company", "link_name": self.company}],
			}
		).insert()
		contract = self.make_contract()
		contract.append("charges", {"charge_type": "Cleaning", "amount": 30, "reason": "<i>torn</i> seat"})
		contract.save()
		html = self.render("Rental Agreement", contract)
		for expected in ("North Fleet", "12 Harbour Road, Portville", "TAX-778", "PRN-1", "130.00"):
			self.assertIn(expected, html)
		self.assertIn("&lt;i&gt;torn", html)
		self.assertNotIn("<i>torn", html)
		self.assertIn("Zed &amp; Sons", html)
		self.assertNotIn("Vormela", html)

	def test_a_letter_head_replaces_the_company_header(self):
		frappe.get_doc(
			{
				"doctype": "Letter Head",
				"letter_head_name": "Own Paper",
				"source": "HTML",
				"content": "OWN-HEAD",
			}
		).insert()
		frappe.db.set_value("Letter Head", "Own Paper", "is_default", 1)
		frappe.db.set_value("Company", self.company, "tax_id", "TAX-778")
		contract = self.make_contract()
		html = self.render("Rental Agreement", contract)
		self.assertIn("OWN-HEAD", html)
		self.assertNotIn("TAX-778", html)
		# Printing on pre-printed paper.
		html = self.render("Rental Agreement", contract, no_letterhead=1)
		self.assertNotIn("OWN-HEAD", html)
		self.assertNotIn("TAX-778", html)

	def test_each_company_prints_its_own_letter_head(self):
		for name in ("Site Paper", "North Paper"):
			frappe.get_doc(
				{"doctype": "Letter Head", "letter_head_name": name, "source": "HTML", "content": name}
			).insert()
		frappe.db.set_value("Letter Head", "Site Paper", "is_default", 1)
		frappe.db.set_value("Company", self.company, "default_letter_head", "North Paper")
		frappe.clear_document_cache("Company", self.company)
		self.addCleanup(frappe.clear_document_cache, "Company", self.company)
		html = self.render("Rental Agreement", self.make_contract())
		self.assertIn("North Paper", html)
		self.assertNotIn("Site Paper", html)

	def test_reservation_is_a_quotation_until_confirmed(self):
		reservation = make_reservation(self.company, self.category, customer=self.customer, status="Enquiry")
		self.assertIn("Rental Quotation", self.render("Reservation Confirmation", reservation))
		reservation.status = "Confirmed"
		reservation.save()
		self.assertIn("Reservation Confirmation", self.render("Reservation Confirmation", reservation))

	def test_inspection_and_job_sheet_print_without_optional_details(self):
		inspection = frappe.get_doc(
			{
				"doctype": "Vehicle Inspection",
				"inspection_type": "Periodic",
				"vehicle": self.vehicle,
				"odometer": 100,
				"fuel_level": "Full",
			}
		).insert()
		self.assertIn("Vehicle Inspection Report", self.render("Vehicle Inspection Report", inspection))
		start = now_datetime()
		job = frappe.get_doc(
			{
				"doctype": "Vehicle Maintenance",
				"vehicle": self.vehicle,
				"maintenance_type": "Repair",
				"description": "Replace wiper blades",
				"from_datetime": start,
				"to_datetime": add_days(start, 1),
			}
		).insert()
		self.assertIn("Replace wiper blades", self.render("Maintenance Job Sheet", job))

	def test_printing_needs_access_to_the_record(self):
		contract = self.make_contract()
		with self.set_user(make_user("print.driver@example.com", "Fleet Driver")):
			self.assertRaises(frappe.PermissionError, self.render, "Rental Agreement", contract)

	def make_contract(self):
		start = now_datetime()
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": self.customer,
				"company": self.company,
				"vehicle_category": self.category,
				"vehicle": self.vehicle,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
			}
		).insert()
		return contract.submit()

	def render(self, print_format, doc, no_letterhead=0):
		# The format alone: the page around it needs built assets, which CI does not have.
		return get_rendered_template(
			frappe.get_doc(doc.doctype, doc.name),
			print_format=frappe.get_doc("Print Format", print_format),
			no_letterhead=no_letterhead,
		)
