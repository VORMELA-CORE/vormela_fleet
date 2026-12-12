import frappe
from frappe.tests import IntegrationTestCase

from vormela_fleet.tests.utils import make_customer, make_driver, make_user


class IntegrationTestDriver(IntegrationTestCase):
	def test_customer_driver_needs_the_customer(self):
		self.assertRaises(frappe.ValidationError, make_driver, "No Customer", vf_driver_kind="Customer")

	def test_renter_licences_are_hidden_from_delivery_staff(self):
		renter = make_driver("Renting Person", vf_driver_kind="Customer", vf_customer=make_customer())
		staff = make_driver("Company Driver")
		delivery = make_user("delivery@example.com", "Delivery User")
		with self.set_user(delivery):
			names = frappe.get_list("Driver", pluck="name")
			self.assertIn(staff, names)
			self.assertNotIn(renter, names)
			self.assertFalse(frappe.has_permission("Driver", "read", renter))

		agent = make_user("driver.agent@example.com", "Fleet Rental Agent")
		with self.set_user(agent):
			self.assertIn(renter, frappe.get_list("Driver", pluck="name"))
