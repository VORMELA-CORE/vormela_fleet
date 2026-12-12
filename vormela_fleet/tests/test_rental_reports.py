import frappe
from erpnext.controllers.sales_and_purchase_return import make_return_doc
from frappe.desk.query_report import run
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, get_datetime, now_datetime, nowdate

from vormela_fleet.billing import make_sales_invoice
from vormela_fleet.deposits import make_deposit_entry
from vormela_fleet.tests.utils import (
	make_accounting,
	make_company,
	make_customer,
	make_fleet_vehicle,
	make_priced_category,
	make_user,
)


class IntegrationTestRentalReports(IntegrationTestCase):
	def setUp(self):
		# A company of its own, so the totals hold only this test's records.
		self.company = make_company("Report Fleet", "RF")
		self.accounts = make_accounting(self.company)
		frappe.db.set_value("Sales Taxes and Charges Template", {"company": self.company}, "is_default", 0)
		self.category = make_priced_category(
			"Reported", {"Day": 50}, terms_currency="USD", deposit_amount=200
		)
		self.vehicle = make_fleet_vehicle("REP-1", self.company, vf_category=self.category).name
		self.contract = self.make_contract()

	def tearDown(self):
		frappe.db.rollback()

	def test_revenue_equals_the_income_posted(self):
		invoice = make_sales_invoice(self.contract.name).insert().submit()
		rows = self.run_report("Rental Revenue", group_by="Customer")
		self.assertEqual(
			[(row.group, row.rentals, row.days, row.revenue) for row in rows],
			[(self.contract.customer, 1, 2, 100)],
		)
		income = frappe.get_all(
			"GL Entry",
			filters={"account": self.accounts.income, "voucher_no": invoice.name, "is_cancelled": 0},
			pluck="credit",
		)
		self.assertEqual(flt(sum(income), 2), 100)

		make_return_doc("Sales Invoice", invoice.name).insert().submit()
		self.assertEqual(self.run_report("Rental Revenue", group_by="Vehicle")[0].revenue, 0)

	def test_profitability_takes_vehicle_costs_from_revenue(self):
		make_sales_invoice(self.contract.name).insert().submit()
		expense = frappe.db.get_value(
			"Account", {"company": self.company, "root_type": "Expense", "is_group": 0, "account_type": ""}
		)
		frappe.get_doc(
			{
				"doctype": "Journal Entry",
				"company": self.company,
				"posting_date": nowdate(),
				"accounts": [
					{"account": expense, "debit_in_account_currency": 30, "vf_vehicle": self.vehicle},
					{"account": self.accounts.cash, "credit_in_account_currency": 30},
				],
			}
		).insert().submit()
		row = self.run_report("Vehicle Profitability")[0]
		self.assertEqual((row["revenue"], row["cost"], row["profit"]), (100, 30, 70))

	def test_billing_shows_invoices_and_deposit_movements(self):
		cash = self.accounts.cash
		make_deposit_entry(self.contract.name, "receive", 200, cash).insert().submit()
		invoice = make_sales_invoice(self.contract.name).insert().submit()
		make_deposit_entry(self.contract.name, "apply", 30, invoice=invoice.name).insert().submit()
		make_deposit_entry(self.contract.name, "refund", 120, cash).insert().submit()
		row = self.run_report("Rental Billing")[0]
		self.assertEqual([row[key] for key in ("invoiced", "to_invoice", "outstanding")], [100, 0, 70])
		self.assertEqual(
			[row[key] for key in ("received", "refunded", "applied", "held")], [200, 120, 30, 50]
		)

	def test_utilization_counts_actual_time_in_the_period(self):
		start = get_datetime(add_days(nowdate(), -10))
		self.contract.db_set(
			{"handed_over_at": add_days(start, -1), "returned_at": add_days(start, 2), "status": "Returned"}
		)
		row = self.run_report(
			"Vehicle Utilization", from_date=start.date(), to_date=add_days(start, 9).date()
		)[0]
		self.assertEqual((row["rented"], row["idle"], row["utilization"]), (2, 8, 20))

	def test_activity_separates_overdue_from_due_soon(self):
		now = now_datetime()
		self.contract.db_set({"status": "Active", "end_datetime": add_days(now, -2)})
		overdue = self.run_report("Rental Activity", view="Overdue")
		self.assertEqual([row.document for row in overdue], [self.contract.name])
		self.assertGreater(overdue[0].hours_late, 47)
		self.assertEqual(self.run_report("Rental Activity", view="Due Back Soon"), [])
		self.contract.db_set("end_datetime", add_days(now, 2))
		self.assertEqual(len(self.run_report("Rental Activity", view="Due Back Soon")), 1)
		self.assertEqual(self.run_report("Rental Activity", view="Overdue"), [])

	def test_operations_reports_need_no_company(self):
		self.contract.db_set({"status": "Active"})
		rows = self.run_report("Rental Activity", view="Out Now", company="")
		self.assertIn(self.contract.name, [row.document for row in rows])
		self.assertIn(
			self.vehicle, [row.vehicle for row in self.run_report("Vehicle Utilization", company="")]
		)

	def test_money_reports_are_for_accounting_roles(self):
		manager = make_user("report.manager@example.com", "Fleet Rental Manager")
		with self.set_user(manager):
			for report in ("Rental Revenue", "Vehicle Profitability", "Rental Billing"):
				self.assertRaises(frappe.PermissionError, self.run_report, report)
			self.run_report("Vehicle Utilization")
			self.run_report("Rental Activity", view="Out Now")

	def test_reports_keep_to_the_users_company(self):
		make_sales_invoice(self.contract.name).insert().submit()
		accountant = make_user("report.other@example.com", "Accounts User")
		frappe.permissions.add_user_permission("Company", make_company("North Fleet", "NF"), accountant)
		with self.set_user(accountant):
			for report in (
				"Rental Revenue",
				"Vehicle Profitability",
				"Rental Billing",
				"Vehicle Utilization",
			):
				self.assertEqual(self.run_report(report), [], report)

	def make_contract(self):
		start = now_datetime()
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": make_customer(),
				"company": self.company,
				"vehicle_category": self.category,
				"vehicle": self.vehicle,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
			}
		).insert()
		return contract.submit()

	def run_report(self, report, **filters):
		filters = {
			"company": self.company,
			"from_date": add_days(nowdate(), -30),
			"to_date": add_days(nowdate(), 30),
			**filters,
		}
		rows = run(report, {key: str(value) for key, value in filters.items()})["result"]
		# Drop the total row some reports add.
		return [frappe._dict(row) for row in rows if isinstance(row, dict)]
