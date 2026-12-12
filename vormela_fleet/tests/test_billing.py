import frappe
from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
from erpnext.controllers.sales_and_purchase_return import make_return_doc
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, now_datetime, nowdate

from vormela_fleet.billing import make_sales_invoice
from vormela_fleet.deposits import make_deposit_entry
from vormela_fleet.tests.utils import (
	ensure,
	make_accounting,
	make_company,
	make_customer,
	make_fleet_vehicle,
	make_priced_category,
	make_user,
)


class IntegrationTestBilling(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def setUp(self):
		self.accounts = make_accounting(self.company)
		# ERPNext gives a new company a default sales tax; only the tax test wants one.
		frappe.db.set_value("Sales Taxes and Charges Template", {"company": self.company}, "is_default", 0)
		self.category = make_priced_category("Billed", {"Day": 50}, terms_currency="USD", deposit_amount=200)

	def tearDown(self):
		frappe.db.rollback()

	def test_invoice_posts_the_rental_once(self):
		contract = self.contract()
		invoice = self.invoice(contract)
		self.assertEqual((invoice.total, invoice.vf_contract), (100, contract.name))
		self.assertEqual(self.balance(invoice.debit_to, invoice.name), 100)
		self.assertRaisesRegex(frappe.ValidationError, "already invoiced", make_sales_invoice, contract.name)
		self.assertRaisesRegex(frappe.ValidationError, "left to invoice", frappe.copy_doc(invoice).insert)

	def test_a_saved_invoice_stays_with_its_rental(self):
		invoice = make_sales_invoice(self.contract().name).insert()
		invoice.vf_contract = None
		self.assertRaises(frappe.CannotChangeConstantError, invoice.save)

	def test_later_charges_are_billed_separately_and_stay(self):
		contract = self.contract()
		self.invoice(contract)
		self.charge(contract, "Cleaning", 30)
		second = self.invoice(contract)
		self.assertEqual([(row.rate, bool(row.vf_charge)) for row in second.items], [(30, True)])
		contract.reload()
		contract.charges = []
		self.assertRaisesRegex(frappe.ValidationError, "already invoiced", contract.save)

	def test_cancelled_and_credited_invoices_can_be_billed_again(self):
		contract = self.contract()
		self.invoice(contract).cancel()
		invoice = self.invoice(contract)
		credit = make_return_doc("Sales Invoice", invoice.name)
		credit.insert().submit()
		self.assertEqual(credit.vf_contract, contract.name)
		self.assertEqual(self.invoice(contract).total, 100)

	def test_an_adjustment_reduces_what_is_billed(self):
		contract = self.contract()
		self.charge(contract, "Cleaning", 30)
		self.charge(contract, "Adjustment", -40)
		invoice = self.invoice(contract)
		self.assertEqual([row.rate for row in invoice.items], [60, 30])
		invoice.cancel()
		# Less is left than the open charges add up to.
		self.charge(contract, "Adjustment", -70)
		self.assertEqual([row.rate for row in self.invoice(contract).items], [20])

	def test_part_payment_leaves_the_rest_outstanding(self):
		invoice = self.invoice(self.contract())
		payment = get_payment_entry("Sales Invoice", invoice.name, bank_account=self.accounts.cash)
		payment.paid_amount = payment.received_amount = 40
		payment.references[0].allocated_amount = 40
		payment.insert().submit()
		invoice.reload()
		self.assertEqual(invoice.outstanding_amount, 60)

	def test_taxes_come_from_erpnext_and_do_not_use_up_the_rental(self):
		template = frappe.get_doc(
			{
				"doctype": "Sales Taxes and Charges Template",
				"title": "Rental VAT",
				"company": self.company,
				"is_default": 1,
				"taxes": [
					{
						"charge_type": "On Net Total",
						"account_head": self.accounts.tax,
						"description": "VAT",
						"rate": 10,
					}
				],
			}
		).insert()
		contract = self.contract()
		invoice = self.invoice(contract)
		self.assertEqual((invoice.taxes_and_charges, invoice.grand_total), (template.name, 110))
		self.assertEqual(self.balance(self.accounts.tax, invoice.name), -10)
		self.assertRaisesRegex(frappe.ValidationError, "already invoiced", make_sales_invoice, contract.name)

	def test_foreign_currency_rental_is_billed_in_its_currency(self):
		ensure({"doctype": "Currency", "currency_name": "EUR", "enabled": 1}, "EUR")
		ensure(
			{"doctype": "Price List", "price_list_name": "Euro Rates", "currency": "EUR", "selling": 1},
			"Euro Rates",
		)
		category = make_priced_category("Euro", {})
		item = frappe.db.get_value("Vehicle Category", category, "rental_item")
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": item,
				"price_list": "Euro Rates",
				"uom": "Day",
				"price_list_rate": 40,
			}
		).insert()
		frappe.get_doc(
			{
				"doctype": "Currency Exchange",
				"date": nowdate(),
				"from_currency": "EUR",
				"to_currency": "USD",
				"exchange_rate": 1.5,
				"for_selling": 1,
			}
		).insert()
		receivable = frappe.get_doc(
			{
				"doctype": "Account",
				"account_name": "Debtors EUR",
				"company": self.company,
				"parent_account": frappe.db.get_value("Account", self.accounts.receivable, "parent_account"),
				"account_type": "Receivable",
				"account_currency": "EUR",
			}
		).insert()
		customer = frappe.get_doc("Customer", make_customer("Euro Visitor"))
		customer.default_currency = "EUR"
		customer.append("accounts", {"company": self.company, "account": receivable.name})
		customer.save()

		contract = self.contract(category=category, customer=customer.name, price_list="Euro Rates")
		invoice = self.invoice(contract)
		self.assertEqual((invoice.currency, invoice.total, invoice.base_total), ("EUR", 80, 120))

	def test_deposit_is_a_liability_and_never_an_advance(self):
		contract = self.contract()
		self.deposit(contract, "receive", 200)
		self.assertEqual(self.balance(self.accounts.deposit), -200)
		self.assertEqual(self.balance(self.accounts.income), 0)

		advance = self.advance(60)
		invoice = make_sales_invoice(contract.name)
		invoice.set_advances()
		# An ordinary advance is offered against the rent; the deposit is not.
		self.assertEqual([row.reference_name for row in invoice.advances], [advance.name])
		invoice.advances = []
		invoice.insert().submit()
		self.deposit(contract, "apply", 30, invoice=invoice.name)
		invoice.reload()
		self.assertEqual(invoice.outstanding_amount, 70)
		self.deposit(contract, "refund", 170)
		self.assertEqual(self.balance(self.accounts.deposit), 0)
		self.assertEqual(self.balance(self.accounts.cash), 90)
		contract.run_method("onload")
		self.assertEqual(
			contract.get_onload("billing"), {"invoiced": 100, "outstanding": 70, "deposit_held": 0}
		)

	def test_deposit_cannot_be_overtaken_or_overpaid_back(self):
		contract = self.contract()
		self.assertRaisesRegex(
			frappe.ValidationError, "agreed deposit", self.deposit, contract, "receive", 201
		)
		self.assertRaisesRegex(frappe.ValidationError, "Only", self.deposit, contract, "refund", 1)
		receipt = self.deposit(contract, "receive", 200)
		self.deposit(contract, "refund", 150)
		self.assertRaisesRegex(frappe.ValidationError, "Only", self.deposit, contract, "refund", 51)
		self.assertRaisesRegex(frappe.ValidationError, "refunds", receipt.cancel)
		self.deposit(contract, "receive", 150)
		self.assertRaisesRegex(frappe.ValidationError, "agreed deposit", self.deposit, contract, "receive", 1)

	def test_deposit_account_must_be_a_plain_liability(self):
		company = frappe.get_doc("Company", self.company)
		for account in (self.accounts.cash, self.accounts.payable):
			company.vf_deposit_account = account
			self.assertRaises(frappe.ValidationError, company.save)
			company.reload()

	def test_billing_needs_accounting_rights(self):
		contract = self.contract()
		manager = make_user("bill.manager@example.com", "Fleet Rental Manager")
		accountant = make_user("bill.accounts@example.com", "Accounts User")
		with self.set_user(manager):
			self.assertRaises(frappe.PermissionError, make_sales_invoice, contract.name)
			self.assertRaises(
				frappe.PermissionError, make_deposit_entry, contract.name, "receive", 10, self.accounts.cash
			)
			opened = frappe.get_doc("Rental Contract", contract.name)
			opened.run_method("onload")
			self.assertFalse(opened.get("__onload"))
		with self.set_user(accountant):
			self.invoice(contract)
			self.deposit(contract, "receive", 200)

	def advance(self, amount):
		payment = frappe.get_doc(
			{
				"doctype": "Payment Entry",
				"payment_type": "Receive",
				"company": self.company,
				"party_type": "Customer",
				"party": make_customer(),
				"paid_from": self.accounts.receivable,
				"paid_to": self.accounts.cash,
				"paid_amount": amount,
				"received_amount": amount,
				"source_exchange_rate": 1,
				"target_exchange_rate": 1,
			}
		).insert()
		return payment.submit()

	def test_charges_have_their_own_item_and_credit_notes_reopen_them(self):
		item = frappe.copy_doc(frappe.get_doc("Item", "Billed Rental"))
		item.item_code = item.item_name = "Rental Extras"
		item.insert()
		frappe.db.set_single_value("Fleet Settings", "charge_item", item.name)
		contract = self.contract()
		self.charge(contract, "Cleaning", 30)
		invoice = self.invoice(contract)
		self.assertEqual(
			[(row.item_code, row.uom) for row in invoice.items],
			[("Billed Rental", "Nos"), ("Rental Extras", "Nos")],
		)
		make_return_doc("Sales Invoice", invoice.name).insert().submit()
		self.assertEqual(
			[(row.rate, bool(row.vf_charge)) for row in self.invoice(contract).items],
			[(100, False), (30, True)],
		)

	def test_contract_with_accounting_documents_cannot_be_cancelled(self):
		contract = self.contract()
		receipt = self.deposit(contract, "receive", 200)
		self.assert_cancel_refused(contract)
		receipt.cancel()
		self.invoice(contract)
		self.assert_cancel_refused(contract)

	def assert_cancel_refused(self, contract):
		# Frappe finds the links after writing; a request would roll that back.
		frappe.db.savepoint("cancel")
		doc = frappe.get_doc("Rental Contract", contract.name)
		self.assertRaises(frappe.LinkExistsError, doc.cancel)
		frappe.db.rollback(save_point="cancel")

	def contract(self, category=None, **values):
		category = category or self.category
		start = now_datetime()
		plate = f"B-{self._testMethodName[5:25]}".upper()
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": make_customer(),
				"company": self.company,
				"vehicle_category": category,
				"vehicle": make_fleet_vehicle(plate, self.company, vf_category=category).name,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
				**values,
			}
		).insert()
		return contract.submit()

	def charge(self, contract, charge_type, amount):
		contract.reload()
		contract.append("charges", {"charge_type": charge_type, "amount": amount, "reason": charge_type})
		contract.save()

	def invoice(self, contract):
		return make_sales_invoice(contract.name).insert().submit()

	def deposit(self, contract, action, amount, **values):
		if action != "apply":
			values.setdefault("account", self.accounts.cash)
		entry = make_deposit_entry(contract.name, action, amount, **values)
		return entry.insert().submit()

	def balance(self, account, voucher=None):
		filters = {"account": account, "is_cancelled": 0}
		if voucher:
			filters["voucher_no"] = voucher
		rows = frappe.get_all("GL Entry", filters=filters, fields=["debit", "credit"])
		return flt(sum(row.debit - row.credit for row in rows), 2)
