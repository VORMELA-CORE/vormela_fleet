import frappe
from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as get_chart
from frappe.desk.doctype.number_card.number_card import get_result
from frappe.tests import IntegrationTestCase

from vormela_fleet.install import (
	ROLES,
	VEHICLE_READERS,
	after_install,
	before_uninstall,
	grant_standard_permissions,
)
from vormela_fleet.permissions import has_app_permission
from vormela_fleet.tests.utils import make_user


class IntegrationTestInstall(IntegrationTestCase):
	def test_roles_exist_once(self):
		after_install()
		for role in ROLES:
			self.assertEqual(frappe.db.count("Role", {"name": role}), 1, role)

	def test_default_settings_are_saved(self):
		self.assertEqual(frappe.db.get_single_value("Fleet Settings", "reservation_hold_hours"), 24)
		self.assertEqual(frappe.db.get_single_value("Fleet Settings", "return_grace_minutes"), 60)

	def test_navigation_is_installed(self):
		for doctype in ("Workspace", "Sidebar"):
			self.assertTrue(frappe.db.exists(doctype, "Vormela Fleet"), doctype)

	def test_sidebar_links_exist(self):
		for item in frappe.get_doc("Sidebar", "Vormela Fleet").items:
			self.assertTrue(frappe.db.exists(item.link_type, item.link_to), item.label)

	def test_dashboard_cards_and_charts_compute(self):
		for workspace in ("Vormela Fleet", "Fleet Finance"):
			page = frappe.get_doc("Workspace", workspace)
			self.assertTrue(page.number_cards and page.charts, workspace)
			for row in page.number_cards:
				card = frappe.get_doc("Number Card", row.number_card_name)
				self.assertIsNotNone(get_result(card.as_json(), card.filters_json), card.name)
			for row in page.charts:
				# Raises on a bad field or filter; a chart without records returns nothing.
				get_chart(chart_name=row.chart_name, refresh=1)

	def test_app_is_shown_to_fleet_staff_only(self):
		agent = make_user("fleet.agent@example.com", "Fleet Rental Agent")
		outsider = make_user("sales.only@example.com", "Sales User")
		with self.set_user(agent):
			self.assertTrue(has_app_permission())
		with self.set_user(outsider):
			self.assertFalse(has_app_permission())

	def test_rental_staff_rights_on_standard_records(self):
		agent = make_user("fleet.agent@example.com", "Fleet Rental Agent")
		for doctype, ptype, allowed in (
			("Vehicle", "read", True),
			("Vehicle", "write", False),
			("Location", "read", True),
			("Location", "write", False),
			("Driver", "create", True),
			("Driver", "delete", False),
		):
			self.assertEqual(frappe.has_permission(doctype, ptype, user=agent), allowed, f"{doctype} {ptype}")

	def test_erpnext_roles_keep_their_rights(self):
		manager = make_user("erpnext.fleet@example.com", "Fleet Manager")
		self.assertTrue(frappe.has_permission("Vehicle", "create", user=manager))
		self.assertTrue(frappe.has_permission("Driver", "write", user=manager))

	def test_fleet_driver_has_no_rights_on_standard_records(self):
		driver = make_user("fleet.driver@example.com", "Fleet Driver")
		for doctype in ("Vehicle", "Driver", "Location"):
			self.assertFalse(frappe.has_permission(doctype, "read", user=driver), doctype)

	def test_uninstall_removes_only_our_rules(self):
		self.addCleanup(grant_standard_permissions)
		before_uninstall()
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"role": ("in", ROLES)}))
		ours = {"parent": "Vehicle", "role": ("in", VEHICLE_READERS)}
		self.assertFalse(frappe.db.exists("Custom DocPerm", ours))
		self.assertTrue(frappe.db.exists("Custom DocPerm", {"parent": "Vehicle", "role": "Fleet Manager"}))
