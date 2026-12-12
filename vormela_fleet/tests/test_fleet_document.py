import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from vormela_fleet.tests.utils import make_company, make_document, make_fleet_vehicle, make_user


class IntegrationTestFleetDocument(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")
		cls.vehicle = make_fleet_vehicle("DOC-1", cls.company).name

	def test_company_follows_the_vehicle(self):
		document = make_document(self.vehicle)
		self.assertEqual(document.company, self.company)

		vehicle = frappe.get_doc("Vehicle", self.vehicle)
		vehicle.company = make_company("South Fleet", "SF")
		vehicle.save()
		self.assertEqual(frappe.db.get_value("Fleet Document", document.name, "company"), "South Fleet")

	def test_plate_change_keeps_documents(self):
		vehicle = make_fleet_vehicle("OLD-PLATE", self.company).name
		document = make_document(vehicle).name
		frappe.rename_doc("Vehicle", vehicle, "NEW-PLATE")
		self.assertEqual(frappe.db.get_value("Fleet Document", document, "reference_name"), "NEW-PLATE")

	def test_expiry_cannot_precede_issue(self):
		self.assertRaises(
			frappe.ValidationError,
			make_document,
			self.vehicle,
			issued_on=nowdate(),
			expires_on=add_days(nowdate(), -1),
		)

	def test_attachment_must_be_private(self):
		for url in ("/files/scan.pdf", "https://example.com/scan.pdf"):
			self.assertRaises(frappe.ValidationError, make_document, self.vehicle, attachment=url)

	def test_same_document_cannot_be_recorded_twice(self):
		values = {"document_number": "POL-9", "expires_on": add_days(nowdate(), 90)}
		make_document(self.vehicle, **values)
		self.assertRaises(frappe.DuplicateEntryError, make_document, self.vehicle, **values)
		make_document(self.vehicle, document_number="POL-9", expires_on=add_days(nowdate(), 455))

	def test_agent_can_add_but_not_edit(self):
		agent = make_user("doc.agent@example.com", "Fleet Rental Agent")
		with self.set_user(agent):
			document = make_document(self.vehicle, document_type="Permit")
			self.assertFalse(document.has_permission("write"))

	def test_driver_role_sees_no_vehicle_documents(self):
		driver = make_user("doc.driver@example.com", "Fleet Driver")
		make_document(make_fleet_vehicle("DOC-DRIVER", make_company("North Fleet", "NF")).name)
		with self.set_user(driver):
			self.assertEqual(frappe.get_list("Fleet Document"), [])
