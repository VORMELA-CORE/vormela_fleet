"""Gets a disposable site with the example data ready for capture_screenshots.py.

    cd <bench>/sites && SITE=<site> PASSWORD=<password> ../env/bin/python <path>/prepare_capture_site.py

Adds one user per role, with the example company as their default, and dates every example record to when it
would have happened, as made by the person who would have made it. Never run it on a site in use.
"""

import os

import frappe
from frappe.utils import add_days, get_datetime, now_datetime
from frappe.utils.password import update_password

COMPANY = "Bluewater Car Hire"
STAFF = {
	"manager": ("Megan", "Clarke", ("Fleet Manager",)),
	"agent": ("Tom", "Reid", ("Fleet Rental Agent", "Sales User")),
	"rental": ("Aisha", "Khan", ("Fleet Rental Manager", "Sales User")),
	"workshop": ("Gareth", "Lloyd", ("Maintenance Manager",)),
	"accounts": ("Nadia", "Petrova", ("Accounts Manager", "Accounts User")),
	"admin": (
		"Ben",
		"Turner",
		(
			"System Manager",
			"Fleet Manager",
			"Fleet Rental Manager",
			"Fleet Rental Agent",
			"Sales User",
			"Maintenance Manager",
			"Accounts Manager",
			"Accounts User",
		),
	),
}
# doctype: who records it, the field that says when it happened, days before that it was entered
WHEN = {
	"Rental Reservation": ("agent", "pickup_datetime", -3),
	"Rental Contract": ("rental", "start_datetime", -1),
	"Vehicle Inspection": ("rental", "inspected_at", 0),
	"Vehicle Maintenance": ("workshop", "from_datetime", -2),
	"Fleet Assignment": ("manager", "from_datetime", -1),
	"Fleet Fuel Entry": ("manager", "filled_at", 0),
	"Sales Invoice": ("accounts", "posting_date", 0),
	"Purchase Invoice": ("accounts", "posting_date", 0),
	"Payment Entry": ("accounts", "posting_date", 0),
	"Journal Entry": ("accounts", "posting_date", 0),
}
AUTHORS = {
	"Customer": "agent",
	"Contact": "agent",
	"Driver": "agent",
	"Vehicle Damage": "rental",
	"Company": "admin",
	"Account": "admin",
}


def add_staff(password):
	for key, (first, last, roles) in STAFF.items():
		email = f"{key}@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": first,
					"last_name": last,
					"send_welcome_email": 0,
					"roles": [{"role": role} for role in roles],
				}
			).insert()
		update_password(email, password)
		frappe.defaults.set_user_default("company", COMPANY, email)


def entered(doctype, name, setup):
	"""Who entered the record and when: a business record shortly before it happened, the rest at setup."""
	if doctype == "Vehicle Damage":
		inspection = frappe.db.get_value(doctype, name, "inspection")
		return "rental", get_datetime(frappe.db.get_value("Vehicle Inspection", inspection, "inspected_at"))
	if doctype not in WHEN:
		return AUTHORS.get(doctype, "manager"), setup
	author, field, days = WHEN[doctype]
	when = get_datetime(frappe.db.get_value(doctype, name, field))
	if when.hour == 0 and when.minute == 0:
		when = when.replace(hour=10, minute=15)
	return author, min(add_days(when, days), add_days(now_datetime(), -1 / 24))


def redate_records():
	now = now_datetime()
	setup = add_days(now, -170)
	for index, row in enumerate(
		frappe.get_all(
			"Fleet Demo Record", fields=["name", "reference_doctype", "reference_name"], order_by="name"
		)
	):
		doctype, name = row.reference_doctype, row.reference_name
		key, when = entered(doctype, name, add_days(setup, index / 96))
		user = f"{key}@example.com"
		values = {"creation": when, "modified": when, "owner": user, "modified_by": user}
		frappe.db.set_value(doctype, name, values, update_modified=False)
		for log in ("Version", "Comment"):
			field = "ref_doctype" if log == "Version" else "reference_doctype"
			name_field = "docname" if log == "Version" else "reference_name"
			for entry in frappe.get_all(log, filters={field: doctype, name_field: name}, pluck="name"):
				frappe.db.set_value(log, entry, values, update_modified=False)
		# The demo keeps a record that changed after it was installed: the stamp moves with it.
		frappe.db.set_value("Fleet Demo Record", row.name, "stamp", when, update_modified=False)


def main():
	frappe.init(site=os.environ["SITE"], sites_path=".")
	frappe.connect()
	# A staging script for a disposable site, run by its owner, not code of the app.
	frappe.set_user("Administrator")  # nosemgrep
	add_staff(os.environ["PASSWORD"])
	redate_records()
	# A standalone script: no request exists to commit for it.
	frappe.db.commit()  # nosemgrep
	frappe.clear_cache()
	frappe.destroy()


main()
