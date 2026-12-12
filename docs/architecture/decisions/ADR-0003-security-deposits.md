# ADR-0003: Security deposits

Status: accepted 2026-12-09, option B, proven by `tests/test_billing.py`.

**Context.** A deposit is a liability, must not become revenue, and must not be absorbed into an invoice by accident.

**Option A.** Customer advance by Payment Entry, with the Company setting `book_advance_payments_in_separate_party_account`.
Fully standard. The setting is company wide, deposits mix with rent prepayments, and automatic advance allocation can
use a deposit to pay rent.

**Option B (preferred if ERPNext accepts it).** A dedicated "Customer Security Deposits" liability account; receive,
apply and refund with standard accounting documents. Keeps deposits apart. Needs a check of which account type and
document allow a customer party there.

**Decision.** Option B, with a plain liability account: no account type and no customer on the deposit line. The
account is chosen per company (`Company.vf_deposit_account`). Receipt, refund and use against an invoice are Journal
Entries that name the Rental Contract; the amount held is calculated from them and never stored.

**Verified on ERPNext 16:** the entries post; the deposit never reaches income; ERPNext does not offer it as an advance
on the rental invoice; part of it can pay that invoice. A Receivable account was rejected because ERPNext would then
require a customer on the line and could offer the money as an advance.

**Limits.** Rentals in the company currency only. A Journal Entry that does not name the contract is not counted.
