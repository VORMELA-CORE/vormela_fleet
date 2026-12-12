"""Security deposits sit in the company's deposit account and move by Journal Entry. See ADR-0003."""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money, nowdate

from vormela_fleet import availability


def deposit_account(company: str) -> str:
	account = frappe.get_cached_value("Company", company, "vf_deposit_account")
	if not account:
		frappe.throw(_("Set the Security Deposit Account on company {0}.").format(company))
	return account


def movements(contract: str, account: str, exclude: str | None = None, lock: bool = True) -> list[dict]:
	"""Debits and credits of the rental's deposit, drafts included. Locked unless only shown."""
	entry = frappe.qb.DocType("Journal Entry")
	line = frappe.qb.DocType("Journal Entry Account")
	query = (
		frappe.qb.from_(line)
		.join(entry)
		.on(line.parent == entry.name)
		.select(entry.docstatus, line.debit, line.credit)
		.where(entry.vf_contract == contract)
		.where(line.account == account)
		.where(entry.docstatus < 2)
	)
	if exclude:
		query = query.where(entry.name != exclude)
	with availability.retryable():
		return (query.for_update() if lock else query).run(as_dict=True)


def held(contract: str, company: str) -> float:
	account = frappe.get_cached_value("Company", company, "vf_deposit_account")
	rows = [row for row in movements(contract, account, lock=False) if row.docstatus == 1]
	return flt(sum(row.credit - row.debit for row in rows), 2)


def totals(contracts: list[str], company: str) -> dict[str, dict]:
	"""Received, refunded, applied and held for each rental, from submitted entries."""
	result = {name: dict.fromkeys(("received", "refunded", "applied", "held"), 0) for name in contracts}
	account = frappe.get_cached_value("Company", company, "vf_deposit_account")
	entries = dict(
		frappe.get_all(
			"Journal Entry",
			filters={"vf_contract": ("in", contracts), "docstatus": 1},
			fields=["name", "vf_contract"],
			as_list=True,
		)
	)
	lines = frappe.get_all(
		"Journal Entry Account",
		filters={"parent": ("in", list(entries))},
		fields=["parent", "account", "debit", "credit", "reference_type"],
	)
	# An entry that also settles an invoice used the deposit; any other debit paid it back.
	applied = {line.parent for line in lines if line.reference_type == "Sales Invoice"}
	for line in lines:
		if line.account != account:
			continue
		row = result[entries[line.parent]]
		row["received"] = flt(row["received"] + line.credit, 2)
		used = "applied" if line.parent in applied else "refunded"
		row[used] = flt(row[used] + line.debit, 2)
		row["held"] = flt(row["held"] + line.credit - line.debit, 2)
	return result


def validate_journal_entry(doc, method=None):
	if not doc.vf_contract:
		return
	contract = lock_contract(doc.vf_contract)
	if contract.docstatus != 1 or contract.company != doc.company:
		frappe.throw(_("Choose a confirmed rental of {0}.").format(doc.company))
	account = frappe.get_cached_value("Company", doc.company, "vf_deposit_account")
	lines = [line for line in doc.accounts if line.account == account]
	if not lines:
		return
	if contract.currency != frappe.get_cached_value("Company", doc.company, "default_currency"):
		frappe.throw(_("Deposits are handled only for rentals in the company currency."))

	others = movements(doc.vf_contract, account, exclude=doc.name)
	credit = flt(sum(line.credit for line in lines), 2)
	debit = flt(sum(line.debit for line in lines), 2)
	# Held now, counting draft receipts so that two cannot be prepared for the same money.
	holding = sum(row.credit - (row.debit if row.docstatus == 1 else 0) for row in others)
	if credit and flt(holding + credit - contract.deposit_amount, 2) > 0:
		frappe.throw(
			_("The agreed deposit is {0}.").format(
				fmt_money(contract.deposit_amount, currency=contract.currency)
			)
		)
	received = sum(row.credit for row in others if row.docstatus == 1)
	available = flt(received - sum(row.debit for row in others), 2)
	if debit and flt(debit - available, 2) > 0:
		frappe.throw(
			_("Only {0} of this deposit can still be refunded or applied.").format(
				fmt_money(max(available, 0), currency=contract.currency)
			)
		)


def before_cancel_journal_entry(doc, method=None):
	if not doc.vf_contract:
		return
	lock_contract(doc.vf_contract)
	account = frappe.get_cached_value("Company", doc.company, "vf_deposit_account")
	others = movements(doc.vf_contract, account, exclude=doc.name)
	received = sum(row.credit for row in others if row.docstatus == 1)
	if flt(sum(row.debit for row in others) - received, 2) > 0:
		frappe.throw(_("Cancel the refunds of this deposit first."))


def lock_contract(name: str):
	return frappe.db.get_value(
		"Rental Contract",
		name,
		["docstatus", "company", "customer", "currency", "deposit_amount"],
		as_dict=True,
		for_update=True,
	)


@frappe.whitelist(methods=["POST"])
def make_deposit_entry(
	contract: str, action: str, amount: float, account: str | None = None, invoice: str | None = None
):
	"""An unsaved Journal Entry that receives, refunds or applies a deposit."""
	rental = frappe.get_doc("Rental Contract", contract)
	rental.check_permission("read")
	frappe.has_permission("Journal Entry", "create", throw=True)
	if flt(amount) <= 0:
		frappe.throw(_("Enter an amount above zero."))
	deposit = {"account": deposit_account(rental.company)}
	if action == "apply":
		other = receivable_line(rental, invoice)
	elif action in ("receive", "refund") and account:
		other = {"account": account}
	else:
		frappe.throw(_("Choose the bank or cash account."))

	debit, credit = (other, deposit) if action == "receive" else (deposit, other)
	entry = frappe.new_doc("Journal Entry")
	entry.update(
		{
			"company": rental.company,
			"posting_date": nowdate(),
			"vf_contract": rental.name,
			"user_remark": _("Security deposit of rental {0}").format(rental.name),
		}
	)
	entry.append("accounts", {**debit, "debit_in_account_currency": flt(amount)})
	entry.append("accounts", {**credit, "credit_in_account_currency": flt(amount)})
	return entry


def receivable_line(rental, invoice: str | None) -> dict:
	values = invoice and frappe.db.get_value(
		"Sales Invoice", invoice, ["vf_contract", "docstatus", "debit_to"], as_dict=True
	)
	if not values or (values.vf_contract, values.docstatus) != (rental.name, 1):
		frappe.throw(_("Choose a submitted invoice of this rental."))
	return {
		"account": values.debit_to,
		"party_type": "Customer",
		"party": rental.customer,
		"reference_type": "Sales Invoice",
		"reference_name": invoice,
	}
