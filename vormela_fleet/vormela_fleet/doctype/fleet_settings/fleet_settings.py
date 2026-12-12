from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from vormela_fleet import demo


class FleetSettings(Document):
	def onload(self):
		self.set_onload("demo_installed", demo.is_installed())

	def validate(self):
		if cint(self.reservation_hold_hours) < 1:
			frappe.throw(_("Reservation Hold must be at least 1 hour."))
		if self.support_url:
			url = urlparse(self.support_url.strip())
			if url.scheme != "https" or not url.netloc:
				frappe.throw(_("Support Address must be an https address."))
			self.support_url = url.geturl()
