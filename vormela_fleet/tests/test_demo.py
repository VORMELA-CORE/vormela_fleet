from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, get_datetime, now_datetime, nowdate

from vormela_fleet import demo
from vormela_fleet.install import before_uninstall
from vormela_fleet.tests.utils import (
	ensure,
	make_accounting,
	make_company,
	make_customer,
	make_fleet_vehicle,
	make_priced_category,
	make_user,
)


class IntegrationTestDemo(IntegrationTestCase):
	def setUp(self):
		# What ERPNext's setup wizard would have created.
		self.company = make_company("North Fleet", "NF")
		# Other tests leave ledger rows of deleted vouchers, which the demo would refuse to post beside.
		for ledger in demo.LEDGERS:
			frappe.db.delete(ledger)
		make_accounting(self.company)
		for unit in ("Day", "Week", "Month", "Litre"):
			ensure({"doctype": "UOM", "uom_name": unit}, unit)
		ensure(
			{"doctype": "Item Group", "item_group_name": "All Item Groups", "is_group": 1}, "All Item Groups"
		)
		# Whether invoices are added depends on what other tests left on the site.
		self.accounting = patch.object(demo, "has_accounting", return_value=False)
		self.accounting.start()
		self.addCleanup(self.accounting.stop)

	def tearDown(self):
		frappe.db.rollback()

	def test_demo_installs_once_and_books_consistently(self):
		demo.install()
		count = frappe.db.count("Fleet Demo Record")
		self.assertIn("already", demo.install())
		self.assertEqual(frappe.db.count("Fleet Demo Record"), count)
		for doctype, minimum in (("Rental Contract", 25), ("Sales Invoice", 20), ("Vehicle", 14)):
			self.assertGreaterEqual(frappe.db.count(doctype, {"company": demo.COMPANY}), minimum, doctype)

		# Each booking in the ledger matches the record that holds it.
		fields = {"Rental Contract": "end_datetime", "Rental Reservation": "return_datetime"}
		for row in frappe.get_all(
			"Fleet Allocation",
			filters={"company": demo.COMPANY, "resource_type": "Vehicle"},
			fields=["source_type", "source_name", "resource", "from_datetime"],
		):
			end = fields.get(row.source_type, "to_datetime")
			until = frappe.db.get_value(row.source_type, row.source_name, end)
			self.assertGreaterEqual(get_datetime(until), row.from_datetime, row.source_name)
		self.assertRaises(frappe.ValidationError, before_uninstall)

	def test_removal_leaves_real_records_and_books_alone(self):
		real = self.make_real_rental()
		before = self.ledger()
		demo.install()
		result = demo.remove()
		self.assertEqual(result.get("kept"), [], result)
		self.assertEqual(self.ledger(), before)
		self.assertTrue(frappe.db.exists("Rental Contract", real.name))
		self.assertFalse(frappe.db.exists("Company", demo.COMPANY))
		self.assertEqual(frappe.db.count("Fleet Demo Record"), 0)
		for doctype in ("Rental Contract", "Vehicle", "Account", "Fleet Allocation", "GL Entry"):
			self.assertFalse(frappe.db.exists(doctype, {"company": demo.COMPANY}), doctype)
		self.assertFalse(frappe.db.exists("Customer", "Cedar Events"))
		demo.install()

	def test_another_companys_ledger_is_never_deleted(self):
		orphan = self.post_orphan()
		demo.install()
		self.assertIn("blocked", demo.remove())
		self.assertTrue(frappe.db.exists("GL Entry", orphan))
		self.assertTrue(frappe.db.exists("Company", demo.COMPANY))

	def test_scheduled_updates_of_the_company_do_not_keep_it(self):
		demo.install()
		frappe.db.set_value("Company", demo.COMPANY, "sales_monthly_history", "{}")
		self.assertEqual(demo.remove()["kept"], [])

	def test_a_preview_commits_nothing(self):
		demo.install()
		self.make_real_rental(customer="Amelia Hart")
		with patch.object(frappe.db, "commit") as commit:
			self.assertTrue(demo.remove(preview=1)["kept"])
		commit.assert_not_called()

	def test_a_demo_customer_used_for_real_business_is_kept(self):
		demo.install()
		real = self.make_real_rental(customer="Amelia Hart")
		result = demo.remove()
		self.assertTrue(frappe.db.exists("Customer", "Amelia Hart"))
		self.assertTrue(frappe.db.exists("Rental Contract", real.name))
		self.assertTrue([line for line in result["kept"] if "Amelia Hart" in line], result)
		self.assertFalse(frappe.db.exists("Customer", "Cedar Events"))
		# What describes the kept customer stays with them.
		self.assertTrue(frappe.db.exists("Contact", {"first_name": "Amelia", "last_name": "Hart"}))
		self.assertTrue(frappe.db.exists("Driver", {"vf_customer": "Amelia Hart"}))

	def test_a_category_used_for_real_business_keeps_its_prices(self):
		demo.install()
		make_fleet_vehicle("REAL-2", self.company, vf_category="SUV (IFAR)")
		demo.remove()
		self.assertTrue(frappe.db.exists("Vehicle Category", "SUV (IFAR)"))
		self.assertEqual(frappe.db.count("Item Price", {"item_code": "SUV (IFAR) Rental"}), 3)
		self.assertFalse(frappe.db.exists("Vehicle Category", "Economy (ECMR)"))

	def test_what_a_user_adds_to_a_demo_record_is_not_deleted(self):
		demo.install()
		frappe.get_doc("Vehicle", "LK23 XRT").add_comment("Comment", "Keep this one")
		photo = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "scratch.png",
				"content": "picture",
				"attached_to_doctype": "Vehicle",
				"attached_to_name": "LT23 FGA",
				"is_private": 1,
			}
		).insert()
		result = demo.remove()
		for plate in ("LK23 XRT", "LT23 FGA"):
			self.assertTrue(frappe.db.exists("Vehicle", plate), result)
		self.assertTrue(frappe.db.exists("File", photo.name))
		self.assertTrue(photo.exists_on_disk())
		self.assertFalse(frappe.db.exists("Vehicle", "LG73 NPK"))

	def test_nothing_is_removed_while_the_demo_is_in_use(self):
		demo.install()
		count = frappe.db.count("Fleet Demo Record")
		reservation = frappe.get_last_doc(
			"Rental Reservation", {"company": demo.COMPANY, "status": "Enquiry"}
		)
		reservation.notes = "Taken by phone"
		reservation.save()
		result = demo.remove()
		self.assertIn(reservation.name, " ".join(result["blocked"]))
		self.assertEqual(frappe.db.count("Fleet Demo Record"), count)

	def test_any_ledger_history_counts_as_accounting(self):
		self.accounting.stop()
		self.addCleanup(self.accounting.start)
		with patch.object(frappe.db, "exists", side_effect=lambda doctype, *args: doctype == "GL Entry"):
			self.assertTrue(demo.has_accounting())

	def test_a_site_with_accounting_gets_no_invoices(self):
		self.accounting.stop()
		with patch.object(demo, "has_accounting", return_value=True):
			self.assertIn("without invoices", demo.install())
		self.accounting.start()
		self.assertFalse(frappe.db.exists("Sales Invoice", {"company": demo.COMPANY}))
		self.assertNotIn("blocked", demo.remove())

	def test_only_a_system_manager_handles_demo_data(self):
		manager = make_user("demo.manager@example.com", "Fleet Rental Manager")
		with self.set_user(manager):
			self.assertRaises(frappe.PermissionError, demo.install)
			self.assertRaises(frappe.PermissionError, demo.remove)

	def post_orphan(self):
		cash = frappe.db.get_value(
			"Account", {"company": self.company, "account_type": "Cash", "is_group": 0}
		)
		number = frappe.db.sql(
			"select current from tabSeries where name = %s", f"ACC-SINV-{now_datetime().year}-"
		)
		name = f"ACC-SINV-{now_datetime().year}-{(number[0][0] if number else 0) + 1:05d}"
		entry = frappe.get_doc(
			{
				"doctype": "GL Entry",
				"company": self.company,
				"account": cash,
				"debit": 1,
				"voucher_type": "Sales Invoice",
				"voucher_no": name,
				"posting_date": nowdate(),
			}
		)
		entry.name = frappe.generate_hash(length=10)
		entry.db_insert()
		return entry.name

	def make_real_rental(self, customer="Ayesha Khan"):
		category = make_priced_category("Real Fleet", {"Day": 40})
		start = add_days(now_datetime(), 1)
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": make_customer(customer),
				"company": self.company,
				"vehicle_category": category,
				"vehicle": make_fleet_vehicle("REAL-1", self.company, vf_category=category).name,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
			}
		).insert()
		return contract.submit()

	def ledger(self):
		rows = frappe.get_all("GL Entry", filters={"company": self.company}, fields=["debit", "credit"])
		return len(rows), flt(sum(row.debit for row in rows), 2), flt(sum(row.credit for row in rows), 2)
