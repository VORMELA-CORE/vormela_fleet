import frappe
from frappe import _
from frappe.utils import add_days, flt

from vormela_fleet import deposits
from vormela_fleet.utils import column


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	if not (filters.company and filters.from_date and filters.to_date):
		return get_columns(), []
	contracts = frappe.get_list(
		"Rental Contract",
		filters={
			"company": filters.company,
			"docstatus": 1,
			"start_datetime": ("between", [filters.from_date, add_days(filters.to_date, 1)]),
		},
		fields=["name as contract", "customer", "vehicle", "status", "currency", "total_amount"],
		order_by="start_datetime asc",
	)
	names = [row.contract for row in contracts]
	invoices = frappe.get_list(
		"Sales Invoice",
		filters={"vf_contract": ("in", names), "docstatus": 1},
		fields=["vf_contract", "total", "outstanding_amount", "party_account_currency"],
	)
	held = deposits.totals(names, filters.company)
	company_currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	for row in contracts:
		own = [invoice for invoice in invoices if invoice.vf_contract == row.contract]
		row.invoiced = flt(sum(invoice.total for invoice in own), 2)
		row.to_invoice = flt(row.total_amount - row.invoiced, 2)
		row.outstanding = flt(sum(invoice.outstanding_amount for invoice in own), 2)
		row.outstanding_currency = own[0].party_account_currency if own else row.currency
		row.company_currency = company_currency
		row.update(held[row.contract])
	return get_columns(), contracts


def get_columns():
	money = [
		("total_amount", _("Rental Total"), "currency"),
		("invoiced", _("Invoiced"), "currency"),
		("to_invoice", _("Still to Invoice"), "currency"),
		("outstanding", _("Unpaid"), "outstanding_currency"),
		("received", _("Deposit Received"), "company_currency"),
		("refunded", _("Deposit Refunded"), "company_currency"),
		("applied", _("Deposit Applied"), "company_currency"),
		("held", _("Deposit Held"), "company_currency"),
	]
	return [
		column("contract", _("Contract"), "Link", 160, "Rental Contract"),
		column("customer", _("Customer"), "Link", 180, "Customer"),
		column("vehicle", _("Vehicle"), "Link", 110, "Vehicle"),
		column("status", _("Status"), width=100),
		*[column(fieldname, label, "Currency", 140, currency) for fieldname, label, currency in money],
	]
