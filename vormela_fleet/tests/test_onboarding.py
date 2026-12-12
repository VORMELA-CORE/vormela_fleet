import frappe
from frappe.tests import IntegrationTestCase

from vormela_fleet.tests.utils import make_user


class IntegrationTestOnboarding(IntegrationTestCase):
	def onboardings(self):
		names = frappe.get_all("Module Onboarding", filters={"module": "Vormela Fleet"}, pluck="name")
		return [frappe.get_doc("Module Onboarding", name) for name in names]

	def test_every_step_can_be_done_by_every_role_it_is_shown_to(self):
		onboardings = self.onboardings()
		self.assertEqual(len(onboardings), 4)
		for onboarding in onboardings:
			for role in (row.role for row in onboarding.allow_roles):
				user = make_user(f"{frappe.scrub(role)}.onboarding@example.com", role)
				for step in onboarding.get_steps():
					label = f"{role}: {step.name}"
					if step.action == "View Report":
						report = frappe.get_doc("Report", step.reference_report)
						self.assertIn(role, [row.role for row in report.roles], label)
					elif step.action == "Create Entry":
						allowed = frappe.has_permission(step.reference_document, "create", user=user)
						self.assertTrue(allowed, label)

	def test_form_tours_point_at_real_fields(self):
		tours = frappe.get_all("Form Tour", filters={"module": "Vormela Fleet"}, pluck="name")
		self.assertEqual(len(tours), 3)
		for name in tours:
			tour = frappe.get_doc("Form Tour", name)
			meta = frappe.get_meta(tour.reference_doctype)
			for step in tour.steps:
				self.assertTrue(meta.has_field(step.fieldname), f"{name}: {step.fieldname}")

	def test_workspaces_show_the_onboardings(self):
		shown = [
			block["data"]["onboarding_name"]
			for name in ("Vormela Fleet", "Fleet Finance")
			for block in frappe.parse_json(frappe.db.get_value("Workspace", name, "content"))
			if block["type"] == "onboarding"
		]
		self.assertEqual(sorted(shown), sorted(doc.name for doc in self.onboardings()))
