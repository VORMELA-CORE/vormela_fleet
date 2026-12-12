import frappe
from frappe import _

from vormela_fleet.utils import column


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	if not (filters.company and filters.from_date and filters.to_date):
		return get_columns(), []
	rows = get_invoice_costs(filters) + get_journal_costs(filters)
	currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	for row in rows:
		row.currency = currency
	return get_columns(), sorted(rows, key=lambda row: (row.vehicle, row.posting_date))


def get_posted(doctype, filters, fields, **conditions):
	return frappe.get_list(
		doctype,
		filters={
			"docstatus": 1,
			"company": filters.company,
			"posting_date": ("between", [filters.from_date, filters.to_date]),
			**conditions,
		},
		fields=["name", "posting_date", *fields],
	)


def get_invoice_costs(filters):
	invoices = get_posted(
		"Purchase Invoice",
		filters,
		["vf_vehicle", "vf_maintenance", "base_net_total"],
		vf_vehicle=filters.vehicle or ("is", "set"),
	)
	return [
		frappe._dict(
			vehicle=invoice.vf_vehicle,
			posting_date=invoice.posting_date,
			voucher_type="Purchase Invoice",
			voucher=invoice.name,
			maintenance=invoice.vf_maintenance,
			amount=invoice.base_net_total,
		)
		for invoice in invoices
	]


def get_journal_costs(filters):
	expense_accounts = frappe.get_all(
		"Account", filters={"company": filters.company, "root_type": "Expense"}, pluck="name"
	)
	lines = frappe.get_all(
		"Journal Entry Account",
		filters={
			"docstatus": 1,
			"account": ("in", expense_accounts),
			"vf_vehicle": filters.vehicle or ("is", "set"),
		},
		fields=["parent", "vf_vehicle", "debit", "credit"],
	)
	names = ("in", [line.parent for line in lines])
	entries = {
		entry.name: entry.posting_date for entry in get_posted("Journal Entry", filters, [], name=names)
	}
	return [
		frappe._dict(
			vehicle=line.vf_vehicle,
			posting_date=entries[line.parent],
			voucher_type="Journal Entry",
			voucher=line.parent,
			amount=line.debit - line.credit,
		)
		for line in lines
		if line.parent in entries
	]


def get_columns():
	return [
		column("vehicle", _("Vehicle"), "Link", options="Vehicle"),
		column("posting_date", _("Date"), "Date", 110),
		{**column("voucher_type", _("Document Type")), "hidden": 1},
		column("voucher", _("Document"), "Dynamic Link", 180, "voucher_type"),
		column("maintenance", _("Maintenance"), "Link", 160, "Vehicle Maintenance"),
		column("amount", _("Net Amount"), "Currency", 130, "currency"),
	]
