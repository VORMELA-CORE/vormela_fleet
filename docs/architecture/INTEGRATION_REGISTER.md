# Integration register

| With | Direction | Mechanism | Required | Phase |
|---|---|---|---|---|
| ERPNext masters | read and extend | custom fields, `doc_events` | yes | 2, 3 |
| ERPNext selling | create Quotation | document API | yes | 3 |
| ERPNext accounting | create invoices and payments; react to cancel | document API, `doc_events` | yes | 7 |
| Accounting Dimension (Vehicle) | configure | ERPNext DocType | opt-in | 7 |
| ERPNext Asset | link | custom field on Vehicle | no | 2 |
| HRMS | Vehicle Log, Expense Claim, driver leave | used only if installed | no | 6 |
| Email | notifications | Frappe Notification | site's setup | 8 |
| Vormela Core support service | send request | HTTPS, configurable URL | no; endpoint not defined | 9 |
