import frappe
from frappe import _


def validate(doc, method=None):
	if not doc.get("vf_deposit_account"):
		return
	account = frappe.db.get_value(
		"Account", doc.vf_deposit_account, ["company", "root_type", "account_type", "is_group"], as_dict=True
	)
	if (account.company, account.root_type, account.is_group) != (doc.name, "Liability", 0):
		frappe.throw(_("The Security Deposit Account must be a liability account of {0}.").format(doc.name))
	# On a party account ERPNext would offer the deposit as an advance against rent.
	if account.account_type in ("Receivable", "Payable"):
		frappe.throw(_("The Security Deposit Account cannot be a Receivable or Payable account."))
