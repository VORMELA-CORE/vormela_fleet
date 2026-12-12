from unittest.mock import patch

import frappe
import requests
from frappe.tests import IntegrationTestCase

from vormela_fleet import support
from vormela_fleet.tests.utils import make_user

URL = "https://support.example.com/requests"


class IntegrationTestSupport(IntegrationTestCase):
	def setUp(self):
		self.configure(URL)
		patcher = patch.object(support.requests, "post")
		self.post = patcher.start()
		self.post.return_value.status_code = 201
		self.addCleanup(patcher.stop)

	def tearDown(self):
		frappe.db.rollback()
		frappe.clear_document_cache("Fleet Settings", "Fleet Settings")

	def configure(self, url, token=None):
		settings = frappe.get_doc("Fleet Settings")
		settings.update({"support_url": url, "support_token": token})
		settings.save()

	def send(self, **values):
		return support.send(**{"kind": "Problem", "title": "T", "description": "D", **values})

	def test_nothing_is_sent_without_an_address(self):
		self.configure(None)
		self.assertFalse(support.get_options()["configured"])
		self.assertRaises(frappe.ValidationError, self.send)
		self.post.assert_not_called()

	def test_only_https_addresses_are_accepted(self):
		for url in ("http://support.example.com", "support.example.com", "file:///etc/passwd"):
			self.assertRaises(frappe.ValidationError, self.configure, url)

	def test_only_typed_fields_and_versions_are_sent(self):
		self.configure(URL, "secret-token")
		details = {"steps": "Open it", "password": "hunter2"}
		self.assertTrue(self.send(details=details)["sent"])
		call = self.post.call_args
		self.assertEqual(
			set(call.kwargs["data"]),
			{"kind", "title", "description", "steps", "frappe", "erpnext", "vormela_fleet"},
		)
		self.assertNotIn("secret-token", str(call.kwargs["data"]))
		self.assertEqual(call.kwargs["headers"], {"Authorization": "Bearer secret-token"})
		self.assertFalse(call.kwargs["allow_redirects"])
		self.assertNotIn("verify", call.kwargs)

		self.send(include_diagnostics=1)
		self.assertIn("diagnostics", self.post.call_args.kwargs["data"])

	def test_an_unreachable_address_is_reported_without_secrets(self):
		self.configure(URL, "secret-token")
		self.post.side_effect = requests.ConnectionError("secret-token")
		self.assertFalse(self.send()["sent"])
		log = frappe.get_last_doc("Error Log")
		self.assertNotIn("secret-token", f"{log.error} {log.method}")
		self.post.side_effect = None
		self.post.return_value.status_code = 302
		self.assertFalse(self.send()["sent"])

	def test_only_the_users_own_picture_can_be_attached(self):
		user = make_user("support.agent@example.com", "Fleet Rental Agent")
		other = self.upload("someone-else.png")
		with self.set_user(user):
			self.assertRaises(frappe.PermissionError, self.send, attachment=other)
			self.assertRaises(frappe.ValidationError, self.send, attachment=self.upload("backup.sql"))
			self.post.assert_not_called()
			self.assertTrue(self.send(attachment=self.upload("screen.png"))["sent"])
		self.assertEqual(self.post.call_args.kwargs["files"]["attachment"][0], "screen.png")

	def test_people_outside_the_fleet_are_refused(self):
		with self.set_user("Guest"):
			self.assertRaises(frappe.PermissionError, self.send)
		self.post.assert_not_called()

	def upload(self, file_name):
		content = f"picture {file_name}"
		file = frappe.get_doc(
			{"doctype": "File", "file_name": file_name, "content": content, "is_private": 1}
		)
		return file.insert().file_url
