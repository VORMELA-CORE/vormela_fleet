import frappe
from frappe.tests import IntegrationTestCase

from vormela_fleet.tests.utils import make_user

IGNORE_TEST_RECORD_DEPENDENCIES = ["Item"]


class IntegrationTestFleetSettings(IntegrationTestCase):
	def test_hold_must_be_at_least_one_hour(self):
		settings = frappe.get_single("Fleet Settings")
		settings.reservation_hold_hours = 0
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_grace_period_cannot_be_negative(self):
		settings = frappe.get_single("Fleet Settings")
		settings.return_grace_minutes = -1
		self.assertRaises(frappe.NonNegativeError, settings.save)

	def test_only_system_manager_can_change(self):
		manager = make_user("fleet.manager@example.com", "Fleet Rental Manager")
		self.assertTrue(frappe.has_permission("Fleet Settings", "read", user=manager))
		self.assertFalse(frappe.has_permission("Fleet Settings", "write", user=manager))

	def test_agent_and_driver_cannot_read(self):
		for role in ("Fleet Rental Agent", "Fleet Driver"):
			user = make_user(f"{frappe.scrub(role)}@example.com", role)
			self.assertFalse(frappe.has_permission("Fleet Settings", "read", user=user), role)
