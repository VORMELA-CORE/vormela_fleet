# 5. Money

Only users with ERPNext rights on Sales Invoice or Journal Entry see the billing actions on a contract (for example an
Accounts Manager or Accounts User).

## Deposits and payments

A deposit is a liability held in the company's **Security Deposit Account**. It is never income.

On a contract, the **Billing** menu offers:

- **Receive Deposit**, up to the agreed amount, into a bank or cash account you choose;
- **Refund Deposit**, up to what is held;
- using the deposit against an invoice of the rental, only as far as it was received.

Each makes an ERPNext Journal Entry that you review and submit. The contract's blue banner shows the amounts invoiced
before tax, unpaid, and the deposit held.

![Billing menu](images/20-billing-menu.png)

Payments, part payments and balances are ordinary ERPNext Payment Entries.

## Invoicing and accounting

**Billing > Invoice** drafts a Sales Invoice for what is not yet billed: the rent line and each charge row. Review it,
add taxes as your ERPNext set-up requires, and submit.

![Sales invoice](images/21-sales-invoice.png)

Rules:

- A charge row is invoiced once. Cancelling the invoice makes it billable again.
- All invoices of a contract (drafts included) cannot exceed its total before tax.
- Corrections are credit notes, not edits of submitted invoices. A fine or toll found after closing goes on a further
  invoice linked to the contract.
- Rental revenue in reports is the net total of submitted rental invoices, credit notes included. Tax and deposits are
  not revenue.
