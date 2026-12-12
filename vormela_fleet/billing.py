"""Rentals are billed with ordinary Sales Invoices: this drafts them and stops billing anything twice."""

from collections import Counter

import frappe
from frappe import _
from frappe.utils import flt, fmt_money

from vormela_fleet import availability


def billed_amount(contract: str, exclude: str | None = None, lock: bool = True) -> float:
	"""Line totals of the rental's invoices, drafts included and credit notes negative."""
	invoice = frappe.qb.DocType("Sales Invoice")
	query = (
		frappe.qb.from_(invoice)
		.select(invoice.total)
		.where(invoice.vf_contract == contract)
		.where(invoice.docstatus < 2)
	)
	if exclude:
		query = query.where(invoice.name != exclude)
	with availability.retryable():
		rows = (query.for_update() if lock else query).run()
	return flt(sum(row[0] for row in rows), 2)


def validate_sales_invoice(doc, method=None):
	if not doc.vf_contract:
		return
	# Locked so that two invoices of one rental cannot both see room for themselves.
	contract = frappe.db.get_value(
		"Rental Contract",
		doc.vf_contract,
		["docstatus", "company", "customer", "currency", "total_amount"],
		as_dict=True,
		for_update=True,
	)
	if contract.docstatus != 1:
		frappe.throw(_("Rental {0} is not confirmed.").format(doc.vf_contract))
	if (doc.company, doc.customer, doc.currency) != (
		contract.company,
		contract.customer,
		contract.currency,
	):
		frappe.throw(
			_("Rental {0} is for {1} of {2} in {3}.").format(
				doc.vf_contract, contract.customer, contract.company, contract.currency
			)
		)
	left = flt(contract.total_amount - billed_amount(doc.vf_contract, exclude=doc.name), 2)
	if flt(doc.total - left, 2) > 0:
		frappe.throw(
			_("Only {0} of rental {1} is left to invoice.").format(
				fmt_money(max(left, 0), currency=contract.currency), doc.vf_contract
			)
		)


@frappe.whitelist()
def make_sales_invoice(source_name: str, target_doc: str | None = None):
	"""An unsaved invoice for what is not billed yet, saved by the user with their own rights."""
	contract = frappe.get_doc("Rental Contract", source_name)
	contract.check_permission("read")
	frappe.has_permission("Sales Invoice", "create", throw=True)
	if contract.docstatus != 1:
		frappe.throw(_("Confirm the contract first."))
	item = frappe.db.get_value("Vehicle Category", contract.vehicle_category, "rental_item")
	if not item:
		frappe.throw(_("Set a Rental Item on category {0}.").format(contract.vehicle_category))
	lines = unbilled_lines(contract)
	if not lines:
		frappe.throw(_("Everything on this rental is already invoiced."))

	invoice = frappe.new_doc("Sales Invoice")
	invoice.update(
		{
			"company": contract.company,
			"customer": contract.customer,
			"currency": contract.currency,
			"selling_price_list": contract.price_list,
			"ignore_pricing_rule": 1,
			"vf_contract": contract.name,
		}
	)
	charge_item = frappe.db.get_single_value("Fleet Settings", "charge_item") or item
	# One line for a whole period must not print as "1 Day" of the rental item.
	unit = {"uom": "Nos", "conversion_factor": 1} if frappe.db.exists("UOM", "Nos") else {}
	extra_time = {row.name for row in contract.charges if row.charge_type == "Extra Time"}
	for description, amount, charge in lines:
		invoice.append(
			"items",
			{
				**unit,
				"item_code": charge_item if charge and charge not in extra_time else item,
				"description": description,
				"qty": 1,
				"price_list_rate": amount,
				"rate": amount,
				"vf_charge": charge,
			},
		)
	invoice.run_method("set_missing_values")
	invoice.run_method("set_taxes")
	invoice.run_method("calculate_taxes_and_totals")
	return invoice


def unbilled_lines(contract) -> list[tuple[str, float, str | None]]:
	"""(description, amount, charge row) for the part of the rental no invoice covers."""
	left = flt(contract.total_amount - billed_amount(contract.name, lock=False), 2)
	if left <= 0:
		return []
	invoices = frappe.get_all(
		"Sales Invoice", filters={"vf_contract": contract.name, "docstatus": ("<", 2)}, pluck="name"
	)
	billed = Counter()
	for line in frappe.get_all(
		"Sales Invoice Item",
		filters={"parent": ("in", invoices), "vf_charge": ("is", "set")},
		fields=["vf_charge", "amount"],
	):
		billed[line.vf_charge] += line.amount
	charges = [
		(f"{_(row.charge_type)}: {row.reason or contract.name}", open_amount, row.name)
		for row in contract.charges
		if (open_amount := flt(row.amount - billed[row.name], 2)) > 0
	]
	rent = flt(left - sum(amount for _description, amount, _charge in charges), 2)
	rental = _("Rental of vehicle {0} from {1} to {2}, contract {3}").format(
		contract.vehicle,
		frappe.format(contract.start_datetime, "Datetime"),
		frappe.format(contract.end_datetime, "Datetime"),
		contract.name,
	)
	# An adjustment can leave less than the open charges add up to: bill the balance as one line.
	if rent < 0:
		return [(rental, left, None)]
	return [*([(rental, rent, None)] if rent else []), *charges]


def get_revenue(company: str, from_date: str, to_date: str) -> Counter:
	"""Net amount each rental was invoiced in the period, in company currency. Credit notes reduce it."""
	invoices = frappe.get_list(
		"Sales Invoice",
		filters={
			"company": company,
			"docstatus": 1,
			"vf_contract": ("is", "set"),
			"posting_date": ("between", [from_date, to_date]),
		},
		fields=["vf_contract", "base_net_total"],
	)
	revenue = Counter()
	for invoice in invoices:
		revenue[invoice.vf_contract] += invoice.base_net_total
	return revenue


def get_summary(contract) -> dict:
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"vf_contract": contract.name, "docstatus": 1},
		fields=["total", "outstanding_amount"],
	)
	return {
		"invoiced": flt(sum(row.total for row in invoices), 2),
		"outstanding": flt(sum(row.outstanding_amount for row in invoices), 2),
	}
